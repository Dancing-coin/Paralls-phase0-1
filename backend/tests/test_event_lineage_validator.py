import pytest

from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.services.event_lineage_validator import EventLineageValidator, LineageIssue
from app.services.siming_consistency import SimingConsistencyValidator
from test_siming_consistency import projected_plan


def event(event_id, ts, *, cause="", actor="actor:1", revision=None):
    payload = {"actor_ref": actor}
    if revision is not None:
        payload["owner_revision"] = revision
    return AuthorityEvent(
        event_id=event_id, event_type="test.event", producer_ts=ts,
        room_id="room", scene_id="scene", zone_id="zone",
        source=AuthorityEventSource(layer="L2", system="test"),
        routing=AuthorityEventRouting(audience_mode="targeted", routing_mode="event_type"),
        priority="p2", durability="replayable", causation_id=cause,
        correlation_id="trace:1", payload=payload,
    )


def test_valid_lineage_no_issues():
    events = [event("e2", 2, cause="e1", revision=6), event("e1", 1, revision=5)]
    before = [item.model_dump() for item in events]
    assert EventLineageValidator().validate(events) == []
    assert [item.model_dump() for item in events] == before


def test_orphan_event_detected():
    assert EventLineageValidator().validate([event("e1", 1, cause="missing")]) == [
        LineageIssue("orphan", "e1", "causation_id=missing not found"),
    ]


def test_broken_causation_chain_detected():
    events = [event("e1", 1, cause="e0"), event("e2", 2, cause="e1")]
    assert EventLineageValidator().validate(events) == [
        LineageIssue("orphan", "e1", "causation_id=e0 not found"),
    ]


@pytest.mark.parametrize("revision", [3, 5])
def test_owner_version_rollback_detected(revision):
    events = [event("e1", 1, revision=5), event("e2", 2, revision=revision)]
    assert EventLineageValidator().validate(events) == [
        LineageIssue("version_rollback", "e2", f"actor=actor:1 version {revision} <= 5"),
    ]


def test_owner_version_skip_detected():
    events = [event("e1", 1, revision=5), event("e2", 2, revision=8)]
    assert EventLineageValidator().validate(events) == [
        LineageIssue("version_skip", "e2", "actor=actor:1 version jumped from 5 to 8"),
    ]


def test_multiple_actors_tracked_independently():
    events = [
        event("e1", 1, revision=5),
        event("e2", 2, actor="actor:2", revision=3),
        event("e3", 3, revision=6),
    ]
    assert EventLineageValidator().validate(events) == []


def test_no_owner_revision_field_skipped():
    events = [event("e1", 1, revision=5), event("e2", 2), event("e3", 3, revision=6)]
    assert EventLineageValidator().validate(events) == []


def test_multiple_issues_in_one_validate():
    events = [event("e1", 1, cause="missing", revision=5), event("e2", 2, revision=3)]
    issues = EventLineageValidator().validate(events)
    assert [(issue.issue_type, issue.event_id) for issue in issues] == [
        ("orphan", "e1"), ("version_rollback", "e2"),
    ]


def test_malformed_revision_payloads_do_not_interrupt_history_scan():
    events = [
        event("e1", 1, revision=5),
        event("e2", 2, revision="invalid"),
        event("e3", 3, actor=[], revision=20),
        event("e4", 4, revision=7),
    ]
    assert [(issue.issue_type, issue.event_id) for issue in EventLineageValidator().validate(events)] == [
        ("version_skip", "e4"),
    ]


def test_siming_consistency_logs_lineage_as_warning_without_blocking(caplog):
    _, plan = projected_plan()
    effects = plan.effects
    assert SimingConsistencyValidator().is_consistent(
        effects.state_tree, effects.global_situation, effects.narrative_snapshot,
        current_tick=effects.state_tree.sim_tick_ts, narrative_state=effects.narrative_state,
        events=[event("e1", 1, cause="missing")],
    )
    assert [record.message for record in caplog.records
            if record.levelname == "WARNING" and record.message.startswith("lineage.")] == [
        "lineage.orphan event_id=e1 details=causation_id=missing not found",
    ]
