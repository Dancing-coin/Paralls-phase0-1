import pytest

from app.models.runtime_rule_schema import RuleValueType, RuntimeRuleSchema
from app.services.json_policy_store import JsonPolicyStore
from app.services.policy_gate import PolicyGate


def schema():
    return RuntimeRuleSchema(rule_key="body.health_regen_rate", value_type=RuleValueType.float,
        default_value=0.5, min_value=0.0, max_value=100.0, description="regen")


def test_set_rule_is_persisted(tmp_path):
    store = JsonPolicyStore(tmp_path)
    gate = PolicyGate(policy_store=store)
    gate.register_schema(schema())
    saved = gate.set_rule("body.health_regen_rate", 1.5, 10, "admin:a", 100)
    assert store.load_instances(saved.rule_key) == [saved]


def test_restart_restores_history_and_schema_registration_preserves_it(tmp_path):
    store = JsonPolicyStore(tmp_path)
    first = PolicyGate(policy_store=store)
    first.register_schema(schema())
    saved = first.set_rule("body.health_regen_rate", 1.5, 10, "admin:a", 100)

    restarted = PolicyGate(policy_store=JsonPolicyStore(tmp_path))
    restarted.register_schema(schema())
    assert restarted.list_rule_history(saved.rule_key) == [saved]
    assert restarted.get_rule(saved.rule_key, 10) == saved.value


def test_none_policy_store_keeps_in_memory_behavior():
    gate = PolicyGate(policy_store=None)
    gate.register_schema(schema())
    value = gate.set_rule("body.health_regen_rate", 2.0, 10, "admin:a", 100)
    assert gate.list_rule_history(value.rule_key) == [value]


def test_storage_error_propagates_after_instance_enters_memory_history():
    class FailingStore:
        def list_all_rule_keys(self):
            return []

        def save_instance(self, _instance):
            raise OSError("policy storage unavailable")

    gate = PolicyGate(policy_store=FailingStore())
    gate.register_schema(schema())
    with pytest.raises(OSError, match="policy storage unavailable"):
        gate.set_rule("body.health_regen_rate", 3.0, 10, "admin:a", 100)
    assert len(gate.list_rule_history("body.health_regen_rate")) == 1
