import hashlib

from app.models.runtime_rule_schema import RuntimeRuleInstance
from app.services.json_policy_store import JsonPolicyStore


def instance(rule_key="body.health_regen_rate", *, effective_from=10, set_at=100, set_by="admin:a", value=1.0):
    return RuntimeRuleInstance(rule_key=rule_key, value=value, version="1.0.0",
        effective_from=effective_from, set_by=set_by, set_at=set_at)


def test_save_instance_writes_model_json(tmp_path):
    store = JsonPolicyStore(tmp_path)
    value = instance()
    store.save_instance(value)
    digest = hashlib.sha256(value.model_dump_json(indent=2).encode()).hexdigest()
    path = tmp_path / store._escape_key(value.rule_key) / f"100-{digest}.json"
    assert RuntimeRuleInstance.model_validate_json(path.read_text(encoding="utf-8")) == value


def test_load_instances_sorts_by_effective_time(tmp_path):
    store = JsonPolicyStore(tmp_path)
    late = instance(effective_from=20, set_at=100)
    early = instance(effective_from=10, set_at=101)
    store.save_instance(late)
    store.save_instance(early)
    assert store.load_instances(late.rule_key) == [early, late]
    assert store.load_instances("missing") == []


def test_list_all_rule_keys_round_trips_path_separators_and_percent(tmp_path):
    store = JsonPolicyStore(tmp_path)
    keys = ["body.health_rate", "world/zone:one", "literal%2Fkey"]
    for index, key in enumerate(keys):
        store.save_instance(instance(key, set_at=index))
    assert set(store.list_all_rule_keys()) == set(keys)
    assert JsonPolicyStore._unescape_key(JsonPolicyStore._escape_key("world/zone:one")) == "world/zone:one"


def test_load_instances_skips_invalid_json_file(tmp_path):
    store = JsonPolicyStore(tmp_path)
    store.save_instance(instance())
    (tmp_path / store._escape_key("body.health_regen_rate") / "999.json").write_text("{bad", encoding="utf-8")
    assert store.load_instances("body.health_regen_rate") == [instance()]
import hashlib



def test_equal_set_time_does_not_overwrite_distinct_rule_instances(tmp_path):
    store = JsonPolicyStore(tmp_path)
    first = instance(set_at=100, value=1.0)
    second = instance(set_at=100, value=2.0)
    store.save_instance(first)
    store.save_instance(second)
    assert store.load_instances(first.rule_key) == [first, second]


def test_escape_key_cannot_resolve_outside_store(tmp_path):
    store = JsonPolicyStore(tmp_path)
    assert (store._path / store._escape_key("..")).resolve().is_relative_to(store._path.resolve())
