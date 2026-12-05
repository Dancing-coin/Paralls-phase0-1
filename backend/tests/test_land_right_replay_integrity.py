"""R2 checks on real, test-owned LandRight receipts and committed events."""

import json
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, decode_durable_json
from app.gameplay.land_right_runtime import LandRightRuntimeError
from g3_credential_fixture import command, setup_reference
from test_land_right_read_snapshot import authority, revoke, transfer


@pytest.fixture
def committed():
    store, registry, chain = setup_reference()
    assert chain.execute("issue_credential", **command("issue_credential")).committed
    service = authority(store, registry)
    receipt = transfer(service)
    assert receipt.committed
    return store, service, receipt


@pytest.mark.parametrize("damage", [
    "uncommitted", "receipt_command", "receipt_transaction", "transaction_missing",
    "transaction_command", "transaction_principal", "transaction_key", "transaction_digest",
    "event_changed", "event_type", "sequence", "revisions",
])
def test_replay_rejects_transaction_mismatch_without_writes(committed, damage):
    store, service, receipt = committed
    receipt_changes = {
        "uncommitted": {"committed": False},
        "receipt_command": {"command_id": "cmd:wrong"},
        "receipt_transaction": {"transaction_id": "tx:wrong"},
        "sequence": {"global_sequence_range": (1, 1)},
        "revisions": {"resulting_stream_revisions": {}},
    }
    index = next(i for i, batch in enumerate(store._transactions)
                 if batch.transaction_id == receipt.transaction_id)
    batch = store._transactions[index]
    if damage in receipt_changes:
        store._idempotency_results[(service._PRINCIPAL, "key:cmd:snapshot:transfer")] = (
            receipt.model_copy(update=receipt_changes[damage], deep=True)
        )
    elif damage == "transaction_missing":
        del store._transaction_results[receipt.transaction_id]
    elif damage == "transaction_command":
        store._transactions[index] = batch.model_copy(update={"command_id": "cmd:wrong"}, deep=True)
    elif damage.startswith("transaction_"):
        field = {"transaction_principal": "principal_ref", "transaction_key": "idempotency_key",
                 "transaction_digest": "payload_digest"}[damage]
        record = batch.idempotency_record.model_copy(update={field: "wrong"}, deep=True)
        store._transactions[index] = batch.model_copy(update={"idempotency_record": record}, deep=True)
    else:
        event_id = receipt.committed_event_ids[0]
        event = store._events_by_id[event_id]
        changes = {"payload": event.payload | {"to_holder_ref": "actor:wrong"}}
        if damage == "event_type":
            changes = {"event_type": "gameplay.ownership.right_revoked"}
        changed = event.model_copy(update=changes, deep=True)
        store._events_by_id[event_id] = changed
        if damage == "event_type":
            store._transactions[index] = batch.model_copy(update={"events": [changed]}, deep=True)
    before = store.export_snapshot()
    with pytest.raises(LandRightRuntimeError, match="^land_right_replay_transaction_mismatch$"):
        transfer(service)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("damage", ["empty", "extra", "duplicate", "transaction_count"])
def test_replay_rejects_event_count_mismatch_without_writes(committed, damage):
    store, service, receipt = committed
    if damage == "transaction_count":
        index = next(i for i, batch in enumerate(store._transactions)
                     if batch.transaction_id == receipt.transaction_id)
        batch = store._transactions[index]
        store._transactions[index] = batch.model_copy(update={"events": []}, deep=True)
    else:
        ids = {
            "empty": [], "extra": receipt.committed_event_ids + ["evt:extra"],
            "duplicate": receipt.committed_event_ids * 2,
        }[damage]
        store._idempotency_results[(service._PRINCIPAL, "key:cmd:snapshot:transfer")] = (
            receipt.model_copy(update={"committed_event_ids": ids}, deep=True)
        )
    before = store.export_snapshot()
    with pytest.raises(LandRightRuntimeError, match="^land_right_replay_event_count_mismatch$"):
        transfer(service)
    assert store.export_snapshot() == before


def test_replay_rejects_missing_event_without_writes(committed):
    store, service, receipt = committed
    del store._events_by_id[receipt.committed_event_ids[0]]
    before = store.export_snapshot()
    with pytest.raises(LandRightRuntimeError, match="^land_right_replay_event_missing$"):
        transfer(service)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("damage", ["healthy", "receipt_command", "empty", "missing_event"])
def test_durable_reopen_validates_original_receipt_after_revocation(tmp_path, damage):
    path = tmp_path / "replay.sqlite"
    store = DurableGameplayEventStore(path)
    try:
        _, registry, chain = setup_reference(store=store)
        assert chain.execute("issue_credential", **command("issue_credential")).committed
        first = transfer(authority(store, registry))
        assert first.committed
        assert revoke(chain).committed
    finally:
        store.close()
    if damage != "healthy":
        with sqlite3.connect(path) as connection:
            if damage == "missing_event":
                connection.execute("DELETE FROM events WHERE event_id=?", (first.committed_event_ids[0],))
            else:
                # Replace only this test's persisted receipt, preserving the real batch.
                value = json.loads(decode_durable_json(connection.execute(
                    "SELECT result FROM transactions WHERE transaction_id=?", (first.transaction_id,),
                ).fetchone()[0]))
                if damage == "empty":
                    value["committed_event_ids"] = []
                else:
                    value["command_id"] = "cmd:wrong"
                connection.execute("UPDATE transactions SET result=? WHERE transaction_id=?",
                                   (json.dumps(value), first.transaction_id))
    store = DurableGameplayEventStore(path)
    try:
        before = store.export_snapshot()
        service = authority(store, registry)
        if damage == "healthy":
            replay = transfer(service)
            assert replay == first.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
        else:
            code = {"receipt_command": "transaction_mismatch", "empty": "event_count_mismatch",
                    "missing_event": "event_missing"}[damage]
            with pytest.raises(LandRightRuntimeError, match=f"^land_right_replay_{code}$"):
                transfer(service)
        assert store.export_snapshot() == before
    finally:
        store.close()
