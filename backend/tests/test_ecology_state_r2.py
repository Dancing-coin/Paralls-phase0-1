from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.ecology_runtime import EcologyHazardAuthority
from app.gameplay.event_store import DurableGameplayEventStore, decode_durable_json, encode_durable_json
from app.gameplay.semantic_authority import SemanticSettlementAuthority
from app.gameplay.semantic_registry import SemanticRegistry
from test_infra_ecology_drought_state_obligation import (
    STREAM as DROUGHT_STREAM,
    _apply as apply_drought,
    _seed_process,
)
from test_infra_ecology_frost_state_action import _command as dispel_command
from test_infra_ecology_frost_state_obligation import _apply as apply_frost, _seed


@pytest.mark.parametrize("operation", ["frost_apply", "drought_apply", "frost_dispel"])
@pytest.mark.parametrize("damage", ["intact", "command_id", "global_sequence_range", "resulting_stream_revisions"])
def test_ecology_state_retry_checks_durable_receipt(tmp_path, operation, damage):
    path = tmp_path / "ecology.sqlite3"
    with closing(DurableGameplayEventStore(path)) as store:
        if operation == "drought_apply":
            _, _, source_id, source_revision = _seed_process(store)
            original_revision = store.get_stream_head(DROUGHT_STREAM)

            def retry(store):
                return apply_drought(
                    EcologyHazardAuthority(store=store),
                    expected_revision=original_revision,
                    source_event_id=source_id,
                    source_event_revision=source_revision,
                )

        else:
            _, authority = _seed(store)
            if operation == "frost_apply":

                def retry(store):
                    return apply_frost(EcologyHazardAuthority(store=store))

            else:
                assert apply_frost(authority).committed
                command = dispel_command(store)

                def retry(store):
                    return SemanticSettlementAuthority(
                        store=store, registry=SemanticRegistry()
                    ).settle_closed_ecology_frost_state_action(command)

        original = retry(store)
        assert original.committed

    if damage != "intact":
        with closing(sqlite3.connect(path)) as connection, connection:
            (raw,) = connection.execute(
                "SELECT result FROM transactions WHERE transaction_id=?", (original.transaction_id,)
            ).fetchone()
            receipt = json.loads(decode_durable_json(raw))
            if damage == "command_id":
                receipt[damage] = "command:unrelated"
            elif damage == "global_sequence_range":
                receipt[damage] = [sequence + 1 for sequence in receipt[damage]]
            else:
                receipt[damage] = {stream: revision + 1 for stream, revision in receipt[damage].items()}
            assert connection.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (encode_durable_json(json.dumps(receipt)), original.transaction_id),
            ).rowcount == 1

    with closing(DurableGameplayEventStore(path)) as store:
        before = store.export_snapshot()
        result = retry(store)
        if damage == "intact":
            assert result == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not result.committed
            assert result.failure is not None
            assert result.failure.error_code == "ecology_state_receipt_invalid"
        assert store.export_snapshot() == before
