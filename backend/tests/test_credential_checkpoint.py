from __future__ import annotations

from contextlib import closing
import sqlite3

import pytest

from app.gameplay.credential_runtime import (
    CredentialAuthorityService, CredentialPresentationValidator, CredentialProjector,
    CredentialRuntimeError,
)
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.ownership_runtime import OwnershipAuthorityService, bond_fact_type_id
from test_credential_runtime import ASSET, _credential_command, _setup


def _configured(store, version):
    _, registry, service = _setup(store)
    _, issue = _credential_command(service, "issue")
    if version == 3:
        assert OwnershipAuthorityService(store=store).grant_bond(
            command_id="cmd:checkpoint-bond", bond_ref="bond:checkpoint",
            subject_ref="actor:alice", target_ref=ASSET, bond_type="ownership",
            scope="asset:title", term_expires_at=10,
            source_event_ref=store.read_events()[0].event_id, world_tick=1,
            expected_ownership_revision=store.get_stream_head(bond_fact_type_id("asset:title")),
            idempotency_key="bond:checkpoint", causation_id="cause", correlation_id="corr",
        ).committed
        issue.pop("right_id")
        issue.update(bond_ref="bond:checkpoint", world_tick=2)
    if version > 1:
        service.activate_v2_authority()
    return registry, service, issue


@pytest.mark.parametrize("durable", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
@pytest.mark.parametrize("boundary", ["before", "issued", "claimed"])
def test_credential_checkpoint_restores_normal_writer_lifecycle(tmp_path, durable, version, boundary):
    path = tmp_path / "checkpoint.sqlite"
    store = DurableGameplayEventStore(path) if durable else GameplayEventStore()
    try:
        registry, service, issue = _configured(store, version)
        projector = CredentialProjector()
        before = store.read_events()
        issued = service.issue_credential(**issue)
        assert issued.committed
        active = store.read_events()
        issue_events = store.get_transaction(issued.transaction_id).events
        cutoff = issue_events[0].global_sequence
        prefix = before if boundary == "before" else (
            [event for event in active if event.global_sequence <= cutoff]
            if boundary == "issued" else active
        )
        checkpoint = projector.create_checkpoint(prefix)
        assert checkpoint.projector_id == "gameplay.credential"
        assert projector.rebuild(active, checkpoint=checkpoint) == projector.rebuild(active)
        store.save_projection_checkpoint(checkpoint)
        active_checkpoint = projector.create_checkpoint(active)
        store.save_projection_checkpoint(active_checkpoint)
        captured = store.export_snapshot()
        assert projector.rebuild_from_store(store, events=prefix) == projector.rebuild(prefix)
        assert store.export_snapshot() == captured
        assert service.supersede_credential(
            command_id="cmd:checkpoint-supersede", prior_credential_id=issue["credential_id"],
            replacement_credential_id="credential:checkpoint:replacement",
            replacement_item_ref="item:deed:2", replacement_holder_ref="actor:alice",
            issuer_ref=issue["issuer_ref"], idempotency_key="checkpoint-supersede",
            causation_id="cause", correlation_id="corr",
        ).committed
        assert service.revoke_credential(
            command_id="cmd:checkpoint-revoke", credential_id="credential:checkpoint:replacement",
            issuer_ref=issue["issuer_ref"], reason="retired", idempotency_key="checkpoint-revoke",
            causation_id="cause", correlation_id="corr",
        ).committed
        final_events = store.read_events()
        expected = projector.rebuild(final_events)
        assert expected.links[issue["credential_id"]].status == "superseded"
        assert expected.links["credential:checkpoint:replacement"].status == "revoked"
        assert projector.rebuild(final_events, checkpoint=checkpoint) == expected
        assert projector.rebuild(final_events, checkpoint=active_checkpoint) == expected
        assert projector.rebuild_from_store(store) == expected
        saved = store.export_snapshot()
        if durable:
            store.close()
            store = DurableGameplayEventStore(path)
        assert store.export_snapshot() == saved
        assert projector.rebuild_from_store(store) == expected
        validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
        presentation = validator.verify_right_holder_presentation(
            credential_id=issue["credential_id"], presenter_ref="actor:alice", world_tick=9,
        )
        assert presentation.error_code == "credential_not_active"
        assert store.export_snapshot() == saved

        without_checkpoints = saved | {"projection_checkpoints": []}
        if durable:
            assert store.get_projection_checkpoint(active_checkpoint.checkpoint_id) == active_checkpoint
            state_digest = projector.create_checkpoint(final_events).projection_hash
            assert final_events[-1].global_sequence > active_checkpoint.last_global_sequence
            store.close()
            with closing(sqlite3.connect(path)) as connection, connection:
                for checkpoint_id in {checkpoint.checkpoint_id, active_checkpoint.checkpoint_id}:
                    deleted = connection.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint_id,))
                    assert deleted.rowcount == 1
            store = DurableGameplayEventStore(path)
            assert projector.create_checkpoint(store.read_events()).projection_hash == state_digest
            reopened_validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
            assert reopened_validator.verify_right_holder_presentation(
                credential_id=issue["credential_id"], presenter_ref="actor:alice", world_tick=9,
            ) == presentation
        else:
            store = GameplayEventStore.from_snapshot(without_checkpoints)
        assert projector.rebuild_from_store(store) == expected
        assert store.export_snapshot() == without_checkpoints
    finally:
        if durable:
            store.close()


@pytest.mark.parametrize("field", [
    "state", "source_revision_vector", "applied_event_ids", "projection_hash",
    "projector_version", "projection_schema_version", "projector_id", "last_global_sequence",
])
def test_credential_checkpoint_rejects_conflicting_snapshot(field):
    store = GameplayEventStore()
    _, service, issue = _configured(store, 2)
    assert service.issue_credential(**issue).committed
    projector = CredentialProjector()
    events = store.read_events()
    checkpoint = projector.create_checkpoint(events)
    changes = {
        "state": checkpoint.state | {"holders": {}},
        "source_revision_vector": {}, "applied_event_ids": [], "projection_hash": "false",
        "projector_version": "99", "projection_schema_version": 99,
        "projector_id": "foreign", "last_global_sequence": checkpoint.last_global_sequence + 1,
    }
    bad = checkpoint.model_copy(update={field: changes[field]}, deep=True)
    before = store.export_snapshot()
    with pytest.raises(CredentialRuntimeError, match="^credential_checkpoint_source_conflict$"):
        projector.rebuild(events, checkpoint=bad)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("fault", ["prefix-gap", "tail-gap", "duplicate-position"])
def test_credential_checkpoint_rejects_discontinuous_source(fault):
    store = GameplayEventStore()
    _, service, issue = _configured(store, 1)
    assert service.issue_credential(**issue).committed
    projector = CredentialProjector()
    prefix = store.read_events()
    checkpoint = projector.create_checkpoint(prefix)
    _, revoke = _credential_command(service, "revoke")
    assert service.revoke_credential(**revoke).committed
    events = store.read_events()
    credential_indexes = [i for i, event in enumerate(events)
                          if event.event_type in projector._EVENT_TYPES]
    index = credential_indexes[0 if fault == "prefix-gap" else -1]
    changes = {"stream_revision": events[index].stream_revision + 1}
    if fault == "duplicate-position":
        changes = {"global_sequence": events[credential_indexes[0]].global_sequence}
    events[index] = events[index].model_copy(update=changes)
    with pytest.raises(CredentialRuntimeError, match="^credential_checkpoint_source_conflict$"):
        projector.rebuild(events, checkpoint=checkpoint)


def test_credential_checkpoint_is_consumed_by_authority_and_presentation():
    store = GameplayEventStore()
    registry, service, issue = _configured(store, 1)
    assert service.issue_credential(**issue).committed
    checkpoint = CredentialProjector().create_checkpoint(store.read_events())
    bad = checkpoint.model_copy(update={"projection_hash": "false"}, deep=True)
    store.save_projection_checkpoint(bad)
    before = store.export_snapshot()
    validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
    _, revoke = _credential_command(service, "revoke")
    for read in (
        lambda: validator.verify_right_holder_presentation(
            credential_id=issue["credential_id"], presenter_ref="actor:alice"),
        lambda: service.revoke_credential(**revoke),
    ):
        with pytest.raises(CredentialRuntimeError, match="^credential_checkpoint_source_conflict$"):
            read()
        assert store.export_snapshot() == before


def test_credential_checkpoint_is_consumed_by_reference_chain_and_land_right():
    from g3_credential_fixture import command, setup_reference
    from app.gameplay.credential_reference_chain import FACT
    from test_credential_v2_land_right_revision_vector import _transfer

    store, registry, chain = setup_reference()
    assert chain.execute("issue_credential", **command("issue_credential")).committed
    checkpoint = CredentialProjector().create_checkpoint(store.read_events())
    store.save_projection_checkpoint(checkpoint)
    frame = chain.freeze_inputs("supersede_credential", command("supersede_credential"))
    assert frame.values[FACT]["credential:g3:1"]["status"] == "issued"
    bad = checkpoint.model_copy(update={"projection_hash": "false"}, deep=True)
    store.save_projection_checkpoint(bad)
    before = store.export_snapshot()
    for read in (
        lambda: chain.freeze_inputs("supersede_credential", command("supersede_credential")),
        lambda: _transfer(store, registry, "credential:g3:1", command_id="cmd:checkpoint-transfer"),
    ):
        with pytest.raises(CredentialRuntimeError, match="^credential_checkpoint_source_conflict$"):
            read()
        assert store.export_snapshot() == before


@pytest.mark.parametrize("durable", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
def test_credential_checkpoint_rejects_persisted_revision_type_change(tmp_path, durable, version):
    path = tmp_path / "checkpoint-type.sqlite"
    store = DurableGameplayEventStore(path) if durable else GameplayEventStore()
    try:
        _, service, issue = _configured(store, version)
        assert service.issue_credential(**issue).committed
        projector = CredentialProjector()
        checkpoint = projector.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
        expected_revision = checkpoint.state["links"][issue["credential_id"]]["issued_holder_inventory_revision"]
        restored = projector.rebuild_from_store(store).links[issue["credential_id"]]
        assert type(restored.issued_holder_inventory_revision) is int
        assert restored.issued_holder_inventory_revision == expected_revision
        corrupt = checkpoint.model_copy(deep=True)
        corrupt.state["links"][issue["credential_id"]]["issued_holder_inventory_revision"] = float(expected_revision)
        store.save_projection_checkpoint(corrupt)
        if durable:
            store.close()
            store = DurableGameplayEventStore(path)
        before = store.export_snapshot()
        persisted = store.list_projection_checkpoints(projector_id="gameplay.credential")[0]
        assert type(persisted.state["links"][issue["credential_id"]]["issued_holder_inventory_revision"]) is float
        with pytest.raises(CredentialRuntimeError, match="^credential_checkpoint_source_conflict$"):
            projector.rebuild_from_store(store)
        assert store.export_snapshot() == before
    finally:
        if durable:
            store.close()
