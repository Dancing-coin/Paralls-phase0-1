from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, decode_durable_json, encode_durable_json
from app.gameplay.prediction_authority import PredictionAuthority
from test_world_prediction import _owner_receipt


def _change_receipt(path, receipt, field):
    with closing(sqlite3.connect(path)) as connection, connection:
        (raw,) = connection.execute(
            "SELECT result FROM transactions WHERE transaction_id=?", (receipt.transaction_id,)
        ).fetchone()
        altered = json.loads(decode_durable_json(raw))
        if field == "command_id":
            altered["command_id"] = "command:unrelated"
        elif field == "global_sequence_range":
            first, last = altered["global_sequence_range"]
            altered["global_sequence_range"] = [first + 1, last + 1]
        else:
            altered["resulting_stream_revisions"] = {
                stream: revision + 1 for stream, revision in altered["resulting_stream_revisions"].items()
            }
        assert connection.execute(
            "UPDATE transactions SET result=? WHERE transaction_id=?",
            (encode_durable_json(json.dumps(altered)), receipt.transaction_id),
        ).rowcount == 1


OPEN = dict(prediction_id="pred:r2", command_id="equip:1", actor_ref="actor:1",
            operation="equipment_overlay", idempotency_key="prediction:open")
CONFIRM = dict(prediction_id="pred:r2", idempotency_key="prediction:confirm",
               owner_principal="actor_gameplay.equipment_domain", owner_idempotency_key="equip:1")


@pytest.mark.parametrize("operation", ["open", "confirm", "reject", "revoke", "expire"])
@pytest.mark.parametrize("receipt_field", ["intact", "command_id", "global_sequence_range"])
def test_prediction_lifecycle_validates_reopened_receipt(tmp_path, operation, receipt_field):
    path = tmp_path / "prediction.sqlite3"
    with closing(DurableGameplayEventStore(path)) as store:
        authority = PredictionAuthority(store=store)
        opened = authority.open(**OPEN)
        assert opened.committed
        if operation == "open":
            args = OPEN
            receipt = opened
        elif operation == "confirm":
            assert _owner_receipt(store).committed
            args = CONFIRM
            receipt = authority.confirm(**args)
        else:
            args = dict(prediction_id=OPEN["prediction_id"], idempotency_key=f"prediction:{operation}",
                        reason="test:terminal")
            receipt = getattr(authority, operation)(**args)
        assert receipt.committed
    if receipt_field != "intact":
        _change_receipt(path, receipt, receipt_field)
    with closing(DurableGameplayEventStore(path)) as store:
        before = store.export_snapshot()
        result = getattr(PredictionAuthority(store=store), operation)(**args)
        if receipt_field == "intact":
            assert result == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not result.committed
            assert result.failure is not None
            assert result.failure.error_code == "prediction_replay_receipt_invalid"
        assert store.export_snapshot() == before


@pytest.mark.parametrize("confirmed", [False, True])
@pytest.mark.parametrize("receipt_field", ["intact", "command_id", "global_sequence_range", "resulting_stream_revisions", "idempotency_key"])
def test_prediction_validates_reopened_linked_equipment_receipt_positions(tmp_path, confirmed, receipt_field):
    path = tmp_path / "prediction.sqlite3"
    with closing(DurableGameplayEventStore(path)) as store:
        authority = PredictionAuthority(store=store)
        assert authority.open(**OPEN).committed
        owner = _owner_receipt(store)
        assert owner.committed
        if confirmed:
            original = authority.confirm(**CONFIRM)
            assert original.committed
    if receipt_field == "idempotency_key":
        with closing(sqlite3.connect(path)) as connection, connection:
            raw, = connection.execute(
                "SELECT batch FROM transactions WHERE transaction_id=?", (owner.transaction_id,)
            ).fetchone()
            batch = json.loads(decode_durable_json(raw))
            batch["idempotency_record"]["idempotency_key"] = "equip:other"
            assert connection.execute(
                "UPDATE transactions SET batch=? WHERE transaction_id=?",
                (encode_durable_json(json.dumps(batch)), owner.transaction_id),
            ).rowcount == 1
    elif receipt_field != "intact":
        _change_receipt(path, owner, receipt_field)
    with closing(DurableGameplayEventStore(path)) as store:
        authority = PredictionAuthority(store=store)
        before = store.export_snapshot()
        result = authority.confirm(**CONFIRM)
        if receipt_field == "intact":
            assert result.committed
            state = authority.state(OPEN["prediction_id"])
            assert state.owner_transaction_id == owner.transaction_id
            assert state.owner_event_ids == tuple(owner.committed_event_ids)
            assert state.owner_idempotency_key == CONFIRM["owner_idempotency_key"]
            assert state == authority.replay(OPEN["prediction_id"], checkpoint_at=1)
            if confirmed:
                assert result == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
                assert store.export_snapshot() == before
        else:
            assert not result.committed
            assert result.failure is not None
            assert result.failure.error_code == "prediction_owner_receipt_invalid"
            assert store.export_snapshot() == before
