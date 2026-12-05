import json
import sqlite3

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import (
    DurableGameplayEventStore, GameplayEventStore, decode_durable_json, encode_durable_json,
)
from app.gameplay.organization_qualification_runtime import (
    QUALIFICATION_EVENT,
    QualificationCommand,
    OrganizationQualificationAuthority,
    qualification_at,
    qualification_stream,
)
from app.gameplay.replay import GameplayProjectionReplay


ORG = "organization:county@1"
SUBJECT = "character:guard-1"
SELECTOR = "role:garrison@1"


def command(**changes):
    return QualificationCommand.model_validate({
        "command_id": "qualification-grant",
        "idempotency_key": "qualification-grant",
        "organization_ref": ORG,
        "subject_ref": SUBJECT,
        "selector": SELECTOR,
        "qualification_state": "granted",
        "effective_from_tick": 10,
        "effective_to_tick": 30,
        "expected_revision": 0,
        **changes,
    })


def read(store, tick, **changes):
    return qualification_at(store, organization_ref=ORG, subject_ref=SUBJECT,
                            selector=SELECTOR, as_of_tick=tick,
                            authoritative_tick=changes.pop("authoritative_tick", 100), **changes)


@pytest.mark.parametrize("tick,status", [(0, "unknown"), (9, "unknown"),
    (10, "allowed"), (29, "allowed"), (30, "denied"), (100, "denied")])
def test_half_open_grant_and_expiry(tick, status):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command())
    assert result.committed
    before = store.export_snapshot()
    view = read(store, tick)
    assert view.status == status
    assert view.source_stream_revision == (1 if tick >= 10 else 0)
    assert view.validated_stream_revision == 1
    assert store.export_snapshot() == before


def test_as_of_tick_cannot_exceed_authoritative_tick():
    store = GameplayEventStore()
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command()).committed
    query = dict(organization_ref=ORG, subject_ref=SUBJECT, selector=SELECTOR)

    assert qualification_at(store, **query, as_of_tick=10, authoritative_tick=9).status == "unknown"
    assert qualification_at(store, **query, as_of_tick=10, authoritative_tick=10).status == "allowed"


def test_revoke_preserves_historical_grant_and_exact_retry_after_clock_advance():
    store = GameplayEventStore()
    clock = [5]
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: clock[0])
    grant = command(effective_to_tick=None)
    first = authority.record(grant)
    clock[0] = 15
    revoked = authority.record(command(command_id="revoke", idempotency_key="revoke",
        qualification_state="revoked", effective_from_tick=20, effective_to_tick=None,
        expected_revision=1, supersedes_event_id=first.committed_event_ids[0]))
    assert revoked.committed
    before = store.export_snapshot()
    clock[0] = 99
    assert authority.record(grant).idempotency_status == "duplicate_replayed"
    assert read(store, 10).status == "allowed"
    assert read(store, 19).status == "allowed"
    assert read(store, 20).status == "denied"
    assert store.export_snapshot() == before


@pytest.mark.parametrize("field,value", [("organization_ref", "organization:other@1"),
    ("subject_ref", "character:other"), ("selector", "role:other@1"),
    ("selector", "faction:county@1")])
def test_scope_and_selector_isolation(field, value):
    store = GameplayEventStore()
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command()).committed
    query = dict(organization_ref=ORG, subject_ref=SUBJECT, selector=SELECTOR,
                 as_of_tick=10, authoritative_tick=10)
    query[field] = value
    assert qualification_at(store, **query).status == "unknown"


@pytest.mark.parametrize("selector", ["world", "role:", "role:bad name", "faction:"])
def test_unsupported_selector_is_unknown(selector):
    assert qualification_at(GameplayEventStore(), organization_ref=ORG, subject_ref=SUBJECT,
                            selector=selector, as_of_tick=10, authoritative_tick=10).status == "unknown"


@pytest.mark.parametrize("changes,code", [
    ({"effective_from_tick": 4}, "organization_qualification_backdated"),
    ({"expected_revision": 1}, "organization_qualification_revision_conflict"),
])
def test_rejections_do_not_write(changes, code):
    store = GameplayEventStore()
    before = store.export_snapshot()
    result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command(**changes))
    assert not result.committed
    assert result.failure.error_code == code
    assert store.export_snapshot() == before


@pytest.mark.parametrize("start,predecessor", [(10, "correct"), (20, None), (20, "event:wrong")])
def test_ambiguous_successor_rejected(start, predecessor):
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    first = authority.record(command())
    predecessor = first.committed_event_ids[0] if predecessor == "correct" else predecessor
    before = store.export_snapshot()
    result = authority.record(command(command_id="next", idempotency_key="next", expected_revision=1,
        effective_from_tick=start, supersedes_event_id=predecessor))
    assert not result.committed
    assert result.failure.error_code == "organization_qualification_successor_invalid"
    assert store.export_snapshot() == before


def test_explicit_unknown_state_and_faction_grant():
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    assert authority.record(command(qualification_state="unknown")).committed
    assert read(store, 10).status == "unknown"
    assert authority.record(command(command_id="faction", idempotency_key="faction",
                                    selector="faction:county@1")).committed
    assert qualification_at(store, organization_ref=ORG, subject_ref=SUBJECT,
                            selector="faction:county@1", as_of_tick=10,
                            authoritative_tick=10).status == "allowed"


@pytest.mark.parametrize("damage", ["receipt", "gap", "payload", "overlap"])
def test_corrupt_history_is_unknown_and_blocks_new_writes(damage):
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    result = authority.record(command())
    event = store.get_event(result.committed_event_ids[0])
    stream = event.stream_id
    if damage == "receipt":
        store._idempotency_results.clear()
    else:
        updates = {"stream_revision": 2} if damage == "gap" else {
            "payload": {**event.payload, "source_revision": 99}}
        if damage == "overlap":
            updates = {"payload": {**event.payload, "supersedes_event_id": "event:missing"}}
        damaged = event.model_copy(update=updates, deep=True)
        store._events_by_id[event.event_id] = damaged
        store._events[0] = damaged
        store._events_by_stream[stream][0] = damaged
    assert read(store, 10).status == "unknown"
    before = (store.get_stream_heads(), store.read_events(), len(store._transactions))
    rejected = authority.record(command(command_id="next", idempotency_key="next", expected_revision=1,
        effective_from_tick=20, supersedes_event_id=event.event_id))
    assert not rejected.committed
    assert (store.get_stream_heads(), store.read_events(), len(store._transactions)) == before


def test_durable_reopen_replays_grant_then_revoke(tmp_path):
    path = tmp_path / "qualification.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    first = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command())
    assert first.committed
    store.close()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert read(store, 10).status == "allowed"
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 15).record(command(
        command_id="revoke", idempotency_key="revoke", expected_revision=1,
        qualification_state="revoked", effective_from_tick=20, effective_to_tick=None,
        supersedes_event_id=first.committed_event_ids[0])).committed
    store.close()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert read(store, 19).status == "allowed"
    assert read(store, 20).status == "denied"
    assert read(store, 20).source_stream_revision == 2
    store.close()


def test_garrison_organization_qualification_reopens_with_same_reference(tmp_path):
    organization_ref = "organization:garrison:east@1"
    path = tmp_path / "garrison-qualification.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(
        command(organization_ref=organization_ref)
    )
    assert result.committed
    expected_stream = qualification_stream(organization_ref, SUBJECT, SELECTOR)
    assert store.read_stream(expected_stream)[0].stream_revision == 1
    store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    view = qualification_at(
        reopened,
        organization_ref=organization_ref,
        subject_ref=SUBJECT,
        selector=SELECTOR,
        as_of_tick=10,
        authoritative_tick=10,
    )
    assert view.status == "allowed"
    assert view.source_stream_id == expected_stream
    reopened.close()


@pytest.mark.parametrize("organization_ref", [
    "organization:@1",
    "organization::east@1",
    "organization:garrison::east@1",
    "organization:garrison east@1",
    "organization:garrison:east",
    "organization:garrison:east@1@2",
])
def test_malformed_organization_ref_is_rejected(organization_ref):
    with pytest.raises(ValueError):
        command(organization_ref=organization_ref)


def test_qualification_checkpoint_tail_replay_preserves_historical_reads_after_reopen(tmp_path):
    path = tmp_path / "qualification-checkpoint-tail.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    grant = authority.record(command(effective_to_tick=None))
    assert grant.committed

    replay = GameplayProjectionReplay(projector_id="test.organization-qualification", projector_version="1")
    checkpoint = replay.create_checkpoint(store.read_events())
    store.save_projection_checkpoint(checkpoint)

    revoke = authority.record(command(
        command_id="revoke",
        idempotency_key="revoke",
        expected_revision=1,
        qualification_state="revoked",
        effective_from_tick=20,
        effective_to_tick=None,
        supersedes_event_id=grant.committed_event_ids[0],
    ))
    assert revoke.committed
    store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        reopened_checkpoint = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
        tail = [event for event in reopened.read_events()
                if event.global_sequence > reopened_checkpoint.last_global_sequence]
        full = replay.full_replay(reopened.read_events())
        checkpoint_tail = replay.checkpoint_plus_tail_replay(reopened_checkpoint, tail)

        assert full.succeeded and checkpoint_tail.succeeded
        assert checkpoint_tail.state == full.state
        assert checkpoint_tail.source_revision_vector == full.source_revision_vector
        assert checkpoint_tail.applied_event_ids == full.applied_event_ids
        assert qualification_at(
            reopened,
            organization_ref=ORG,
            subject_ref=SUBJECT,
            selector=SELECTOR,
            as_of_tick=19,
            authoritative_tick=20,
        ).status == "allowed"
        assert qualification_at(
            reopened,
            organization_ref=ORG,
            subject_ref=SUBJECT,
            selector=SELECTOR,
            as_of_tick=20,
            authoritative_tick=20,
        ).status == "denied"
    finally:
        reopened.close()


def test_event_visible_to_schema_discovery_and_graph_registry():
    from app.models.fact_type import FACT_TYPE_REGISTRY

    assert QUALIFICATION_EVENT in FACT_TYPE_REGISTRY.event_types()
    fact_type = FACT_TYPE_REGISTRY.from_event_type(QUALIFICATION_EVENT)
    assert fact_type is not None
    assert FACT_TYPE_REGISTRY.domain_for(fact_type) == "organization"
    stream = qualification_stream(ORG, SUBJECT, SELECTOR)
    assert ORG in stream and SUBJECT in stream and SELECTOR in stream


def test_stream_keys_cannot_collide_across_subject_and_selector():
    assert qualification_stream(ORG, "character:a:role:b", "role:c") != qualification_stream(
        ORG, "character:a", "role:b:role:c")


def test_idempotency_key_reuse_does_not_change_truth():
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    assert authority.record(command()).committed
    before = store.export_snapshot()
    result = authority.record(command(qualification_state="revoked"))
    assert not result.committed
    assert result.failure.error_code == "idempotency_key_reused"
    assert store.export_snapshot() == before


def test_historical_result_pins_historical_revision_and_validated_head():
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    first = authority.record(command())
    assert authority.record(command(command_id="next", idempotency_key="next", expected_revision=1,
        effective_from_tick=20, supersedes_event_id=first.committed_event_ids[0])).committed
    historical = read(store, 10)
    assert historical.source_stream_revision == 1
    assert historical.validated_stream_revision == 2


def test_reopened_durable_reader_rejects_missing_idempotency_receipt(tmp_path):
    path = tmp_path / "corrupt.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command()).committed
    store.close()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    with sqlite3.connect(path) as connection:
        raw = connection.execute("SELECT result FROM transactions").fetchone()[0]
        damaged = json.loads(decode_durable_json(raw))
        damaged["committed"] = False
        connection.execute("UPDATE transactions SET result=?", (encode_durable_json(json.dumps(damaged)),))
    assert read(store, 10).status == "unknown"
    store.close()
