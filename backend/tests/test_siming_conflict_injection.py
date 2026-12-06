import logging

import pytest

from app.models.siming_runtime_state import ProjectionRunSnapshot, StorylineMarker, StorylineStateSnapshot
from app.services.conflict_generator import ConflictGenerator
from app.services.siming_runtime import SimingRuntime
from test_siming_storyline_obligations import make_state_tree


def test_generate_conflict_uses_injected_narrative_generator_and_logs(caplog):
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))
    with caplog.at_level(logging.INFO):
        event = runtime.generate_conflict_if_needed("actor:one", {}, 100)
    assert event is not None
    assert event["actor_ref"] == "actor:one"
    assert event["world_ts"] == 100
    assert event["conflict_type"]
    assert "siming.conflict_generated" in caplog.text


def test_generate_conflict_uses_current_snapshot_when_context_is_omitted():
    class RecordingGenerator:
        def __init__(self):
            self.arguments = None

        def generate_conflict(self, actor_ref, environment_summary, world_ts):
            self.arguments = (actor_ref, environment_summary, world_ts)
            return None

    generator = RecordingGenerator()
    runtime = SimingRuntime(narrative_conflict_generator=generator)
    runtime._state_tree.install_snapshot(make_state_tree())
    assert runtime.generate_conflict_if_needed("char_b") is None
    actor, environment, world_ts = generator.arguments
    assert actor == "char_b"
    assert environment == runtime._state_tree.latest_snapshot.environment.summary
    assert world_ts == runtime._state_tree.latest_snapshot.world_ts


def test_generate_conflict_propagates_invalid_actor_error():
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))
    with pytest.raises(ValueError, match="actor_ref_required"):
        runtime.generate_conflict_if_needed("")


def test_storyline_balance_trigger_calls_generator_with_current_scene_context():
    class RecordingGenerator:
        def __init__(self):
            self.arguments = None

        def generate_conflict(self, actor_ref, environment_summary, world_ts):
            self.arguments = (actor_ref, environment_summary, world_ts)
            return {"conflict_type": "test_conflict", "actor_ref": actor_ref, "world_ts": world_ts}

    generator = RecordingGenerator()
    runtime = SimingRuntime(narrative_conflict_generator=generator)
    tree = make_state_tree()
    storyline = StorylineStateSnapshot(snapshot_id="storyline:c6", schema_version=1,
        producer_system="test", room_id=tree.room_id, world_ts=100, sim_tick_ts=100,
        causation_id="cause:c6", correlation_id="corr:c6", active_phase="setup",
        markers=[StorylineMarker(marker_id=f"marker:{index}", marker_type="opportunity",
            status="active", entity_refs=["char_b"], reason="trigger imbalance") for index in range(9)])
    projection = ProjectionRunSnapshot(projection_id="projection:c6", schema_version=1,
        producer_system="test", room_id=tree.room_id, world_ts=100, sim_tick_ts=100,
        causation_id="cause:c6", correlation_id="corr:c6", status="fresh", candidate_hints=[], summary={})

    enriched = runtime._enrich_storyline_projection(storyline, tree, projection)

    assert enriched.summary["generated_conflict"]["conflict_type"] == "test_conflict"
    assert generator.arguments == (tree.character.node_id, tree.environment.summary, 100)
