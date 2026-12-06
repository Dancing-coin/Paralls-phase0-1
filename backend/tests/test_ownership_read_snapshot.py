from __future__ import annotations

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.ownership_runtime import OwnershipAuthorityService, OwnershipRuntimeError


@pytest.mark.parametrize("durable", [False, True], ids=["memory", "sqlite"])
def test_ownership_snapshot_reuses_stable_head_and_refreshes_after_real_commits(tmp_path, monkeypatch, durable):
    database = tmp_path / "ownership.sqlite"
    store = DurableGameplayEventStore(database) if durable else GameplayEventStore()
    try:
        writer = OwnershipAuthorityService(store=store)
        grant = writer.grant_initial_title(
            command_id="grant", asset_ref="asset:observatory", holder_ref="actor:alice",
            right_id="right:observatory", idempotency_key="grant",
            causation_id="cause", correlation_id="corr",
        )
        assert grant.committed
        reader = OwnershipAuthorityService(store=store)
        reads = []
        read_events = store.read_events

        def counted_read_events(**kwargs):
            reads.append(kwargs)
            return read_events(**kwargs)

        monkeypatch.setattr(store, "read_events", counted_read_events)

        def fragment(holder, revision):
            return reader.build_package_declared_negotiated_exchange_fragment(
                provider_holder_ref=holder, receiver_holder_ref="actor:receiver",
                source_ref="source:observatory", asset_ref="asset:observatory",
                outcome_ref="outcome:exchange", package_revision="1.0.0",
                expected_revision=revision,
            )

        def transfer(authority, name, previous, current):
            return authority.transfer_title(
                command_id=name, asset_ref="asset:observatory", right_id="right:observatory",
                from_holder_ref=previous, to_holder_ref=current, idempotency_key=name,
                causation_id="cause", correlation_id="corr",
            )

        expected = fragment("actor:alice", 1)
        before = store.export_snapshot()
        reads.clear()
        for _ in range(3):
            assert fragment("actor:alice", 1) == expected
            with pytest.raises(OwnershipRuntimeError, match="^ownership_right_holder_mismatch$"):
                transfer(reader, "bad", "actor:wrong", "actor:bob")
        assert reads == []
        assert store.export_snapshot() == before

        moved = transfer(writer, "external-transfer", "actor:alice", "actor:bob")
        assert moved.committed
        reads.clear()
        with pytest.raises(OwnershipRuntimeError, match="^revision_conflict$"):
            fragment("actor:alice", 1)
        with pytest.raises(OwnershipRuntimeError, match="^ownership_right_holder_mismatch$"):
            fragment("actor:alice", 2)
        bob = fragment("actor:bob", 2)
        assert bob.event_specs["gameplay:ownership"][0][1]["from_holder_ref"] == "actor:bob"
        assert len(reads) == 1

        assert transfer(reader, "own-transfer", "actor:bob", "actor:carol").committed
        reads.clear()
        with pytest.raises(OwnershipRuntimeError, match="^ownership_right_holder_mismatch$"):
            fragment("actor:bob", 3)
        carol = fragment("actor:carol", 3)
        assert carol.event_specs["gameplay:ownership"][0][1]["from_holder_ref"] == "actor:carol"
        assert len(reads) == 1
        before = store.export_snapshot()
        reads.clear()
        duplicate = transfer(reader, "own-transfer", "actor:bob", "actor:carol")
        assert duplicate.committed and duplicate.idempotency_status == "duplicate_replayed"
        assert fragment("actor:carol", 3) == carol
        assert reads == []
        assert store.export_snapshot() == before
    finally:
        if durable:
            store.close()

    if durable:
        reopened = DurableGameplayEventStore(database)
        try:
            service = OwnershipAuthorityService(store=reopened)
            assert service.build_package_declared_negotiated_exchange_fragment(
                provider_holder_ref="actor:carol", receiver_holder_ref="actor:receiver",
                source_ref="source:observatory", asset_ref="asset:observatory",
                outcome_ref="outcome:exchange", package_revision="1.0.0", expected_revision=3,
            ) == carol
            assert reopened.export_snapshot() == before
        finally:
            reopened.close()
