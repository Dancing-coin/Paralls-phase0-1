import logging

from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import GameplayOutboxEntry
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.models.mental_catalyst_contract import (
    CatalystKind,
    CatalystReceipt,
    MentalCatalystRequest,
    MentalCatalystResponse,
    intensity_from_label,
)
from app.services.catalyst_resistance_calculator import ResistanceCalculator
from app.services.catalyst_command_adapter import CatalystCommandAdapter


logger = logging.getLogger(__name__)


class MentalCatalystProcessor:
    def __init__(
        self, *, resistance_calculator: ResistanceCalculator | None = None,
        command_store: GameplayEventStore | None = None,
    ) -> None:
        self._receipts: list[MentalCatalystResponse] = []
        self._request_index: dict[str, MentalCatalystRequest] = {}
        self._effective_history: list[tuple[str, int, float]] = []
        self._resistance_calculator = resistance_calculator
        self._command_store = command_store
        self._command_adapter = CatalystCommandAdapter()
        self._pending_catalysts: dict[str, tuple[MentalCatalystRequest, MentalCatalystResponse]] = {}

    def process(
        self,
        request: MentalCatalystRequest,
        resistance: float | None = None,
        current_ts: int | None = None,
        *,
        stage_command: bool = True,
    ) -> MentalCatalystResponse:
        if current_ts is None:
            raise ValueError("current_ts_required")
        final_intensity = (intensity_from_label(request.intensity_label)
            if request.intensity_label is not None else request.intensity)
        if resistance is None:
            resistance = (self._resistance_calculator.calculate(request)
                if self._resistance_calculator is not None else 0.0)
        if isinstance(resistance, bool) or not isinstance(resistance, (int, float)) or not 0.0 <= resistance <= 1.0:
            raise ValueError("resistance_out_of_range")

        if request.expires_at is not None and current_ts >= request.expires_at:
            receipt = CatalystReceipt.immune
            reason = "expired"
            effective_intensity = 0.0
        else:
            effective_intensity = max(0.0, final_intensity - resistance)
            if effective_intensity <= 0:
                receipt = CatalystReceipt.immune
                reason = "resistance_full"
            elif effective_intensity < final_intensity * 0.5:
                receipt = CatalystReceipt.resisted
                reason = "resistance_partial"
            else:
                receipt = CatalystReceipt.accepted
                reason = None

        response = MentalCatalystResponse(
            request_id=request.request_id,
            receipt=receipt,
            original_intensity=final_intensity,
            resistance=float(resistance),
            effective_intensity=effective_intensity,
            accepted_at=current_ts if receipt == CatalystReceipt.accepted else None,
            reason=reason,
        )
        if stage_command:
            self._stage_command(request, response)
        else:
            self.restore_prepared_catalyst(request, response)
        self._receipts.append(response)
        self._request_index[request.request_id] = request
        if receipt in {CatalystReceipt.accepted, CatalystReceipt.resisted}:
            self._effective_history.append(
                (request.target_ref, current_ts, effective_intensity)
            )
        logger.info("mental_catalyst.request_id=%s receipt=%s", request.request_id, receipt.value)
        return response

    def stage_accepted_command(self, request_id: str) -> None:
        if self._command_store is None:
            return
        request, response = self._pending_catalysts[request_id]
        self._stage_command(request, response)

    def prepared_catalyst(self, request_id: str) -> dict | None:
        prepared = self._pending_catalysts.get(request_id)
        if prepared is None:
            return None
        request, receipt = prepared
        return {"request": request.model_dump(mode="json"), "receipt": receipt.model_dump(mode="json")}

    def restore_prepared_catalyst(self, request: MentalCatalystRequest, receipt: MentalCatalystResponse) -> None:
        if self._command_store is not None and receipt.receipt == CatalystReceipt.accepted:
            self._pending_catalysts[request.request_id] = (request, receipt)

    def discard_prepared_catalyst(self, request_id: str) -> None:
        self._pending_catalysts.pop(request_id, None)

    def _stage_command(self, request: MentalCatalystRequest, response: MentalCatalystResponse) -> None:
        store = self._command_store
        if store is None or response.receipt != CatalystReceipt.accepted:
            return
        revisions = {}
        if request.kind == CatalystKind.impulse:
            actor_ref = request.target_ref if request.target_ref.startswith("character:") else f"character:{request.target_ref}"
            stream_id = f"gameplay:survival:{actor_ref}"
            revisions[stream_id] = store.get_stream_head(stream_id)
        elif request.kind == CatalystKind.opportunity:
            actor_ref = request.target_ref if request.target_ref.startswith("character:") else f"character:{request.target_ref}"
            stream_id = f"daily-rhythm:{actor_ref.removeprefix('character:')}"
            revisions[stream_id] = store.get_stream_head(stream_id)
        elif request.kind == CatalystKind.fact_reveal:
            actor_ref = request.target_ref if request.target_ref.startswith("character:") else f"character:{request.target_ref}"
            stream_id = f"information:{actor_ref.removeprefix('character:')}"
            revisions[stream_id] = store.get_stream_head(stream_id)
        command = self._command_adapter.convert_catalyst_to_command(request, response, revisions)
        assert command is not None
        command_payload = command.model_dump(mode="json")
        existing = store.get_by_idempotency(command.principal_ref, command.idempotency_key)
        if existing is not None:
            entry = store.get_outbox(f"outbox:{command.command_id}")
            previous = entry.payload_projection["command"]
            # A retry keeps the version pins captured during first admission.
            command_payload["expected_revisions"] = previous["expected_revisions"]
            if previous != command_payload:
                raise ValueError("catalyst_command_idempotency_conflict")
            return
        batch = build_atomic_event_batch(
            command_id=f"admission:{command.command_id}", principal_ref=command.principal_ref,
            stream_id=command.command_id, expected_revision=0,
            event_specs=[("siming.catalyst.command_admitted", {"request_id": request.request_id, "command": command_payload})],
            idempotency_key=command.idempotency_key, causation_id=command.causation_id,
            correlation_id=command.correlation_id,
        )
        batch.outbox_entries.append(GameplayOutboxEntry(
            outbox_id=f"outbox:{command.command_id}", transaction_id=batch.transaction_id,
            event_id=batch.events[0].event_id, global_sequence=0, topic=GameplayOutboxDispatcher.COMMAND_TOPIC,
            audience="owner", payload_projection={"command": command_payload},
        ))
        result = store.append_batch(batch)
        if not result.committed:
            raise ValueError(result.failure.error_code if result.failure else "catalyst_command_admission_rejected")

    def get_accumulated_intensity(self, target_ref: str, since_ts: int) -> float:
        if not target_ref:
            raise ValueError("target_ref_required")
        return sum(
            intensity
            for target, processed_at, intensity in self._effective_history
            if target == target_ref and processed_at >= since_ts
        )

    def list_receipts(self) -> list[MentalCatalystResponse]:
        return list(self._receipts)

    def query_receipts(
        self, *, receipt: CatalystReceipt | None = None,
        after_ts: int | None = None, before_ts: int | None = None,
        target_ref: str | None = None, kind: CatalystKind | None = None,
    ) -> list[MentalCatalystResponse]:
        results = []
        for response in self._receipts:
            if receipt is not None and response.receipt != receipt:
                continue
            if after_ts is not None and (
                response.accepted_at is None or response.accepted_at < after_ts
            ):
                continue
            if before_ts is not None and (
                response.accepted_at is None or response.accepted_at > before_ts
            ):
                continue
            if target_ref is not None or kind is not None:
                request = self._request_index.get(response.request_id)
                if request is None:
                    continue
                if target_ref is not None and request.target_ref != target_ref:
                    continue
                if kind is not None and request.kind != kind:
                    continue
            results.append(response)
        return results

    def get_receipt(self, request_id: str) -> MentalCatalystResponse | None:
        return next((response for response in self._receipts if response.request_id == request_id), None)

    def get_receipt_stats(self) -> dict[str, int]:
        stats = {receipt.value: 0 for receipt in CatalystReceipt}
        for response in self._receipts:
            stats[response.receipt.value] += 1
        return stats
