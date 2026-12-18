from contextlib import closing
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, encode_durable_json
from app.gameplay.ownership_runtime import OwnershipAuthorityService
import test_inf4u_municipal_drought_assessment_certificate as fixture
import test_infra_weather_front_government_drought_advisory as source


@pytest.mark.parametrize("race", ["ownership-head", "projection", "intact-append", "damaged-append"])
def test_certificate_concurrent_receipt(tmp_path, monkeypatch, race):
    path = tmp_path / "certificate.sqlite3"
    with closing(DurableGameplayEventStore(path)) as reader, closing(DurableGameplayEventStore(path)) as writer:
        with monkeypatch.context() as patch:
            patch.setattr(source, "GameplayEventStore", lambda: reader)
            store, advisory_id = fixture._setup_completed_assessment()
        assert store is reader
        intent = fixture._intent_for(reader, advisory_id)
        reader_authority = OwnershipAuthorityService(store=reader)
        writer_authority = OwnershipAuthorityService(store=writer)
        winner = None
        snapshot = None
        method = {"ownership-head": "get_stream_head", "projection": "read_events",
                  "intact-append": "append_batch", "damaged-append": "append_batch"}[race]
        original = getattr(reader, method)

        def interleave(*args, **kwargs):
            nonlocal winner, snapshot
            if race == "ownership-head" and args != ("gameplay:ownership",):
                return original(*args, **kwargs)
            if winner is None:
                winner = writer_authority.grant_municipal_drought_assessment_certificate(intent)
                assert winner.committed, winner.failure
                if race == "damaged-append":
                    changed = winner.model_copy(update={"committed_event_ids": []})
                    with closing(sqlite3.connect(path)) as connection, connection:
                        mutation = connection.execute(
                            "UPDATE transactions SET result=? WHERE transaction_id=?",
                            (encode_durable_json(changed.model_dump_json()), winner.transaction_id),
                        )
                        assert mutation.rowcount == 1
                snapshot = writer.export_snapshot()
            return original(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(reader, method, interleave)
            result = reader_authority.grant_municipal_drought_assessment_certificate(intent)
        assert winner is not None
        assert reader.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        cold = OwnershipAuthorityService(store=reopened).grant_municipal_drought_assessment_certificate(intent)
        assert reopened.export_snapshot() == snapshot
    if race == "damaged-append":
        assert not cold.committed and cold.failure.error_code == "ownership_replay_event_count_mismatch"
    else:
        assert cold == winner.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert result == cold
