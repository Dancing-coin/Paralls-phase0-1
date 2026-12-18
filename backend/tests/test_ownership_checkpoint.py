from __future__ import annotations

from contextlib import closing
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.ownership_runtime import (
    OwnershipAuthorityService, OwnershipProjector, OwnershipRuntimeError,
)
from test_ownership_bond_lifecycle import TARGET, append_source_event, command, grant


def _history(store):
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    assert service.grant_initial_title(
        command_id="cmd:title", asset_ref=TARGET, holder_ref="actor:alice",
        right_id="right:title", idempotency_key="title", causation_id="cause",
        correlation_id="corr",
    ).committed
    assert service.grant_bond(**grant("north", 0, term_expires_at=10)).committed
    assert service.transfer_bond(
        **command("transfer", 1), bond_ref="bond:north", new_bond_ref="bond:bob",
        new_subject="actor:bob", source_event_ref="evt:source",
    ).committed
    assert service.supersede_bond(
        **command("supersede", 3), old_bond_ref="bond:bob",
        new_bond_ref="bond:replacement", subject_ref="actor:bob",
        target_ref=TARGET, bond_type="custody", scope="region:north",
        source_event_ref="evt:source", term_expires_at=11,
        attributes={"capacity": "20.0"},
    ).committed
    assert service.expire_bond(
        **(command("expire", 5) | {"world_tick": 11}), bond_ref="bond:replacement",
    ).committed
    assert service.grant_bond(**grant("revoke-me", 6, target_ref="item:evidence")).committed
    assert service.revoke_bond(
        **command("revoke", 7), bond_ref="bond:revoke-me", reason_code="party_requested",
    ).committed
    return service


@pytest.mark.parametrize("durable", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("cut", [0, 2, 3, 4, 5, 6, 7, 8, 10])
def test_ownership_checkpoint_restores_lifecycle_and_legacy_indexes(tmp_path, monkeypatch, durable, cut):
    path = tmp_path / "ownership.sqlite"
    store = DurableGameplayEventStore(path) if durable else GameplayEventStore()
    try:
        service = _history(store)
        projector = OwnershipProjector()
        events = store.read_events()
        checkpoint = projector.create_checkpoint(events[:cut])
        expected = projector.rebuild(events)
        assert expected.rights["right:title"].holder_ref == "actor:alice"
        assert expected.active_right_by_asset == {TARGET: "right:title"}
        assert expected.active_right_by_asset_and_type == {TARGET: {"ownership": ("right:title",)}}
        assert {key: bond.status for key, bond in expected.bonds.items()} == {
            "bond:north": "transferred", "bond:bob": "superseded",
            "bond:replacement": "expired", "bond:revoke-me": "revoked",
        }
        assert expected.bonds["bond:replacement"].attributes == {"capacity": "20.0"}
        assert projector.rebuild(events, checkpoint=checkpoint) == expected
        assert projector.rebuild(events, checkpoint_at=cut) == expected
        store.save_projection_checkpoint(checkpoint)
        transfer = {
            "command_id": "cmd:title-transfer", "asset_ref": TARGET, "right_id": "right:title",
            "from_holder_ref": "actor:alice", "to_holder_ref": "actor:carol",
            "idempotency_key": "title-transfer", "causation_id": "cause", "correlation_id": "corr",
        }
        transferred = service.transfer_title(**transfer)
        assert transferred.committed
        final = projector.rebuild(store.read_events())
        assert final.rights["right:title"].holder_ref == "actor:carol"
        assert projector.rebuild_from_store(store) == final
        saved = store.export_snapshot()
        if durable:
            store.close()
            store = DurableGameplayEventStore(path)
        rebuild = projector.rebuild
        used_checkpoints = []

        def observe_rebuild(events, *, checkpoint=None):
            used_checkpoints.append(checkpoint)
            return rebuild(events, checkpoint=checkpoint)

        with monkeypatch.context() as patch:
            patch.setattr(projector, "rebuild", observe_rebuild)
            restored = projector.rebuild_from_store(store)
        assert used_checkpoints == [checkpoint]
        assert restored == final
        assert store.export_snapshot() == saved
        with pytest.raises(TypeError):
            restored.bonds["bond:replacement"].attributes["capacity"] = "999"

        without_checkpoint = saved | {"projection_checkpoints": []}
        if durable:
            assert store.get_projection_checkpoint(checkpoint.checkpoint_id) == checkpoint
            final_events = store.read_events()
            assert final_events[-1].global_sequence > checkpoint.last_global_sequence
            state_digest = projector.create_checkpoint(final_events).projection_hash
            store.close()
            with closing(sqlite3.connect(path)) as connection, connection:
                deleted = connection.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint.checkpoint_id,))
                assert deleted.rowcount == 1
            store = DurableGameplayEventStore(path)
            assert projector.create_checkpoint(store.read_events()).projection_hash == state_digest
            retry = OwnershipAuthorityService(store=store).transfer_title(**transfer)
            assert retry == transferred.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            store = GameplayEventStore.from_snapshot(without_checkpoint)
        assert projector.rebuild_from_store(store) == final
        assert store.export_snapshot() == without_checkpoint
    finally:
        if durable:
            store.close()


@pytest.mark.parametrize("field", [
    "state", "source_revision_vector", "applied_event_ids", "projection_hash",
    "projector_version", "projection_schema_version", "projector_id",
    "last_global_sequence", "checkpoint_id",
])
def test_ownership_checkpoint_rejects_conflicting_derived_state(field):
    store = GameplayEventStore()
    _history(store)
    projector = OwnershipProjector()
    events = store.read_events()
    checkpoint = projector.create_checkpoint(events)
    changes = {
        "state": {}, "source_revision_vector": {}, "applied_event_ids": [],
        "projection_hash": "false", "projector_version": "99",
        "projection_schema_version": 99, "projector_id": "foreign",
        "last_global_sequence": checkpoint.last_global_sequence + 1,
        "checkpoint_id": "checkpoint:false",
    }
    bad = checkpoint.model_copy(update={field: changes[field]}, deep=True)
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        projector.rebuild(events, checkpoint=bad)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("fault", ["prefix-gap", "tail-gap", "duplicate-position"])
def test_ownership_checkpoint_rejects_discontinuous_source(fault):
    store = GameplayEventStore()
    _history(store)
    projector = OwnershipProjector()
    events = store.read_events()
    checkpoint = projector.create_checkpoint(events[:3])
    index = 1 if fault == "prefix-gap" else len(events) - 1
    changes = {"stream_revision": events[index].stream_revision + 1}
    if fault == "duplicate-position":
        changes = {"global_sequence": events[1].global_sequence}
    events[index] = events[index].model_copy(update=changes)
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        projector.rebuild(events, checkpoint=checkpoint)


def test_ownership_checkpoint_historical_capture_excludes_future_snapshots():
    store = GameplayEventStore()
    _history(store)
    projector = OwnershipProjector()
    events = store.read_events()
    past = events[:3]
    store.save_projection_checkpoint(projector.create_checkpoint(past))
    store.save_projection_checkpoint(projector.create_checkpoint(events))
    before = store.export_snapshot()
    historical = projector.rebuild_from_store(store, events=past)
    assert historical.bonds["bond:north"].status == "active"
    assert historical.bonds["bond:north"].subject_ref == "actor:alice"
    assert projector.rebuild_from_store(store).bonds["bond:north"].status == "transferred"
    assert store.export_snapshot() == before


def test_ownership_authority_consumes_checkpoint_before_writing():
    store = GameplayEventStore()
    service = _history(store)
    checkpoint = OwnershipProjector().create_checkpoint(store.read_events())
    store.save_projection_checkpoint(checkpoint.model_copy(update={"projection_hash": "false"}))
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        service.grant_bond(**grant("blocked", 9))
    assert store.export_snapshot() == before


def test_ownership_checkpoint_cannot_hide_incomplete_final_lifecycle():
    store = GameplayEventStore()
    _history(store)
    events = store.read_events()[:4]
    projector = OwnershipProjector()
    checkpoint = projector.create_checkpoint(events)
    with pytest.raises(OwnershipRuntimeError, match="^ownership_bond_lifecycle_link_invalid$"):
        projector.rebuild(events, checkpoint=checkpoint)


def test_ownership_checkpoint_rejects_ambiguous_boundary_arguments():
    projector = OwnershipProjector()
    checkpoint = projector.create_checkpoint([])
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_invalid$"):
        projector.rebuild([], checkpoint=checkpoint, checkpoint_at=0)


@pytest.mark.parametrize("version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
def test_ownership_checkpoint_is_consumed_by_credential_issue_and_presentation(version):
    from app.gameplay.credential_runtime import CredentialPresentationValidator
    from test_credential_checkpoint import _configured

    store = GameplayEventStore()
    registry, service, issue = _configured(store, version)
    checkpoint = OwnershipProjector().create_checkpoint(store.read_events())
    bad = checkpoint.model_copy(update={"projection_hash": "false"}, deep=True)
    store.save_projection_checkpoint(bad)
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        service.issue_credential(**issue)
    assert store.export_snapshot() == before
    store.save_projection_checkpoint(checkpoint)
    assert service.issue_credential(**issue).committed
    validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
    assert validator.verify_right_holder_presentation(
        credential_id=issue["credential_id"], presenter_ref="actor:alice", world_tick=2,
    ).error_code is None
    store.save_projection_checkpoint(bad)
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        validator.verify_right_holder_presentation(
            credential_id=issue["credential_id"], presenter_ref="actor:alice", world_tick=2,
        )
    assert store.export_snapshot() == before


def test_ownership_checkpoint_is_consumed_by_reference_chain_and_land_right():
    from g3_credential_fixture import command, setup_reference
    from test_credential_v2_land_right_revision_vector import _transfer

    store, registry, chain = setup_reference()
    assert chain.execute("issue_credential", **command("issue_credential")).committed
    checkpoint = OwnershipProjector().create_checkpoint(store.read_events())
    store.save_projection_checkpoint(checkpoint)
    chain.freeze_inputs("issue_credential", command("issue_credential"))
    store.save_projection_checkpoint(checkpoint.model_copy(update={"projection_hash": "false"}))
    before = store.export_snapshot()
    for read in (
        lambda: chain.freeze_inputs("issue_credential", command("issue_credential")),
        lambda: _transfer(store, registry, "credential:g3:1", command_id="cmd:ownership-checkpoint-transfer"),
    ):
        with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
            read()
        assert store.export_snapshot() == before


@pytest.mark.parametrize("field,value", [("term_expires_at", True), ("capacity", 10.0)])
def test_ownership_checkpoint_rejects_equal_values_with_corrupt_types(field, value):
    store = GameplayEventStore()
    append_source_event(store)
    service = OwnershipAuthorityService(store=store)
    assert service.grant_bond(**grant(
        "typed", 0, term_expires_at=1, attributes={"capacity": 10},
    )).committed
    projector = OwnershipProjector()
    events = store.read_events()
    checkpoint = projector.create_checkpoint(events).model_copy(deep=True)
    bond = checkpoint.state["bonds"]["bond:typed"]
    if field == "capacity":
        bond["attributes"][field] = value
    else:
        bond[field] = value
    store.save_projection_checkpoint(checkpoint)
    before = store.export_snapshot()
    with pytest.raises(OwnershipRuntimeError, match="^ownership_checkpoint_source_conflict$"):
        projector.rebuild_from_store(store)
    assert store.export_snapshot() == before
