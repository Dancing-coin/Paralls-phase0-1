from __future__ import annotations

from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.event_store import (
    DurableGameplayEventStore,
    GameplayEventStore,
    decode_durable_json,
    encode_durable_json,
)
from app.gameplay.survival_runtime import NeedDefinition, NeedState, SurvivalAuthority, SurvivalMode, SurvivalPolicy


def test_disabled_and_narrative_modes_do_not_consume_or_decay() -> None:
    definition = NeedDefinition(need_ref="need:food", category="food", decay_per_tick=0.2)
    state = NeedState(need_ref="need:food", value=1, last_tick=0)
    for mode in (SurvivalMode.DISABLED, SurvivalMode.NARRATIVE):
        next_state, plan = SurvivalAuthority.tick(policy=SurvivalPolicy(policy_ref="p", mode=mode, revision="v1"), definition=definition, state=state, tick=5)
        assert next_state == state
        assert plan is None


def test_simulation_tick_is_deterministic_and_yields_proposal_only() -> None:
    definition = NeedDefinition(need_ref="need:food", category="food", decay_per_tick=0.2)
    state = NeedState(need_ref="need:food", value=0.6, last_tick=0)
    policy = SurvivalPolicy(policy_ref="p", mode=SurvivalMode.SIMULATION, revision="v1")
    first = SurvivalAuthority.tick(policy=policy, definition=definition, state=state, tick=1)
    second = SurvivalAuthority.tick(policy=policy, definition=definition, state=state, tick=1)
    assert first == second
    assert first[1] is not None


def test_settle_tick_and_consumption_append_survival_events_only_after_acceptance() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    definition = NeedDefinition(need_ref="need:food", category="food", decay_per_tick=0.2)
    state = NeedState(need_ref="need:food", value=0.6, last_tick=0)
    policy = SurvivalPolicy(policy_ref="p", mode=SurvivalMode.SIMULATION, revision="v1")
    result = authority.settle_tick(
        actor_ref="character:survivor", policy=policy, definition=definition, state=state, tick=1,
        command_id="command:survival:tick:1", idempotency_key="idem:survival:tick:1",
        causation_id="cause:survival:tick:1", correlation_id="corr:survival:1",
    )
    assert result is not None and result.committed is True
    changed = authority.settle_tick(
        actor_ref="character:survivor", policy=policy, definition=definition, state=state, tick=1,
        command_id="command:survival:tick:changed", idempotency_key="idem:survival:tick:1",
        causation_id="cause:survival:tick:1", correlation_id="corr:survival:1",
    )
    assert not changed.committed and changed.failure is not None
    assert changed.failure.error_code == "idempotency_key_reused"
    assert store.read_events()[-1].event_type == "gameplay.survival.need_tick"
    plan = authority.projector().latest_plan
    assert plan is not None
    with pytest.raises(ValueError, match="reservation_required"):
        authority.settle_consumption(
            actor_ref="character:survivor", plan=plan, command_id="command:survival:consume:1",
            idempotency_key="idem:survival:consume:1", causation_id="cause:survival:consume:1",
            correlation_id="corr:survival:1", accepted_reservation_refs=(),
        )
    assert len(store.read_events()) == 1
    accepted = authority.settle_consumption(
        actor_ref="character:survivor", plan=plan, accepted_reservation_refs=tuple(plan.required_owner_refs),
        command_id="command:survival:consume:1", idempotency_key="idem:survival:consume:1",
        causation_id="cause:survival:consume:1", correlation_id="corr:survival:1",
    )
    changed = authority.settle_consumption(
        actor_ref="character:survivor", plan=plan, accepted_reservation_refs=tuple(plan.required_owner_refs),
        command_id="command:survival:consume:changed", idempotency_key="idem:survival:consume:1",
        causation_id="cause:survival:consume:1", correlation_id="corr:survival:1",
    )
    assert accepted.committed
    assert not changed.committed and changed.failure is not None
    assert changed.failure.error_code == "idempotency_key_reused"


@pytest.mark.parametrize("operation", ["tick", "consumption"])
@pytest.mark.parametrize("receipt_field", ["intact", "command_id", "global_sequence_range"])
def test_survival_settlement_validates_durable_receipt(tmp_path, operation, receipt_field):
    path = tmp_path / "survival.db"
    identity = {
        "actor_ref": "character:survivor",
        "command_id": f"command:survival:{operation}:durable",
        "idempotency_key": f"idem:survival:{operation}:durable",
        "causation_id": "cause:survival:durable",
        "correlation_id": "corr:survival:durable",
    }
    definition = NeedDefinition(need_ref="need:food", category="food", decay_per_tick=0.2)
    state = NeedState(need_ref="need:food", value=0.6, last_tick=0)
    policy = SurvivalPolicy(policy_ref="p", mode=SurvivalMode.SIMULATION, revision="v1")
    tick_args = dict(policy=policy, definition=definition, state=state, tick=1)

    with closing(DurableGameplayEventStore(path)) as store:
        authority = SurvivalAuthority(store=store)
        tick_identity = identity if operation == "tick" else {
            **identity,
            "command_id": "command:survival:tick:setup",
            "idempotency_key": "idem:survival:tick:setup",
        }
        tick_receipt = authority.settle_tick(**tick_identity, **tick_args)
        assert tick_receipt.committed
        if operation == "tick":
            receipt = tick_receipt
            args = tick_args
        else:
            plan = authority.projector().latest_plan
            assert plan is not None
            args = dict(plan=plan, accepted_reservation_refs=tuple(plan.required_owner_refs))
            receipt = authority.settle_consumption(**identity, **args)
            assert receipt.committed

    if receipt_field != "intact":
        with closing(sqlite3.connect(path)) as connection, connection:
            raw, = connection.execute(
                "SELECT result FROM transactions WHERE transaction_id=?", (receipt.transaction_id,)
            ).fetchone()
            changed = json.loads(decode_durable_json(raw))
            if receipt_field == "command_id":
                changed[receipt_field] = "unrelated-command"
            else:
                first, last = changed[receipt_field]
                changed[receipt_field] = [first + 1, last + 1]
            assert connection.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (encode_durable_json(json.dumps(changed)), receipt.transaction_id),
            ).rowcount == 1

    with closing(DurableGameplayEventStore(path)) as reopened:
        snapshot = reopened.export_snapshot()
        authority = SurvivalAuthority(store=reopened)
        settle = authority.settle_tick if operation == "tick" else authority.settle_consumption
        result = settle(**identity, **args)
        if receipt_field == "intact":
            assert result == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not result.committed
            assert result.failure is not None
            assert result.failure.error_code == "owner_replay_transaction_mismatch"
        assert reopened.export_snapshot() == snapshot
