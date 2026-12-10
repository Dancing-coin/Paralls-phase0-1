from collections.abc import Mapping

from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.models.mental_catalyst_contract import (
    CatalystKind, CatalystReceipt, MentalCatalystRequest, MentalCatalystResponse,
)


class CatalystCommandAdapter:
    DEFAULT_IMPULSE_TTL = 86_400

    _TYPES = {
        CatalystKind.impulse: "survival.apply_impulse",
        CatalystKind.opportunity: "morale.apply_opportunity",
        CatalystKind.fact_reveal: "information.reveal_fact",
    }

    def convert_catalyst_to_command(
        self,
        request: MentalCatalystRequest,
        receipt: MentalCatalystResponse,
        expected_revisions: Mapping[str, int],
    ) -> GameplayCommandEnvelope | None:
        if receipt.receipt != CatalystReceipt.accepted:
            return None
        if receipt.request_id != request.request_id or receipt.accepted_at is None:
            raise ValueError("catalyst_command_receipt_mismatch")
        key = request.request_id
        expires_at = request.expires_at
        if request.kind == CatalystKind.impulse and expires_at is None:
            expires_at = request.issued_at + self.DEFAULT_IMPULSE_TTL
        return GameplayCommandEnvelope(
            command_id=f"siming-command:{key}",
            command_type=self._TYPES[request.kind],
            command_version=1,
            principal_ref="system:siming",
            actor_ref=request.target_ref,
            idempotency_key=key,
            expected_revisions=dict(expected_revisions),
            causation_id=key,
            correlation_id=key,
            source_ref=request.source_ref,
            submitted_at=str(receipt.accepted_at),
            payload={
                "request_id": key,
                "catalyst_kind": request.kind.value,
                "effective_intensity": receipt.effective_intensity,
                "reason": request.reason,
                "expires_at": expires_at,
                "stimulus": dict(request.payload),
            },
        )
