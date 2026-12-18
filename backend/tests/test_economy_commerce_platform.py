from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.economy_commerce_platform import EconomyCommerceAuthority, EconomyCommerceProjector, EconomyCommerceRuntimeError
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore, decode_durable_json, encode_durable_json


def test_delivery_settlement_and_labor_period_are_owner_bound_and_replayable():
    store = GameplayEventStore()
    authority = EconomyCommerceAuthority(store=store)
    assert authority.record_delivery_settlement(command_id="cmd:d", idempotency_key="idem:d", settlement_ref="settlement:d", commitment_ref="commit:1", policy_revision="policy:delivery@1", expected_revision=0, causation_id="cause", correlation_id="corr").committed
    assert authority.record_labor_period(command_id="cmd:l", idempotency_key="idem:l", period_ref="period:1", organization_ref="organization:bakery", payroll_amount_minor=10, policy_revision="policy:payroll@1", expected_revision=0, causation_id="cause", correlation_id="corr").committed
    projector = EconomyCommerceProjector()
    full = projector.rebuild(store.read_events())
    checkpoint = projector.rebuild(store.read_events()[:1])
    tail = projector.rebuild(store.read_events()[1:], checkpoint=checkpoint)
    assert full == tail
    assert "settlement:d" in full.delivery_settlements
    assert "period:1" in full.labor_periods


def test_tax_regulation_rejects_negative_amount_without_write():
    store = GameplayEventStore()
    authority = EconomyCommerceAuthority(store=store)
    with pytest.raises(EconomyCommerceRuntimeError, match="economy_tax_regulation_invalid"):
        authority.record_tax_regulation(command_id="cmd:t", idempotency_key="idem:t", assessment_ref="tax:1", organization_ref="organization:bakery", amount_minor=-1, policy_revision="policy:tax@1", expected_revision=0, causation_id="cause", correlation_id="corr")
    assert store.read_events() == []


@pytest.mark.parametrize(
    ("method", "fields", "changed_payload"),
    [
        pytest.param(
            "record_delivery_settlement",
            {"settlement_ref": "settlement:d", "commitment_ref": "commit:1", "policy_revision": "policy:delivery@1"},
            {"commitment_ref": "commit:2"},
            id="delivery",
        ),
        pytest.param(
            "record_labor_period",
            {"period_ref": "period:1", "organization_ref": "organization:bakery", "payroll_amount_minor": 10, "policy_revision": "policy:payroll@1"},
            {"payroll_amount_minor": 11},
            id="labor",
        ),
        pytest.param(
            "record_tax_regulation",
            {"assessment_ref": "tax:1", "organization_ref": "organization:bakery", "amount_minor": 10, "policy_revision": "policy:tax@1"},
            {"amount_minor": 11},
            id="tax",
        ),
    ],
)
def test_commerce_retry_recovers_original_durable_receipt(tmp_path, method, fields, changed_payload):
    path = tmp_path / "commerce.sqlite3"
    request = {
        "command_id": "original",
        "idempotency_key": "original",
        "expected_revision": 0,
        "causation_id": "cause",
        "correlation_id": "correlation",
        **fields,
    }

    store = DurableGameplayEventStore(path)
    try:
        write = getattr(EconomyCommerceAuthority(store=store), method)
        original = write(**request)
        assert original.committed
    finally:
        store.close()

    store = DurableGameplayEventStore(path)
    try:
        write = getattr(EconomyCommerceAuthority(store=store), method)
        snapshot = store.export_snapshot()
        replayed = write(**request)
        assert replayed == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        for change in (changed_payload, {"command_id": "different"}, {"expected_revision": 1}):
            with pytest.raises(EconomyCommerceRuntimeError, match="^idempotency_key_reused$"):
                write(**{**request, **change})
            assert store.export_snapshot() == snapshot
        with pytest.raises(EconomyCommerceRuntimeError, match="^economy_commerce_revision_conflict$"):
            write(**{**request, "command_id": "new", "idempotency_key": "new"})
        assert store.export_snapshot() == snapshot
    finally:
        store.close()


@pytest.mark.parametrize("interleaving", ["before_head", "before_append", "damaged_before_append"])
def test_concurrent_commerce_retry_validates_original_receipt(tmp_path, interleaving):
    path = tmp_path / "commerce.sqlite3"
    request = dict(
        command_id="cmd:d",
        idempotency_key="idem:d",
        settlement_ref="settlement:d",
        commitment_ref="commit:1",
        policy_revision="policy:delivery@1",
        expected_revision=0,
        causation_id="cause",
        correlation_id="corr",
    )
    with closing(DurableGameplayEventStore(path)) as first:
        initial_receipts = []

        def commit_initial_request():
            receipt = EconomyCommerceAuthority(store=first).record_delivery_settlement(**request)
            assert receipt.committed and receipt.idempotency_status == "new_commit"
            initial_receipts.append(receipt)
            if interleaving == "damaged_before_append":
                with closing(sqlite3.connect(path)) as conn, conn:
                    raw, = conn.execute(
                        "SELECT result FROM transactions WHERE transaction_id=?", (receipt.transaction_id,),
                    ).fetchone()
                    damaged = json.loads(decode_durable_json(raw))
                    damaged["global_sequence_range"] = [2, 2]
                    conn.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(json.dumps(damaged)), receipt.transaction_id),
                    )

        class InterleavedStore(DurableGameplayEventStore):
            def get_stream_head(self, stream_id):
                if interleaving == "before_head":
                    commit_initial_request()
                return super().get_stream_head(stream_id)

            def append_batch(self, batch, *, authority_contexts=None):
                if interleaving != "before_head":
                    commit_initial_request()
                return super().append_batch(batch, authority_contexts=authority_contexts)

        with closing(InterleavedStore(path)) as second:
            write = EconomyCommerceAuthority(store=second).record_delivery_settlement
            if interleaving == "damaged_before_append":
                with pytest.raises(EconomyCommerceRuntimeError, match="^economy_commerce_receipt_invalid$"):
                    write(**request)
            else:
                receipt = write(**request)
                assert receipt == initial_receipts[0].model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert len(initial_receipts) == len(first.read_events()) == 1
        snapshot = first.export_snapshot()

    with closing(DurableGameplayEventStore(path)) as reopened:
        assert reopened.export_snapshot() == snapshot
