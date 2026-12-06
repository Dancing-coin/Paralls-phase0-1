from typing import Protocol

from app.models.mental_catalyst_contract import CatalystKind, MentalCatalystRequest


class ResistanceCalculator(Protocol):
    def calculate(self, request: MentalCatalystRequest) -> float:
        """Calculate resistance in the inclusive 0-to-1 range."""
        ...


class FixedResistanceCalculator:
    def __init__(self, resistance: float) -> None:
        if isinstance(resistance, bool) or not isinstance(resistance, (int, float)) or not 0.0 <= resistance <= 1.0:
            raise ValueError("resistance_out_of_range")
        self._resistance = float(resistance)

    def calculate(self, request: MentalCatalystRequest) -> float:
        return self._resistance


class KindBasedResistanceCalculator:
    def __init__(self, resistances: dict[CatalystKind, float]) -> None:
        for resistance in resistances.values():
            if isinstance(resistance, bool) or not isinstance(resistance, (int, float)) or not 0.0 <= resistance <= 1.0:
                raise ValueError("resistance_out_of_range")
        self._resistances = dict(resistances)

    def calculate(self, request: MentalCatalystRequest) -> float:
        return self._resistances.get(request.kind, 0.0)
