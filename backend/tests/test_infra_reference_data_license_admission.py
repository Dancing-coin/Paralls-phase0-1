from __future__ import annotations

from contextlib import closing
from pathlib import Path
import hashlib
import hmac
import json
import sqlite3

import pytest

from app.character_agent.profile.registry import CharacterProfileRegistry
from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore, decode_durable_json
from app.gameplay.reference_data_runtime import (
    ReferenceDataAuthority,
    ReferenceDatasetCommandReceipt,
    ReferenceDatasetRecord,
)
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.models.fact_type import FACT_TYPE_REGISTRY
from app.models.siming_heavenly_graph import HeavenlyGraphScope, HeavenlyNodeQuery
from app.population_continuity.branch_preview import (
    BranchPreviewAuthority,
    BranchPreviewRequest,
    CalibrationInput,
    FrozenReferenceDatasetInput,
)
from app.population_continuity.models import WorldModeProfile
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter


PROFILE_DIR = Path(__file__).resolve().parents[1].parent / "assets" / "characters" / "profiles"
REFERENCE_DATA_EVENT_TYPES = (
    "gameplay.reference_data.dataset_registered",
    "gameplay.reference_data.dataset_corrected",
    "gameplay.reference_data.dataset_revoked",
)


def _envelope(*, command_id: str, expected_revision: int = 0) -> GameplayCommandEnvelope:
    stream_id = ReferenceDataAuthority.dataset_stream_id(dataset_ref="dataset:prices:1")
    return GameplayCommandEnvelope(
        command_id=command_id,
        command_type="reference_data.register",
        command_version=1,
        principal_ref="authority:reference_data",
        idempotency_key=command_id,
        expected_revisions={stream_id: expected_revision},
        causation_id=f"cause:{command_id}",
        correlation_id=f"corr:{command_id}",
        source_ref="authority:reference_data",
        submitted_at="2026-08-13T00:00:00Z",
    )


def _record() -> ReferenceDatasetRecord:
    return ReferenceDatasetRecord(
        dataset_ref="dataset:prices:1",
        provenance="fixture",
        license_ref="license:permitted",
        schema_revision="1",
        digest="sha256:dataset",
        classification="creator_debug",
        allowed_scopes=("creator_debug",),
        license_status="permitted",
    )


def _signed_command(*, command_type: str, record=None, dataset_ref=None, expected_revision=0):
    unsigned = ReferenceDatasetCommandReceipt(
        authority_ref="authority:reference_data:fixture",
        receipt_id=f"receipt:{command_type}:{expected_revision}",
        command_type=command_type,
        idempotency_key=f"key:{command_type}:{expected_revision}",
        expected_revision=expected_revision,
        causation_id="cause:reference-data",
        correlation_id="correlation:reference-data",
        submitted_at="2026-12-11T00:00:00Z",
        record=record,
        dataset_ref=dataset_ref,
        signature="0" * 64,
    )
    signature = hmac.new(
        b"reference-data-signing-secret-for-tests-32",
        unsigned.canonical_bytes(),
        hashlib.sha256,
    ).hexdigest()
    return unsigned.model_copy(update={"signature": signature})


def test_signed_reference_data_ingress_accepts_canonical_and_legacy_command_names():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    authority = ReferenceDataAuthority(
        store=store,
        authority_secrets={
            "authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32",
        },
    )
    register_receipt = _signed_command(
        command_type="information.register_dataset", record=_record(),
    )
    registered = authority.submit_signed_command(receipt=register_receipt)
    duplicate = authority.submit_signed_command(receipt=register_receipt)
    corrected = authority.submit_signed_command(receipt=_signed_command(
        command_type="reference_data.correct",
        record=_record().model_copy(update={"digest": "sha256:corrected"}),
        expected_revision=1,
    ))

    assert registered.committed
    assert duplicate.committed
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert duplicate.committed_event_ids == registered.committed_event_ids
    assert corrected.committed
    events = store.read_events()
    assert [event.event_type for event in events] == [
        "gameplay.reference_data.dataset_registered",
        "gameplay.reference_data.dataset_corrected",
    ]
    assert [event.stream_revision for event in events] == [1, 2]
    assert all(event.visibility_policy == "authority_only" for event in events)


def test_signed_reference_data_ingress_rejects_bad_signature_and_stale_revision_without_writes():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    authority = ReferenceDataAuthority(
        store=store,
        authority_secrets={
            "authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32",
        },
    )
    unsigned = _signed_command(
        command_type="information.register_dataset", record=_record(),
    )
    forged = unsigned.model_copy(update={"record": _record().model_copy(update={"digest": "sha256:forged"})})
    bad_signature = authority.submit_signed_command(receipt=forged)
    assert bad_signature.failure.error_code == "reference_data_signature_invalid"
    assert store.read_events() == []

    assert authority.submit_signed_command(receipt=unsigned).committed
    stale = authority.submit_signed_command(receipt=_signed_command(
        command_type="information.correct_dataset",
        record=_record().model_copy(update={"digest": "sha256:stale"}),
        expected_revision=0,
    ))
    assert stale.failure.error_code == "revision_conflict"
    assert len(store.read_events()) == 1


def test_signed_reference_data_ingress_survives_durable_reopen(tmp_path):
    path = tmp_path / "reference-data.sqlite"
    registry = create_stormnight_event_schema_registry()
    first_store = DurableGameplayEventStore(path, event_schema_registry=registry)
    first_authority = ReferenceDataAuthority(
        store=first_store,
        authority_secrets={
            "authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32",
        },
    )
    first = first_authority.submit_signed_command(receipt=_signed_command(
        command_type="information.register_dataset", record=_record(),
    ))
    assert first.committed
    first_store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    authority = ReferenceDataAuthority(
        store=reopened,
        authority_secrets={
            "authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32",
        },
    )
    repeated = authority.submit_signed_command(receipt=_signed_command(
        command_type="information.register_dataset", record=_record(),
    ))
    assert repeated.committed
    assert repeated.idempotency_status == "duplicate_replayed"
    view = authority.view_for(dataset_ref="dataset:prices:1", reader_scope="authority")
    assert view.accepted and view.view is not None
    assert view.view.dataset_revision == 1
    reopened.close()


@pytest.mark.parametrize("operation", ["register_dataset", "correct_dataset", "revoke_dataset"])
@pytest.mark.parametrize("history", [
    "intact", "event_missing", "transaction_mismatch", "event_count_mismatch",
])
def test_reference_data_signed_lifecycle_receipt_after_reopen(tmp_path, operation, history):
    path = tmp_path / "test-receipts.sqlite"
    registry = create_stormnight_event_schema_registry()
    signer = {"authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32"}
    start = _signed_command(command_type="information.register_dataset", record=_record())
    correct = _signed_command(
        command_type="information.correct_dataset", expected_revision=1,
        record=_record().model_copy(update={"digest": "sha256:corrected"}),
    )
    revoke = _signed_command(
        command_type="information.revoke_dataset", expected_revision=2, dataset_ref=_record().dataset_ref,
    )
    requests = dict(register_dataset=start, correct_dataset=correct, revoke_dataset=revoke)
    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        owner = ReferenceDataAuthority(store=store, authority_secrets=signer)
        committed = {key: owner.submit_signed_command(receipt=receipt) for key, receipt in requests.items()}
        assert all(receipt.committed for receipt in committed.values())
    original = committed[operation]
    event_id, = original.committed_event_ids
    if history == "event_missing":
        with closing(sqlite3.connect(path)) as db, db:
            deleted = db.execute("DELETE FROM events WHERE event_id = ?", (event_id,))
            assert deleted.rowcount == 1
    elif history != "intact":
        other = next(result for key, result in committed.items() if key != operation)
        with closing(sqlite3.connect(path)) as db, db:
            encoded, = db.execute(
                "SELECT result FROM transactions WHERE transaction_id = ?", (original.transaction_id,),
            ).fetchone()
            receipt = json.loads(decode_durable_json(encoded))
            if history == "transaction_mismatch":
                receipt["transaction_id"] = other.transaction_id
            else:
                receipt["committed_event_ids"] += other.committed_event_ids
            changed = db.execute(
                "UPDATE transactions SET result = ? WHERE transaction_id = ?",
                (json.dumps(receipt), original.transaction_id),
            )
            assert changed.rowcount == 1
    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        owner = ReferenceDataAuthority(store=store, authority_secrets=signer)
        before = store.export_snapshot()
        retry = owner.submit_signed_command(receipt=requests[operation])
        assert store.export_snapshot() == before
        if history == "intact":
            assert retry == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            if history == "event_missing":
                with pytest.raises(KeyError):
                    store.get_event(event_id)
            assert not retry.committed
            assert retry.failure.error_code == f"reference_data_replay_{history}"


def _request() -> BranchPreviewRequest:
    return BranchPreviewRequest(
        branch_ref="branch:licensed",
        world_ref="world:bakery",
        base_event_digest="sha256:empty",
        deterministic_seed="seed:licensed",
        active_revision_refs=("mode:licensed",),
        calibration_ref="calibration:licensed",
        privacy_scope="creator_debug",
    )


def _mode() -> WorldModeProfile:
    return WorldModeProfile(
        world_ref="world:bakery",
        mode="preview",
        revision="mode:licensed",
        cadence_class="fixed-base",
        batch_limit=1,
        wake_budget=1,
        catch_up_limit=1,
        allowed_intent_kinds=("supply",),
        degraded_threshold=1,
    )


def test_inf4z_authoritative_reference_dataset_admits_branch_without_production_write() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    registered = owner.register(envelope=_envelope(command_id="reference:register"), record=_record())
    assert registered.committed is True
    view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority", expected_dataset_revision=1)
    assert view.accepted and view.view is not None
    frozen = FrozenReferenceDatasetInput.freeze(view=view.view)
    result = BranchPreviewAuthority(store=store, registry=CharacterProfileRegistry.from_directory(PROFILE_DIR)).preview_authorized(
        request=_request(),
        dataset_input=frozen,
        calibration=CalibrationInput(calibration_ref="calibration:licensed", dataset_ref="dataset:prices:1", parameter_mapping_revision="map:1", world_revision="world:1", ruleset_revision="rules:1", privacy_scope="creator_debug"),
        family_inputs=(),
        candidates=(),
        mode=_mode(),
    )
    assert result.accepted is True
    assert len(store.read_events()) == 1


def test_inf4z_reference_dataset_revocation_rejects_branch_without_production_write() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    owner.register(envelope=_envelope(command_id="reference:register"), record=_record())
    authority_view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority")
    assert authority_view.view is not None
    frozen = FrozenReferenceDatasetInput.freeze(view=authority_view.view)
    owner.revoke(envelope=_envelope(command_id="reference:revoke", expected_revision=1), dataset_ref="dataset:prices:1")
    view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority")
    rejected_preview = BranchPreviewAuthority(store=store, registry=CharacterProfileRegistry.from_directory(PROFILE_DIR)).preview_authorized(
        request=_request(), dataset_input=frozen,
        calibration=CalibrationInput(calibration_ref="calibration:licensed", dataset_ref="dataset:prices:1", parameter_mapping_revision="map:1", world_revision="world:1", ruleset_revision="rules:1", privacy_scope="creator_debug"),
        family_inputs=(), candidates=(), mode=_mode(),
    )

    assert view.accepted is False
    assert view.error_code == "reference_dataset_revoked"
    assert rejected_preview.accepted is False
    assert rejected_preview.error_code == "reference_dataset_revoked"
    assert len(store.read_events()) == 2
    assert len(store.list_outbox()) == 2


def test_inf4z_forged_reference_dataset_digest_rejects_branch_without_write() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    owner.register(envelope=_envelope(command_id="reference:register"), record=_record())
    view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority", expected_dataset_revision=1)
    assert view.view is not None
    frozen = FrozenReferenceDatasetInput.freeze(view=view.view).model_copy(update={"projection_digest": "sha256:forged"})
    result = BranchPreviewAuthority(store=store, registry=CharacterProfileRegistry.from_directory(PROFILE_DIR)).preview_authorized(
        request=_request(), dataset_input=frozen,
        calibration=CalibrationInput(calibration_ref="calibration:licensed", dataset_ref="dataset:prices:1", parameter_mapping_revision="map:1", world_revision="world:1", ruleset_revision="rules:1", privacy_scope="creator_debug"),
        family_inputs=(), candidates=(), mode=_mode(),
    )

    assert result.accepted is False
    assert result.error_code == "reference_dataset_projection_digest_mismatch"
    assert len(store.read_events()) == 1
    assert len(store.list_outbox()) == 1


def test_inf4z_reference_dataset_full_and_checkpoint_tail_replay_match(tmp_path: Path) -> None:
    path = tmp_path / "reference-data-checkpoint.sqlite"
    registry = create_stormnight_event_schema_registry()
    signer = {"authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32"}
    active = _record()
    removed = active.model_copy(update={"dataset_ref": "dataset:withdrawn:1"})
    requests = (
        _signed_command(command_type="information.register_dataset", record=active),
        _signed_command(command_type="reference_data.register", record=removed),
        _signed_command(
            command_type="reference_data.correct", expected_revision=1,
            record=active.model_copy(update={"digest": "sha256:dataset:corrected"}),
        ),
        _signed_command(command_type="reference_data.revoke", expected_revision=1, dataset_ref=removed.dataset_ref),
    )
    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        owner = ReferenceDataAuthority(store=store, authority_secrets=signer)
        registrations = tuple(owner.submit_signed_command(receipt=request) for request in requests[:2])
        assert all(result.committed for result in registrations)
        prefix = owner.replay()
        projector = GameplayProjectionReplay(projector_id=prefix.projector_id, projector_version=prefix.projector_version)
        checkpoint = projector.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
        terminal = tuple(owner.submit_signed_command(receipt=request) for request in requests[2:])
        assert all(result.committed for result in terminal)

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        owner = ReferenceDataAuthority(store=store, authority_secrets=signer)
        stored = store.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert stored == checkpoint
        tail = store.read_events(global_sequence_after=stored.last_global_sequence)
        assert [event.event_type for event in tail] == list(REFERENCE_DATA_EVENT_TYPES[1:])
        checkpoint_result = projector.checkpoint_plus_tail_replay(stored, tail)
        assert checkpoint_result.succeeded
        assert checkpoint_result == owner.replay(checkpoint_at=2)
        assert checkpoint_result.source_revision_vector == {
            owner.dataset_stream_id(dataset_ref=active.dataset_ref): 2,
            owner.dataset_stream_id(dataset_ref=removed.dataset_ref): 2,
        }
        authority_view = owner.view_for(dataset_ref=active.dataset_ref, reader_scope="authority", expected_dataset_revision=2)
        assert authority_view.view is not None
        assert authority_view.view.digest == "sha256:dataset:corrected"
        assert authority_view.view.source_event_refs == (
            registrations[0].committed_event_ids[0], terminal[0].committed_event_ids[0],
        )
        assert authority_view.view.source_revision_vector == {owner.dataset_stream_id(dataset_ref=active.dataset_ref): 2}
        revoked = owner.view_for(dataset_ref=removed.dataset_ref, reader_scope="authority")
        assert revoked.error_code == "reference_dataset_revoked"
        before_deletion = store.export_snapshot()
        assert before_deletion["projection_checkpoints"] == [checkpoint.model_dump(mode="json")]

    with closing(sqlite3.connect(path)) as db, db:
        deleted = db.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint.checkpoint_id,))
        assert deleted.rowcount == 1

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        owner = ReferenceDataAuthority(store=store, authority_secrets=signer)
        assert store.get_projection_checkpoint(checkpoint.checkpoint_id) is None
        assert owner.replay() == checkpoint_result
        assert owner.view_for(dataset_ref=active.dataset_ref, reader_scope="authority", expected_dataset_revision=2) == authority_view
        assert owner.view_for(dataset_ref=removed.dataset_ref, reader_scope="authority") == revoked
        denied = owner.view_for(dataset_ref=active.dataset_ref, reader_scope="creator")
        assert denied.error_code == "reference_dataset_scope_denied"
        for request, original in zip(requests, registrations + terminal, strict=True):
            assert owner.submit_signed_command(receipt=request) == original.model_copy(
                update={"idempotency_status": "duplicate_replayed"},
            )
        assert store.export_snapshot() == {**before_deletion, "projection_checkpoints": []}


def test_reference_data_rejects_unsupported_schema_after_sqlite_reopen(tmp_path):
    path = tmp_path / "reference-data-schema.sqlite"
    registry = create_stormnight_event_schema_registry()
    signer = {"authority:reference_data:fixture": "reference-data-signing-secret-for-tests-32"}
    record = _record()
    unaffected = record.model_copy(update={"dataset_ref": "dataset:unaffected:1"})
    register_unaffected = _signed_command(command_type="reference_data.register", record=unaffected)
    register = _signed_command(command_type="information.register_dataset", record=record)
    correct = _signed_command(
        command_type="reference_data.correct", expected_revision=1,
        record=record.model_copy(update={"digest": "sha256:dataset:corrected"}),
    )

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        authority = ReferenceDataAuthority(store=store, authority_secrets=signer)
        initial = authority.submit_signed_command(receipt=register)
        terminal = authority.submit_signed_command(receipt=correct)
        assert initial.committed and terminal.committed
        assert authority.submit_signed_command(receipt=register_unaffected).committed
        unaffected_before = authority.view_for(dataset_ref=unaffected.dataset_ref, reader_scope="authority")
        assert unaffected_before.accepted
        assert authority.replay(checkpoint_at=1) == authority.replay()
        assert authority.view_for(dataset_ref=record.dataset_ref, reader_scope="authority").accepted

    event_id, = terminal.committed_event_ids
    with closing(sqlite3.connect(path)) as db, db:
        encoded, = db.execute(
            "SELECT COALESCE(full_value, value) FROM events WHERE event_id = ?", (event_id,),
        ).fetchone()
        event = json.loads(decode_durable_json(encoded))
        event["schema_version"] = 99
        assert db.execute(
            "UPDATE events SET full_value = ? WHERE event_id = ?", (json.dumps(event), event_id),
        ).rowcount == 1

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as store:
        authority = ReferenceDataAuthority(store=store, authority_secrets=signer)
        before = store.export_snapshot()
        for checkpoint_at in (None, 1, 2):
            replay = authority.replay(checkpoint_at=checkpoint_at)
            assert not replay.succeeded and replay.failure is not None
            assert replay.failure.error_code == "upcaster_chain_missing"
        view = authority.view_for(dataset_ref=record.dataset_ref, reader_scope="authority")
        assert not view.accepted and view.error_code == "reference_dataset_event_schema_unsupported"
        assert authority.view_for(dataset_ref=unaffected.dataset_ref, reader_scope="authority") == unaffected_before
        revoke = _signed_command(
            command_type="reference_data.revoke", expected_revision=2, dataset_ref=record.dataset_ref,
        )
        rejected = authority.submit_signed_command(receipt=revoke)
        assert not rejected.committed and rejected.failure is not None
        assert rejected.failure.error_code == "reference_dataset_event_schema_unsupported"
        retried = authority.submit_signed_command(receipt=register)
        assert retried == initial.model_copy(update={"idempotency_status": "duplicate_replayed"})
        invalid_retry = authority.submit_signed_command(receipt=correct)
        assert not invalid_retry.committed and invalid_retry.failure is not None
        assert invalid_retry.failure.error_code == "reference_data_replay_transaction_mismatch"
        assert store.export_snapshot() == before


def test_inf4z_reference_dataset_register_appends_authority_outbox() -> None:
    store = GameplayEventStore()
    registered = ReferenceDataAuthority(store=store).register(envelope=_envelope(command_id="reference:register"), record=_record())

    assert registered.committed is True
    assert registered.resulting_stream_revisions == {ReferenceDataAuthority.dataset_stream_id(dataset_ref="dataset:prices:1"): 1}
    assert [event.event_type for event in store.read_events()] == ["gameplay.reference_data.dataset_registered"]
    assert [entry.topic for entry in store.list_outbox()] == ["world.reference_data.scoped_projection"]
    assert store.list_outbox()[0].audience == "authority_only"
    assert "license_ref" not in store.list_outbox()[0].payload_projection


def test_inf4z_reference_dataset_correction_advances_view_revision_and_outbox() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    owner.register(envelope=_envelope(command_id="reference:register"), record=_record())
    corrected = owner.correct(envelope=_envelope(command_id="reference:correct", expected_revision=1), record=_record().model_copy(update={"digest": "sha256:dataset:corrected"}))
    view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority", expected_dataset_revision=2)

    assert corrected.committed is True
    assert corrected.resulting_stream_revisions == {ReferenceDataAuthority.dataset_stream_id(dataset_ref="dataset:prices:1"): 2}
    assert view.accepted and view.view is not None
    assert view.view.digest == "sha256:dataset:corrected"
    assert view.view.source_revision_vector == {ReferenceDataAuthority.dataset_stream_id(dataset_ref="dataset:prices:1"): 2}
    assert [entry.payload_projection["event_type"] for entry in store.list_outbox()] == ["gameplay.reference_data.dataset_registered", "gameplay.reference_data.dataset_corrected"]


def test_inf4z_reference_data_owner_mismatch_is_zero_write() -> None:
    store = GameplayEventStore()
    rejected = ReferenceDataAuthority(store=store).register(
        envelope=_envelope(command_id="reference:wrong-owner").model_copy(update={"principal_ref": "creator:tool"}),
        record=_record(),
    )

    assert rejected.committed is False
    assert rejected.failure is not None
    assert rejected.failure.error_code == "reference_data_authority_required"
    assert store.read_events() == []
    assert store.list_outbox() == []


def test_inf4z_reference_data_revision_conflict_is_zero_write() -> None:
    store = GameplayEventStore()
    rejected = ReferenceDataAuthority(store=store).register(
        envelope=_envelope(command_id="reference:stale", expected_revision=1), record=_record()
    )

    assert rejected.committed is False
    assert rejected.failure is not None
    assert rejected.failure.error_code == "revision_conflict"
    assert store.read_events() == []
    assert store.list_outbox() == []


def test_inf4z_reference_data_duplicate_and_changed_duplicate_are_distinct() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    envelope = _envelope(command_id="reference:duplicate")
    first = owner.register(envelope=envelope, record=_record())
    duplicate = owner.register(envelope=envelope, record=_record())
    changed = owner.register(envelope=envelope, record=_record().model_copy(update={"digest": "sha256:changed"}))

    assert first.committed is True
    assert duplicate.committed is True
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert changed.committed is False
    assert changed.failure is not None
    assert changed.failure.error_code == "idempotency_key_reused"
    assert len(store.read_events()) == 1
    assert len(store.list_outbox()) == 1


def test_inf4z_reference_dataset_view_scope_and_preview_scope_are_zero_write() -> None:
    store = GameplayEventStore()
    owner = ReferenceDataAuthority(store=store)
    owner.register(envelope=_envelope(command_id="reference:register"), record=_record())
    denied_view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="creator")
    authority_view = owner.view_for(dataset_ref="dataset:prices:1", reader_scope="authority")
    assert authority_view.view is not None
    frozen = FrozenReferenceDatasetInput.freeze(view=authority_view.view)
    denied_preview = BranchPreviewAuthority(store=store, registry=CharacterProfileRegistry.from_directory(PROFILE_DIR)).preview_authorized(
        request=_request().model_copy(update={"privacy_scope": "public"}),
        dataset_input=frozen,
        calibration=CalibrationInput(calibration_ref="calibration:licensed", dataset_ref="dataset:prices:1", parameter_mapping_revision="map:1", world_revision="world:1", ruleset_revision="rules:1", privacy_scope="creator_debug"),
        family_inputs=(), candidates=(), mode=_mode(),
    )

    assert denied_view.accepted is False
    assert denied_view.error_code == "reference_dataset_scope_denied"
    assert denied_preview.accepted is False
    assert denied_preview.error_code == "dataset_scope_denied"
    assert len(store.read_events()) == 1
    assert len(store.list_outbox()) == 1


@pytest.mark.parametrize("event_type", REFERENCE_DATA_EVENT_TYPES)
def test_reference_data_schema_event_is_discovered_and_projected(event_type: str) -> None:
    scope = HeavenlyGraphScope(world_id="world:reference-data", session_id="session:reference-data", story_branch_id="branch:main")
    graph = InMemoryHeavenlyGraphAdapter()
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: scope)
    bus = InMemoryAuthorityEventBus()
    bus.subscribe(event_type, projector.project)
    event = AuthorityEvent(
        event_id=f"event:{event_type}",
        event_type=event_type,
        producer_ts=1,
        room_id="room:reference-data",
        scene_id="scene:reference-data",
        zone_id="zone:reference-data",
        source=AuthorityEventSource(layer="L2", system="reference_data"),
        routing=AuthorityEventRouting(audience_mode="room", routing_mode="event_type", target_ids=[]),
        priority="p1",
        durability="replayable",
        causation_id="cause:reference-data",
        correlation_id="corr:reference-data",
        payload={"dataset_ref": "dataset:prices:1", "source_revision_vector": {"dataset:prices:1": 1}},
    )

    assert event_type in FACT_TYPE_REGISTRY.event_types()
    fact_type = FACT_TYPE_REGISTRY.from_event_type(event_type)
    assert fact_type is not None
    assert FACT_TYPE_REGISTRY.domain_for(fact_type) == "reference_data"
    bus.publish(event)

    nodes = graph.query_nodes(HeavenlyNodeQuery(scope=scope, valid_at=1, node_types=["causal_event"]))
    assert len(nodes) == 1
    assert nodes[0].attributes["event_type"] == event_type


def test_reference_data_durable_writes_keep_scoped_topic_after_reopen(tmp_path):
    path = tmp_path / "reference-data.sqlite3"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        owner = ReferenceDataAuthority(store=store)
        record = _record()
        registered = owner.register(envelope=_envelope(command_id="reference:register"), record=record)
        assert registered.committed, registered.failure
        corrected = owner.correct(
            envelope=_envelope(command_id="reference:correct", expected_revision=1),
            record=record.model_copy(update={"digest": "sha256:dataset:updated"}),
        )
        assert corrected.committed, corrected.failure
        revoked = owner.revoke(
            envelope=_envelope(command_id="reference:revoke", expected_revision=2),
            dataset_ref=record.dataset_ref,
        )
        assert revoked.committed, revoked.failure
        event_ids = [result.committed_event_ids[0] for result in (registered, corrected, revoked)]
    finally:
        store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        events = reopened.read_events()
        assert [event.event_id for event in events] == event_ids
        assert [event.event_type for event in events] == list(REFERENCE_DATA_EVENT_TYPES)
        assert [event.stream_revision for event in events] == [1, 2, 3]
        assert all(event.visibility_policy == "authority_only" for event in events)
        scoped_frames = []
        canonical_frames = []
        bus = InMemoryAuthorityEventBus()
        bus.subscribe("world.reference_data.scoped_projection", scoped_frames.append)
        for event_type in REFERENCE_DATA_EVENT_TYPES:
            bus.subscribe(event_type, canonical_frames.append)

        dispatcher = GameplayOutboxDispatcher(store=reopened, bus=bus)
        dispatched = dispatcher.dispatch_pending()
        assert dispatched.published_count == 3 and dispatched.failed_count == 0
        assert [event.event_id for event in scoped_frames] == event_ids
        assert all(frame.routing.audience_mode == "authority_only" for frame in scoped_frames)
        assert not canonical_frames
        assert dispatcher.dispatch_pending().published_count == 0
    finally:
        reopened.close()
