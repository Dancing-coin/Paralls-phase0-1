import pytest

from app.models.mental_catalyst_contract import CatalystKind, MentalCatalystRequest
from app.services.catalyst_resistance_calculator import (
    FixedResistanceCalculator,
    KindBasedResistanceCalculator,
)
from app.services.mental_catalyst_processor import MentalCatalystProcessor


def request(kind=CatalystKind.impulse):
    return MentalCatalystRequest(request_id=f"request:{kind.value}", kind=kind,
        target_ref="actor:1", intensity=0.8, issued_at=10, source_ref="siming.catalyst", reason="test")


def test_missing_resistance_uses_configured_calculator():
    processor = MentalCatalystProcessor(resistance_calculator=FixedResistanceCalculator(0.3))
    response = processor.process(request(), current_ts=10)
    assert response.resistance == 0.3
    assert response.effective_intensity == 0.5


def test_explicit_resistance_takes_precedence_over_calculator():
    processor = MentalCatalystProcessor(resistance_calculator=FixedResistanceCalculator(0.5))
    response = processor.process(request(), resistance=0.3, current_ts=10)
    assert response.resistance == 0.3


def test_missing_calculator_defaults_to_zero_resistance():
    response = MentalCatalystProcessor().process(request(), current_ts=10)
    assert response.resistance == 0.0
    assert response.effective_intensity == 0.8


def test_kind_based_calculator_selects_each_kind_and_defaults_to_zero():
    calculator = KindBasedResistanceCalculator({CatalystKind.impulse: 0.2, CatalystKind.opportunity: 0.5})
    assert calculator.calculate(request(CatalystKind.impulse)) == 0.2
    assert calculator.calculate(request(CatalystKind.opportunity)) == 0.5
    assert calculator.calculate(request(CatalystKind.fact_reveal)) == 0.0


@pytest.mark.parametrize("resistance", [True, -0.1, 1.1, float("nan")])
def test_calculator_output_is_validated_by_processor(resistance):
    class Calculator:
        def calculate(self, _request):
            return resistance

    processor = MentalCatalystProcessor(resistance_calculator=Calculator())
    with pytest.raises(ValueError, match="resistance_out_of_range"):
        processor.process(request(), current_ts=10)


@pytest.mark.parametrize("resistance", [True, -0.1, 1.1, float("nan")])
def test_fixed_calculator_rejects_invalid_configuration(resistance):
    with pytest.raises(ValueError, match="resistance_out_of_range"):
        FixedResistanceCalculator(resistance)


def test_kind_based_calculator_rejects_invalid_configuration():
    with pytest.raises(ValueError, match="resistance_out_of_range"):
        KindBasedResistanceCalculator({CatalystKind.impulse: 1.1})


def test_kind_based_calculator_copies_caller_configuration():
    values = {CatalystKind.impulse: 0.2}
    calculator = KindBasedResistanceCalculator(values)
    values[CatalystKind.impulse] = 0.9
    assert calculator.calculate(request()) == 0.2
