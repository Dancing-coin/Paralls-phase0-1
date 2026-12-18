from contextlib import closing
from decimal import Decimal
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, encode_durable_json
from app.gameplay.pool_runtime import PoolError
from test_morale_refold_runtime import MORALE_FACT, ORGANIZATION, ROLE, _append, _authority, _seed_garrison


def _initialize(authority):
    return authority.initialize(
        organization_ref=ORGANIZATION, role_ref=ROLE, command_id="morale:init",
        idempotency_key="morale:init", event_time=40,
    )


def _corrupt_position(path, receipt):
    start, end = receipt.global_sequence_range
    damaged = receipt.model_copy(update={"global_sequence_range": (start + 1, end + 1)})
    with closing(sqlite3.connect(path)) as connection, connection:
        cursor = connection.execute(
            "UPDATE transactions SET result=? WHERE transaction_id=?",
            (encode_durable_json(damaged.model_dump_json()), receipt.transaction_id),
        )
        assert cursor.rowcount == 1


@pytest.mark.parametrize("interleaving", [
    "projection",
    "projection-auto-init",
    "pool-read",
    "intact-append",
    "damaged-append",
    "damaged-projection",
    "different-cause-projection",
    "different-cause-append",
    "unrelated-pool-read",
])
def test_morale_refold_concurrent_exact_receipt(tmp_path, monkeypatch, interleaving):
    path = tmp_path / "morale.sqlite"
    first_member, second_member = "character:defender-1", "character:defender-2"
    roster_stream = f"gameplay:organization:{ORGANIZATION}"
    first_life_stream = f"gameplay:character:life:{first_member}"
    second_life_stream = f"gameplay:character:life:{second_member}"
    different_cause = interleaving.startswith("different-cause")
    unrelated = interleaving == "unrelated-pool-read"
    damaged = interleaving.startswith("damaged")
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _seed_garrison(second, members=(first_member, second_member))
        death = _append(
            second, principal="authority:character:life-state",
            stream_id=first_life_stream, event_type="gameplay.character.life_state_changed",
            payload={"actor_ref": first_member, "from_state": "alive", "to_state": "dead"},
            command_id="life:death", event_time=42,
        )
        _append(
            second, principal="actor_gameplay.organization_domain", stream_id=roster_stream,
            event_type="gameplay.organization.membership_delegation_recorded@1",
            payload={
                "organization_ref": ORGANIZATION, "member_ref": second_member, "role_ref": ROLE,
                "provenance_ref": "provenance:revocation@1", "source_revision_pin": 2,
                "delegation_state": "revoked",
            }, command_id="roster:revoked",
        )
        other_death = _append(
            second, principal="authority:character:life-state",
            stream_id=second_life_stream, event_type="gameplay.character.life_state_changed",
            payload={"actor_ref": second_member, "from_state": "alive", "to_state": "dead"},
            command_id="life:other-death", event_time=42,
        )
        winner = _authority(second)
        loser = _authority(first)
        if interleaving != "projection-auto-init":
            assert _initialize(winner).committed
        receipt = snapshot = None
        command_id = f"morale-refold:{death.event_id}"
        historical = {roster_stream: 2, first_life_stream: 2, second_life_stream: 1}
        current = historical | {roster_stream: 3, second_life_stream: 2}

        def commit_winner():
            nonlocal receipt, snapshot
            assert receipt is None
            if different_cause or unrelated:
                winning_command = command_id if different_cause else "morale:other-command"
                receipt = winner._pool.adjust(
                    fact_type=MORALE_FACT, delta=Decimal("-50"), reason_code="manual_authority",
                    command_id=winning_command, idempotency_key=winning_command, expected_revision=1,
                    causation_id=other_death.event_id, correlation_id=f"siege:{ORGANIZATION}",
                    model_ref="morale_refold@1", event_time=death.event_time,
                    input_revision_vector=historical, read_stream_revisions=current,
                )
            else:
                receipt = winner.refold_after_casualty(death_event_id=death.event_id)
            assert receipt.committed and len(receipt.committed_event_ids) == 1
            transaction = second.get_transaction(receipt.transaction_id)
            for stream, revision in historical.items():
                assert transaction.pinned_revisions[f"input:{stream}"] == revision
                assert transaction.read_stream_revisions[stream] == current[stream]
            event = second.get_event(receipt.committed_event_ids[0])
            expected_cause = other_death.event_id if different_cause or unrelated else death.event_id
            assert event.causation_id == expected_cause and event.event_time == 42
            assert winner.projection(MORALE_FACT).value == Decimal("50")
            if damaged:
                _corrupt_position(path, receipt)
            snapshot = second.export_snapshot()

        if interleaving.endswith("projection") or interleaving == "projection-auto-init":
            target, name = loser, "projection"
        elif interleaving.endswith("pool-read"):
            target, name = loser._pool, "_read"
        else:
            target, name = first, "append_batch"
        invoke = getattr(target, name)

        def after_winner(*args, **kwargs):
            commit_winner()
            return invoke(*args, **kwargs)

        with monkeypatch.context() as patches:
            patches.setattr(target, name, after_winner)
            if unrelated:
                with pytest.raises(PoolError, match="^revision_conflict$"):
                    loser.refold_after_casualty(death_event_id=death.event_id)
                assert first.get_by_idempotency("actor_gameplay.morale_domain", command_id) is None
            elif interleaving == "damaged-append":
                with pytest.raises(PoolError, match="^pool_replay_transaction_mismatch$"):
                    loser.refold_after_casualty(death_event_id=death.event_id)
            else:
                observed = loser.refold_after_casualty(death_event_id=death.event_id)
                if different_cause or damaged:
                    code = "idempotency_key_reused" if different_cause else "morale_replay_transaction_mismatch"
                    assert not observed.committed and observed.failure.error_code == code
                else:
                    assert observed == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert first.export_snapshot() == snapshot
        assert len(first.read_stream(MORALE_FACT)) == 2

    with closing(DurableGameplayEventStore(path)) as reopened:
        if unrelated:
            assert reopened.get_by_idempotency("actor_gameplay.morale_domain", command_id) is None
        else:
            retry = _authority(reopened).refold_after_casualty(death_event_id=death.event_id)
            if damaged or different_cause:
                code = "idempotency_key_reused" if different_cause else "morale_replay_transaction_mismatch"
                assert not retry.committed and retry.failure.error_code == code
            else:
                assert retry == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert reopened.export_snapshot() == snapshot


@pytest.mark.parametrize("damage", [False, True], ids=["intact", "damaged"])
def test_morale_initialize_concurrent_append_control(tmp_path, monkeypatch, damage):
    path = tmp_path / "morale.sqlite"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        original_append = first.append_batch
        receipt = snapshot = None

        def append_after_winner(batch):
            nonlocal receipt, snapshot
            receipt = _initialize(_authority(second))
            assert receipt.committed
            if damage:
                _corrupt_position(path, receipt)
            snapshot = second.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(first, "append_batch", append_after_winner)
        if damage:
            with pytest.raises(PoolError, match="^pool_replay_transaction_mismatch$"):
                _initialize(_authority(first))
        else:
            observed = _initialize(_authority(first))
            assert observed == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert first.export_snapshot() == snapshot
    with closing(DurableGameplayEventStore(path)) as reopened:
        if damage:
            with pytest.raises(PoolError, match="^pool_replay_transaction_mismatch$"):
                _initialize(_authority(reopened))
        else:
            assert _initialize(_authority(reopened)) == observed
        assert len(reopened.read_stream(MORALE_FACT)) == 1
        assert reopened.export_snapshot() == snapshot
