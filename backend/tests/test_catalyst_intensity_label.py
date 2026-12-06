import pytest

from app.models.mental_catalyst_contract import (
    CatalystIntensity,
    CatalystKind,
    MentalCatalystRequest,
    intensity_from_label,
    label_from_intensity,
)
from app.services.mental_catalyst_processor import MentalCatalystProcessor


def request(*, intensity=0.1, intensity_label=None):
    return MentalCatalystRequest(request_id="request:1", kind=CatalystKind.impulse,
        target_ref="actor:1", intensity=intensity, intensity_label=intensity_label,
        issued_at=10, source_ref="siming.catalyst", reason="test")


def test_process_uses_intensity_label_over_numeric_intensity():
    response = MentalCatalystProcessor().process(
        request(intensity=0.1, intensity_label=CatalystIntensity.moderate), resistance=0.0, current_ts=10)
    assert response.original_intensity == 0.5
    assert response.effective_intensity == 0.5


def test_process_keeps_numeric_intensity_when_label_is_absent():
    response = MentalCatalystProcessor().process(request(intensity=0.3), resistance=0.0, current_ts=10)
    assert response.original_intensity == 0.3


@pytest.mark.parametrize(("intensity", "label"), [
    (0.0, CatalystIntensity.negligible),
    (0.1, CatalystIntensity.negligible),
    (0.2, CatalystIntensity.minor),
    (0.4, CatalystIntensity.moderate),
    (0.6, CatalystIntensity.strong),
    (0.8, CatalystIntensity.overwhelming),
    (1.0, CatalystIntensity.overwhelming),
])
def test_label_from_intensity_boundaries(intensity, label):
    assert label_from_intensity(intensity) == label


def test_label_from_intensity_rejects_values_outside_contract():
    with pytest.raises(ValueError, match="intensity_out_of_range"):
        label_from_intensity(1.1)


def test_label_round_trip_uses_center_of_each_label_band():
    for label in CatalystIntensity:
        assert label_from_intensity(intensity_from_label(label)) == label
