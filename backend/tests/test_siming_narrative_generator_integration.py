from app.models.siming_runtime_state import ProjectionRunSnapshot, StorylineMarker, StorylineStateSnapshot
from app.services.conflict_generator import ConflictGenerator
from app.services.siming_runtime import SimingRuntime
from test_siming_storyline_obligations import make_state_tree


def test_main_chain_caches_opportunity_and_surfaces_controlled_conflict():
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))
    tree = make_state_tree()
    storyline = StorylineStateSnapshot(
        snapshot_id="storyline:integration",
        schema_version=1,
        producer_system="test",
        room_id=tree.room_id,
        world_ts=10,
        sim_tick_ts=10,
        causation_id="cause:1",
        correlation_id="corr:1",
        active_phase="setup",
        markers=[StorylineMarker(
            marker_id="marker:opportunity",
            marker_type="opportunity",
            status="active",
            entity_refs=["char_b", "cart"],
            reason="active opportunity",
        )],
    )
    projection = ProjectionRunSnapshot(
        projection_id="projection:integration",
        schema_version=1,
        producer_system="test",
        room_id=tree.room_id,
        world_ts=10,
        sim_tick_ts=10,
        causation_id="cause:1",
        correlation_id="corr:1",
        status="fresh",
        candidate_hints=[],
        summary={},
    )

    enriched = runtime._enrich_storyline_projection(storyline, tree, projection)

    assert enriched.summary["balance_issues"][0]["severity"] == 0.6
    assert enriched.summary["generated_conflict"]["conflict_type"] == "hostile_unit_spawn"
    assert enriched.candidate_hints == []
    assert enriched.summary["story_opportunity_candidates"][0]["opportunity_id"] == "marker:opportunity"


def test_uncommitted_storyline_plan_does_not_mutate_opportunity_cache_or_history():
    runtime = SimingRuntime()
    tree = make_state_tree()
    storyline = StorylineStateSnapshot(
        snapshot_id="storyline:planned", schema_version=1,
        producer_system="test", room_id=tree.room_id, world_ts=10,
        sim_tick_ts=10, causation_id="cause:1", correlation_id="corr:1",
        active_phase="setup", markers=[StorylineMarker(
            marker_id="marker:planned", marker_type="opportunity", status="active",
            entity_refs=["char_b"], reason="planned marker",
        )],
    )
    projection = ProjectionRunSnapshot(
        projection_id="projection:planned", schema_version=1,
        producer_system="test", room_id=tree.room_id, world_ts=10,
        sim_tick_ts=10, causation_id="cause:1", correlation_id="corr:1",
        status="fresh", candidate_hints=[], summary={},
    )

    runtime._enrich_storyline_projection(storyline, tree, projection, cache_markers=False)

    assert runtime._storyline_history == []
    assert runtime._opportunity_graph.query_top_k() == []
