import pytest

from app.models.siming_event import SimingInput
from app.models.state_tree_checkpoint import StateTreeCheckpoint
from app.services.siming_data_layer import SimingDataLayer
from app.services.siming_runtime import SimingRuntime
from app.services.state_tree_checkpoint_store import StateTreeCheckpointStore
from test_siming_llm_runtime import make_visual_fact_event


def checkpoint(checkpoint_id="cp1", *, actor="actor:1", scene="scene:1", ts=1000):
    return StateTreeCheckpoint(
        checkpoint_id=checkpoint_id, actor_ref=actor, scene_id=scene, world_ts=ts,
        scoped_state={"key": "值"}, public_situation={"weather": "sunny"},
        narrative_state={"chapter": 1}, event_count_since_last=100, created_at=1234567890,
    )


@pytest.fixture
def store(tmp_path):
    return StateTreeCheckpointStore(tmp_path)


def test_save_checkpoint(store, tmp_path):
    store.save(checkpoint())
    assert (tmp_path / "cp1.json").is_file()


def test_get_checkpoint(store):
    item = checkpoint("checkpoint:actor:1")
    store.save(item)
    assert store.get(item.checkpoint_id) == item


def test_get_nonexistent_checkpoint(store):
    assert store.get("missing") is None


def test_list_by_actor(store):
    items = [checkpoint("cp2", ts=2000), checkpoint(), checkpoint("cp3", actor="actor:2")]
    for item in items:
        store.save(item)
    assert store.list_by_actor("actor:1") == [items[1], items[0]]


def test_list_by_actor_and_scene(store):
    item = checkpoint()
    store.save(item)
    store.save(checkpoint("cp2", scene="scene:2"))
    assert store.list_by_actor("actor:1", "scene:1") == [item]


def test_get_latest_checkpoint(store):
    newest = checkpoint("cp2", ts=2000)
    store.save(newest)
    store.save(checkpoint())
    assert store.get_latest("actor:1", "scene:1") == newest


def test_get_latest_no_checkpoints(store):
    assert store.get_latest("actor:1", "scene:1") is None


def test_delete_checkpoint(store):
    store.save(checkpoint())
    store.delete("cp1")
    store.delete("cp1")
    assert store.get("cp1") is None


def test_checkpoint_survives_restart(store, tmp_path):
    store.save(checkpoint())
    assert StateTreeCheckpointStore(tmp_path).get("cp1") == checkpoint()


def test_corrupt_file_does_not_hide_valid_checkpoint(store, tmp_path):
    (tmp_path / "corrupt.json").write_text("{", encoding="utf-8")
    store.save(checkpoint())
    assert store.get_latest("actor:1", "scene:1") == checkpoint()


def source(index):
    return make_visual_fact_event().model_copy(update={
        "event_id": f"checkpoint-source:{index}", "producer_ts": 1000 + index,
    })


def as_input(event):
    return SimingInput(input_type="visual_fact_event", source_event=event)


@pytest.mark.parametrize("planned", [False, True])
def test_automatic_checkpoint_and_incremental_recovery(store, planned):
    first, second, third = [source(index) for index in range(3)]
    actor = first.payload["target_actor_id"]
    layer = SimingDataLayer(":memory:", checkpoint_store=store, checkpoint_interval=2)
    runtime = SimingRuntime(data_layer=layer)
    try:
        for event in (first, second):
            if planned:
                plan = runtime.plan_initial(as_input(event))
                runtime.install_planned_state(plan.effects)
                runtime.install_planned_state(plan.effects)
            else:
                runtime.tick([as_input(event)])
            if event is first:
                assert store.list_by_actor(actor) == []
        saved = store.get_latest(actor, first.scene_id)
        assert saved.event_count_since_last == 2
        assert saved.scoped_state["source_event_id"] == second.event_id
        assert saved.narrative_state["room_state"]["revision"] == 2
        assert layer.load_state_tree_snapshot(second.room_id, second.producer_ts + 1) == saved.scoped_state
        assert layer.load_global_situation_snapshot(second.room_id, second.producer_ts + 1) == saved.public_situation
        assert layer.load_narrative_snapshot(second.room_id, second.producer_ts + 1) == saved.narrative_state
        with pytest.raises(ValueError, match="checkpoint_not_found"):
            layer.load_state_tree_snapshot(second.room_id, second.producer_ts)
    finally:
        layer.close()

    reopened = SimingDataLayer(":memory:", checkpoint_store=store)
    try:
        assert reopened.catch_up_from_checkpoint(actor, first.scene_id) == saved
        restored = SimingRuntime(data_layer=reopened)
        recovered = restored.restore_checkpoint(actor, first.scene_id, saved.checkpoint_id, [second, third])
        assert recovered.scoped_state["source_event_id"] == third.event_id
        assert recovered.public_situation["authority_event_refs"] == [third.event_id]
        assert recovered.narrative_state["room_state"]["revision"] == 3
        assert restored._state_tree.latest_snapshot.source_event_id == third.event_id
        assert store.list_by_actor(actor) == [saved]
        with pytest.raises(ValueError, match="checkpoint_scope_mismatch"):
            reopened.catch_up_from_checkpoint("different", first.scene_id, saved.checkpoint_id)
    finally:
        reopened.close()
