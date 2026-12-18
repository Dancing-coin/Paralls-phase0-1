from contextlib import closing
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, encode_durable_json
from app.gameplay.ownership_runtime import OwnershipAuthorityService, OwnershipRuntimeError
from test_ownership_bond_lifecycle import TARGET, append_source_event, command, grant


def prepare_command(service, operation):
    if operation.endswith(("title", "right")):
        args = {
            "command_id": "cmd:tested-right",
            "asset_ref": TARGET,
            "right_id": "right:tested",
            "idempotency_key": "tested-right",
            "causation_id": "evt:source",
            "correlation_id": "corr:ownership",
        }
        if operation.endswith("right"):
            args["bond_type"] = "custody"
        if operation.startswith("grant"):
            return args | {"holder_ref": "actor:alice"}
        grant_operation = "grant_right" if operation.endswith("right") else "grant_initial_title"
        assert getattr(service, grant_operation)(**(args | {
            "command_id": "cmd:seed-right",
            "idempotency_key": "seed-right",
            "holder_ref": "actor:alice",
        })).committed
        return args | {"from_holder_ref": "actor:alice", "to_holder_ref": "actor:bob"}

    if operation == "grant_bond":
        return grant("tested", 0)
    assert service.grant_bond(**grant("seed", 0, term_expires_at=10)).committed
    args = command("tested-bond", 1)
    if operation == "revoke_bond":
        return args | {"bond_ref": "bond:seed", "reason_code": "party_requested"}
    if operation == "expire_bond":
        return args | {"bond_ref": "bond:seed", "world_tick": 10}
    if operation == "transfer_bond":
        return args | {
            "bond_ref": "bond:seed",
            "new_bond_ref": "bond:tested",
            "new_subject": "actor:bob",
            "source_event_ref": "evt:source",
        }
    return args | {
        "old_bond_ref": "bond:seed",
        "new_bond_ref": "bond:tested",
        "subject_ref": "actor:alice",
        "target_ref": TARGET,
        "bond_type": "custody",
        "scope": "region:north",
        "term_expires_at": 12,
        "source_event_ref": "evt:source",
    }


@pytest.mark.parametrize("operation", [
    "grant_initial_title", "transfer_title", "grant_right", "transfer_right",
    "grant_bond", "revoke_bond", "transfer_bond", "supersede_bond", "expire_bond",
])
@pytest.mark.parametrize("interleaving", ["projection", "intact-append", "damaged-append"])
def test_ownership_concurrent_exact_retry(tmp_path, monkeypatch, operation, interleaving):
    path = tmp_path / "ownership.sqlite"
    damaged = interleaving == "damaged-append"

    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        append_source_event(second)
        writer = OwnershipAuthorityService(store=second)
        args = prepare_command(writer, operation)
        invoke = getattr(OwnershipAuthorityService(store=first), operation)
        before = second.get_last_global_sequence()
        receipt = None

        def commit_winner():
            nonlocal receipt
            assert receipt is None
            receipt = getattr(writer, operation)(**args)
            assert receipt.committed
            if damaged:
                truncated = receipt.model_copy(update={"committed_event_ids": receipt.committed_event_ids[:-1]})
                with closing(sqlite3.connect(path)) as connection, connection:
                    cursor = connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(truncated.model_dump_json()), receipt.transaction_id),
                    )
                    assert cursor.rowcount == 1

        with monkeypatch.context() as patches:
            if interleaving == "projection":
                read = first.read_events

                def read_after_winner():
                    commit_winner()
                    return read()

                patches.setattr(first, "read_events", read_after_winner)
            else:
                append = first.append_batch

                def append_after_winner(batch, **kwargs):
                    commit_winner()
                    return append(batch, **kwargs)

                patches.setattr(first, "append_batch", append_after_winner)

            if damaged:
                with pytest.raises(OwnershipRuntimeError, match="^ownership_replay_event_count_mismatch$"):
                    invoke(**args)
            else:
                retry = invoke(**args)
                assert receipt is not None
                expected = receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
                assert retry == expected

        assert receipt is not None
        assert second.get_last_global_sequence() == before + len(receipt.committed_event_ids)
        snapshot = second.export_snapshot()
        assert first.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        invoke = getattr(OwnershipAuthorityService(store=reopened), operation)
        if damaged:
            with pytest.raises(OwnershipRuntimeError, match="^ownership_replay_event_count_mismatch$"):
                invoke(**args)
        else:
            assert invoke(**args) == expected
        assert reopened.export_snapshot() == snapshot
