from contextlib import closing
from hashlib import sha256
import json
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, decode_durable_json, encode_durable_json
from app.gameplay.government_treasury_runtime import GovernmentTreasuryCollectorAuthority
from test_infra_economy_tax_payment_owner_admission import _seed_current_tax_obligation


REQUEST = dict(
    command_id="command:tax-payment:collector-admit",
    jurisdiction_ref="jurisdiction:harbor-city",
    currency_ref="currency:local",
    collector_account_ref="account:treasury:harbor-city",
    collector_owner_ref="government:harbor-city",
    idempotency_key="idem:tax-payment:collector-admit",
    causation_id="cause:tax-payment:collector-admit",
    correlation_id="corr:tax-payment:collector-admit",
    expected_revision=0,
)


@pytest.mark.parametrize("field", ["intact", "command_id", "global_sequence_range", "committed_event_ids"])
def test_treasury_collector_validates_sqlite_reopened_receipt(tmp_path, field):
    path = tmp_path / "treasury.sqlite3"
    with closing(DurableGameplayEventStore(path)) as store:
        _, _, authority, *_ = _seed_current_tax_obligation(admit_collector=False, store=store)
        original = authority.admit_collector_account(**REQUEST)
        assert original.committed
        transaction = store.get_transaction(original.transaction_id)
        event = store.get_event(original.committed_event_ids[0])
        expected_digest = sha256(
            json.dumps({key: value for key, value in REQUEST.items() if key != "idempotency_key"}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        ).hexdigest()
        assert transaction.idempotency_record.payload_digest == expected_digest
        assert transaction.idempotency_record.principal_ref == "actor_gameplay.government_treasury_collector"
        assert event.visibility_policy == "authority_only"
        assert list(store.list_outbox())[-1].audience == "authority:government_treasury"
    if field != "intact":
        with closing(sqlite3.connect(path)) as connection, connection:
            raw, = connection.execute("SELECT result FROM transactions WHERE transaction_id=?", (original.transaction_id,)).fetchone()
            altered = json.loads(decode_durable_json(raw))
            if field == "command_id":
                altered[field] = "command:unrelated"
            elif field == "global_sequence_range":
                altered[field] = [position + 1 for position in altered[field]]
            else:
                altered[field].append("event:missing")
            assert connection.execute("UPDATE transactions SET result=? WHERE transaction_id=?",
                                      (encode_durable_json(json.dumps(altered)), original.transaction_id)).rowcount == 1
    with closing(DurableGameplayEventStore(path)) as store:
        before = store.export_snapshot()
        actual = GovernmentTreasuryCollectorAuthority(store=store).admit_collector_account(**REQUEST)
        if field == "intact":
            assert actual == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not actual.committed
            expected = ("treasury_collector_replay_event_count_mismatch" if field == "committed_event_ids"
                        else "treasury_collector_replay_transaction_mismatch")
            assert actual.failure.error_code == expected
        assert store.export_snapshot() == before



@pytest.mark.parametrize("damage", [False, True], ids=["intact", "damaged"])
def test_treasury_collector_validates_duplicate_discovered_during_append(tmp_path, monkeypatch, damage):
    path = tmp_path / "treasury.sqlite3"
    with closing(DurableGameplayEventStore(path)) as reader, closing(DurableGameplayEventStore(path)) as writer:
        _, _, authority, *_ = _seed_current_tax_obligation(admit_collector=False, store=reader)
        original_append = reader.append_batch
        committed = before = None

        def competing_commit(batch):
            nonlocal committed, before
            committed = GovernmentTreasuryCollectorAuthority(store=writer).admit_collector_account(**REQUEST)
            assert committed.committed
            if damage:
                with closing(sqlite3.connect(path)) as connection, connection:
                    raw, = connection.execute(
                        "SELECT result FROM transactions WHERE transaction_id=?", (committed.transaction_id,),
                    ).fetchone()
                    altered = json.loads(decode_durable_json(raw))
                    altered["global_sequence_range"] = [position + 1 for position in altered["global_sequence_range"]]
                    assert connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(json.dumps(altered)), committed.transaction_id),
                    ).rowcount == 1
            before = writer.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(reader, "append_batch", competing_commit)
        actual = authority.admit_collector_account(**REQUEST)
        assert committed is not None
        if damage:
            assert not actual.committed
            assert actual.failure.error_code == "treasury_collector_replay_transaction_mismatch"
        else:
            assert actual == committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert reader.export_snapshot() == before
