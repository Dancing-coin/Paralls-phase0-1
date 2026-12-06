from app.services.conflict_generator import ConflictGenerator
from app.services.json_conflict_store import JsonConflictStore
from app.services.siming_runtime import SimingRuntime


def conflict(actor_ref="actor:1", world_ts=100):
    return {
        "conflict_type": "resource_shortage",
        "actor_ref": actor_ref,
        "world_ts": world_ts,
        "source": "test",
    }


def test_save_and_list_all_returns_conflict(tmp_path):
    store = JsonConflictStore(tmp_path)

    store.save(conflict())

    records = store.list_all()
    assert len(records) == 1
    assert records[0].conflict_type == "resource_shortage"
    assert records[0].actor_ref == "actor:1"
    assert records[0].world_ts == 100
    assert records[0].source == "test"


def test_list_by_actor_filters_conflicts(tmp_path):
    store = JsonConflictStore(tmp_path)
    store.save(conflict("actor:1"))
    store.save(conflict("actor:2", 101))

    assert [record.actor_ref for record in store.list_by_actor("actor:1")] == [
        "actor:1"
    ]


def test_repeated_save_does_not_overwrite_conflict(tmp_path):
    store = JsonConflictStore(tmp_path)
    event = conflict()

    store.save(event)
    store.save(event)

    assert len(store.list_all()) == 2


def test_siming_runtime_persists_generated_conflict_when_store_is_injected(tmp_path):
    store = JsonConflictStore(tmp_path)
    runtime = SimingRuntime(
        narrative_conflict_generator=ConflictGenerator(random_seed=1),
        conflict_store=store,
    )

    event = runtime.generate_conflict_if_needed("actor:1", {}, 100)

    assert event is not None
    assert store.list_all()[0].actor_ref == event["actor_ref"]


def test_siming_runtime_without_conflict_store_still_returns_event():
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))

    event = runtime.generate_conflict_if_needed("actor:1", {}, 100)

    assert event is not None
    assert event["actor_ref"] == "actor:1"
