from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.economy_platform_runtime import EconomyPlatformAuthority, EconomyPlatformRuntimeError
from app.gameplay.event_store import DurableGameplayEventStore, decode_durable_json, encode_durable_json


_CORE_RECORDS = [
    pytest.param(
        "record_currency_issuance",
        dict(
            currency_ref="currency:local",
            amount_minor=3,
            issuer_ref="government:district",
            policy_revision="policy:money@1",
        ),
        id="currency-issuance",
    ),
    pytest.param(
        "record_population_market_signal",
        dict(
            signal_ref="signal:one",
            region_ref="region:district",
            period_ref="period:1",
            item_ref="item:bread",
            side="demand",
            quantity=1,
            source_revision="population:district@1",
        ),
        id="population-market-signal",
    ),
    pytest.param(
        "record_fx_fixing",
        dict(
            fixing_ref="fixing:local-usd",
            base_currency_ref="currency:local",
            quote_currency_ref="currency:usd",
            numerator=3,
            denominator=2,
            policy_revision="policy:fx@1",
        ),
        id="fx-fixing",
    ),
    pytest.param(
        "record_ledger_posting",
        dict(
            posting_ref="posting:1",
            account_ref="account:a",
            direction="credit",
            amount_minor=7,
            transaction_ref="tx:1",
        ),
        id="ledger-posting",
    ),
    pytest.param(
        "record_hold",
        dict(
            hold_ref="hold:1",
            account_ref="account:a",
            amount_minor=2,
            purpose_ref="purpose:order",
            expires_at_tick=10,
        ),
        id="hold",
    ),
    pytest.param(
        "record_obligation",
        dict(
            obligation_ref="obligation:1",
            debtor_ref="actor:a",
            creditor_ref="actor:b",
            amount_minor=5,
            due_tick=12,
            policy_revision="policy:pay@1",
        ),
        id="obligation",
    ),
]


@pytest.mark.parametrize(("method", "fields"), _CORE_RECORDS)
def test_core_records_replay_original_receipt_after_sqlite_reopen(tmp_path, method, fields):
    path = tmp_path / "events.sqlite3"
    request = dict(
        command_id="cmd:first",
        idempotency_key="idem:first",
        expected_revision=0,
        causation_id="cause:first",
        correlation_id="corr:first",
        **fields,
    )
    store = DurableGameplayEventStore(path)
    try:
        original = getattr(EconomyPlatformAuthority(store=store), method)(**request)
        assert original.committed
        committed_snapshot = store.export_snapshot()
    finally:
        store.close()

    reopened = DurableGameplayEventStore(path)
    try:
        write = getattr(EconomyPlatformAuthority(store=reopened), method)
        assert write(**request) == original.model_copy(
            update={"idempotency_status": "duplicate_replayed"},
        )
        assert reopened.export_snapshot() == committed_snapshot

        with pytest.raises(EconomyPlatformRuntimeError, match="^idempotency_key_reused$"):
            write(**{**request, "command_id": "cmd:changed"})
        assert reopened.export_snapshot() == committed_snapshot

        with pytest.raises(EconomyPlatformRuntimeError, match="^idempotency_key_reused$"):
            write(**{**request, "expected_revision": 1})
        assert reopened.export_snapshot() == committed_snapshot

        with pytest.raises(EconomyPlatformRuntimeError, match="^economy_platform_revision_conflict$"):
            write(**{**request, "command_id": "cmd:fresh", "idempotency_key": "idem:fresh"})
        assert reopened.export_snapshot() == committed_snapshot
    finally:
        reopened.close()


@pytest.mark.parametrize("interleave_at", ["get_stream_head", "append_batch"])
def test_core_duplicate_recovers_concurrent_sqlite_receipt(tmp_path, monkeypatch, interleave_at):
    path = tmp_path / "events.sqlite3"
    request = dict(
        command_id="cmd:issue",
        idempotency_key="idem:issue",
        expected_revision=0,
        causation_id="cause:issue",
        correlation_id="corr:issue",
        currency_ref="currency:local",
        amount_minor=3,
        issuer_ref="government:district",
        policy_revision="policy:money@1",
    )
    competing = DurableGameplayEventStore(path)
    winning = DurableGameplayEventStore(path)
    try:
        read_or_append = getattr(competing, interleave_at)
        original = committed_snapshot = None

        def commit_before_read_or_append(*args, **kwargs):
            nonlocal original, committed_snapshot
            monkeypatch.setattr(competing, interleave_at, read_or_append)
            original = EconomyPlatformAuthority(store=winning).record_currency_issuance(**request)
            assert original.committed
            committed_snapshot = winning.export_snapshot()
            return read_or_append(*args, **kwargs)

        monkeypatch.setattr(competing, interleave_at, commit_before_read_or_append)
        replay = EconomyPlatformAuthority(store=competing).record_currency_issuance(**request)
        assert replay == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert competing.export_snapshot() == committed_snapshot
    finally:
        winning.close()
        competing.close()

    reopened = DurableGameplayEventStore(path)
    try:
        assert reopened.export_snapshot() == committed_snapshot
        assert len(reopened.read_events()) == 1
    finally:
        reopened.close()


@pytest.mark.parametrize(("method", "fields"), _CORE_RECORDS)
@pytest.mark.parametrize(
    ("receipt_field", "unrelated_value"),
    [
        pytest.param("command_id", "cmd:unrelated", id="command-id"),
        pytest.param("global_sequence_range", [2, 2], id="global-sequence-range"),
    ],
)
def test_core_records_reject_inconsistent_durable_receipt(
    tmp_path, method, fields, receipt_field, unrelated_value,
):
    path = tmp_path / "events.sqlite3"
    request = dict(
        command_id="cmd:first",
        idempotency_key="idem:first",
        expected_revision=0,
        causation_id="cause:first",
        correlation_id="corr:first",
        **fields,
    )
    with closing(DurableGameplayEventStore(path)) as store:
        original = getattr(EconomyPlatformAuthority(store=store), method)(**request)
        assert original.committed
        original_events = store.read_events()

    with closing(sqlite3.connect(path)) as connection, connection:
        (raw_receipt,) = connection.execute(
            "SELECT result FROM transactions WHERE transaction_id=?",
            (original.transaction_id,),
        ).fetchone()
        receipt = json.loads(decode_durable_json(raw_receipt))
        receipt[receipt_field] = unrelated_value
        assert connection.execute(
            "UPDATE transactions SET result=? WHERE transaction_id=?",
            (encode_durable_json(json.dumps(receipt)), original.transaction_id),
        ).rowcount == 1

    with closing(DurableGameplayEventStore(path)) as reopened:
        before = reopened.export_snapshot()
        write = getattr(EconomyPlatformAuthority(store=reopened), method)
        with pytest.raises(EconomyPlatformRuntimeError, match="^economy_platform_receipt_invalid$"):
            write(**request)
        assert reopened.read_events() == original_events
        assert reopened.export_snapshot() == before
