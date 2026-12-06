import logging

import pytest

from app.models.runtime_rule_schema import RuleValueType, RuntimeRuleSchema
from app.services.policy_gate import PolicyGate


def schema(version="1.0.0", *, minimum=0.0, maximum=100.0):
    return RuntimeRuleSchema(rule_key="body.health_regen_rate", value_type=RuleValueType.float,
        default_value=0.5, min_value=minimum, max_value=maximum, description="regen", version=version)


def test_schema_upgrade_requires_explicit_opt_in_and_higher_version(caplog):
    gate = PolicyGate()
    gate.register_schema(schema())
    gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 100)
    with caplog.at_level(logging.WARNING):
        gate.register_schema(schema("2.0.0", maximum=10.0))
    assert "schema_already_registered" in caplog.text
    assert gate._schemas["body.health_regen_rate"].version == "1.0.0"
    gate.register_schema(schema("2.0.0", maximum=10.0), allow_upgrade=True)
    assert gate._schemas["body.health_regen_rate"].version == "2.0.0"
    assert gate.list_rule_history("body.health_regen_rate")[0].version == "1.0.0"


@pytest.mark.parametrize("version", ["1.0.0", "0.9.9"])
def test_schema_upgrade_rejects_equal_or_lower_version(version):
    gate = PolicyGate()
    gate.register_schema(schema("1.0.0"))
    with pytest.raises(ValueError, match="schema_version_not_higher"):
        gate.register_schema(schema(version), allow_upgrade=True)


def test_schema_upgrade_accepts_lexically_higher_non_semver_version():
    gate = PolicyGate()
    gate.register_schema(schema("release-a"))
    gate.register_schema(schema("release-b"), allow_upgrade=True)
    assert gate._schemas["body.health_regen_rate"].version == "release-b"


def test_schema_upgrade_compares_semver_components_numerically():
    gate = PolicyGate()
    gate.register_schema(schema("1.9.0"))
    gate.register_schema(schema("1.10.0"), allow_upgrade=True)
    assert gate._schemas["body.health_regen_rate"].version == "1.10.0"


def test_invalid_upgrade_does_not_replace_current_schema():
    gate = PolicyGate()
    gate.register_schema(schema("1.0.0"))
    with pytest.raises(ValueError, match="schema_bounds_invalid"):
        gate.register_schema(schema("2.0.0", minimum=10.0, maximum=1.0), allow_upgrade=True)
    assert gate._schemas["body.health_regen_rate"].version == "1.0.0"


def test_set_rule_uses_current_schema_version():
    gate = PolicyGate()
    gate.register_schema(schema("1.0.0"))
    gate.register_schema(schema("2.0.0"), allow_upgrade=True)
    assert gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 100).version == "2.0.0"


def test_query_rule_instances_filters_and_sorts_by_set_time():
    gate = PolicyGate()
    gate.register_schema(schema())
    older = gate.set_rule("body.health_regen_rate", 1.0, 10, "admin:a", 200)
    newer = gate.set_rule("body.health_regen_rate", 2.0, 20, "admin:b", 100)
    assert gate.query_rule_instances() == [newer, older]
    assert gate.query_rule_instances(rule_key="missing") == []
    assert gate.query_rule_instances(set_by="admin:a") == [older]
    assert gate.query_rule_instances(after_ts=200, before_ts=200) == [older]
    assert gate.query_rule_instances(rule_key=older.rule_key, set_by="admin:b", after_ts=100, before_ts=100) == [newer]
