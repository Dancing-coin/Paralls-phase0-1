import logging

from app.models.mental_catalyst_contract import (
    CatalystReceipt,
    MentalCatalystRequest,
    MentalCatalystResponse,
)


logger = logging.getLogger(__name__)


class MentalCatalystProcessor:
    def __init__(self) -> None:
        self._receipts: list[MentalCatalystResponse] = []
        self._effective_history: list[tuple[str, int, float]] = []

    def process(
        self,
        request: MentalCatalystRequest,
        resistance: float,
        current_ts: int,
    ) -> MentalCatalystResponse:
        if isinstance(resistance, bool) or not isinstance(resistance, (int, float)) or not 0.0 <= resistance <= 1.0:
            raise ValueError("resistance_out_of_range")

        if request.expires_at is not None and current_ts >= request.expires_at:
            receipt = CatalystReceipt.immune
            reason = "expired"
            effective_intensity = 0.0
        else:
            effective_intensity = max(0.0, request.intensity - resistance)
            if effective_intensity <= 0:
                receipt = CatalystReceipt.immune
                reason = "resistance_full"
            elif effective_intensity < request.intensity * 0.5:
                receipt = CatalystReceipt.resisted
                reason = "resistance_partial"
            else:
                receipt = CatalystReceipt.accepted
                reason = None

        response = MentalCatalystResponse(
            request_id=request.request_id,
            receipt=receipt,
            original_intensity=request.intensity,
            resistance=float(resistance),
            effective_intensity=effective_intensity,
            accepted_at=current_ts if receipt == CatalystReceipt.accepted else None,
            reason=reason,
        )
        self._receipts.append(response)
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
