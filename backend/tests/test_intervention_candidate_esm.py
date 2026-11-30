from types import SimpleNamespace

from app.models.siming_event import SimingOutput
from app.gameplay.event_store import GameplayEventStore
from app.services.siming_runtime import SimingRuntime


class EventStore:
    def __init__(self):
        self.events = []

    def append(self, event):
        self.events.append(event)


def candidate(**payload):
    values = {
        "narrative_conflict_generated": True,
        "target_actor_id": "char_a",
        "conflict_type": "hostile_unit_spawn",
        "suggested_event_type": "environment.hostile_unit_spawned",
    }
    values.update(payload)
    return SimingOutput(
        output_type="intervention_candidate", room_id="room:1", scene_id="scene:1",
        zone_id="zone:1", causation_id="cause:1", correlation_id="corr:1",
        producer_ts=10, payload=values,
    )


def test_narrative_conflict_generates_env_event():
    store = EventStore()
    runtime = SimingRuntime(event_store=store)

    runtime._handle_intervention_candidate(candidate())

    assert store.events[0].event_type == "environment.hostile_unit_spawned"


def test_env_event_appended_to_event_store():
    store = EventStore()
    runtime = SimingRuntime(event_store=store)

    runtime._handle_intervention_candidate(candidate())

    event = store.events[0]
    assert event.source.system == "siming.narrative_balance"
    assert event.causation_id == "cause:1"


def test_environment_event_commits_to_gameplay_event_store():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)

    runtime._handle_intervention_candidate(candidate())

    events = store.read_events(event_type="environment.hostile_unit_spawned")
    assert len(events) == 1
    assert events[0].causation_id == "cause:1"
    assert events[0].payload["auto_generated"] is True


def test_tick_applies_intervention_candidate_outputs():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)

    def new_frame(siming_input, *, synchronous, result):
        return SimpleNamespace(stage="created", turn_id="turn:1", result=result)

    def start_tick(frame, effects=None):
        frame.result.outputs.append(candidate())
        frame.stage = "completed"

    runtime._new_frame = new_frame
    runtime._start_tick = start_tick

    runtime.tick([object()])

    events = store.read_events(event_type="environment.hostile_unit_spawned")
    assert len(events) == 1
    assert events[0].causation_id == "cause:1"


def test_non_narrative_candidate_not_applied():
    store = EventStore()
    runtime = SimingRuntime(event_store=store)

    runtime._handle_intervention_candidate(candidate(narrative_conflict_generated=False))

    assert store.events == []


def test_invalid_payload_skipped(caplog):
    store = EventStore()
    runtime = SimingRuntime(event_store=store)

    runtime._handle_intervention_candidate(candidate(suggested_event_type=None))

    assert store.events == []
    assert "intervention_candidate.invalid_payload" in caplog.text


def test_hostile_spawn_resource_shortage_political_pressure():
    store = EventStore()
    runtime = SimingRuntime(event_store=store)
    types = (
        "environment.hostile_unit_spawned",
        "environment.resource_shortage",
        "environment.political_pressure",
    )

    for event_type in types:
        runtime._handle_intervention_candidate(
            candidate(suggested_event_type=event_type)
        )

    assert [event.event_type for event in store.events] == list(types)
