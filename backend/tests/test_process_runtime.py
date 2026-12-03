from fractions import Fraction

import pytest

from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.models import GameplayEvent
from app.gameplay.owner_runtime_base import OwnerCommitBuilder
from app.gameplay.process_runtime import ProcessProjection, ProcessProjector, temporal_process_work
from app.world_runtime.temporal_contracts import ScheduledWork, SimulationTime


EVENT_TYPES = {
    "started": "gameplay.example.process_started@1",
    "step_done": "gameplay.example.process_step_done@1",
    "interrupted": "gameplay.example.process_interrupted@1",
    "resumed": "gameplay.example.process_resumed@1",
    "completed": "gameplay.example.process_completed@1",
    "failed": "gameplay.example.process_failed@1",
    "cancelled": "gameplay.example.process_cancelled@1",
}


def event(sequence, operation, payload):
    return GameplayEvent(
        event_id=f"event-{sequence}",
        event_type=EVENT_TYPES[operation],
        schema_version=1,
        stream_id="gameplay:example:owner-1",
        stream_revision=sequence,
        global_sequence=sequence,
        transaction_id=f"tx-{sequence}",
        command_id=f"command-{sequence}",
        causation_id=f"cause-{sequence}",
        correlation_id="process-1",
        visibility_policy="owner_private",
        payload=payload,
    )


def test_rebuild_keeps_completed_steps_across_interrupt_and_resume():
    projection = ProcessProjector().rebuild(
        [
            event(1, "started", {
                "process_id": "process-1",
                "process_def_ref": "pack:example/process@1",
                "input_revisions": {"fact:input": 7},
            }),
            event(2, "step_done", {
                "process_id": "process-1",
                "step_index": 0,
                "result_ref": "fact:result-1",
                "receipt_ref": "receipt:step-0",
            }),
            event(3, "interrupted", {
                "process_id": "process-1",
                "step_index": 1,
                "reason": "input_missing",
                "open_obligations": ["obligation:1"],
            }),
            event(4, "resumed", {
                "process_id": "process-1",
                "from_step": 1,
            }),
            event(5, "step_done", {
                "process_id": "process-1",
                "step_index": 1,
                "result_ref": None,
                "receipt_ref": "receipt:step-1",
            }),
        ],
        EVENT_TYPES,
    )

    process = projection["process-1"]
    assert process.status == "active"
    assert process.next_step == 2
    assert [step.step_index for step in process.completed_steps] == [0, 1]
    assert process.open_obligations == ("obligation:1",)


def test_rebuild_ignores_event_types_not_declared_by_the_owner():
    unmapped = GameplayEvent(
        event_id="unmapped-event",
        event_type="gameplay.example.unrelated@1",
        schema_version=1,
        stream_id="gameplay:example:owner-1",
        stream_revision=1,
        global_sequence=1,
        transaction_id="tx-unmapped",
        command_id="command-unmapped",
        causation_id="cause-unmapped",
        correlation_id="process-1",
        visibility_policy="owner_private",
        payload={"process_id": "process-1"},
    )

    projection = ProcessProjector().rebuild([unmapped], EVENT_TYPES)

    assert projection == {}


def test_rebuild_rejects_a_skipped_step_index():
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, "step_done", {
            "process_id": "process-1",
            "step_index": 1,
            "result_ref": None,
            "receipt_ref": "receipt:step-1",
        }),
    ]

    try:
        ProcessProjector().rebuild(events, EVENT_TYPES)
    except ValueError as error:
        assert str(error) == "process_step_index_invalid"
    else:
        raise AssertionError("skipped step index was accepted")


def test_rebuild_rejects_resume_from_a_different_step():
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, "interrupted", {
            "process_id": "process-1",
            "step_index": 0,
            "reason": "input_missing",
            "open_obligations": [],
        }),
        event(3, "resumed", {
            "process_id": "process-1",
            "from_step": 1,
        }),
    ]

    try:
        ProcessProjector().rebuild(events, EVENT_TYPES)
    except ValueError as error:
        assert str(error) == "process_resume_position_invalid"
    else:
        raise AssertionError("resume from a different step was accepted")


def test_rebuild_rejects_step_done_without_owner_receipt():
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, "step_done", {
            "process_id": "process-1",
            "step_index": 0,
            "result_ref": None,
            "receipt_ref": "",
        }),
    ]

    try:
        ProcessProjector().rebuild(events, EVENT_TYPES)
    except ValueError as error:
        assert str(error) == "process_receipt_missing"
    else:
        raise AssertionError("step without an Owner receipt was accepted")


def test_cancellation_preserves_committed_steps_and_rejects_later_events():
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, "step_done", {
            "process_id": "process-1",
            "step_index": 0,
            "result_ref": "fact:result-1",
            "receipt_ref": "receipt:step-0",
        }),
        event(3, "cancelled", {
            "process_id": "process-1",
            "committed_steps": [0],
            "reason": "owner_cancelled",
        }),
    ]
    projection = ProcessProjector().rebuild(events, EVENT_TYPES)["process-1"]
    assert projection.status == "cancelled"
    assert [step.step_index for step in projection.completed_steps] == [0]

    try:
        ProcessProjector().rebuild(
            [*events, event(4, "step_done", {
                "process_id": "process-1",
                "step_index": 1,
                "result_ref": None,
                "receipt_ref": "receipt:step-1",
            })],
            EVENT_TYPES,
        )
    except ValueError as error:
        assert str(error) == "process_terminal"
    else:
        raise AssertionError("event after cancellation was accepted")


@pytest.mark.parametrize(
    ("operation", "terminal_payload", "expected"),
    [
        ("completed", {"outputs": ["fact:result"]}, {"outputs": ("fact:result",)}),
        ("failed", {"step_index": 0, "reason": "input_rejected", "compensations": []},
         {"step_index": 0, "reason": "input_rejected", "compensations": ()}),
    ],
)
def test_terminal_outcomes_rebuild_and_reject_later_steps(operation, terminal_payload, expected):
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, operation, {"process_id": "process-1", **terminal_payload}),
    ]

    projection = ProcessProjector().rebuild(events, EVENT_TYPES)["process-1"]
    assert projection.status == operation
    assert dict(projection.terminal_payload) == expected
    with pytest.raises(ValueError, match="^process_terminal$"):
        ProcessProjector().rebuild(
            [*events, event(3, "step_done", {
                "process_id": "process-1", "step_index": 0,
                "receipt_ref": "receipt:late", "result_ref": None,
            })],
            EVENT_TYPES,
        )


def test_rebuild_rejects_unsupported_persisted_schema_version():
    started = event(1, "started", {
        "process_id": "process-1",
        "process_def_ref": "pack:example/process@1",
        "input_revisions": {},
    }).model_copy(update={"schema_version": 2})

    with pytest.raises(ValueError, match="^process_schema_version_unsupported$"):
        ProcessProjector().rebuild([started], EVENT_TYPES)


def test_cancellation_rejects_a_different_committed_step_history():
    events = [
        event(1, "started", {
            "process_id": "process-1",
            "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, "cancelled", {
            "process_id": "process-1", "committed_steps": [0],
            "reason": "owner_cancelled",
        }),
    ]

    with pytest.raises(ValueError, match="^process_cancelled_payload_invalid$"):
        ProcessProjector().rebuild(events, EVENT_TYPES)


@pytest.mark.parametrize(
    ("operation", "payload", "error_code"),
    [
        ("completed", {}, "process_completed_payload_invalid"),
        ("completed", {"outputs": [""]}, "process_completed_payload_invalid"),
        ("failed", {"step_index": 0, "compensations": []}, "process_failed_payload_invalid"),
        ("failed", {"step_index": 0, "reason": "rejected", "compensations": [""]},
         "process_failed_payload_invalid"),
    ],
)
def test_terminal_payloads_require_formal_fields(operation, payload, error_code):
    events = [
        event(1, "started", {
            "process_id": "process-1", "process_def_ref": "pack:example/process@1",
            "input_revisions": {},
        }),
        event(2, operation, {"process_id": "process-1", **payload}),
    ]

    with pytest.raises(ValueError, match=f"^{error_code}$"):
        ProcessProjector().rebuild(events, EVENT_TYPES)


def lifecycle_events(terminal):
    terminal_payload = {
        "completed": {"outputs": ["fact:output"]},
        "failed": {"step_index": 1, "reason": "rejected", "compensations": ["receipt:compensate"]},
        "cancelled": {"committed_steps": [0], "reason": "cancelled"},
    }[terminal]
    return [
        event(1, "started", {
            "process_id": "process-1", "process_def_ref": "pack:example/process@1",
            "input_revisions": {"fact:input": 7},
        }),
        event(2, "step_done", {
            "process_id": "process-1", "step_index": 0,
            "receipt_ref": "receipt:step-0", "result_ref": "fact:result",
        }),
        event(3, "interrupted", {
            "process_id": "process-1", "step_index": 1,
            "reason": "input_missing", "open_obligations": ["obligation:1"],
        }),
        event(4, "resumed", {"process_id": "process-1", "from_step": 1}),
        event(5, terminal, {"process_id": "process-1", **terminal_payload}),
    ]


@pytest.mark.parametrize("terminal", ["completed", "failed", "cancelled"])
def test_checkpoint_json_tail_matches_full_rebuild_at_every_boundary(terminal):
    from app.gameplay.models import ProjectionCheckpoint

    events = lifecycle_events(terminal)
    projector = ProcessProjector()
    expected = projector.rebuild(events, EVENT_TYPES)
    for boundary in range(len(events) + 1):
        checkpoint = projector.create_checkpoint(events[:boundary], EVENT_TYPES)
        decoded = ProjectionCheckpoint.model_validate_json(checkpoint.model_dump_json())
        assert projector.rebuild(events[boundary:], EVENT_TYPES, checkpoint=decoded) == expected


def test_checkpoint_survives_durable_store_close_and_reopen(tmp_path):
    events = lifecycle_events("cancelled")
    projector = ProcessProjector()
    path = tmp_path / "process-checkpoint.db"
    store = DurableGameplayEventStore(path)
    try:
        for source in events:
            batch = OwnerCommitBuilder.build(
                principal_ref="authority:example", command_id=source.command_id,
                transaction_id=source.transaction_id, idempotency_key=source.command_id,
                payload_digest=source.event_id, result_digest=source.event_id,
                expected_stream_revisions={source.stream_id: source.stream_revision - 1},
                pinned_revisions={},
                events=[source.model_dump() | {"stream_revision": 0, "global_sequence": 0}],
            )
            assert store.append_batch(batch).committed
        checkpoint = projector.create_checkpoint(store.read_events()[:3], EVENT_TYPES)
        store.save_projection_checkpoint(checkpoint)
    finally:
        store.close()
    reopened = DurableGameplayEventStore(path)
    try:
        saved = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert saved is not None
        assert saved == checkpoint
        recovered = projector.rebuild(
            reopened.read_events(global_sequence_after=saved.last_global_sequence),
            EVENT_TYPES, checkpoint=saved,
        )
        assert recovered == projector.rebuild(reopened.read_events(), EVENT_TYPES)
        assert recovered["process-1"].open_obligations == ("obligation:1",)
    finally:
        reopened.close()


@pytest.mark.parametrize("field,value", [
    ("projector_id", "other-projector"),
    ("projector_version", "2"),
    ("projection_schema_version", 2),
    ("last_global_sequence", 99),
    ("state", {}),
])
def test_checkpoint_rejects_wrong_identity_or_corruption(field, value):
    projector = ProcessProjector()
    checkpoint = projector.create_checkpoint(lifecycle_events("completed")[:3], EVENT_TYPES)
    changed = checkpoint.model_copy(update={field: value}, deep=True)
    with pytest.raises(ValueError, match="^process_checkpoint_invalid$"):
        projector.rebuild([], EVENT_TYPES, checkpoint=changed)


def test_checkpoint_rejects_owner_mapping_change():
    projector = ProcessProjector()
    checkpoint = projector.create_checkpoint(lifecycle_events("completed")[:1], EVENT_TYPES)
    changed = dict(EVENT_TYPES, started="gameplay.other.process_started@1")
    with pytest.raises(ValueError, match="^process_checkpoint_mapping_mismatch$"):
        projector.rebuild([], changed, checkpoint=checkpoint)


@pytest.mark.parametrize("change", [
    {"global_sequence": 2},
    {"stream_revision": 2},
    {"event_id": "event-2"},
])
def test_checkpoint_rejects_overlap_and_keeps_original_cache(change):
    projector = ProcessProjector()
    events = lifecycle_events("completed")
    checkpoint = projector.create_checkpoint(events[:2], EVENT_TYPES)
    original = checkpoint.model_dump_json()
    with pytest.raises(ValueError, match="^process_checkpoint_tail_invalid$"):
        projector.rebuild([events[2].model_copy(update=change)], EVENT_TYPES, checkpoint=checkpoint)
    assert checkpoint.model_dump_json() == original


def test_checkpoint_tail_preserves_stream_and_terminal_guards():
    projector = ProcessProjector()
    events = lifecycle_events("completed")
    checkpoint = projector.create_checkpoint(events[:2], EVENT_TYPES)
    changed = events[2].model_copy(update={"stream_id": "gameplay:example:other-owner"})
    with pytest.raises(ValueError, match="^process_stream_mismatch$"):
        projector.rebuild([changed], EVENT_TYPES, checkpoint=checkpoint)
    terminal = projector.create_checkpoint(events, EVENT_TYPES)
    with pytest.raises(ValueError, match="^process_terminal$"):
        projector.rebuild([
            event(6, "resumed", {"process_id": "process-1", "from_step": 1}),
        ], EVENT_TYPES, checkpoint=terminal)


def test_checkpoint_allows_sparse_positions_and_unrelated_events():
    projector = ProcessProjector()
    started, step = lifecycle_events("completed")[:2]
    started = started.model_copy(update={"global_sequence": 10})
    unrelated = started.model_copy(update={
        "event_id": "unrelated", "event_type": "gameplay.example.other",
        "global_sequence": 12, "stream_revision": 2,
    })
    step = step.model_copy(update={"global_sequence": 20, "stream_revision": 3})
    checkpoint = projector.create_checkpoint([started, unrelated], EVENT_TYPES)
    assert projector.rebuild([step], EVENT_TYPES, checkpoint=checkpoint) == projector.rebuild(
        [started, unrelated, step], EVENT_TYPES,
    )


@pytest.mark.parametrize("field,value", [
    ("next_step", 10), ("status", "unknown"), ("stream_id", "other-stream"),
    ("process_id", "different-process"), ("completed_steps", []),
])
def test_checkpoint_rejects_invalid_decoded_state_even_with_matching_checksum(field, value):
    projector = ProcessProjector()
    checkpoint = projector.create_checkpoint(lifecycle_events("completed")[:3], EVENT_TYPES)
    changed = checkpoint.model_copy(deep=True)
    changed.state["processes"]["process-1"][field] = value
    changed.projection_hash = projector._checkpoint_digest(
        changed.state, changed.source_revision_vector,
        changed.last_global_sequence, changed.applied_event_ids,
    )
    with pytest.raises(ValueError, match="^process_checkpoint_invalid$"):
        projector.rebuild([], EVENT_TYPES, checkpoint=changed)


def test_checkpoint_rejects_duplicate_terminal_payload_keys():
    projector = ProcessProjector()
    checkpoint = projector.create_checkpoint(lifecycle_events("completed"), EVENT_TYPES)
    checkpoint.state["processes"]["process-1"]["terminal_payload"].append(["outputs", ["fact:other"]])
    checkpoint.projection_hash = projector._checkpoint_digest(
        checkpoint.state, checkpoint.source_revision_vector,
        checkpoint.last_global_sequence, checkpoint.applied_event_ids,
    )
    with pytest.raises(ValueError, match="^process_checkpoint_invalid$"):
        projector.rebuild([], EVENT_TYPES, checkpoint=checkpoint)


def test_checkpoint_keeps_multiple_process_streams_independent():
    projector = ProcessProjector()
    started, step = lifecycle_events("completed")[:2]
    other_start = started.model_copy(update={
        "event_id": "other-start", "global_sequence": 2,
        "stream_id": "gameplay:example:owner-2",
        "payload": {**started.payload, "process_id": "process-2"},
    })
    step = step.model_copy(update={"global_sequence": 3})
    other_step = step.model_copy(update={
        "event_id": "other-step", "global_sequence": 4,
        "stream_id": "gameplay:example:owner-2",
        "payload": {**step.payload, "process_id": "process-2"},
    })
    checkpoint = projector.create_checkpoint([started, other_start, step], EVENT_TYPES)
    recovered = projector.rebuild([other_step], EVENT_TYPES, checkpoint=checkpoint)
    assert recovered == projector.rebuild([started, other_start, step, other_step], EVENT_TYPES)
    assert recovered["process-1"].stream_id != recovered["process-2"].stream_id


def test_checkpoint_rejects_out_of_order_tail_before_reducing_lifecycle():
    projector = ProcessProjector()
    events = lifecycle_events("completed")
    checkpoint = projector.create_checkpoint(events[:2], EVENT_TYPES)
    with pytest.raises(ValueError, match="^process_checkpoint_tail_invalid$"):
        projector.rebuild([events[3], events[2]], EVENT_TYPES, checkpoint=checkpoint)
def tick(world_tick, due_value):
    return ScheduledWork(
        work_ref=f"process-tick:process-1:{world_tick}",
        domain_ref="owner:status",
        due_time=SimulationTime("timeline:1", world_tick, Fraction(due_value)),
        trigger_ref="tick:status_effect@1",
        ordering_key=("process-1", f"{world_tick:020d}"),
        expected_revision_vector=(("status:actor-1", 4),),
        owner_contract_ref="owner:status",
    )


def test_temporal_process_work_returns_only_due_ticks_in_world_tick_order():
    process = ProcessProjection(
        process_id="process-1",
        process_def_ref="pack:status/burn@1",
        input_revisions=(("status:actor-1", 3),),
        next_step=1,
        stream_id="gameplay:status_tags:actor-1",
    )
    now = SimulationTime("timeline:1", 5, Fraction(5))

    work = temporal_process_work(
        process,
        ticks=(tick(2, 2), tick(3, 3), tick(4, 4), tick(5, 5), tick(6, 6), tick(7, 7)),
        now=now,
        expected_revision_vector=(("status:actor-1", 4),),
        owner_contract_ref="owner:status",
        budget=4,
    )

    assert [item.work_ref for item in work] == [
        "process-tick:process-1:2",
        "process-tick:process-1:3",
        "process-tick:process-1:4",
        "process-tick:process-1:5",
    ]
    assert len({item.work_ref for item in work}) == len(work)
    assert all(item.expected_revision_vector == (("status:actor-1", 4),) for item in work)


def test_temporal_process_work_respects_catch_up_budget_without_merging_ticks():
    process = ProcessProjection(
        process_id="process-1",
        process_def_ref="pack:status/burn@1",
        input_revisions=(),
        stream_id="gameplay:status_tags:actor-1",
    )
    now = SimulationTime("timeline:1", 5, Fraction(5))

    work = temporal_process_work(
        process,
        ticks=(tick(1, 1), tick(2, 2), tick(3, 3), tick(4, 4)),
        now=now,
        expected_revision_vector=(),
        owner_contract_ref="owner:status",
        budget=2,
    )

    assert [item.work_ref for item in work] == [
        "process-tick:process-1:1",
        "process-tick:process-1:2",
    ]


def test_temporal_process_work_suppresses_interrupted_and_terminal_processes():
    base = ProcessProjection(
        process_id="process-1",
        process_def_ref="pack:status/burn@1",
        input_revisions=(),
        stream_id="gameplay:status_tags:actor-1",
    )
    now = SimulationTime("timeline:1", 3, Fraction(3))
    due = (tick(1, 1), tick(2, 2), tick(3, 3))

    assert temporal_process_work(
        ProcessProjection(**{**base.__dict__, "status": "interrupted"}),
        ticks=due,
        now=now,
        expected_revision_vector=(),
        owner_contract_ref="owner:status",
        budget=3,
    ) == ()
    assert temporal_process_work(
        ProcessProjection(**{**base.__dict__, "status": "completed"}),
        ticks=due,
        now=now,
        expected_revision_vector=(),
        owner_contract_ref="owner:status",
        budget=3,
    ) == ()


def test_temporal_process_work_rejects_duplicate_tick_identity():
    process = ProcessProjection(
        process_id="process-1",
        process_def_ref="pack:status/burn@1",
        input_revisions=(),
        stream_id="gameplay:status_tags:actor-1",
    )
    now = SimulationTime("timeline:1", 3, Fraction(3))

    with pytest.raises(ValueError, match="^process_tick_identity_duplicate$"):
        temporal_process_work(
            process,
            ticks=(tick(1, 1), tick(1, 2)),
            now=now,
            expected_revision_vector=(),
            owner_contract_ref="owner:status",
            budget=3,
        )


def test_temporal_process_work_rejects_cross_timeline_ticks():
    process = ProcessProjection(
        process_id="process-1",
        process_def_ref="pack:status/burn@1",
        input_revisions=(),
        stream_id="gameplay:status_tags:actor-1",
    )
    now = SimulationTime("timeline:1", 3, Fraction(3))
    other_timeline = ScheduledWork(
        work_ref="process-tick:process-1:1",
        domain_ref="owner:status",
        due_time=SimulationTime("timeline:other", 1, Fraction(1)),
        trigger_ref="tick:status_effect@1",
        ordering_key=("process-1", "00000000000000000001"),
        expected_revision_vector=(),
        owner_contract_ref="owner:status",
    )

    with pytest.raises(ValueError, match="^process_tick_timeline_mismatch$"):
        temporal_process_work(
            process,
            ticks=(other_timeline,),
            now=now,
            expected_revision_vector=(),
            owner_contract_ref="owner:status",
            budget=3,
        )
