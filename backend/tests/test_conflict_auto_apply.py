from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.models.siming_event import SimingOutput, SimingTickResult
from app.models.siming_runtime_state import ProjectionRunSnapshot, StorylineMarker, StorylineStateSnapshot
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.conflict_generator import ConflictGenerator
from app.services.siming_event_producer import SimingEventProducer
from app.services.narrative_balance_checker import NarrativeBalanceIssue
from app.services.siming_runtime import SimingRuntime
from test_siming_storyline_obligations import make_state_tree
from types import SimpleNamespace


def make_storyline(tree):
    return StorylineStateSnapshot(
        snapshot_id="storyline:conflict-auto-apply",
        schema_version=1,
        producer_system="test",
        room_id=tree.room_id,
        world_ts=10,
        sim_tick_ts=10,
        causation_id="cause:storyline",
        correlation_id="corr:storyline",
        active_phase="setup",
        markers=[StorylineMarker(
            marker_id="marker:opportunity",
            marker_type="opportunity",
            status="active",
            entity_refs=["char_b"],
            reason="active opportunity",
        )],
    )


def make_approved_dispatch(tree):
    return SimingOutput(
        output_type="dispatch_intent",
        room_id=tree.room_id,
        scene_id="scene:1",
        zone_id="zone:1",
        causation_id="cause:approved-dispatch",
        correlation_id=tree.correlation_id,
        producer_ts=10,
        selected_path="character_input_path",
        intervention_band="opportunity",
        payload={"target_actor_id": "char_b"},
    )


def make_projection(tree):
    return ProjectionRunSnapshot(
        projection_id="projection:conflict-auto-apply",
        schema_version=1,
        producer_system="test",
        room_id=tree.room_id,
        world_ts=10,
        sim_tick_ts=10,
        causation_id="cause:projection",
        correlation_id="corr:projection",
        status="fresh",
        candidate_hints=[],
        summary={},
    )


def make_event():
    return AuthorityEvent(
        event_id="event:conflict-trigger",
        event_type="world_fact_event",
        producer_ts=10,
        room_id="room:1",
        scene_id="scene:1",
        zone_id="zone:1",
        source=AuthorityEventSource(layer="L1", system="test.world"),
        routing=AuthorityEventRouting(
            audience_mode="targeted", routing_mode="event_type", target_ids=["siming"]
        ),
        priority="p1",
        durability="replayable",
        causation_id="cause:trigger",
        correlation_id="corr:trigger",
        payload={},
    )


def test_lacking_conflicts_generates_and_publishes_opportunity_event():
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))
    tree = make_state_tree()
    projection = runtime._enrich_storyline_projection(
        make_storyline(tree), tree, make_projection(tree)
    )
    result = SimingTickResult()
    result.outputs.append(make_approved_dispatch(tree))

    runtime._read_model_builder = SimpleNamespace(
        build_checkpoint=lambda **kwargs: SimpleNamespace(
            checkpoint_type=kwargs["checkpoint_type"],
            correlation_id=tree.correlation_id,
        ),
        build_read_model=lambda **_kwargs: None,
    )
    runtime._finalize_tick_state(
        result,
        event=make_event(),
        prepared=None,
        state_tree=tree,
        fairness_snapshot=None,
        storyline=make_storyline(tree),
        projection=projection,
    )
    bus = InMemoryAuthorityEventBus()
    published = SimingEventProducer(bus).publish_outputs(result.outputs)

    conflict_events = [event for event in published if event.causation_id.endswith(":narrative-conflict")]
    assert len(conflict_events) == 1
    conflict_event = conflict_events[0]
    assert conflict_event.event_type == "siming.intervention_candidate"
    assert conflict_event.source.system == "siming.narrative_balance"
    assert conflict_event.payload["conflict_type"] == "hostile_unit_spawn"
    assert conflict_event.payload["suggested_event_type"] == "environment.hostile_unit_spawned"
    assert conflict_event in bus.list_events(event_type="siming.intervention_candidate")


def test_no_conflict_output_when_balance_severity_is_low():
    runtime = SimingRuntime()
    runtime._balance_checker.check = lambda *_args, **_kwargs: [NarrativeBalanceIssue(
        issue_type="lacking_conflicts", severity=0.5, reason="low", suggestion="wait"
    )]
    tree = make_state_tree()

    projection = runtime._enrich_storyline_projection(
        make_storyline(tree), tree, make_projection(tree)
    )
    result = SimingTickResult()
    runtime._append_narrative_conflict_output(result, make_event(), projection)

    assert "generated_conflict" not in projection.summary
    assert result.outputs == []


def test_conflict_output_requires_approved_character_dispatch():
    runtime = SimingRuntime()
    tree = make_state_tree()
    projection = make_projection(tree)
    projection.summary["generated_conflict"] = {
        "conflict_type": "hostile_unit_spawn",
        "actor_ref": "char_b",
        "world_ts": 10,
    }
    result = SimingTickResult()

    runtime._append_narrative_conflict_output(result, make_event(), projection)

    assert result.outputs == []


def test_conflict_generator_skips_when_environment_conflict_exists():
    runtime = SimingRuntime(narrative_conflict_generator=ConflictGenerator(random_seed=1))
    tree = make_state_tree()
    tree.environment.summary["hostile_unit_count"] = 1

    projection = runtime._enrich_storyline_projection(
        make_storyline(tree), tree, make_projection(tree)
    )
    result = SimingTickResult()
    runtime._append_narrative_conflict_output(result, make_event(), projection)

    assert "generated_conflict" not in projection.summary
    assert result.outputs == []


def test_multiple_conflict_types_map_to_environment_suggestions():
    runtime = SimingRuntime()
    event = make_event()
    expected = {
        "hostile_unit_spawn": "environment.hostile_unit_spawned",
        "resource_shortage": "environment.resource_shortage",
        "political_pressure": "environment.political_pressure",
    }

    for conflict_type, event_type in expected.items():
        projection = make_projection(make_state_tree())
        result = SimingTickResult()
        result.outputs.append(make_approved_dispatch(make_state_tree()))
        projection.summary["generated_conflict"] = {
            "conflict_type": conflict_type,
            "actor_ref": "char_b",
            "world_ts": 10,
        }
        runtime._append_narrative_conflict_output(result, event, projection)
        assert result.outputs[-1].payload["suggested_event_type"] == event_type
