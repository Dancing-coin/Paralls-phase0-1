import logging

from app.models.mental_catalyst_contract import (
    CatalystKind,
    CatalystReceipt,
    MentalCatalystRequest,
    MentalCatalystResponse,
    intensity_from_label,
)
from app.services.catalyst_resistance_calculator import ResistanceCalculator


logger = logging.getLogger(__name__)


class MentalCatalystProcessor:
    def __init__(self, *, resistance_calculator: ResistanceCalculator | None = None) -> None:
        self._receipts: list[MentalCatalystResponse] = []
        self._request_index: dict[str, MentalCatalystRequest] = {}
        self._effective_history: list[tuple[str, int, float]] = []
        self._resistance_calculator = resistance_calculator

    def process(
        self,
        request: MentalCatalystRequest,
        resistance: float | None = None,
        current_ts: int | None = None,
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
        self._receipts.append(response)
        self._request_index[request.request_id] = request
        if receipt in {CatalystReceipt.accepted, CatalystReceipt.resisted}:
            self._effective_history.append(
                (request.target_ref, current_ts, effective_intensity)
            )
        logger.info("mental_catalyst.request_id=%s receipt=%s", request.request_id, receipt.value)
        return response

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
