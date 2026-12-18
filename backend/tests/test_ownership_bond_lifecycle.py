from __future__ import annotations

from decimal import Decimal
import json
import sqlite3

import pytest

from app.gameplay.event_store import (
    DurableGameplayEventStore,
    GameplayEventStore,
    decode_durable_json,
    encode_durable_json,
)
from app.gameplay.ownership_runtime import OwnershipAuthorityService, OwnershipProjector, OwnershipRuntimeError
from app.models.fact_type import FACT_TYPE_REGISTRY


STREAM = "gameplay:ownership"
TARGET = "asset:observatory"


def append_source_event(store):
    store.append_batch({
        "transaction_id": "tx:source",
        "command_id": "cmd:source",
        "expected_stream_revisions": {"gameplay:test:sources": 0},
        "events": [{
            "event_id": "evt:source",
            "event_type": "gameplay.test.source_recorded",
            "schema_version": 1,
            "stream_id": "gameplay:test:sources",
            "stream_revision": 0,
            "global_sequence": 0,
            "transaction_id": "tx:source",
            "command_id": "cmd:source",
            "causation_id": "evt:seed",
            "correlation_id": "corr:source",
            "visibility_policy": "authority_only",
            "payload": {},
        }],
        "idempotency_record": {
            "principal_ref": "actor:test.source",
            "idempotency_key": "source",
            "payload_digest": "sha256:test-source",
        },
        "outbox_entries": [],
        "result_digest": "sha256:test-source",
        "projection_refresh_hints": [],
    })


def command(name, expected_revision):
    return {
        "command_id": f"cmd:{name}",
        "idempotency_key": name,
        "causation_id": "evt:source",
        "correlation_id": "corr:bonds",
        "expected_ownership_revision": expected_revision,
        "world_tick": 0,
    }


def grant(ref, revision, **changes):
    return command(ref, revision) | {
        "bond_ref": f"bond:{ref}",
        "idempotency_key": f"bond:{ref}",
        "subject_ref": "actor:alice",
        "target_ref": TARGET,
        "bond_type": "custody",
        "scope": "region:north",
        "term_expires_at": None,
        "source_event_ref": "evt:source",
        "attributes": {"capacity": "10.0"},
    } | changes


def _rewrite_bond_event_copy(store, path, receipt, location, payload):
    event_id = receipt.committed_event_ids[0]
    if isinstance(store, DurableGameplayEventStore):
        store.close()
        with sqlite3.connect(path) as connection:
            if location == "transaction":
                raw = connection.execute(
                    "SELECT batch FROM transactions WHERE transaction_id=?",
                    (receipt.transaction_id,),
                ).fetchone()[0]
                batch = json.loads(decode_durable_json(raw))
                batch["events"][0]["payload"] = payload
                connection.execute(
                    "UPDATE transactions SET batch=? WHERE transaction_id=?",
                    (encode_durable_json(json.dumps(batch)), receipt.transaction_id),
                )
            else:
                raw = connection.execute(
                    "SELECT full_value FROM events WHERE event_id=?", (event_id,),
                ).fetchone()[0]
                event = json.loads(decode_durable_json(raw))
                event["payload"] = payload
                connection.execute(
                    "UPDATE events SET full_value=? WHERE event_id=?",
                    (encode_durable_json(json.dumps(event)), event_id),
                )
        return DurableGameplayEventStore(path)
    if location == "transaction":
        transaction = next(
            batch for batch in store._transactions
            if batch.transaction_id == receipt.transaction_id
        )
        transaction.events[0] = transaction.events[0].model_copy(
            update={"payload": payload}, deep=True,
        )
    else:
        store._events_by_id[event_id] = store._events_by_id[event_id].model_copy(
            update={"payload": payload}, deep=True,
        )
    return store


@pytest.mark.parametrize("backend", ["memory", "sqlite"])
@pytest.mark.parametrize("location", ["transaction", "index"])
@pytest.mark.parametrize(
    ("field", "original", "corrupt"),
    [
        pytest.param("term_expires_at", 10, 10.0, id="term-int-float"),
        pytest.param("attribute", 1, 1.0, id="attribute-int-float"),
        pytest.param("attribute", 1, True, id="attribute-int-bool"),
        pytest.param("attribute", True, 1, id="attribute-bool-int"),
    ],
)
def test_bond_retry_rejects_json_type_mismatch(
    tmp_path, backend, location, field, original, corrupt,
):
    path = tmp_path / "r2-types.sqlite"
    store = DurableGameplayEventStore(path) if backend == "sqlite" else GameplayEventStore()
    try:
        append_source_event(store)
        args = grant("r2-types", 0, term_expires_at=10, attributes={"capacity": original})
        first = OwnershipAuthorityService(store=store).grant_bond(**args)
        assert first.committed
        payload = store.get_event(first.committed_event_ids[0]).model_dump(mode="json")["payload"]
        if field == "attribute":
            payload["attributes"]["capacity"] = corrupt
        else:
            payload[field] = corrupt
        store = _rewrite_bond_event_copy(store, path, first, location, payload)
        before = json.dumps(store.export_snapshot(), sort_keys=True)
        indexed_before = store.get_event(first.committed_event_ids[0]).model_dump_json()
        assert json.dumps(
            store.get_transaction(first.transaction_id).events[0].payload, sort_keys=True,
        ) != json.dumps(store.get_event(first.committed_event_ids[0]).payload, sort_keys=True)

        with pytest.raises(OwnershipRuntimeError, match="^ownership_replay_transaction_mismatch$"):
            OwnershipAuthorityService(store=store).grant_bond(**args)

        assert json.dumps(store.export_snapshot(), sort_keys=True) == before
        assert store.get_event(first.committed_event_ids[0]).model_dump_json() == indexed_before
    finally:
        if isinstance(store, DurableGameplayEventStore):
            store.close()


@pytest.mark.parametrize("backend", ["memory", "sqlite"])
@pytest.mark.parametrize("location", ["transaction", "index"])
def test_bond_retry_accepts_reordered_json_object_keys(tmp_path, backend, location):
    path = tmp_path / "r2-key-order.sqlite"
    store = DurableGameplayEventStore(path) if backend == "sqlite" else GameplayEventStore()
    try:
        append_source_event(store)
        args = grant("r2-order", 0, term_expires_at=10, bond_type="affiliation", attributes={"rank": 1, "slot": True})
        first = OwnershipAuthorityService(store=store).grant_bond(**args)
        assert first.committed
        assert OwnershipAuthorityService(store=store).grant_bond(**args).idempotency_status == "duplicate_replayed"
        original = store.get_event(first.committed_event_ids[0]).model_dump(mode="json")["payload"]
        payload = dict(reversed(list(original.items())))
        payload["attributes"] = dict(reversed(list(payload["attributes"].items())))
        store = _rewrite_bond_event_copy(store, path, first, location, payload)
        before = json.dumps(store.export_snapshot(), sort_keys=True)

        replay = OwnershipAuthorityService(store=store).grant_bond(**args)

        assert replay == first.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert json.dumps(store.export_snapshot(), sort_keys=True) == before
    finally:
        if isinstance(store, DurableGameplayEventStore):
            store.close()


def test_scoped_bonds_coexist_and_do_not_grant_legacy_title():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    args = grant("north", 0, term_expires_at=10)
    wrong_key_store = GameplayEventStore()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_idempotency_invalid$"):
        OwnershipAuthorityService(store=wrong_key_store).grant_bond(**(args | {"idempotency_key": "other"}))
    assert wrong_key_store.read_events() == []
    first = service.grant_bond(**args)
    assert first.committed
    assert service.grant_bond(**grant("south", 0, scope="region:south")).committed
    assert service.grant_bond(**grant("title", 1, bond_type="ownership", attributes={"share": "1.0"})).committed
    bond_grants = [
        event
        for event in store.read_events()
        if event.event_type == "gameplay.ownership.bond_granted"
    ]
    assert "term_expires_at" in bond_grants[0].payload
    assert "term_expires_at" not in bond_grants[1].payload
    projection = OwnershipProjector().rebuild(store.read_events())
    north = projection.active_bonds(TARGET, "custody", "region:north", world_tick=9)
    assert tuple(bond.bond_ref for bond in north) == ("bond:north",)
    assert north[0].attributes == {"capacity": "10.0"}
    with pytest.raises(TypeError):
        north[0].attributes["capacity"] = "20.0"
    assert projection.active_bonds(TARGET, "custody", "region:north", world_tick=10) == ()
    assert projection.active_bonds(TARGET, "custody", "region:elsewhere", world_tick=0) == ()
    assert projection.active_right_by_asset == {}
    assert projection.rights == {}
    assert projection.source_revision_vector == {
        "fact:ownership:s-region%3Anorth:bonds": 2,
        "fact:ownership:s-region%3Asouth:bonds": 1,
    }
    changed_events = list(store.read_events())
    grant_index = next(
        index
        for index, event in enumerate(changed_events)
        if event.event_type == "gameplay.ownership.bond_granted"
        and event.payload["bond_ref"] == "bond:north"
    )
    changed_payload = dict(changed_events[grant_index].payload)
    changed_payload["attributes"] = {"capacity": "11.0"}
    changed_events[grant_index] = changed_events[grant_index].model_copy(
        update={"payload": changed_payload}
    )
    changed_projection = OwnershipProjector().rebuild(changed_events)
    assert changed_projection.source_revision_vector == projection.source_revision_vector
    assert changed_projection.projection_revision != projection.projection_revision

    later_replay = service.grant_bond(**(args | {"world_tick": 100}))
    assert later_replay == first.model_copy(update={"idempotency_status": "duplicate_replayed"})
    renewed = service.grant_bond(**grant(
        "north-renewed", 2, term_expires_at=20, world_tick=10,
    ))
    assert renewed.committed and len(renewed.committed_event_ids) == 2
    assert [event.event_type for event in store.read_events()[-2:]] == [
        "gameplay.ownership.bond_expired",
        "gameplay.ownership.bond_granted",
    ]
    assert OwnershipProjector().rebuild(store.read_events()).bonds["bond:north"].status == "expired"
    assert OwnershipProjector().rebuild(store.read_events()).active_bonds(
        TARGET, "custody", "region:north", world_tick=10,
    )[0].bond_ref == "bond:north-renewed"
    assert service.grant_bond(**args) == first.model_copy(update={"idempotency_status": "duplicate_replayed"})

    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^idempotency_key_reused$"):
        service.grant_bond(**(args | {"scope": "region:elsewhere"}))
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_conflict$"):
        service.grant_bond(**grant("conflict", 4))
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_attributes_invalid$"):
        service.grant_bond(**grant(
            "attributes", 4, attributes={f"value_{index}": index for index in range(9)},
        ))
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_attributes_invalid$"):
        service.grant_bond(**grant("attributes-shape", 4, attributes=[]))
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_term_invalid$"):
        service.grant_bond(**grant("term", 4, term_expires_at=True))
    with pytest.raises(OwnershipRuntimeError, match="^revision_conflict$"):
        service.grant_bond(**grant("stale", 3, target_ref="item:other"))
    assert store.export_snapshot() == before


def test_bond_attributes_reject_keys_outside_the_type_contract_without_write():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    before = store.export_snapshot()

    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_attributes_invalid$"):
        service.grant_bond(**grant(
            "extension-key", 0, attributes={"outstanding_amount": 5},
        ))

    assert store.export_snapshot() == before


def test_bond_projection_preserves_legacy_extension_attributes():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    assert service.grant_bond(**grant("legacy-extension", 0)).committed

    events = list(store.read_events())
    grant_index = next(
        index for index, event in enumerate(events)
        if event.event_type == "gameplay.ownership.bond_granted"
    )
    payload = dict(events[grant_index].payload)
    payload["attributes"] = {"outstanding_amount": 5}
    events[grant_index] = events[grant_index].model_copy(update={"payload": payload})

    projection = OwnershipProjector().rebuild(events)

    assert projection.bonds["bond:legacy-extension"].attributes == {
        "outstanding_amount": 5,
    }


def test_bond_decimal_attributes_round_trip_and_replay_deterministically():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    args = grant(
        "decimal-attribute", 0,
        bond_type="obligation",
        attributes={"amount": Decimal("5.2500")},
    )

    committed = service.grant_bond(**args)
    replayed = service.grant_bond(**args)
    restored = GameplayEventStore.from_snapshot(store.export_snapshot())
    bond = OwnershipProjector().rebuild(restored.read_events()).bonds[
        "bond:decimal-attribute"
    ]

    assert committed.committed
    assert replayed.idempotency_status == "duplicate_replayed"
    assert bond.attributes == {"amount": "5.2500"}


def test_bond_lifecycle_rebuilds_all_history_after_snapshot_restore():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    assert service.grant_initial_title(
        **{
            key: value
            for key, value in command("legacy", 0).items()
            if key not in {"expected_ownership_revision", "world_tick"}
        },
        asset_ref=TARGET,
        holder_ref="actor:legacy",
        right_id="right:legacy",
    ).committed
    assert service.grant_bond(**grant("north", 0, term_expires_at=10)).committed
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_not_due$"):
        service.expire_bond(**(command("early", 1) | {"world_tick": 9}), bond_ref="bond:north")
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_ref_duplicate$"):
        service.transfer_bond(
            **command("reuse", 1), bond_ref="bond:north", new_bond_ref="bond:north",
            new_subject="actor:bob", source_event_ref="evt:source",
        )
    assert store.export_snapshot() == before

    assert service.transfer_bond(
        **command("transfer", 1), bond_ref="bond:north", new_bond_ref="bond:bob",
        new_subject="actor:bob", source_event_ref="evt:source",
    ).committed
    replace_args = command("supersede", 3) | {
        "old_bond_ref": "bond:bob",
        "new_bond_ref": "bond:replacement",
        "subject_ref": "actor:bob",
        "target_ref": TARGET,
        "bond_type": "custody",
        "scope": "region:north",
        "source_event_ref": "evt:source",
        "term_expires_at": 11,
        "attributes": {"capacity": "20.0"},
    }
    superseded = service.supersede_bond(**replace_args)
    assert superseded.committed and len(superseded.committed_event_ids) == 2
    assert service.expire_bond(
        **(command("expire", 5) | {"world_tick": 11}), bond_ref="bond:replacement",
    ).committed
    assert service.grant_bond(**grant("revoke-me", 6, target_ref="item:evidence")).committed
    before_invalid_revoke = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_revoke_reason_invalid$"):
        service.revoke_bond(
            **command("invalid-revoke", 7),
            bond_ref="bond:revoke-me",
            reason_code="unknown_reason",
        )
    assert store.export_snapshot() == before_invalid_revoke
    assert service.revoke_bond(
        **command("revoke", 7), bond_ref="bond:revoke-me", reason_code="party_requested",
    ).committed

    restored = GameplayEventStore.from_snapshot(store.export_snapshot())
    events = restored.read_events()
    projector = OwnershipProjector()
    full = projector.rebuild(events)
    for checkpoint in range(len(events) + 1):
        assert projector.rebuild(events, checkpoint_at=checkpoint) == full
    assert full.active_right_by_asset == {TARGET: "right:legacy"}
    assert full.bonds["bond:north"].status == "transferred"
    assert full.bonds["bond:bob"].status == "superseded"
    assert full.bonds["bond:bob"].attributes == {"capacity": "10.0"}
    assert full.bonds["bond:replacement"].status == "expired"
    assert full.bonds["bond:replacement"].attributes == {"capacity": "20.0"}
    assert full.bonds["bond:revoke-me"].status == "revoked"
    malformed_events = list(events)
    revoke_index = next(
        index
        for index, event in enumerate(malformed_events)
        if event.event_type == "gameplay.ownership.bond_revoked"
    )
    malformed_payload = dict(malformed_events[revoke_index].payload)
    malformed_payload["reason_code"] = "unknown_reason"
    malformed_events[revoke_index] = malformed_events[revoke_index].model_copy(
        update={"payload": malformed_payload}
    )
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_revoke_reason_invalid$"):
        projector.rebuild(malformed_events)
    assert full.active_bonds(TARGET, "custody", "region:north", world_tick=11) == ()
    replay = OwnershipAuthorityService(store=restored).supersede_bond(**replace_args)
    assert replay == superseded.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert restored.export_snapshot() == store.export_snapshot()
    for event in events:
        if not event.event_type.startswith("gameplay.ownership."):
            continue
        event_type = FACT_TYPE_REGISTRY.from_event_type(event.event_type)
        assert event_type is not None and FACT_TYPE_REGISTRY.domain_for(event_type) == "ownership"
        assert event.visibility_policy == "authority_only"


def test_bond_grant_requires_a_stored_source_event_without_writes():
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    before = store.export_snapshot()

    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_source_missing$"):
        service.grant_bond(**grant("missing-source", 0))

    assert store.export_snapshot() == before


def test_bond_transfer_and_supersede_require_stored_source_events():
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    assert service.grant_bond(**grant("source-check", 0)).committed
    before = store.export_snapshot()

    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_source_missing$"):
        service.transfer_bond(
            **command("missing-transfer-source", 1),
            bond_ref="bond:source-check",
            new_bond_ref="bond:unwritten-transfer",
            new_subject="actor:bob",
            source_event_ref="evt:missing",
        )
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_source_missing$"):
        service.supersede_bond(
            **command("missing-supersede-source", 1),
            old_bond_ref="bond:source-check",
            new_bond_ref="bond:unwritten-supersede",
            subject_ref="actor:alice",
            target_ref=TARGET,
            bond_type="custody",
            scope="region:north",
            term_expires_at=None,
            source_event_ref="evt:missing",
        )

    assert store.export_snapshot() == before
