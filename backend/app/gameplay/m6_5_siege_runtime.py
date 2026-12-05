"""Versioned M6-5 content bindings for Morale and Presence tests/readers."""

from decimal import Decimal
from pathlib import Path

from app.gameplay.morale_refold_runtime import calculate_morale_percentage

_PACK_ROOT = Path(__file__).resolve().parents[3] / "packs"
M6_5_PACK = _PACK_ROOT / "county_siege_morale_presence_1_0_2"
FACILITY_PACK = _PACK_ROOT / "county_siege_facility"
MORALE_OWNER_DOMAINS = {"Morale": "morale", "Presence": "presence"}


def _resolve_facility_gate_impact(inputs, _params):
    current = Decimal(str(inputs["current_value"]))
    lower = Decimal(str(inputs["lower_bound"]))
    damage = Decimal(str(inputs["remaining_damage"]))
    applied = min(max(current - lower, Decimal("0")), damage)
    return {"fact_type": inputs["fact_type"], "applied": format(applied, "f"),
            "next_value": format(current - applied, "f"),
            "remaining_damage": format(damage - applied, "f")}


def _resolve_presence_assessment(inputs, _params):
    return {"state": inputs["state"], "source_event_ids": inputs["source_event_ids"]}


def _resolve_morale_refold(inputs, params):
    places = params["decimal_places"]
    value = calculate_morale_percentage(inputs["living_count"], inputs["member_count"], places)
    return {"value": format(value, f".{places}f")}


M6_5_RESOLVER_HANDLERS = {
    "facility_gate_impact@1": _resolve_facility_gate_impact,
    "presence_assessment@1": _resolve_presence_assessment,
    "morale_refold@1": _resolve_morale_refold,
}
