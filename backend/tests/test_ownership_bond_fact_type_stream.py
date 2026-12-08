from pathlib import Path

import pytest

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import GameplayEvent
from app.gameplay.rule_pack_validator import load_pack
from app.gameplay.ownership_runtime import (
    OwnershipAuthorityService,
    OwnershipProjector,
    OwnershipRuntimeError,
    bond_fact_type_id,
)


def test_ownership_bond_has_stewarded_owner_declaration():
    from app.gameplay.fact_type_registry import REGISTERED_OWNER_DECLARATIONS

    declaration = REGISTERED_OWNER_DECLARATIONS["Ownership"]

    assert declaration.kind == "stewarded"
    assert declaration.domain == "ownership"
    assert declaration.writes == ("fact:ownership:*:bonds",)
    assert declaration.denies == (
        "fact:inventory:*:*",
        "fact:pool:*:*",
        "fact:machine:*:*",
        "fact:place:*:*",
    )
    assert declaration.invariants == (
        "inv_transfer_needs_authority",
        "inv_distinct_rights_coexist",
    )
    assert declaration.resolvers == ()
    assert declaration.default_scope == "world"
    assert declaration.host == "paralls"


def test_active_stewarded_ownership_declaration_must_cover_bond_fact_type(monkeypatch):
    from dataclasses import replace

    from app.gameplay import fact_type_registry, rule_pack_validator
    from app.gameplay.fact_type_registry import RegistrationRejected

    declaration = replace(
        fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Ownership"],
        writes=("fact:ownership:other:*",),
    )
    declarations = {"Ownership": declaration}
    monkeypatch.setattr(fact_type_registry, "REGISTERED_OWNER_DECLARATIONS", declarations)
    monkeypatch.setattr(rule_pack_validator, "REGISTERED_OWNER_DECLARATIONS", declarations)
    root = Path(__file__).resolve().parents[2]

    with pytest.raises(RegistrationRejected) as error:
        load_pack(
            root / "packs" / "ownership_bonds",
            handlers={},
            owner_domains={"Ownership": "ownership"},
        )

    assert "owner_fact_write_missing" in {violation.code for violation in error.value.violations}


def test_bond_fact_type_id_encodes_authority_scope_as_one_collection_segment():
    assert bond_fact_type_id("region:north") == "fact:ownership:s-region%3Anorth:bonds"
    assert bond_fact_type_id("region-north") != bond_fact_type_id("region:north")
    assert bond_fact_type_id("global") == "fact:ownership:s-global:bonds"


def test_bond_fact_type_id_rejects_ids_that_exceed_fact_type_limit():
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_scope_invalid$"):
        bond_fact_type_id("a" * 106)


def test_ownership_bond_pack_registers_private_scope_fact_type_and_event_schema():
    root = Path(__file__).resolve().parents[2]
    pack = load_pack(
        root / "packs" / "ownership_bonds",
        handlers={},
        owner_domains={"Ownership": "ownership"},
    )

    fact_type = pack.registry.facts["fact:ownership:*:bonds"]
    assert fact_type.owner_ref == "Ownership"
    assert pack.registry.owner_declarations["Ownership"].kind == "stewarded"
    assert fact_type.primitive == "bond"
    assert fact_type.visibility["class"] == "private"
    assert tuple(fact_type.visibility["learnable_by"]) == ("bond_party",)
    assert len(pack.registry.fact_types_for_event("gameplay.ownership.bond_granted", 1)) == 1
    assert len(pack.registry.fact_types_for_event("gameplay.ownership.bond_superseded", 1)) == 1


def test_bond_scope_streams_have_independent_revisions_and_replay_together():
    store = GameplayEventStore()
    store.append_batch({
        "transaction_id": "tx:bond-source",
        "command_id": "cmd:bond-source",
        "expected_stream_revisions": {"gameplay:test:sources": 0},
        "events": [{
            "event_id": "evt:bond-source",
            "event_type": "gameplay.test.source_recorded",
            "schema_version": 1,
            "stream_id": "gameplay:test:sources",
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
    authority = OwnershipAuthorityService(store=store)

    def grant(command_id, scope, expected_revision):
        return authority.grant_bond(
            command_id=command_id,
            bond_ref=f"bond:{command_id}",
            subject_ref="actor:alice",
            target_ref=f"asset:{command_id}",
            bond_type="custody",
            scope=scope,
            term_expires_at=None,
            source_event_ref="evt:bond-source",
            world_tick=0,
            expected_ownership_revision=expected_revision,
            idempotency_key=f"bond:{command_id}",
            causation_id="evt:bond-source",
            correlation_id="corr:bond-streams",
        )

    assert grant("north-1", "region:north", 0).committed
    assert grant("south-1", "region:south", 0).committed
    assert grant("north-2", "region:north", 1).committed

    projection = OwnershipProjector().rebuild_from_store(store)
    assert projection.source_revision_vector[bond_fact_type_id("region:north")] == 2
    assert projection.source_revision_vector[bond_fact_type_id("region:south")] == 1
    assert store.get_stream_head(bond_fact_type_id("region:north")) == 2
    assert store.get_stream_head(bond_fact_type_id("region:south")) == 1
    assert all(event.stream_id != "gameplay:ownership" for event in store.read_events())


def test_legacy_bond_events_on_ownership_stream_remain_readable():
    event = GameplayEvent(
        event_id="evt:legacy-bond-granted",
        event_type="gameplay.ownership.bond_granted",
        schema_version=1,
        stream_id="gameplay:ownership",
        stream_revision=1,
        global_sequence=1,
        transaction_id="tx:legacy-bond",
        command_id="cmd:legacy-bond",
        causation_id="evt:legacy-source",
        correlation_id="corr:legacy-bond",
        visibility_policy="authority_only",
        payload={
            "bond_ref": "bond:legacy",
            "subject_ref": "character:alice",
            "target_ref": "character:target",
            "bond_type": "affiliation",
            "scope": "region:north",
            "term_expires_at": 20,
            "source_event_ref": "evt:legacy-source",
            "attributes": {"rank": "captain"},
        },
    )

    projection = OwnershipProjector().rebuild([event])

    assert projection.bonds["bond:legacy"].status == "active"
    assert projection.bonds["bond:legacy"].attributes == {"rank": "captain"}
    assert projection.source_revision_vector == {"gameplay:ownership": 1}
