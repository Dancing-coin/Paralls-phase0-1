from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, BrokenBarrierError
import pytest

from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.character_agent.models.mind_frame import CharacterMindFrame
from app.character_agent.models.turn_context import CharacterTurnContext
from app.character_agent.services.character_turn_coordinator import CharacterTurnCoordinator
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.models.character_perceived import CharacterPerceivedEvent


def perceived_event(*, actor_id: str, event_id: str) -> CharacterPerceivedEvent:
    return CharacterPerceivedEvent(
        actor_id=actor_id,
        percept_channel="visual",
        producer_ts=101,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary="obj_letter is visible",
        source_candidate_event_id=event_id,
    )


def test_coordinator_freezes_frame_at_turn_boundary(tmp_path: Path) -> None:
    store = CharacterAgentSessionStore(tmp_path)
    coordinator = CharacterTurnCoordinator(store)
    turn = CharacterTurnContext.begin(
        actor_id="char_a", source_event_ref="event:1", producer_ts=1,
        causation_id="cause:1", correlation_id="corr:1",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    frame = CharacterMindFrame(actor_id="char_a", mind_turn_id="mind_turn:char_a:1")

    frozen = coordinator.freeze_frame(context=turn, frame=frame)

    assert frozen.turn_id == turn.turn_id
    assert frozen.frame_digest


def test_rejected_execution_is_durable_and_replays_as_terminal(tmp_path: Path) -> None:
    store = CharacterAgentSessionStore(tmp_path)
    coordinator = CharacterTurnCoordinator(store)
    turn = coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:speech", producer_ts=1,
        causation_id="cause:speech", correlation_id="corr:speech",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    for stage in ("context", "interpretation", "goal", "intent"):
        turn = coordinator.append_stage(
            context=turn, stage=stage, producer_ts=1, payload={"stage": stage},
        )

    rejected = coordinator.reject_execution(
        context=turn, producer_ts=1, reason="speech_lease_required",
    )
    replayed = coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:speech", producer_ts=1,
        causation_id="cause:speech", correlation_id="corr:speech",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )

    assert rejected.lifecycle == "rejected"
    assert rejected.stage_events["execution"].outcome == "rejected"
    assert replayed == rejected
    assert len([
        event for event in store.list_events("char_a")
        if event["event_type"] == "character_turn_lifecycle_transition"
    ]) == 1


def test_rejected_execution_rolls_back_stage_when_terminal_transition_write_fails(
    tmp_path: Path,
    monkeypatch,
) -> None:
    store = CharacterAgentSessionStore(tmp_path)
    coordinator = CharacterTurnCoordinator(store)
    turn = coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:speech-rollback", producer_ts=1,
        causation_id="cause:rollback", correlation_id="corr:rollback",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    for stage in ("context", "interpretation", "goal", "intent"):
        turn = coordinator.append_stage(
            context=turn, stage=stage, producer_ts=1, payload={"stage": stage},
        )
    append_event = store.append_event

    def fail_transition(*, event_type: str, **kwargs):
        if event_type == "character_turn_lifecycle_transition":
            raise RuntimeError("transition_write_failed")
        return append_event(event_type=event_type, **kwargs)

    monkeypatch.setattr(store, "append_event", fail_transition)
    with pytest.raises(RuntimeError, match="transition_write_failed"):
        coordinator.reject_execution(
            context=turn, producer_ts=1, reason="speech_lease_required",
        )

    assert not any(
        event["event_type"] == "character_turn_stage_recorded"
        and event["payload"].get("stage") == "execution"
        for event in store.list_events("char_a")
    )
    monkeypatch.setattr(store, "append_event", append_event)
    assert coordinator.reject_execution(
        context=turn, producer_ts=1, reason="speech_lease_required",
    ).lifecycle == "rejected"


def test_concurrent_rejection_reuses_one_persisted_terminal_transition(tmp_path: Path) -> None:
    first_store = CharacterAgentSessionStore(tmp_path)
    second_store = CharacterAgentSessionStore(tmp_path)
    first_coordinator = CharacterTurnCoordinator(first_store)
    second_coordinator = CharacterTurnCoordinator(second_store)
    turn = first_coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:speech-race", producer_ts=1,
        causation_id="cause:race", correlation_id="corr:race",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    for stage in ("context", "interpretation", "goal", "intent"):
        turn = first_coordinator.append_stage(
            context=turn, stage=stage, producer_ts=1, payload={"stage": stage},
        )
    second_coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:speech-race", producer_ts=1,
        causation_id="cause:race", correlation_id="corr:race",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    barrier = Barrier(2)
    for coordinator in (first_coordinator, second_coordinator):
        load_context = coordinator._load_context

        def synchronize_load(actor_id: str, turn_id: str, *, load_context=load_context):
            try:
                barrier.wait(timeout=0.15)
            except BrokenBarrierError:
                pass
            return load_context(actor_id, turn_id)

        coordinator._load_context = synchronize_load

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = [
            executor.submit(
                coordinator.reject_execution,
                context=turn,
                producer_ts=1,
                reason="speech_lease_required",
            )
            for coordinator in (first_coordinator, second_coordinator)
        ]
        assert [future.result(timeout=3).lifecycle for future in results] == [
            "rejected", "rejected",
        ]

    timeline = first_store.list_events("char_a")
    assert len([
        event for event in timeline
        if event["event_type"] == "character_turn_stage_recorded"
        and event["payload"].get("stage") == "execution"
    ]) == 1
    assert len([
        event for event in timeline
        if event["event_type"] == "character_turn_lifecycle_transition"
    ]) == 1


def test_runtime_checkpoint_rejects_invalid_lifecycle_transition(tmp_path: Path) -> None:
    store = CharacterAgentSessionStore(tmp_path)
    runtime = CharacterAgentRuntime(session_store=store)
    turn = runtime._turn_coordinator.begin_or_replay(
        actor_id="char_a", source_event_ref="event:invalid-transition", producer_ts=1,
        causation_id="cause:invalid-transition", correlation_id="corr:invalid-transition",
        input_revision_vector={"l1": 1}, memory_revision_vector={"memory": 1},
        policy_revision="policy:1", snapshot_revision=1, branch_id="branch:main",
    )
    for stage in ("context", "interpretation", "goal", "intent"):
        turn = runtime._turn_coordinator.append_stage(
            context=turn, stage=stage, producer_ts=1, payload={"stage": stage},
        )
    store.append_event(
        actor_id="char_a",
        event_type="character_turn_lifecycle_transition",
        producer_ts=1,
        expected_revision=store.event_count("char_a"),
        payload={
            "turn_id": turn.turn_id,
            "transition": {
                "to_lifecycle": "rejected",
                "transition_ref": "execution-rejected:invalid",
                "producer_ts": 1,
                "payload": {"reason": "speech_lease_required"},
            },
        },
    )

    with pytest.raises(ValueError, match="character_turn_transition_invalid"):
        runtime._active_turns_snapshot("char_a")


def test_runtime_attaches_one_turn_id_to_every_pre_settlement_stage(
    tmp_path: Path,
) -> None:
    runtime = CharacterAgentRuntime(
        session_store=CharacterAgentSessionStore(tmp_path)
    )

    runtime.ingest_character_perceived_event(
        perceived_event(actor_id="char_b", event_id="p-1")
    )

    entries = runtime.get_session_timeline("char_b")
    stages = [
        entry
        for entry in entries
        if entry["event_type"] == "character_turn_stage_recorded"
    ]
    assert [entry["payload"]["stage"] for entry in stages] == [
        "context",
        "interpretation",
        "goal",
        "intent",
        "execution",
    ]
    assert {entry["payload"]["turn_id"] for entry in stages} == {
        "turn:char_b:p-1"
    }


def test_duplicate_source_event_does_not_issue_a_second_execution(
    tmp_path: Path,
) -> None:
    runtime = CharacterAgentRuntime(
        session_store=CharacterAgentSessionStore(tmp_path)
    )
    event = perceived_event(actor_id="char_b", event_id="p-duplicate")

    runtime.ingest_character_perceived_event(event)
    runtime.ingest_character_perceived_event(event)

    entries = runtime.get_session_timeline("char_b")
    assert len(
        [
            entry
            for entry in entries
            if entry["event_type"] == "character_agent_execution_request"
        ]
    ) == 1
    assert len(
        [
            entry
            for entry in entries
            if entry["event_type"] == "character_turn_context_created"
        ]
    ) == 1
