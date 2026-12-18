import sqlite3
from contextlib import closing

import pytest

from app.gameplay.models import GameplayEvent
from app.gameplay.machine_runtime import MachineRuntimeError, evaluate_machine_transition


FACT_TYPE = "fact:facility:gate-east:latch"
MACHINE = {
    "states": ("secured", "damaged", "broken"),
    "terminal_states": ("broken",),
    "reentrant_terminal_states": (),
    "transitions": (("secured", "damaged"), ("secured", "broken"), ("damaged", "broken")),
}


def test_true_condition_returns_transition_event_draft():
    decision = evaluate_machine_transition(
        fact_type_ref=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        evidence_refs=("event:impact:7",),
    )

    assert decision.outcome == "transitioned"
    assert decision.next_state == "damaged"
    assert decision.event_type == "gameplay.machine.transitioned"
    assert decision.event_schema_version == 2
    assert decision.event_payload == {
        "fact_type": FACT_TYPE,
        "from_state": "secured",
        "to_state": "damaged",
        "condition_ref": "condition:gate-damage@1",
        "condition_revision": 3,
        "evidence_refs": ["event:impact:7"],
    }


def test_false_condition_returns_unchanged_without_event():
    decision = evaluate_machine_transition(
        fact_type_ref=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="false",
    )

    assert (decision.outcome, decision.next_state, decision.event_type, decision.event_payload) == (
        "unchanged", "secured", None, None,
    )


def _unknown_decision(reason):
    decision = evaluate_machine_transition(
        fact_type_ref=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="unknown",
        unknown_reason=reason,
    )

    return decision


def test_unknown_condition_unknown_returns_pending():
    decision = _unknown_decision("condition_unknown")
    assert decision.outcome == "pending"
    assert decision.next_state == "secured"
    assert decision.event_type == "gameplay.machine.pending"
    assert decision.event_payload == {
        "fact_type": FACT_TYPE,
        "target_state": "damaged",
        "reason_code": "condition_unknown",
    }


def test_unknown_missing_input_returns_pending():
    decision = _unknown_decision("input_missing")

    assert decision.event_type == "gameplay.machine.pending"
    assert decision.event_payload["reason_code"] == "input_missing"


def test_unknown_stale_input_returns_pending():
    decision = _unknown_decision("input_stale")

    assert decision.event_type == "gameplay.machine.pending"
    assert decision.event_payload["reason_code"] == "input_stale"


def test_invalid_state_and_undeclared_edge_are_rejected():
    with pytest.raises(MachineRuntimeError, match="machine_state_unknown"):
        evaluate_machine_transition(
            fact_type_ref=FACT_TYPE, machine=MACHINE, current_state="missing", target_state="damaged",
            condition_ref="condition:gate-damage@1", condition_revision=3, condition_result="true",
        )
    with pytest.raises(MachineRuntimeError, match="machine_transition_undeclared"):
        evaluate_machine_transition(
            fact_type_ref=FACT_TYPE, machine=MACHINE, current_state="damaged", target_state="secured",
            condition_ref="condition:gate-damage@1", condition_revision=3, condition_result="false",
        )


def test_nonreentrant_terminal_returns_locked_event_draft():
    decision = evaluate_machine_transition(
        fact_type_ref=FACT_TYPE,
        machine=MACHINE,
        current_state="broken",
        target_state="secured",
        condition_ref="condition:repair@1",
        condition_revision=4,
        condition_result="true",
    )

    assert decision.outcome == "locked"
    assert decision.next_state == "broken"
    assert decision.event_type == "gameplay.machine.locked"
    assert decision.event_payload == {
        "fact_type": FACT_TYPE,
        "state": "broken",
        "reason_code": "terminal",
    }


def test_declared_reentrant_terminal_can_transition():
    reentrant_machine = {
        **MACHINE,
        "reentrant_terminal_states": ("broken",),
        "transitions": (*MACHINE["transitions"], ("broken", "secured")),
    }

    decision = evaluate_machine_transition(
        fact_type_ref=FACT_TYPE,
        machine=reentrant_machine,
        current_state="broken",
        target_state="secured",
        condition_ref="condition:repair@1",
        condition_revision=4,
        condition_result="true",
    )

    assert (decision.outcome, decision.next_state, decision.event_payload["to_state"]) == (
        "transitioned", "secured", "secured",
    )
    assert decision.event_schema_version == 2


def test_replay_machine_events_applies_v2_transition_chain():
    from app.gameplay.machine_runtime import replay_machine_events

    events = [
        GameplayEvent(
            event_id="event:machine:pending",
            event_type="gameplay.machine.pending",
            schema_version=1,
            stream_id=FACT_TYPE,
            stream_revision=1,
            global_sequence=1,
            transaction_id="transaction:pending",
            command_id="command:pending",
            causation_id="cause:pending",
            correlation_id="correlation:pending",
            visibility_policy="authority_only",
            payload={
                "fact_type": FACT_TYPE,
                "target_state": "damaged",
                "reason_code": "input_missing",
            },
        ),
        GameplayEvent(
            event_id="event:machine:transition",
            event_type="gameplay.machine.transitioned",
            schema_version=2,
            stream_id=FACT_TYPE,
            stream_revision=2,
            global_sequence=2,
            transaction_id="transaction:transition",
            command_id="command:transition",
            causation_id="cause:transition",
            correlation_id="correlation:transition",
            visibility_policy="authority_only",
            payload={
                "fact_type": FACT_TYPE,
                "from_state": "secured",
                "to_state": "damaged",
                "condition_ref": "condition:gate-damage@1",
                "condition_revision": 3,
                "evidence_refs": ["event:impact:7"],
            },
        ),
    ]

    projection = replay_machine_events(
        events,
        machines={FACT_TYPE: MACHINE},
        initial_states={FACT_TYPE: "secured"},
    )

    assert projection == {FACT_TYPE: "damaged"}


def test_replay_machine_events_rejects_transition_chain_gap():
    from app.gameplay.machine_runtime import replay_machine_events

    event = GameplayEvent(
        event_id="event:machine:1",
        event_type="gameplay.machine.transitioned",
        schema_version=2,
        stream_id=FACT_TYPE,
        stream_revision=1,
        global_sequence=1,
        transaction_id="transaction:1",
        command_id="command:1",
        causation_id="cause:1",
        correlation_id="correlation:1",
        visibility_policy="authority_only",
        payload={
            "fact_type": FACT_TYPE,
            "from_state": "damaged",
            "to_state": "broken",
            "condition_ref": "condition:gate-break@1",
            "condition_revision": 4,
            "evidence_refs": [],
        },
    )

    with pytest.raises(MachineRuntimeError, match="machine_replay_state_mismatch"):
        replay_machine_events(
            [event],
            machines={FACT_TYPE: MACHINE},
            initial_states={FACT_TYPE: "secured"},
        )


def test_replay_machine_events_locked_event_preserves_terminal_state():
    from app.gameplay.machine_runtime import replay_machine_events

    event = GameplayEvent(
        event_id="event:machine:locked",
        event_type="gameplay.machine.locked",
        schema_version=1,
        stream_id=FACT_TYPE,
        stream_revision=1,
        global_sequence=1,
        transaction_id="transaction:locked",
        command_id="command:locked",
        causation_id="cause:locked",
        correlation_id="correlation:locked",
        visibility_policy="authority_only",
        payload={"fact_type": FACT_TYPE, "state": "broken", "reason_code": "terminal"},
    )

    projection = replay_machine_events(
        [event],
        machines={FACT_TYPE: MACHINE},
        initial_states={FACT_TYPE: "broken"},
    )

    assert projection == {FACT_TYPE: "broken"}


def test_replay_machine_events_rejects_facility_transitioned_v1():
    from app.gameplay.machine_runtime import replay_machine_events

    event = GameplayEvent(
        event_id="event:facility:latch-v1",
        event_type="gameplay.machine.transitioned",
        schema_version=1,
        stream_id=FACT_TYPE,
        stream_revision=1,
        global_sequence=1,
        transaction_id="transaction:facility",
        command_id="command:facility",
        causation_id="cause:facility",
        correlation_id="correlation:facility",
        visibility_policy="authority_only",
        payload={"fact_type": FACT_TYPE, "from": "secured", "to": "damaged"},
    )

    with pytest.raises(MachineRuntimeError, match="machine_replay_schema_version_unsupported"):
        replay_machine_events(
            [event],
            machines={FACT_TYPE: MACHINE},
            initial_states={FACT_TYPE: "secured"},
        )


def test_commit_machine_transition_persists_tick_and_source_revision_vector():
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition

    store = GameplayEventStore()
    outcome = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={"source:impact": 0},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:42",
        causation_id="cause:impact:42",
        correlation_id="corr:gate:42",
        evidence_refs=("event:impact:42",),
    )

    assert outcome.decision.outcome == "transitioned"
    assert outcome.append_result is not None
    assert outcome.append_result.committed
    [event] = store.read_stream(FACT_TYPE)
    assert event.event_type == "gameplay.machine.transitioned"
    assert event.schema_version == 2
    assert event.event_time == 42
    assert event.visibility_policy == "project"
    assert event.payload["condition_revision"] == 3
    assert event.payload["evidence_refs"] == ["event:impact:42"]
    transaction = store.get_transaction(event.transaction_id)
    assert transaction.read_stream_revisions == {"source:impact": 0}
    assert transaction.pinned_revisions == {"source:impact": 0}


def test_commit_machine_transition_false_condition_performs_no_write():
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition

    store = GameplayEventStore()
    outcome = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="false",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:42:no-op",
        causation_id="cause:impact:42",
        correlation_id="corr:gate:42",
    )

    assert outcome.decision.outcome == "unchanged"
    assert outcome.append_result is None
    assert store.get_stream_head(FACT_TYPE) == 0


def test_commit_machine_transition_rejects_stale_source_revision_without_write():
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition

    store = GameplayEventStore()
    outcome = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={"source:impact": 1},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:stale",
        causation_id="cause:impact:stale",
        correlation_id="corr:gate:stale",
    )

    assert outcome.decision is None
    assert outcome.append_result is not None
    assert not outcome.append_result.committed
    assert outcome.append_result.failure.error_code == "machine_source_revision_stale"
    assert outcome.append_result.failure.expected_revision == 1
    assert outcome.append_result.failure.actual_revision == 0
    assert store.get_stream_head(FACT_TYPE) == 0


def test_commit_machine_transition_replays_receipt_after_source_stream_advances():
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition
    from app.gameplay.models import AtomicEventBatch, GameplayEvent, IdempotencyRecord

    store = GameplayEventStore()
    arguments = dict(
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={"source:impact": 0},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:receipt",
        causation_id="cause:impact:receipt",
        correlation_id="corr:gate:receipt",
        evidence_refs=("event:impact:42",),
    )
    first = commit_machine_transition(store, **arguments)
    assert first.append_result is not None and first.append_result.committed

    source_event = GameplayEvent(
        event_id="event:source:advance",
        event_type="test.source.advanced",
        schema_version=1,
        stream_id="source:impact",
        stream_revision=0,
        global_sequence=0,
        transaction_id="transaction:source:advance",
        command_id="cmd:source:advance",
        causation_id="cause:source:advance",
        correlation_id="corr:source:advance",
        visibility_policy="authority_only",
        payload={},
    )
    store.append_batch(AtomicEventBatch(
        transaction_id="transaction:source:advance",
        command_id="cmd:source:advance",
        expected_stream_revisions={"source:impact": 0},
        events=[source_event],
        idempotency_record=IdempotencyRecord(
            principal_ref="authority:test", idempotency_key="source:advance", payload_digest="sha256:test",
        ),
        result_digest="sha256:test",
    ))

    replayed = commit_machine_transition(store, **arguments)

    assert replayed.append_result is not None
    assert replayed.append_result.committed
    assert replayed.append_result.idempotency_status == "duplicate_replayed"
    assert store.get_stream_head(FACT_TYPE) == 1


def test_committed_machine_transition_survives_durable_reopen(tmp_path):
    from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
    from app.gameplay.event_store import DurableGameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition, replay_machine_events

    database = tmp_path / "machine.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(database, event_schema_registry=registry)
    outcome = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:durable",
        causation_id="cause:impact:durable",
        correlation_id="corr:gate:durable",
    )
    assert outcome.append_result is not None and outcome.append_result.committed
    store.close()

    reopened = DurableGameplayEventStore(database, event_schema_registry=registry)
    [event] = reopened.read_stream(FACT_TYPE)
    projection = replay_machine_events(
        reopened.read_events(),
        machines={FACT_TYPE: MACHINE},
        initial_states={FACT_TYPE: "secured"},
    )

    assert event.event_time == 42
    assert event.schema_version == 2
    assert projection == {FACT_TYPE: "damaged"}
    transaction = reopened.get_transaction(event.transaction_id)
    idempotency_key = transaction.idempotency_record.idempotency_key
    assert reopened.get_by_idempotency("authority:facility:gate", idempotency_key) is not None
    reopened.close()


def test_changed_condition_revision_allows_a_new_evaluation_at_the_same_tick():
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition

    store = GameplayEventStore()
    first = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="secured",
        target_state="damaged",
        condition_ref="condition:gate-damage@1",
        condition_revision=3,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=0,
        source_revision_vector={},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:condition-v1",
        causation_id="cause:condition:v1",
        correlation_id="corr:gate:condition",
    )
    assert first.append_result is not None and first.append_result.committed

    second = commit_machine_transition(
        store,
        fact_type_ref=FACT_TYPE,
        stream_id=FACT_TYPE,
        machine=MACHINE,
        current_state="damaged",
        target_state="broken",
        condition_ref="condition:gate-break@1",
        condition_revision=4,
        condition_result="true",
        authoritative_tick=42,
        expected_stream_revision=1,
        source_revision_vector={},
        principal_ref="authority:facility:gate",
        visibility_policy="project",
        command_id="cmd:machine:condition-v2",
        causation_id="cause:condition:v2",
        correlation_id="corr:gate:condition",
    )

    assert second.append_result is not None and second.append_result.committed
    assert store.get_stream_head(FACT_TYPE) == 2


def _machine_event(event_id, event_type, stream_revision, global_sequence, payload):
    return GameplayEvent(
        event_id=event_id,
        event_type=event_type,
        schema_version=2 if event_type == "gameplay.machine.transitioned" else 1,
        stream_id=FACT_TYPE,
        stream_revision=stream_revision,
        global_sequence=global_sequence,
        transaction_id=f"transaction:{event_id}",
        command_id=f"command:{event_id}",
        causation_id=f"cause:{event_id}",
        correlation_id=f"correlation:{event_id}",
        visibility_policy="authority_only",
        payload=payload,
    )


def _machine_checkpoint_events():
    return [
        _machine_event(
            "event:machine:pending",
            "gameplay.machine.pending",
            1,
            2,
            {"fact_type": FACT_TYPE, "target_state": "damaged", "reason_code": "input_missing"},
        ),
        _machine_event(
            "event:machine:transition",
            "gameplay.machine.transitioned",
            2,
            5,
            {
                "fact_type": FACT_TYPE,
                "from_state": "secured",
                "to_state": "broken",
                "condition_ref": "condition:gate-break@1",
                "condition_revision": 4,
                "evidence_refs": [],
            },
        ),
        _machine_event(
            "event:machine:locked",
            "gameplay.machine.locked",
            3,
            8,
            {"fact_type": FACT_TYPE, "state": "broken", "reason_code": "terminal"},
        ),
    ]


def _machine_state_projector():
    from app.gameplay.machine_runtime import MachineStateProjector

    return MachineStateProjector(
        machines={FACT_TYPE: MACHINE},
        initial_states={FACT_TYPE: "secured"},
        stream_ids={FACT_TYPE: FACT_TYPE},
    )


def test_machine_state_projector_accepts_immutable_registry_machine_definitions():
    from app.gameplay.fact_type_registry import freeze
    from app.gameplay.machine_runtime import MachineStateProjector

    projector = MachineStateProjector(
        machines={FACT_TYPE: freeze({**MACHINE, "params": {"gate": {"reentry": False}}})},
        initial_states={FACT_TYPE: "secured"},
        stream_ids={FACT_TYPE: FACT_TYPE},
    )

    result = projector.full_replay([])

    assert result.succeeded
    assert result.state["states"] == {FACT_TYPE: "secured"}


def test_machine_checkpoint_tail_replay_matches_full_rebuild():
    projector = _machine_state_projector()
    events = _machine_checkpoint_events()

    full = projector.full_replay(events)
    checkpoint = projector.create_checkpoint(events[:2])
    continued = projector.checkpoint_plus_tail_replay(checkpoint, events[2:])

    assert full.succeeded
    assert continued.succeeded
    assert full.state["states"] == {FACT_TYPE: "broken"}
    assert continued.state == full.state
    assert continued.source_revision_vector == full.source_revision_vector == {FACT_TYPE: 3}
    assert continued.last_global_sequence == full.last_global_sequence == 8
    assert continued.applied_event_ids == full.applied_event_ids
    assert continued.projection_hash == full.projection_hash


def test_machine_checkpoint_rejects_changed_initial_state_without_fallback():
    from app.gameplay.machine_runtime import MachineStateProjector

    events = _machine_checkpoint_events()
    checkpoint = _machine_state_projector().create_checkpoint(events[:2])
    changed_projector = MachineStateProjector(
        machines={FACT_TYPE: MACHINE},
        initial_states={FACT_TYPE: "damaged"},
        stream_ids={FACT_TYPE: FACT_TYPE},
    )

    result = changed_projector.checkpoint_plus_tail_replay(checkpoint, events[2:])
    selected = changed_projector.select_compatible_checkpoint([checkpoint], events)

    assert not result.succeeded
    assert result.failure.error_code == "machine_checkpoint_incompatible"
    assert result.state == {}
    assert selected is None


def test_machine_checkpoint_selection_rejects_history_with_changed_prefix():
    projector = _machine_state_projector()
    events = _machine_checkpoint_events()
    checkpoint = projector.create_checkpoint(events[:2])
    changed_transition = events[1].model_copy(
        update={
            "payload": {
                **events[1].payload,
                "to_state": "damaged",
            },
        },
        deep=True,
    )

    selected = projector.select_compatible_checkpoint(
        [checkpoint], [events[0], changed_transition],
    )

    assert selected is None


def test_machine_checkpoint_rejects_tail_stream_revision_gap_without_partial_state():
    projector = _machine_state_projector()
    events = _machine_checkpoint_events()
    checkpoint = projector.create_checkpoint(events[:1])
    gapped_event = _machine_event(
        "event:machine:gapped",
        "gameplay.machine.transitioned",
        3,
        8,
        {
            "fact_type": FACT_TYPE,
            "from_state": "secured",
            "to_state": "broken",
            "condition_ref": "condition:gate-break@1",
            "condition_revision": 4,
            "evidence_refs": [],
        },
    )

    result = projector.checkpoint_plus_tail_replay(checkpoint, [gapped_event])

    assert not result.succeeded
    assert result.failure.error_code == "machine_checkpoint_tail_invalid"
    assert result.state == {}


def test_machine_checkpoint_replay_rejects_facility_transitioned_v1():
    projector = _machine_state_projector()
    legacy_event = GameplayEvent(
        event_id="event:facility:latch-v1",
        event_type="gameplay.machine.transitioned",
        schema_version=1,
        stream_id=FACT_TYPE,
        stream_revision=1,
        global_sequence=1,
        transaction_id="transaction:facility-v1",
        command_id="command:facility-v1",
        causation_id="cause:facility-v1",
        correlation_id="correlation:facility-v1",
        visibility_policy="authority_only",
        payload={"fact_type": FACT_TYPE, "from": "secured", "to": "damaged"},
    )

    result = projector.full_replay([legacy_event])

    assert not result.succeeded
    assert result.failure.error_code == "machine_replay_schema_version_unsupported"
    assert result.state == {}


def test_machine_checkpoint_survives_durable_store_reopen(tmp_path):
    from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
    from app.gameplay.event_store import DurableGameplayEventStore
    from app.gameplay.machine_runtime import commit_machine_transition

    path = tmp_path / "machine.sqlite"
    registry = create_stormnight_event_schema_registry()
    projector = _machine_state_projector()

    def commit(store, *, revision, current, target):
        result = commit_machine_transition(
            store,
            fact_type_ref=FACT_TYPE, stream_id=FACT_TYPE, machine=MACHINE,
            current_state=current, target_state=target,
            condition_ref="condition:gate-damage@1", condition_revision=revision + 1,
            condition_result="true", authoritative_tick=42 + revision,
            expected_stream_revision=revision, source_revision_vector={},
            principal_ref="authority:facility:gate", visibility_policy="project",
            command_id=f"cmd:machine:r3:{revision}",
            causation_id=f"cause:impact:r3:{revision}", correlation_id="corr:gate:r3",
        ).append_result
        assert result.committed
        return result

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        first = commit(store, revision=0, current="secured", target="damaged")
        checkpoint = projector.create_checkpoint(store.read_stream(FACT_TYPE))
        store.save_projection_checkpoint(checkpoint)
        second = commit(store, revision=1, current="damaged", target="broken")

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        events = store.read_stream(FACT_TYPE)
        assert [event.event_id for event in events] == first.committed_event_ids + second.committed_event_ids
        candidates = store.list_projection_checkpoints(projector_id=projector.PROJECTOR_ID)
        selected = projector.select_compatible_checkpoint(candidates, events)
        assert selected == checkpoint
        tail = [event for event in events if event.global_sequence > selected.last_global_sequence]
        assert [event.event_id for event in tail] == second.committed_event_ids
        continued = projector.checkpoint_plus_tail_replay(selected, tail)
        assert continued.succeeded
        assert continued.state["states"] == {FACT_TYPE: "broken"}
        snapshot = store.export_snapshot()

    with closing(sqlite3.connect(path)) as connection, connection:
        deleted = connection.execute(
            "DELETE FROM checkpoints WHERE id = ?", (checkpoint.checkpoint_id,),
        )
        assert deleted.rowcount == 1

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        events = store.read_stream(FACT_TYPE)
        candidates = store.list_projection_checkpoints(projector_id=projector.PROJECTOR_ID)
        assert projector.select_compatible_checkpoint(candidates, events) is None
        assert projector.full_replay(events) == continued
        for revision, current, target, original in (
            (0, "secured", "damaged", first),
            (1, "damaged", "broken", second),
        ):
            assert commit(store, revision=revision, current=current, target=target) == original.model_copy(
                update={"idempotency_status": "duplicate_replayed"}
            )
        assert store.export_snapshot() == snapshot | {"projection_checkpoints": []}
