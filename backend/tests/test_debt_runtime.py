from __future__ import annotations

import asyncio
from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.debt_runtime import DebtAuthorityService, DebtProjector, DebtRuntimeError
from app.gameplay.economy_runtime import EconomyAuthorityService, EconomyProjector
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore, encode_durable_json
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import _rebuild_after_checkpoint_deletion, capture, tail_call


CREDITOR = "actor:creditor"
DEBTOR = "actor:debtor"
CONTRACT = "contract:bridge-loan"
DEBT = "debt:bridge-loan"


def _setup(store: GameplayEventStore | None = None) -> tuple[GameplayEventStore, DebtAuthorityService]:
    if store is None:
        store = GameplayEventStore()
    accounts = EconomyAuthorityService(store=store)
    accounts.open_account(command_id="cmd:creditor-account", account_id="account:creditor", owner_ref=CREDITOR, currency_ref="coin", initial_balance=20, idempotency_key="creditor-account", causation_id="cause", correlation_id="corr")
    accounts.open_account(command_id="cmd:debtor-account", account_id="account:debtor", owner_ref=DEBTOR, currency_ref="coin", initial_balance=1, idempotency_key="debtor-account", causation_id="cause", correlation_id="corr")
    return store, DebtAuthorityService(store=store)


def _issue(service: DebtAuthorityService, *, command_id: str = "cmd:issue", idempotency_key: str = "issue"):
    return service.issue_simple_debt(
        command_id=command_id,
        contract_id=CONTRACT,
        debt_id=DEBT,
        creditor_ref=CREDITOR,
        debtor_ref=DEBTOR,
        creditor_account_id="account:creditor",
        debtor_account_id="account:debtor",
        currency_ref="coin",
        principal_amount=8,
        idempotency_key=idempotency_key,
        causation_id="cause",
        correlation_id="corr",
    )


def _pay(service: DebtAuthorityService, amount: int, *, command_id: str, idempotency_key: str):
    return service.pay_debt(
        command_id=command_id,
        debt_id=DEBT,
        debtor_account_id="account:debtor",
        creditor_account_id="account:creditor",
        amount=amount,
        idempotency_key=idempotency_key,
        causation_id="cause",
        correlation_id="corr",
    )


def test_debt_issue_delivers_principal_with_contract_claim_and_record_in_one_batch() -> None:
    store, service = _setup()
    result = _issue(service)
    assert result.committed
    transaction = store.read_transactions()[-1]
    assert [event.event_type for event in transaction.events] == [
        "gameplay.economy.account_debited",
        "gameplay.economy.account_credited",
        "gameplay.contract.simple_debt_created",
        "gameplay.debt.claim_issued",
        "gameplay.commerce.debt_issued_settled",
    ]
    assert EconomyProjector().rebuild(store.read_events()).balances == {"account:creditor": 12, "account:debtor": 9}
    projection = DebtProjector().rebuild(store.read_events())
    assert projection.contracts[CONTRACT].status == "active"
    assert projection.claims[DEBT].outstanding_amount == 8
    assert projection.transactions["debt-issue:cmd:issue"].settlement_transaction_id == result.transaction_id


def test_partial_then_full_debt_payment_updates_outstanding_and_settles_contract() -> None:
    store, service = _setup()
    _issue(service)
    partial = _pay(service, 3, command_id="cmd:partial", idempotency_key="partial")
    assert partial.committed
    after_partial = DebtProjector().rebuild(store.read_events())
    assert after_partial.claims[DEBT].outstanding_amount == 5
    assert after_partial.claims[DEBT].status == "active"
    assert after_partial.contracts[CONTRACT].status == "active"

    final = _pay(service, 5, command_id="cmd:final", idempotency_key="final")
    assert final.committed
    transaction = store.read_transactions()[-1]
    assert [event.event_type for event in transaction.events] == [
        "gameplay.economy.account_debited",
        "gameplay.economy.account_credited",
        "gameplay.debt.payment_applied",
        "gameplay.debt.claim_satisfied",
        "gameplay.contract.simple_debt_fulfilled",
        "gameplay.commerce.debt_payment_settled",
    ]
    settled = DebtProjector().rebuild(store.read_events())
    assert settled.claims[DEBT].outstanding_amount == 0
    assert settled.claims[DEBT].status == "satisfied"
    assert settled.contracts[CONTRACT].status == "fulfilled"


def test_overpayment_writes_nothing_and_retry_does_not_double_pay() -> None:
    store, service = _setup()
    _issue(service)
    before = store.read_events()
    with pytest.raises(DebtRuntimeError, match="economy_payment_exceeds_outstanding"):
        _pay(service, 9, command_id="cmd:too-much", idempotency_key="too-much")
    assert store.read_events() == before

    first = _pay(service, 4, command_id="cmd:pay", idempotency_key="pay")
    replay = _pay(service, 4, command_id="cmd:pay", idempotency_key="pay")
    assert first.committed and replay.committed
    assert replay.idempotency_status == "duplicate_replayed"
    assert DebtProjector().rebuild(store.read_events()).claims[DEBT].outstanding_amount == 4


def test_policy_cancellation_is_a_new_event_and_blocks_later_payment() -> None:
    store, service = _setup()
    _issue(service)
    before_balances = EconomyProjector().rebuild(store.read_events()).balances
    cancelled = service.cancel_debt_by_policy(
        command_id="cmd:cancel",
        debt_id=DEBT,
        authority_ref="authority:collections",
        reason="settlement_error",
        idempotency_key="cancel",
        causation_id="cause",
        correlation_id="corr",
    )
    assert cancelled.committed
    assert [event.event_type for event in store.read_transactions()[-1].events] == [
        "gameplay.debt.claim_cancelled",
        "gameplay.contract.simple_debt_cancelled",
        "gameplay.commerce.debt_cancelled_settled",
    ]
    projection = DebtProjector().rebuild(store.read_events())
    assert projection.claims[DEBT].status == "cancelled"
    assert projection.claims[DEBT].outstanding_amount == 0
    assert projection.contracts[CONTRACT].status == "cancelled"
    assert EconomyProjector().rebuild(store.read_events()).balances == before_balances
    with pytest.raises(DebtRuntimeError, match="economy_debt_not_active"):
        _pay(service, 1, command_id="cmd:after-cancel", idempotency_key="after-cancel")


def test_payment_correction_reverses_funds_and_restores_outstanding_once() -> None:
    store, service = _setup()
    _issue(service)
    _pay(service, 3, command_id="cmd:partial", idempotency_key="partial")
    corrected = service.correct_debt_payment_by_policy(
        command_id="cmd:correct",
        debt_id=DEBT,
        original_payment_record_id="debt-payment:cmd:partial",
        debtor_account_id="account:debtor",
        creditor_account_id="account:creditor",
        authority_ref="authority:collections",
        reason="duplicate_receipt",
        idempotency_key="correct",
        causation_id="cause",
        correlation_id="corr",
    )
    assert corrected.committed
    assert [event.event_type for event in store.read_transactions()[-1].events] == [
        "gameplay.economy.account_debited",
        "gameplay.economy.account_credited",
        "gameplay.debt.payment_corrected",
        "gameplay.commerce.debt_payment_corrected_settled",
    ]
    assert EconomyProjector().rebuild(store.read_events()).balances == {"account:creditor": 12, "account:debtor": 9}
    projection = DebtProjector().rebuild(store.read_events())
    assert projection.claims[DEBT].outstanding_amount == 8
    assert projection.claims[DEBT].status == "active"
    assert projection.corrections["debt-payment:cmd:partial"] == "debt-correction:cmd:correct"

    replay = service.correct_debt_payment_by_policy(command_id="cmd:correct", debt_id=DEBT, original_payment_record_id="debt-payment:cmd:partial", debtor_account_id="account:debtor", creditor_account_id="account:creditor", authority_ref="authority:collections", reason="duplicate_receipt", idempotency_key="correct", causation_id="cause", correlation_id="corr")
    assert replay.idempotency_status == "duplicate_replayed"
    before = store.read_events()
    with pytest.raises(DebtRuntimeError, match="economy_payment_already_corrected"):
        service.correct_debt_payment_by_policy(command_id="cmd:second-correct", debt_id=DEBT, original_payment_record_id="debt-payment:cmd:partial", debtor_account_id="account:debtor", creditor_account_id="account:creditor", authority_ref="authority:collections", reason="again", idempotency_key="second-correct", causation_id="cause", correlation_id="corr")
    assert store.read_events() == before


def test_final_payment_correction_reopens_claim_and_contract_once() -> None:
    store, service = _setup()
    _issue(service)
    _pay(service, 8, command_id="cmd:final", idempotency_key="final")

    corrected = service.correct_debt_payment_by_policy(
        command_id="cmd:correct-final",
        debt_id=DEBT,
        original_payment_record_id="debt-payment:cmd:final",
        debtor_account_id="account:debtor",
        creditor_account_id="account:creditor",
        authority_ref="authority:collections",
        reason="payment_reversed",
        idempotency_key="correct-final",
        causation_id="cause",
        correlation_id="corr",
    )

    assert corrected.committed
    assert [event.event_type for event in store.read_transactions()[-1].events] == [
        "gameplay.economy.account_debited",
        "gameplay.economy.account_credited",
        "gameplay.contract.simple_debt_reopened",
        "gameplay.debt.claim_reopened",
        "gameplay.debt.payment_corrected",
        "gameplay.commerce.debt_payment_corrected_settled",
    ]
    assert EconomyProjector().rebuild(store.read_events()).balances == {
        "account:creditor": 12,
        "account:debtor": 9,
    }
    projection = DebtProjector().rebuild(store.read_events())
    assert projection.contracts[CONTRACT].status == "active"
    assert projection.claims[DEBT].status == "active"
    assert projection.claims[DEBT].outstanding_amount == 8
    assert projection.corrections["debt-payment:cmd:final"] == "debt-correction:cmd:correct-final"

    replay = service.correct_debt_payment_by_policy(
        command_id="cmd:correct-final",
        debt_id=DEBT,
        original_payment_record_id="debt-payment:cmd:final",
        debtor_account_id="account:debtor",
        creditor_account_id="account:creditor",
        authority_ref="authority:collections",
        reason="payment_reversed",
        idempotency_key="correct-final",
        causation_id="cause",
        correlation_id="corr",
    )
    assert replay.idempotency_status == "duplicate_replayed"


def test_payment_correction_cannot_reopen_cancelled_debt() -> None:
    store, service = _setup()
    _issue(service)
    _pay(service, 3, command_id="cmd:partial", idempotency_key="partial")
    service.cancel_debt_by_policy(
        command_id="cmd:cancel",
        debt_id=DEBT,
        authority_ref="authority:collections",
        reason="waived",
        idempotency_key="cancel",
        causation_id="cause",
        correlation_id="corr",
    )

    before = store.read_events()
    with pytest.raises(DebtRuntimeError, match="economy_debt_not_active"):
        service.correct_debt_payment_by_policy(
            command_id="cmd:correct-cancelled",
            debt_id=DEBT,
            original_payment_record_id="debt-payment:cmd:partial",
            debtor_account_id="account:debtor",
            creditor_account_id="account:creditor",
            authority_ref="authority:collections",
            reason="late_error",
            idempotency_key="correct-cancelled",
            causation_id="cause",
            correlation_id="corr",
        )
    assert store.read_events() == before


def test_policy_cancellation_reversal_restores_pinned_outstanding_without_moving_funds() -> None:
    store, service = _setup()
    _issue(service)
    _pay(service, 3, command_id="cmd:partial", idempotency_key="partial")
    service.cancel_debt_by_policy(
        command_id="cmd:cancel",
        debt_id=DEBT,
        authority_ref="authority:collections",
        reason="waived",
        idempotency_key="cancel",
        causation_id="cause",
        correlation_id="corr",
    )
    balances_before = EconomyProjector().rebuild(store.read_events()).balances

    reversed_cancellation = service.reverse_debt_cancellation_by_policy(
        command_id="cmd:reverse-cancel",
        debt_id=DEBT,
        original_cancellation_record_id="debt-cancel:cmd:cancel",
        authority_ref="authority:collections",
        reason="waiver_revoked",
        idempotency_key="reverse-cancel",
        causation_id="cause",
        correlation_id="corr",
    )

    assert reversed_cancellation.committed
    assert [event.event_type for event in store.read_transactions()[-1].events] == [
        "gameplay.contract.simple_debt_cancellation_reversed",
        "gameplay.debt.claim_cancellation_reversed",
        "gameplay.commerce.debt_cancellation_reversed",
    ]
    assert EconomyProjector().rebuild(store.read_events()).balances == balances_before
    projection = DebtProjector().rebuild(store.read_events())
    assert projection.contracts[CONTRACT].status == "active"
    assert projection.claims[DEBT].status == "active"
    assert projection.claims[DEBT].outstanding_amount == 5
    assert projection.cancellation_reversals["debt-cancel:cmd:cancel"] == "debt-cancellation-reversal:cmd:reverse-cancel"

    replay = service.reverse_debt_cancellation_by_policy(
        command_id="cmd:reverse-cancel",
        debt_id=DEBT,
        original_cancellation_record_id="debt-cancel:cmd:cancel",
        authority_ref="authority:collections",
        reason="waiver_revoked",
        idempotency_key="reverse-cancel",
        causation_id="cause",
        correlation_id="corr",
    )
    assert replay.idempotency_status == "duplicate_replayed"
    before_second_reversal = store.read_events()
    with pytest.raises(DebtRuntimeError, match="economy_cancellation_already_reversed"):
        service.reverse_debt_cancellation_by_policy(
            command_id="cmd:second-reverse",
            debt_id=DEBT,
            original_cancellation_record_id="debt-cancel:cmd:cancel",
            authority_ref="authority:collections",
            reason="again",
            idempotency_key="second-reverse",
            causation_id="cause",
            correlation_id="corr",
        )
    assert store.read_events() == before_second_reversal


def _g1_command(kind: str):
    store, service = _setup()
    common = dict(command_id=f"cmd:g1:{kind}", idempotency_key=f"g1:{kind}", causation_id="cause", correlation_id="corr")
    issue_args = dict(contract_id=CONTRACT, debt_id=DEBT, creditor_ref=CREDITOR, debtor_ref=DEBTOR,
                      creditor_account_id="account:creditor", debtor_account_id="account:debtor",
                      currency_ref="coin", principal_amount=8, due_tick=10)
    if kind == "issue":
        return store, service, service.issue_simple_debt, common | issue_args
    assert service.issue_simple_debt(**(issue_args | dict(command_id="cmd:seed", idempotency_key="seed", causation_id="cause", correlation_id="corr"))).committed
    if kind == "pay":
        return store, service, service.pay_debt, common | dict(debt_id=DEBT, debtor_account_id="account:debtor", creditor_account_id="account:creditor", amount=3)
    if kind == "overdue":
        return store, service, service.mark_debt_overdue, common | dict(debt_id=DEBT, due_tick=10, overdue_tick=11)
    if kind == "default":
        assert service.mark_debt_overdue(command_id="cmd:overdue", debt_id=DEBT, due_tick=10, overdue_tick=11, idempotency_key="overdue", causation_id="cause", correlation_id="corr").committed
        return store, service, service.mark_debt_default, common | dict(debt_id=DEBT, due_tick=10, default_tick=12)
    policy = dict(debt_id=DEBT, authority_ref="authority:collections", reason="test")
    if kind == "cancel":
        return store, service, service.cancel_debt_by_policy, common | policy
    if kind == "reverse":
        assert service.cancel_debt_by_policy(command_id="cmd:cancel", idempotency_key="cancel", causation_id="cause", correlation_id="corr", **policy).committed
        return store, service, service.reverse_debt_cancellation_by_policy, common | policy | dict(original_cancellation_record_id="debt-cancel:cmd:cancel")
    assert _pay(service, 3, command_id="cmd:partial", idempotency_key="partial").committed
    return store, service, service.correct_debt_payment_by_policy, common | policy | dict(original_payment_record_id="debt-payment:cmd:partial", debtor_account_id="account:debtor", creditor_account_id="account:creditor")


@pytest.mark.parametrize("kind", ["issue", "pay", "cancel", "overdue", "default", "reverse", "correct"])
def test_g1_debt_replay_boundaries(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, _, command, args = _g1_command(kind)
    first = command(**args)
    assert first.committed
    before = store.read_events()
    assert command(**args) == first.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
    with pytest.raises(DebtRuntimeError, match="^idempotency_key_reused$"):
        command(**(args | {"command_id": "cmd:changed"}))
    monkeypatch.setattr(store, "get_by_idempotency", lambda *_: None)
    with pytest.raises(DebtRuntimeError, match="^economy_idempotency_missing_result$"):
        command(**args)
    assert store.read_events() == before


@pytest.mark.parametrize("kind", ["issue", "pay", "cancel", "overdue", "default", "reverse", "correct"])
def test_g1_debt_stale_commit_has_no_partial_writes(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, _, command, args = _g1_command(kind)
    read_events = store.read_events
    events_after_competitor = None
    interleaved = False

    def read_then_open_account():
        nonlocal events_after_competitor, interleaved
        history = read_events()
        if not interleaved:
            interleaved = True
            opened = EconomyAuthorityService(store=store).open_account(
                command_id="cmd:competing-account", account_id="account:competing",
                owner_ref=CREDITOR, currency_ref="coin", initial_balance=0,
                idempotency_key="competing-account", causation_id="cause", correlation_id="corr",
            )
            assert opened.committed
            events_after_competitor = read_events()
        return history

    with monkeypatch.context() as patch:
        patch.setattr(store, "read_events", read_then_open_account)
        result = command(**args)

    assert not result.committed
    assert result.failure is not None and result.failure.error_code == "revision_conflict"
    assert events_after_competitor is not None
    assert store.read_events() == events_after_competitor


def test_concurrent_debt_payments_preserve_replay_after_sqlite_reopen(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    database = tmp_path / "debt.sqlite3"
    with closing(DurableGameplayEventStore(database)) as store:
        _, first = _setup(store)
        assert _issue(first).committed
        with closing(DurableGameplayEventStore(database)) as competing_store:
            second = DebtAuthorityService(store=competing_store)
            read_events = store.read_events
            winner = None
            state_after_winner = None

            def read_then_pay():
                nonlocal winner, state_after_winner
                history = read_events()
                if winner is None:
                    winner = _pay(second, 5, command_id="cmd:winner", idempotency_key="winner")
                    assert winner.committed
                    state_after_winner = (
                        read_events(), store.read_transactions(), store.list_outbox(), store.get_stream_heads(),
                    )
                return history

            with monkeypatch.context() as patch:
                patch.setattr(store, "read_events", read_then_pay)
                rejected = _pay(first, 4, command_id="cmd:stale", idempotency_key="stale")

            assert not rejected.committed
            assert rejected.failure is not None and rejected.failure.error_code == "revision_conflict"
            assert winner is not None and state_after_winner is not None
            assert (
                store.read_events(), store.read_transactions(), store.list_outbox(), store.get_stream_heads(),
            ) == state_after_winner

    with closing(DurableGameplayEventStore(database)) as reopened:
        projection = DebtProjector().rebuild(reopened.read_events())
        assert projection.claims[DEBT].outstanding_amount == 3
        assert projection.claims[DEBT].status == "active"
        replay = _pay(DebtAuthorityService(store=reopened), 5, command_id="cmd:winner", idempotency_key="winner")
        assert replay == winner.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert (
            reopened.read_events(), reopened.read_transactions(), reopened.list_outbox(), reopened.get_stream_heads(),
        ) == state_after_winner


@pytest.mark.parametrize("damaged", [False, True], ids=["intact", "event-count-mismatch"])
def test_debt_r2_validates_concurrent_append_receipt(tmp_path, monkeypatch, damaged):
    path = tmp_path / "debt.sqlite3"
    request = {"command_id": "cmd:final-pay-race", "idempotency_key": "final-pay-race"}
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, reader = _setup(first)
        assert _issue(reader).committed
        writer = DebtAuthorityService(store=second)
        original_append = first.append_batch
        committed = None
        snapshot = None

        def append_after_winner(batch):
            nonlocal committed, snapshot
            committed = _pay(writer, 8, **request)
            assert committed.committed and len(committed.committed_event_ids) == 6
            if damaged:
                modified = committed.model_copy(update={"committed_event_ids": committed.committed_event_ids[:-1]})
                with closing(sqlite3.connect(path)) as connection, connection:
                    updated = connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(modified.model_dump_json()), committed.transaction_id),
                    )
                    assert updated.rowcount == 1
            snapshot = second.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(first, "append_batch", append_after_winner)
        if damaged:
            with pytest.raises(DebtRuntimeError, match="^owner_replay_event_count_mismatch$"):
                _pay(reader, 8, **request)
        else:
            assert _pay(reader, 8, **request) == committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert first.export_snapshot() == snapshot
    with closing(DurableGameplayEventStore(path)) as reopened:
        assert reopened.export_snapshot() == snapshot
        assert DebtProjector().rebuild(reopened.read_events()).claims[DEBT].status == "satisfied"
        authority = DebtAuthorityService(store=reopened)
        if damaged:
            with pytest.raises(DebtRuntimeError, match="^owner_replay_event_count_mismatch$"):
                _pay(authority, 8, **request)
        else:
            assert _pay(authority, 8, **request) == committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert reopened.export_snapshot() == snapshot


def test_debt_r2_recovers_exact_retry_committed_before_projection_read(tmp_path, monkeypatch):
    path = tmp_path / "debt.sqlite3"
    request = {"command_id": "cmd:final-pay-read-race", "idempotency_key": "final-pay-read-race"}
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, reader = _setup(first)
        assert _issue(reader).committed
        writer = DebtAuthorityService(store=second)
        original_read = first.read_events
        committed = None

        def read_after_winner():
            nonlocal committed
            if committed is None:
                committed = _pay(writer, 8, **request)
                assert committed.committed
            return original_read()

        monkeypatch.setattr(first, "read_events", read_after_winner)
        result = _pay(reader, 8, **request)
        assert committed is not None
        duplicate = committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert result == duplicate
        snapshot = second.export_snapshot()
        assert first.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        assert _pay(DebtAuthorityService(store=reopened), 8, **request) == duplicate
        assert reopened.export_snapshot() == snapshot


@pytest.mark.asyncio
async def test_debt_application_store_rebuilds_after_checkpoint_deletion(application, record_property):
    main, start, advance = application
    principal = "actor_gameplay.debt_domain"
    checkpoint_ref = "replay:legacy-debt"
    payment = dict(command_id="cmd:final", idempotency_key="final")

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    def owner_state():
        events = main.gameplay_event_store.read_events()
        return DebtProjector().rebuild(events), EconomyProjector().rebuild(events).balances

    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    store = main.gameplay_event_store
    assert isinstance(store, DurableGameplayEventStore)
    _, owner = await execute(lambda: _setup(store))
    issued = await execute(lambda: _issue(owner))
    assert issued.committed
    active, issued_balances = await execute(owner_state)
    assert active.claims[DEBT].status == "active" and active.claims[DEBT].outstanding_amount == 8
    assert active.contracts[CONTRACT].status == "active"
    assert active.transactions["debt-issue:cmd:issue"].settlement_transaction_id == issued.transaction_id
    assert {key: issued_balances[key] for key in ("account:creditor", "account:debtor")} == {
        "account:creditor": 12, "account:debtor": 9,
    }

    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    cut_sequence = cut.checkpoint.last_global_sequence
    assert cut_sequence == issued.global_sequence_range[1]
    assert set(issued.committed_event_ids).issubset(cut.checkpoint.applied_event_ids)
    cut_revisions = issued.resulting_stream_revisions
    assert {stream: cut.checkpoint.source_revision_vector[stream] for stream in cut_revisions} == cut_revisions

    paid = await execute(lambda: _pay(owner, 8, **payment))
    assert paid.committed
    transaction = store.get_transaction(paid.transaction_id)
    assert transaction.idempotency_record.principal_ref == principal
    assert transaction.expected_stream_revisions == transaction.read_stream_revisions == cut_revisions
    assert [event.event_id for event in transaction.events] == paid.committed_event_ids
    assert all(event.visibility_policy == "authority_only" for event in transaction.events)
    assert [event.event_type for event in transaction.events] == [
        "gameplay.economy.account_debited",
        "gameplay.economy.account_credited",
        "gameplay.debt.payment_applied",
        "gameplay.debt.claim_satisfied",
        "gameplay.contract.simple_debt_fulfilled",
        "gameplay.commerce.debt_payment_settled",
    ]
    assert paid.resulting_stream_revisions == {
        "gameplay:economy": cut_revisions["gameplay:economy"] + 2,
        "gameplay:contracts": cut_revisions["gameplay:contracts"] + 1,
        "gameplay:debt": cut_revisions["gameplay:debt"] + 2,
        "gameplay:commerce": cut_revisions["gameplay:commerce"] + 1,
    }
    settled, balances = await execute(owner_state)
    assert settled.claims[DEBT].status == "satisfied" and settled.claims[DEBT].outstanding_amount == 0
    assert settled.contracts[CONTRACT].status == "fulfilled"
    payment_row = settled.transactions["debt-payment:cmd:final"]
    assert payment_row.settlement_transaction_id == paid.transaction_id and payment_row.amount == 8
    assert settled.source_revision_vector == {
        stream: revision for stream, revision in paid.resulting_stream_revisions.items()
        if stream != "gameplay:economy"
    }
    assert {key: balances[key] for key in ("account:creditor", "account:debtor")} == {
        "account:creditor": 20, "account:debtor": 1,
    }

    await main._stop_population_runtime_on_shutdown()
    await start()
    stable_store = main.gameplay_event_store
    assert stable_store is not store
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    assert [row["event_id"] for row in tail.payload["events"]] == paid.committed_event_ids
    assert tail.payload["from_sequence"] == cut_sequence
    assert tail.payload["to_sequence"] == paid.global_sequence_range[1]
    assert await execute(owner_state) == (settled, balances)
    stable_owner = DebtAuthorityService(store=stable_store)
    full = await execute(stable_owner.replay_projection)
    split = await execute(lambda: stable_owner.replay_projection(checkpoint_at=cut_sequence))
    assert full.succeeded and split == full

    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    for manifest in (cut.checkpoint.state["participants"], tail.payload["participants"], rebuilt):
        assert not any("debt" in key for key in manifest)
        assert not any("debt" in key for key in manifest["versions"])
    reopened = main.gameplay_event_store
    assert reopened is not stable_store
    rebuilt_tail = await tail_call(main, checkpoint_ref=f"{checkpoint_ref}:rebuilt")
    assert rebuilt_tail.status == "verified", rebuilt_tail.diagnostics
    assert rebuilt_tail.payload["result_digest"] == tail.payload["result_digest"]
    assert rebuilt_tail.payload["to_sequence"] == tail.payload["to_sequence"]
    assert await execute(owner_state) == (settled, balances)

    rebuilt_owner = DebtAuthorityService(store=reopened)
    assert await execute(rebuilt_owner.replay_projection) == full
    assert await execute(lambda: rebuilt_owner.replay_projection(checkpoint_at=cut_sequence)) == split
    before_retry = await execute(reopened.export_snapshot)
    issue_retry = await execute(lambda: _issue(rebuilt_owner))
    payment_retry = await execute(lambda: _pay(rebuilt_owner, 8, **payment))
    for retry, original, key in ((issue_retry, issued, "issue"), (payment_retry, paid, "final")):
        assert retry == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert reopened.get_by_idempotency(principal, key) == original
    assert await execute(reopened.export_snapshot) == before_retry
    record_property("legacy_debt_r3", json.dumps(dict(
        head=rebuilt_tail.payload["to_sequence"], application_digest=rebuilt_tail.payload["result_digest"],
        event_projection_digest=full.projection_hash, debt_status=settled.claims[DEBT].status,
        terminal_revisions=paid.resulting_stream_revisions,
        transaction_ids=[issued.transaction_id, paid.transaction_id],
        exact_receipts_no_write=True, application_debt_participant=False,
    )))
