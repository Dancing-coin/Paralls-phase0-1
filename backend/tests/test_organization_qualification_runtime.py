import json
import sqlite3
from contextlib import closing

import pytest

from app.gameplay.event_schema_registry import (
    EventSchemaRegistration,
    EventSchemaRegistry,
    create_stormnight_event_schema_registry,
)
from app.gameplay.event_store import (
    DurableGameplayEventStore, GameplayEventStore, decode_durable_json, encode_durable_json,
)
from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.gameplay.organization_qualification_runtime import (
    QUALIFICATION_EVENT,
    QUALIFICATION_LEGACY_EVENT,
    QUALIFICATION_CUTOVER_EVENT,
    QualificationCommand,
    OrganizationQualificationAuthority,
    QUALIFICATION_CUTOVER_EVENT,
    qualification_at,
    qualification_collection_scope_id,
    qualification_collection_stream,
    create_qualification_checkpoint,
    qualification_stream,
)
from app.gameplay.organization_government_social_platform_runtime import OGS_ORGANIZATION_PRINCIPAL_REF
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.models.fact_type import FACT_TYPE_REGISTRY
from app.models.siming_heavenly_graph import HeavenlyGraphScope, HeavenlyNodeQuery
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter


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


def append_legacy_qualification(store):
    stream_id = qualification_stream(ORG, SUBJECT, SELECTOR)
    batch = build_atomic_event_batch(
        command_id="qualification:legacy-grant",
        principal_ref=OGS_ORGANIZATION_PRINCIPAL_REF,
        stream_id=stream_id,
        expected_revision=0,
        event_specs=[(QUALIFICATION_LEGACY_EVENT, {
            "organization_ref": ORG,
            "subject_ref": SUBJECT,
            "selector": SELECTOR,
            "qualification_state": "granted",
            "effective_from_tick": 10,
            "effective_to_tick": None,
            "supersedes_event_id": None,
            "recorded_at_tick": 5,
            "source_stream_id": stream_id,
            "source_revision": 1,
        })],
        idempotency_key="qualification:legacy-grant",
        causation_id="qualification:legacy-grant",
        correlation_id="qualification:legacy-grant",
    )
    batch.events[0].event_time = 5
    return store.append_batch(batch)


@pytest.mark.parametrize("tick,status", [(0, "unknown"), (9, "unknown"),
    (10, "allowed"), (29, "allowed"), (30, "denied"), (100, "denied")])
def test_half_open_grant_and_expiry(tick, status):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command())
    assert result.committed
    before = store.export_snapshot()
    view = read(store, tick)
    assert view.status == status
    assert view.source_stream_revision == (2 if tick >= 10 else 0)
    assert view.validated_stream_revision == 2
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
        expected_revision=2, supersedes_event_id=first.committed_event_ids[-1]))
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
    predecessor = first.committed_event_ids[-1] if predecessor == "correct" else predecessor
    before = store.export_snapshot()
    result = authority.record(command(command_id="next", idempotency_key="next", expected_revision=2,
        effective_from_tick=start, supersedes_event_id=predecessor))
    assert not result.committed
    assert result.failure.error_code == "organization_qualification_successor_invalid"
    assert store.export_snapshot() == before


def test_explicit_unknown_state_and_faction_grant():
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    assert authority.record(command(qualification_state="unknown")).committed
    assert read(store, 10).status == "unknown"
    assert authority.record(command(command_id="faction", idempotency_key="faction", expected_revision=2,
                                    selector="faction:county@1")).committed
    assert qualification_at(store, organization_ref=ORG, subject_ref=SUBJECT,
                            selector="faction:county@1", as_of_tick=10,
                            authoritative_tick=10).status == "allowed"


@pytest.mark.parametrize("damage", ["receipt", "gap", "payload", "overlap"])
def test_corrupt_history_is_unknown_and_blocks_new_writes(damage):
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    result = authority.record(command())
    event = store.get_event(result.committed_event_ids[-1])
    stream = event.stream_id
    if damage == "receipt":
        store._idempotency_results.clear()
    else:
        updates = {"stream_revision": 99} if damage == "gap" else {
            "payload": {**event.payload, "source_revision": 99}}
        if damage == "overlap":
            updates = {"payload": {**event.payload, "supersedes_event_id": "event:missing"}}
        damaged = event.model_copy(update=updates, deep=True)
        store._events_by_id[event.event_id] = damaged
        store._events[store._events.index(event)] = damaged
        store._events_by_stream[stream][0] = damaged
    assert read(store, 10).status == "unknown"
    before = (store.get_stream_heads(), store.read_events(), len(store._transactions))
    rejected = authority.record(command(command_id="next", idempotency_key="next", expected_revision=2,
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
        command_id="revoke", idempotency_key="revoke", expected_revision=2,
        qualification_state="revoked", effective_from_tick=20, effective_to_tick=None,
        supersedes_event_id=first.committed_event_ids[-1])).committed
    store.close()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert read(store, 19).status == "allowed"
    assert read(store, 20).status == "denied"
    assert read(store, 20).source_stream_revision == 3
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
    expected_stream = qualification_collection_stream(organization_ref)
    assert store.read_stream(expected_stream)[1].stream_revision == 2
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


def test_first_collection_write_atomically_freezes_and_dual_reads_legacy_history(tmp_path):
    path = tmp_path / "qualification-cutover.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    legacy = append_legacy_qualification(store)
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 15)
    cutover = authority.record(command(
        command_id="qualification-revoke-after-cutover",
        idempotency_key="qualification-revoke-after-cutover",
        expected_revision=0,
        qualification_state="revoked",
        effective_from_tick=20,
        effective_to_tick=None,
        supersedes_event_id=legacy.committed_event_ids[0],
    ))
    assert cutover.committed
    assert len(cutover.committed_event_ids) == 2
    assert store.get_event(cutover.committed_event_ids[0]).event_type == QUALIFICATION_CUTOVER_EVENT
    assert store.get_event(cutover.committed_event_ids[1]).event_type == QUALIFICATION_EVENT
    assert read(store, 10).status == "allowed"
    assert read(store, 20).status == "denied"
    store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert read(reopened, 10).status == "allowed"
    assert read(reopened, 20).status == "denied"
    reopened.close()


def test_old_qualification_database_reopens_with_additive_schemas_and_migrates(tmp_path):
    path = tmp_path / "qualification-old-schema.db"
    old_registry = EventSchemaRegistry()
    old_registry.register(EventSchemaRegistration(
        QUALIFICATION_LEGACY_EVENT, 1, "sha256:organization:membership-qualification:v1",
    ))
    store = DurableGameplayEventStore(path, event_schema_registry=old_registry)
    legacy = append_legacy_qualification(store)
    store.close()

    extended_registry = EventSchemaRegistry.from_snapshot(old_registry.export_snapshot())
    extended_registry.register(EventSchemaRegistration(
        QUALIFICATION_EVENT, 2, "sha256:organization:membership-qualification:v2-collection",
    ))
    extended_registry.register(EventSchemaRegistration(
        QUALIFICATION_CUTOVER_EVENT, 1, "sha256:organization:membership-qualification-cutover:v1",
    ))
    reopened = DurableGameplayEventStore(path, event_schema_registry=extended_registry)
    assert read(reopened, 10).status == "allowed"
    migrated = OrganizationQualificationAuthority(reopened, current_tick=lambda: 15).record(command(
        command_id="qualification:old-schema-cutover",
        idempotency_key="qualification:old-schema-cutover",
        expected_revision=0,
        qualification_state="revoked",
        effective_from_tick=20,
        effective_to_tick=None,
        supersedes_event_id=legacy.committed_event_ids[0],
    ))
    assert migrated.committed
    reopened.close()

    verified = DurableGameplayEventStore(path, event_schema_registry=extended_registry)
    assert read(verified, 10).status == "allowed"
    assert read(verified, 20).status == "denied"
    verified.close()


def test_committed_qualification_event_reaches_registered_graph_projector():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command())
    assert result.committed

    scope = HeavenlyGraphScope(
        world_id="world:qualification",
        session_id="session:qualification",
        story_branch_id="branch:main",
    )
    graph = InMemoryHeavenlyGraphAdapter()
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: scope)
    bus = InMemoryAuthorityEventBus()
    bus.subscribe(QUALIFICATION_EVENT, projector.project)

    dispatched = GameplayOutboxDispatcher(store=store, bus=bus).dispatch_pending()

    assert QUALIFICATION_EVENT in FACT_TYPE_REGISTRY.event_types()
    assert FACT_TYPE_REGISTRY.domain_for(FACT_TYPE_REGISTRY.from_event_type(QUALIFICATION_EVENT)) == "organization"
    assert dispatched.failed_count == 0
    assert dispatched.published_count == 2
    nodes = graph.query_nodes(
        HeavenlyNodeQuery(scope=scope, valid_at=100, node_types=["causal_event"])
    )
    assert len(nodes) == 1
    assert nodes[0].attributes["event_type"] == QUALIFICATION_EVENT
    assert nodes[0].attributes["domain"] == "organization"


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
        expected_revision=2,
        qualification_state="revoked",
        effective_from_tick=20,
        effective_to_tick=None,
        supersedes_event_id=grant.committed_event_ids[-1],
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


def test_qualification_reader_consumes_checkpoint_and_tail_after_reopen(tmp_path, monkeypatch):
    path = tmp_path / "qualification-owner-checkpoint.db"
    registry = create_stormnight_event_schema_registry()
    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
        grant = authority.record(command())
        assert grant.committed

        checkpoint = create_qualification_checkpoint(store, ORG)
        store.save_projection_checkpoint(checkpoint)
        revoke_command = command(
            command_id="checkpoint-revoke",
            idempotency_key="checkpoint-revoke",
            expected_revision=2,
            qualification_state="revoked",
            effective_from_tick=20,
            effective_to_tick=None,
            supersedes_event_id=grant.committed_event_ids[-1],
        )
        revoke = authority.record(revoke_command)
        assert revoke.committed

    def history(store):
        return tuple(
            qualification_at(
                store, organization_ref=ORG, subject_ref=SUBJECT, selector=SELECTOR,
                as_of_tick=tick, authoritative_tick=20,
            )
            for tick in (19, 20)
        )

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as reopened:
        assert reopened.get_projection_checkpoint(checkpoint.checkpoint_id) == checkpoint
        reads = []
        read_events = reopened.read_events

        def observe(*args, **kwargs):
            events = read_events(*args, **kwargs)
            reads.append((kwargs.get("global_sequence_after"), [event.event_id for event in events]))
            return events

        with monkeypatch.context() as patch:
            patch.setattr(reopened, "read_events", observe)
            before_revocation, after_revocation = history(reopened)
        assert reads.count((checkpoint.last_global_sequence, revoke.committed_event_ids)) == 2
        assert before_revocation.status == "allowed"
        assert before_revocation.source_event_id == grant.committed_event_ids[-1]
        assert after_revocation.status == "denied"
        assert after_revocation.source_event_id == revoke.committed_event_ids[-1]
        assert after_revocation.validated_stream_revision == 3
        digest = create_qualification_checkpoint(reopened, ORG).projection_hash
        snapshot = reopened.export_snapshot()

    with closing(sqlite3.connect(path)) as connection, connection:
        deleted = connection.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint.checkpoint_id,))
        assert deleted.rowcount == 1

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as reopened:
        assert reopened.list_projection_checkpoints() == []
        assert history(reopened) == (before_revocation, after_revocation)
        assert create_qualification_checkpoint(reopened, ORG).projection_hash == digest
        authority = OrganizationQualificationAuthority(reopened, current_tick=lambda: 5)
        assert authority.record(revoke_command) == revoke.model_copy(
            update={"idempotency_status": "duplicate_replayed"},
        )
        assert reopened.export_snapshot() == snapshot | {"projection_checkpoints": []}

def test_invalid_qualification_checkpoint_returns_unknown_without_full_replay(tmp_path):
    store = GameplayEventStore()
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 5)
    assert authority.record(command()).committed
    checkpoint = create_qualification_checkpoint(store, ORG)
    store.save_projection_checkpoint(checkpoint.model_copy(update={"state": {"organization_ref": ORG}}))
    event_count_before_read = len(store.read_events())

    result = read(store, 10)

    assert result.status == "unknown"
    assert len(store.read_events()) == event_count_before_read


def test_qualification_checkpoint_preserves_legacy_prefix_through_cutover_tail():
    store = GameplayEventStore()
    legacy = append_legacy_qualification(store)
    checkpoint = create_qualification_checkpoint(store, ORG)
    assert checkpoint.source_revision_vector[qualification_collection_stream(ORG)] == 0
    assert checkpoint.source_revision_vector[qualification_stream(ORG, SUBJECT, SELECTOR)] == 1
    store.save_projection_checkpoint(checkpoint)
    authority = OrganizationQualificationAuthority(store, current_tick=lambda: 6)
    revoke = authority.record(command(
        command_id="legacy-checkpoint-revoke",
        idempotency_key="legacy-checkpoint-revoke",
        expected_revision=0,
        qualification_state="revoked",
        effective_from_tick=20,
        effective_to_tick=None,
        supersedes_event_id=legacy.committed_event_ids[-1],
    ))
    assert revoke.committed

    before_cutoff = read(store, 19)
    after_cutoff = read(store, 20)

    assert before_cutoff.status == "allowed"
    assert before_cutoff.source_event_id == legacy.committed_event_ids[-1]
    assert after_cutoff.status == "denied"
    assert after_cutoff.source_event_id == revoke.committed_event_ids[-1]


def test_event_visible_to_schema_discovery_and_graph_registry():
    from app.models.fact_type import FACT_TYPE_REGISTRY

    assert QUALIFICATION_EVENT in FACT_TYPE_REGISTRY.event_types()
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
    assert authority.record(command(command_id="next", idempotency_key="next", expected_revision=2,
        effective_from_tick=20, supersedes_event_id=first.committed_event_ids[-1])).committed
    historical = read(store, 10)
    assert historical.source_stream_revision == 2
    assert historical.validated_stream_revision == 3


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
