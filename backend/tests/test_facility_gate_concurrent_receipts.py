from contextlib import closing
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, encode_durable_json
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from test_facility_gate_layered_runtime import AUTHORITY, GATE, _authorities_for_store, _receipt


@pytest.mark.parametrize("race", ["projection", "intact-append", "damaged-append", "unrelated-projection", "unrelated-append"])
def test_layered_gate_impact_concurrent_receipt(tmp_path, monkeypatch, race):
    path = tmp_path / "facility.sqlite3"
    registry = create_stormnight_event_schema_registry()
    receipt = _receipt("impact:concurrent-signed-layered")
    with (
        closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as first,
        closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as second,
    ):
        _, reader_inputs, reader = _authorities_for_store(first, magnitude="270")
        _, writer_inputs, writer = _authorities_for_store(second, magnitude="270")
        assert reader_inputs.record_gate_impact_v2(receipt).committed
        arguments = dict(authority_ref=AUTHORITY, receipt_id=receipt.receipt_id)
        unrelated = race.startswith("unrelated")
        winner_id = receipt.receipt_id
        if unrelated:
            competitor = _receipt("impact:concurrent-unrelated-signed-layered")
            assert writer_inputs.record_gate_impact_v2(competitor).committed
            winner_id = competitor.receipt_id
        projection_race = race.endswith("projection")
        method = "read_stream" if projection_race else "append_batch"
        original = getattr(first, method)
        winner = snapshot = None

        def interleave(*args, **kwargs):
            nonlocal winner, snapshot
            if projection_race and not args[0].startswith(f"fact:facility:{GATE}:"):
                return original(*args, **kwargs)
            if winner is None:
                winner = writer.apply_signed_impact(
                    input_authority=writer_inputs, authority_ref=AUTHORITY, receipt_id=winner_id,
                )
                assert winner.committed and len(winner.committed_event_ids) > 1, winner
                if race == "damaged-append":
                    shortened = winner.model_copy(update={"committed_event_ids": winner.committed_event_ids[:-1]})
                    with closing(sqlite3.connect(path)) as connection, connection:
                        updated = connection.execute(
                            "UPDATE transactions SET result=? WHERE transaction_id=?",
                            (encode_durable_json(shortened.model_dump_json()), winner.transaction_id),
                        )
                        assert updated.rowcount == 1
                snapshot = second.export_snapshot()
            return original(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(first, method, interleave)
            result = reader.apply_signed_impact(input_authority=reader_inputs, **arguments)
        assert winner is not None
        assert first.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path, event_schema_registry=registry)) as reopened:
        _, inputs, authority = _authorities_for_store(reopened, magnitude="270")
        after_reopen = authority.apply_signed_impact(input_authority=inputs, **arguments)
        assert reopened.export_snapshot() == snapshot
    if unrelated:
        assert not result.committed
        assert result.failure.error_code == (
            "facility_impact_revision_conflict" if projection_race else "revision_conflict"
        )
        assert not after_reopen.committed
        assert after_reopen.failure.error_code == "facility_impact_revision_conflict"
        return
    if race == "damaged-append":
        assert not after_reopen.committed
        assert after_reopen.failure.error_code == "facility_replay_event_count_mismatch"
    else:
        assert after_reopen == winner.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert result == after_reopen
