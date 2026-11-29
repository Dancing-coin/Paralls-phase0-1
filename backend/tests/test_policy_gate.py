import logging

import pytest
from pydantic import ValidationError

from app.models.runtime_rule_schema import (
    RuleValueType,
    RuntimeRuleSchema,
)
from app.services.policy_gate import PolicyGate
from app.services.policy_gate_presets import register_core_schemas


def float_schema(rule_key="body.health_regen_rate"):
    return RuntimeRuleSchema(
        rule_key=rule_key,
        value_type=RuleValueType.float,
        default_value=0.5,
        min_value=0.0,
        max_value=100.0,
        description="Health regeneration rate",
        unit="hp/tick",
    )


def test_register_schema_stores_schema():
    gate = PolicyGate()
    schema = float_schema()
    gate.register_schema(schema)
    assert gate.get_rule(schema.rule_key, 0) == 0.5


def test_set_rule_within_bounds_succeeds():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    instance = gate.set_rule(
        "body.health_regen_rate", 1.0, 10, "admin:test", 100
    )
    assert instance.value == 1.0
    assert gate.get_rule("body.health_regen_rate", 10) == 1.0


def test_set_rule_below_min_raises_error():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    with pytest.raises(ValueError, match="below_min"):
        gate.set_rule("body.health_regen_rate", -0.1, 10, "admin:test", 100)


def test_set_rule_above_max_raises_error():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    with pytest.raises(ValueError, match="above_max"):
        gate.set_rule("body.health_regen_rate", 100.1, 10, "admin:test", 100)


def test_set_rule_wrong_type_raises_error():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    with pytest.raises(ValueError, match="value_type_mismatch"):
        gate.set_rule("body.health_regen_rate", True, 10, "admin:test", 100)


def test_set_rule_enum_not_allowed_raises_error():
    gate = PolicyGate()
    register_core_schemas(gate)
    with pytest.raises(ValueError, match="value_not_allowed"):
        gate.set_rule("game.difficulty", "impossible", 10, "admin:test", 100)


def test_get_rule_returns_effective_instance():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    instance = gate.set_rule(
        "body.health_regen_rate", 1.0, 10, "admin:test", 100
    )
    assert gate.get_rule("body.health_regen_rate", 10) == instance.value


def test_get_rule_returns_default_when_no_instance():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    assert gate.get_rule("body.health_regen_rate", 9) == 0.5


def test_get_rule_returns_latest_when_multiple_overlap():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 100, 40)
    gate.set_rule("body.health_regen_rate", 2.0, 20, "admin:b", 101, 30)
    assert gate.get_rule("body.health_regen_rate", 25) == 2.0


def test_get_rule_respects_effective_until():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:test", 100, 20)
    assert gate.get_rule("body.health_regen_rate", 19) == 1.0
    assert gate.get_rule("body.health_regen_rate", 20) == 0.5


def test_list_rule_history_returns_all_instances():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    first = gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 100)
    second = gate.set_rule("body.health_regen_rate", 2.0, 20, "admin:b", 101)
    assert gate.list_rule_history("body.health_regen_rate") == [first, second]


def test_set_rule_unregistered_key_raises_error():
    gate = PolicyGate()
    with pytest.raises(ValueError, match="schema_not_registered"):
        gate.set_rule("missing.rule", 1.0, 10, "admin:test", 100)


def test_duplicate_schema_registration_warns_and_keeps_original():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    changed = float_schema().model_copy(update={"max_value": 10.0})
    with pytest.raises(ValidationError):
        changed.max_value = 10.0
    gate.register_schema(changed)
    assert gate.set_rule("body.health_regen_rate", 11.0, 0, "admin:test", 1).value == 11.0


def test_register_core_schemas_adds_all_presets():
    gate = PolicyGate()
    register_core_schemas(gate)
    assert gate.get_rule("body.health_regen_rate", 0) == 0.5
    assert gate.get_rule("combat.damage_multiplier", 0) == 1.0
    assert gate.get_rule("loot.drop_chance", 0) == 0.3
    assert gate.get_rule("combat.friendly_fire_enabled", 0) is False
    assert gate.get_rule("game.difficulty", 0) == "normal"


def test_equal_effective_from_prefers_latest_inserted_rule():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 100)
    gate.set_rule("body.health_regen_rate", 2.0, 10, "admin:b", 101)
    assert gate.get_rule("body.health_regen_rate", 10) == 2.0


def test_duplicate_registration_logs_warning_and_does_not_replace_schema(caplog):
    gate = PolicyGate()
    gate.register_schema(float_schema())
    with caplog.at_level(logging.WARNING):
        gate.register_schema(float_schema("body.health_regen_rate"))
    assert "schema_already_registered" in caplog.text


def test_invalid_effective_window_raises_error():
    gate = PolicyGate()
    gate.register_schema(float_schema())
    with pytest.raises(ValueError, match="effective_window_invalid"):
        gate.set_rule("body.health_regen_rate", 1.0, 20, "admin:test", 100, 20)
