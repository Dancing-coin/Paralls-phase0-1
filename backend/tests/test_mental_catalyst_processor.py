import logging

import pytest
from pydantic import ValidationError

from app.models.mental_catalyst_contract import (
    CatalystIntensity,
    CatalystKind,
    CatalystReceipt,
    MentalCatalystRequest,
    intensity_from_label,
)
from app.services.mental_catalyst_processor import MentalCatalystProcessor


def request(*, intensity=0.7, expires_at=None, target_ref="actor:one"):
    return MentalCatalystRequest(
        request_id=f"request:{intensity}:{expires_at}",
        kind=CatalystKind.impulse,
        target_ref=target_ref,
        intensity=intensity,
        issued_at=10,
        expires_at=expires_at,
        source_ref="siming:test",
        reason="test catalyst",
        payload={},
    )


def test_process_with_zero_resistance_accepts_full_intensity():
    response = MentalCatalystProcessor().process(request(), 0.0, 11)
    assert response.receipt == CatalystReceipt.accepted
    assert response.effective_intensity == 0.7
    assert response.accepted_at == 11


def test_process_with_full_resistance_gives_immune():
    processor = MentalCatalystProcessor()
    response = processor.process(request(), 0.7, 11)
    assert response.receipt == CatalystReceipt.immune
    assert response.effective_intensity == 0.0
    assert processor.get_accumulated_intensity("actor:one", 0) == 0.0


def test_process_with_partial_resistance_gives_resisted():
    response = MentalCatalystProcessor().process(request(), 0.4, 11)
    assert response.receipt == CatalystReceipt.resisted
    assert response.effective_intensity == pytest.approx(0.3)


def test_process_with_minor_resistance_still_accepts():
    response = MentalCatalystProcessor().process(request(), 0.1, 11)
    assert response.receipt == CatalystReceipt.accepted
    assert response.effective_intensity == pytest.approx(0.6)


def test_process_expired_request_returns_immune():
    response = MentalCatalystProcessor().process(request(expires_at=11), 0.0, 11)
    assert response.receipt == CatalystReceipt.immune
    assert response.reason == "expired"
    assert response.accepted_at is None


def test_get_accumulated_intensity_sums_since_ts():
    processor = MentalCatalystProcessor()
    processor.process(request(intensity=0.7, target_ref="actor:one"), 0.1, 12)
    processor.process(request(intensity=0.5, target_ref="actor:one"), 0.1, 15)
    assert processor.get_accumulated_intensity("actor:one", 12) == pytest.approx(1.0)


def test_get_accumulated_intensity_ignores_before_ts():
    processor = MentalCatalystProcessor()
    processor.process(request(intensity=0.7), 0.1, 12)
    processor.process(request(intensity=0.5), 0.1, 15)
    assert processor.get_accumulated_intensity("actor:one", 13) == pytest.approx(0.4)


def test_process_logs_accepted_receipt(caplog):
    processor = MentalCatalystProcessor()
    with caplog.at_level(logging.INFO):
        response = processor.process(request(), 0.0, 11)
    assert response in processor.list_receipts()
    assert "receipt=accepted" in caplog.text


def test_process_does_not_log_immune_receipt_to_effect_history():
    processor = MentalCatalystProcessor()
    response = processor.process(request(), 1.0, 11)
    assert response in processor.list_receipts()
    assert processor.get_accumulated_intensity("actor:one", 0) == 0.0


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        (CatalystIntensity.negligible, 0.1),
        (CatalystIntensity.minor, 0.3),
        (CatalystIntensity.moderate, 0.5),
        (CatalystIntensity.strong, 0.7),
        (CatalystIntensity.overwhelming, 0.9),
    ],
)
def test_intensity_from_label_returns_correct_value(label, expected):
    assert intensity_from_label(label) == expected


@pytest.mark.parametrize("intensity", [-0.01, 1.01])
def test_request_rejects_intensity_outside_unit_range(intensity):
    with pytest.raises(ValidationError):
        request(intensity=intensity)


@pytest.mark.parametrize("resistance", [-0.01, 1.01, True])
def test_process_rejects_resistance_outside_unit_range(resistance):
    with pytest.raises(ValueError, match="resistance_out_of_range"):
        MentalCatalystProcessor().process(request(), resistance, 11)


def test_request_rejects_missing_target():
    with pytest.raises(ValidationError):
        request(target_ref="")
