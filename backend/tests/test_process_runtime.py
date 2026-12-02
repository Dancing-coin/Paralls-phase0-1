import pytest

from app.gameplay.models import GameplayEvent
from app.gameplay.process_runtime import ProcessProjector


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
