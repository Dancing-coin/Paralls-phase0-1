import hashlib
import hmac
import importlib
import json
import sqlite3
from contextlib import closing

import pytest

from app.gameplay.event_store import (
    DurableGameplayEventStore,
    GameplayEventStore,
    decode_durable_json,
    encode_durable_json,
)
from app.gameplay.settlement_plan import build_atomic_event_batch
from test_street_combat_authority import attempt


_SECRET = "test-physics-runtime-shared-secret-material"
_AUTHORITY = "physics-runtime:street-server"


def _api():
    assert importlib.util.find_spec("app.gameplay.physics_contact_receipt"), (
        "authenticated physics contact receipt verifier is missing"
    )
    return importlib.import_module("app.gameplay.physics_contact_receipt")


def _signed_receipt(action_attempt, *, secret=_SECRET, **changes):
    api = _api()
    fields = dict(
        authority_ref=_AUTHORITY,
        actor_ref=action_attempt.actor_ref,
        target_ref=action_attempt.target_refs[0],
        connection_epoch=action_attempt.connection_epoch,
        attempt_id=action_attempt.attempt_id,
        physics_tick=action_attempt.physics_tick,
        target_incarnation_ref="character:char_a@1",
        action_descriptor_digest=action_attempt.action_descriptor_digest,
        attempt_payload_digest=action_attempt.payload_digest,
        contact_source_digest="sha256:" + "a" * 64,
    ) | changes
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    fields["signature"] = hmac.new(secret.encode(), canonical, hashlib.sha256).hexdigest()
    return api.PhysicsContactReceipt.model_validate(fields)


def test_physics_contact_receipt_verifies_authenticated_source_and_frozen_attempt_pins():
    action_attempt = attempt("receipt-valid", actor="street_bandage", target="char_a")
    receipt = _signed_receipt(action_attempt)
    verifier = _api().PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET})

    verified = verifier.verify(
        receipt,
        attempt=action_attempt,
        target_incarnation_ref="character:char_a@1",
    )

    assert verified is not None
    assert verified.authority_ref == _AUTHORITY
    assert verified.receipt_digest.startswith("sha256:")
    assert verified.attempt_id == action_attempt.attempt_id


@pytest.mark.parametrize(
    "receipt_changes,target_incarnation_ref",
    [
        ({"connection_epoch": 99}, "character:char_a@1"),
        ({"physics_tick": 99}, "character:char_a@1"),
        ({"attempt_payload_digest": "sha256:" + "b" * 64}, "character:char_a@1"),
        ({"action_descriptor_digest": "sha256:" + "c" * 64}, "character:char_a@1"),
        ({}, "character:char_a@2"),
    ],
)
def test_physics_contact_receipt_rejects_mismatched_frozen_pins(
    receipt_changes, target_incarnation_ref
):
    action_attempt = attempt("receipt-mismatch", actor="street_bandage", target="char_a")
    receipt = _signed_receipt(action_attempt, **receipt_changes)
    verifier = _api().PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET})

    assert verifier.verify(
        receipt,
        attempt=action_attempt,
        target_incarnation_ref=target_incarnation_ref,
    ) is None


def test_physics_contact_receipt_rejects_untrusted_authority_and_invalid_signature():
    action_attempt = attempt("receipt-untrusted", actor="street_bandage", target="char_a")
    receipt = _signed_receipt(action_attempt)

    api = _api()
    assert api.PhysicsContactReceiptVerifier({}).verify(
        receipt, attempt=action_attempt, target_incarnation_ref="character:char_a@1"
    ) is None

    invalid_signature = receipt.model_copy(update={"signature": "0" * 64})
    assert api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET}).verify(
        invalid_signature,
        attempt=action_attempt,
        target_incarnation_ref="character:char_a@1",
    ) is None


def test_physics_contact_receipt_rejects_malformed_source_digest():
    action_attempt = attempt("receipt-digest", actor="street_bandage", target="char_a")

    with pytest.raises(ValueError):
        _signed_receipt(action_attempt, contact_source_digest="client-contact")


def test_physics_contact_receipt_authority_persists_once_and_replays_exact_receipt(tmp_path):
    api = _api()
    action_attempt = attempt("receipt-durable", actor="street_bandage", target="char_a")
    receipt = _signed_receipt(action_attempt)
    path = tmp_path / "physics-contact.db"
    store = DurableGameplayEventStore(path)
    authority = api.PhysicsContactReceiptAuthority(
        store=store,
        verifier=api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET}),
    )

    first = authority.record(
        receipt, attempt=action_attempt, target_incarnation_ref="character:char_a@1"
    )
    replay = authority.record(
        receipt, attempt=action_attempt, target_incarnation_ref="character:char_a@1"
    )

    assert first.committed is True
    assert replay.committed is True
    assert replay.idempotency_status == "duplicate_replayed"
    assert len(store.read_events()) == 1
    store.close()

    reopened = DurableGameplayEventStore(path)
    recovered = api.PhysicsContactReceiptAuthority(
        store=reopened,
        verifier=api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET}),
    ).receipt_for_attempt(action_attempt)
    assert recovered == receipt
    assert len(reopened.read_events()) == 1
    reopened.close()


def test_physics_contact_receipt_authority_rejects_changed_or_unauthenticated_attempt_without_writes():
    api = _api()
    action_attempt = attempt("receipt-conflict", actor="street_bandage", target="char_a")
    store = GameplayEventStore()
    verifier = api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET})
    authority = api.PhysicsContactReceiptAuthority(store=store, verifier=verifier)
    original = _signed_receipt(action_attempt)
    changed = _signed_receipt(
        action_attempt, contact_source_digest="sha256:" + "b" * 64
    )

    assert authority.record(
        original, attempt=action_attempt, target_incarnation_ref="character:char_a@1"
    ).committed is True
    conflict = authority.record(
        changed, attempt=action_attempt, target_incarnation_ref="character:char_a@1"
    )
    unauthenticated = api.PhysicsContactReceiptAuthority(
        store=store, verifier=api.PhysicsContactReceiptVerifier({})
    ).record(original, attempt=action_attempt, target_incarnation_ref="character:char_a@1")

    assert conflict.committed is False
    assert conflict.failure.error_code == "contact_attempt_receipt_conflict"
    assert unauthenticated.committed is False
    assert unauthenticated.failure.error_code == "contact_receipt_unverified"
    assert len(store.read_events()) == 1


@pytest.mark.parametrize("damage", [None, "global_sequence", "stream_revision", "other_transaction"])
def test_physics_contact_exact_retry_validates_durable_receipt(tmp_path, damage):
    api = _api()
    action_attempt = attempt("receipt-reopen", actor="street_bandage", target="char_a")
    signed = _signed_receipt(action_attempt)
    verifier = api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET})
    request = dict(attempt=action_attempt, target_incarnation_ref="character:char_a@1")
    path = tmp_path / "physics-contact.sqlite"

    with closing(DurableGameplayEventStore(path)) as store:
        authority = api.PhysicsContactReceiptAuthority(store=store, verifier=verifier)
        original = authority.record(signed, **request)
        assert original.committed
        if damage == "other_transaction":
            original_event = store.get_event(original.committed_event_ids[0])
            unrelated = store.append_batch(build_atomic_event_batch(
                command_id="different-contact-command",
                principal_ref=api.PHYSICS_CONTACT_RECEIPT_PRINCIPAL,
                stream_id="gameplay:combat:physics-contact:other",
                expected_revision=0,
                event_specs=((original_event.event_type, original_event.payload),),
                idempotency_key="contact:other",
                causation_id=original_event.causation_id,
                correlation_id=original_event.correlation_id,
            ))
            assert unrelated.committed
            assert unrelated.committed_event_ids != original.committed_event_ids

    if damage is not None:
        with closing(sqlite3.connect(path)) as connection, connection:
            raw = connection.execute(
                "SELECT result FROM transactions WHERE transaction_id=?", (original.transaction_id,),
            ).fetchone()[0]
            modified = json.loads(decode_durable_json(raw))
            if damage == "global_sequence":
                modified["global_sequence_range"] = [2, 2]
            elif damage == "stream_revision":
                modified["resulting_stream_revisions"] = {
                    stream: revision + 1 for stream, revision in original.resulting_stream_revisions.items()
                }
            else:
                modified = unrelated.model_dump(mode="json")
            connection.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (encode_durable_json(json.dumps(modified)), original.transaction_id),
            )

    with closing(DurableGameplayEventStore(path)) as reopened:
        authority = api.PhysicsContactReceiptAuthority(store=reopened, verifier=verifier)
        before = reopened.export_snapshot()
        replay = authority.record(signed, **request)
        assert reopened.export_snapshot() == before
        if damage is None:
            assert replay == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not replay.committed, replay
            assert replay.failure is not None
            assert replay.failure.error_code == "contact_attempt_receipt_conflict"


@pytest.mark.parametrize("damage", [False, True], ids=["intact", "invalid-position"])
def test_physics_contact_append_time_duplicate_receipt(tmp_path, monkeypatch, damage):
    api = _api()
    action = attempt("receipt-race", actor="street_bandage", target="char_a")
    signed = _signed_receipt(action)
    verifier = api.PhysicsContactReceiptVerifier({_AUTHORITY: _SECRET})
    args = dict(attempt=action, target_incarnation_ref="character:char_a@1")
    path = tmp_path / "contact.sqlite"

    def record(store):
        return api.PhysicsContactReceiptAuthority(store=store, verifier=verifier).record(signed, **args)

    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        original_append = first.append_batch

        original = None
        durable_snapshot = None

        def commit_from_second_connection(batch):
            nonlocal original, durable_snapshot
            original = record(second)
            assert original.committed
            if damage:
                with closing(sqlite3.connect(path)) as connection, connection:
                    broken = original.model_copy(update={"global_sequence_range": (2, 2)})
                    connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(broken.model_dump_json()), original.transaction_id),
                    )
            durable_snapshot = second.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(first, "append_batch", commit_from_second_connection)
        during_race = record(first)
        assert original is not None
        assert first.export_snapshot() == durable_snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        after_reopen = record(reopened)
        assert len(reopened.read_events()) == 1
        assert reopened.export_snapshot() == durable_snapshot
        if damage:
            assert not after_reopen.committed
            assert after_reopen.failure.error_code == "contact_attempt_receipt_conflict"
            assert not during_race.committed, during_race
            assert during_race.failure.error_code == after_reopen.failure.error_code
        else:
            expected = original.model_copy(update={"idempotency_status": "duplicate_replayed"})
            assert after_reopen == during_race == expected
