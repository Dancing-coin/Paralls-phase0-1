from pathlib import Path

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.information_runtime import InformationAuthority
from app.gameplay.ownership_runtime import (
    OwnershipAuthorityService,
    OwnershipProjector,
    bond_fact_type_id,
)
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.rule_pack_validator import load_pack


def _reader_and_store(store=None, *, seed=True):
    root = Path(__file__).resolve().parents[2]
    pack = load_pack(
        root / "packs" / "ownership_bonds",
        handlers={},
        owner_domains={"Ownership": "ownership"},
    )
    if store is None:
        store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    if seed:
        store.append_batch({
            "transaction_id": "tx:bond-source",
            "command_id": "cmd:bond-source",
            "expected_stream_revisions": {"world:test:sources": 0},
            "events": [{
                "event_id": "evt:bond-source",
                "event_type": "world.stormnight.spatial_snapshot_committed",
                "schema_version": 1,
                "stream_id": "world:test:sources",
                "stream_revision": 0,
                "global_sequence": 0,
                "transaction_id": "tx:bond-source",
                "command_id": "cmd:bond-source",
                "causation_id": "evt:seed",
                "correlation_id": "corr:bond-source",
                "visibility_policy": "authority_only",
                "payload": {},
            }],
            "idempotency_record": {
                "principal_ref": "actor:test.source",
                "idempotency_key": "bond-source",
                "payload_digest": "sha256:bond-source",
            },
            "outbox_entries": [],
            "result_digest": "sha256:bond-source",
            "projection_refresh_hints": [],
        })
    return GameplayReadAs(
        authority=InformationAuthority(store=store),
        registry=pack.registry,
        ownership_store=store,
    ), store


def test_read_as_bond_is_private_to_subject_or_target_and_historical():
    reader, store = _reader_and_store()
    authority = OwnershipAuthorityService(store=store)
    assert authority.grant_bond(
        command_id="cmd:grant-private-bond",
        bond_ref="bond:private",
        subject_ref="character:alice",
        target_ref="character:target",
        bond_type="affiliation",
        scope="region:north",
        term_expires_at=20,
        source_event_ref="evt:bond-source",
        world_tick=5,
        expected_ownership_revision=0,
        idempotency_key="bond:private",
        causation_id="evt:bond-source",
        correlation_id="corr:private-bond",
    ).committed
    assert authority.revoke_bond(
        command_id="cmd:revoke-private-bond",
        bond_ref="bond:private",
        reason_code="party_requested",
        world_tick=10,
        expected_ownership_revision=1,
        idempotency_key="revoke:private-bond",
        causation_id="evt:bond-source",
        correlation_id="corr:private-bond",
    ).committed

    fact_type = bond_fact_type_id("region:north")
    query = {
        "scope": {},
        "as_of_tick": 7,
        "authoritative_tick": 10,
        "fact_types": [fact_type],
    }
    subject = reader.read_as(principal="character:alice", **query)
    target = reader.read_as(principal="character:target", **query)
    outsider = reader.read_as(principal="character:outsider", **query)
    revoked = reader.read_as(
        principal="character:alice",
        **(query | {"as_of_tick": 10}),
    )

    assert len(subject.facts) == 1
    assert subject.facts[0].value["bond_ref"] == "bond:private"
    assert len(target.facts) == 1
    assert outsider.facts == ()
    assert revoked.facts == ()


def test_read_as_bond_respects_expiration_at_historical_tick():
    reader, store = _reader_and_store()
    authority = OwnershipAuthorityService(store=store)
    assert authority.grant_bond(
        command_id="cmd:grant-expiring-bond",
        bond_ref="bond:expiring",
        subject_ref="character:alice",
        target_ref="character:target",
        bond_type="affiliation",
        scope="region:north",
        term_expires_at=10,
        source_event_ref="evt:bond-source",
        world_tick=5,
        expected_ownership_revision=0,
        idempotency_key="bond:expiring",
        causation_id="evt:bond-source",
        correlation_id="corr:expiring-bond",
    ).committed
    assert authority.expire_bond(
        command_id="cmd:expire-bond",
        bond_ref="bond:expiring",
        world_tick=10,
        expected_ownership_revision=1,
        idempotency_key="expire:bond",
        causation_id="evt:bond-source",
        correlation_id="corr:expiring-bond",
    ).committed

    query = {
        "scope": {},
        "authoritative_tick": 10,
        "fact_types": [bond_fact_type_id("region:north")],
    }
    before_expiration = reader.read_as(
        principal="character:alice",
        as_of_tick=9,
        **query,
    )
    at_expiration = reader.read_as(
        principal="character:alice",
        as_of_tick=10,
        **query,
    )

    assert [fact.value["bond_ref"] for fact in before_expiration.facts] == [
        "bond:expiring",
    ]
    assert at_expiration.facts == ()


def test_read_as_bond_survives_durable_reopen(tmp_path):
    path = tmp_path / "ownership-bond-read-as.sqlite"
    store = DurableGameplayEventStore(
        path,
        event_schema_registry=create_stormnight_event_schema_registry(),
    )
    reader, store = _reader_and_store(store)
    assert OwnershipAuthorityService(store=store).grant_bond(
        command_id="cmd:grant-durable-bond",
        bond_ref="bond:durable",
        subject_ref="character:alice",
        target_ref="character:target",
        bond_type="affiliation",
        scope="region:north",
        term_expires_at=None,
        source_event_ref="evt:bond-source",
        world_tick=5,
        expected_ownership_revision=0,
        idempotency_key="bond:durable",
        causation_id="evt:bond-source",
        correlation_id="corr:durable-bond",
    ).committed
    store.save_projection_checkpoint(OwnershipProjector().create_checkpoint(store.read_events()))
    assert OwnershipAuthorityService(store=store).revoke_bond(
        command_id="cmd:revoke-durable-bond",
        bond_ref="bond:durable",
        reason_code="party_requested",
        world_tick=10,
        expected_ownership_revision=1,
        idempotency_key="revoke:durable",
        causation_id="evt:bond-source",
        correlation_id="corr:durable-bond",
    ).committed
    store.close()

    reopened = DurableGameplayEventStore(
        path,
        event_schema_registry=create_stormnight_event_schema_registry(),
    )
    reopened_reader, _ = _reader_and_store(reopened, seed=False)
    historical = reopened_reader.read_as(
        principal="character:alice",
        scope={},
        as_of_tick=7,
        authoritative_tick=10,
        fact_types=[bond_fact_type_id("region:north")],
    )
    current = reopened_reader.read_as(
        principal="character:alice",
        scope={},
        as_of_tick=10,
        authoritative_tick=10,
        fact_types=[bond_fact_type_id("region:north")],
    )

    assert [fact.value["bond_ref"] for fact in historical.facts] == ["bond:durable"]
    assert current.facts == ()
    reopened.close()
