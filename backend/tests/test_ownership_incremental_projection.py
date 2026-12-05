from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.ownership_runtime import (
    OwnershipAuthorityService,
    OwnershipProjector,
    OwnershipRuntimeError,
)
from app.gameplay.pool_runtime import PoolAuthorityService, PoolDefinition


def grant(service, name="one"):
    return service.grant_initial_title(
        command_id=f"cmd:grant:{name}", asset_ref=f"asset:{name}",
        holder_ref="actor:alice", right_id=f"right:{name}",
        idempotency_key=f"grant:{name}", causation_id="cause", correlation_id="corr",
    )


def transfer(service, name="one"):
    return service.transfer_title(
        command_id=f"cmd:transfer:{name}", asset_ref=f"asset:{name}",
        right_id=f"right:{name}", from_holder_ref="actor:alice",
        to_holder_ref="actor:bob", idempotency_key=f"transfer:{name}",
        causation_id="cause", correlation_id="corr",
    )


def interleave_pool(store):
    result = PoolAuthorityService(store=store, owner_ref="Production").initialize(
        definition=PoolDefinition(
            fact_type="fact:facility:incremental:condition", lower=Decimal("0"),
            upper=Decimal("100"), initial=Decimal("100"),
        ),
        command_id="cmd:pool", idempotency_key="pool",
        causation_id="cause", correlation_id="corr", event_time=10,
    )
    assert result.committed


def history():
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    assert grant(service).committed
    interleave_pool(store)
    assert transfer(service).committed
    return store.read_events()


def test_incremental_matches_full_and_checkpoint_tail_with_interleaved_domain():
    events = history()
    projector = OwnershipProjector()
    current = projector.rebuild([])
    for event in events:
        current = projector.advance(current, [event], cut=event.global_sequence)
    full = projector.rebuild(events)
    assert current == full == projector.rebuild(events, checkpoint_at=1)
    assert current.cursor_global_sequence == len(events)
    assert current.source_revision_vector == {"gameplay:ownership": 2}
    assert projector.advance(current, [], cut=len(events)) is current
    assert projector.rebuild([]).projection_revision != current.projection_revision
    assert projector.rebuild(events).projection_revision == current.projection_revision


@pytest.mark.parametrize("case", ["gap", "duplicate", "truncated", "beyond_cut", "rewind"])
def test_incremental_rejects_incomplete_interval_without_mutating_previous(case):
    events = history()
    projector = OwnershipProjector()
    previous = projector.rebuild(events[:1])
    tail = events[1:]
    cut = len(events)
    if case == "gap":
        tail = tail[1:]
    elif case == "duplicate":
        tail = [tail[0], *tail]
    elif case == "truncated":
        tail = tail[:-1]
    elif case == "beyond_cut":
        cut -= 1
    else:
        cut = 0
        tail = []
    with pytest.raises(OwnershipRuntimeError, match="ownership_projection_interval_invalid"):
        projector.advance(previous, tail, cut=cut)
    assert previous == projector.rebuild(events[:1])


def test_incremental_orders_tail_and_preserves_legacy_digest():
    events = history()
    projector = OwnershipProjector()
    result = projector.advance(projector.rebuild([]), list(reversed(events)), cut=len(events))
    full = projector.rebuild(events)
    assert result == full
    assert replace(full, cursor_global_sequence=0).projection_revision == full.projection_revision


def test_failed_reducer_keeps_installed_projection_and_receipts(monkeypatch):
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    assert grant(service).committed
    previous = service.projection()
    assert grant(service, "two").committed
    assert grant(OwnershipAuthorityService(store=store), "three").committed
    events = store.read_events()
    read_events = store.read_events

    def corrupt_tail(**kwargs):
        tail = read_events(**kwargs)
        return [*tail[:-1], tail[-1].model_copy(update={"payload": {}})]

    monkeypatch.setattr(store, "read_events", corrupt_tail)
    with pytest.raises(OwnershipRuntimeError, match="ownership_event_payload_invalid"):
        service.projection()
    assert service._projection is previous
    monkeypatch.setattr(store, "read_events", read_events)
    assert service.projection() == OwnershipProjector().rebuild(events)
    assert store.read_events() == events


def test_missing_tail_rejects_command_with_zero_writes(monkeypatch):
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    assert grant(service).committed
    before = store.read_events()
    previous = service._projection
    monkeypatch.setattr(store, "read_events", lambda **kwargs: [])
    with pytest.raises(OwnershipRuntimeError, match="ownership_projection_interval_invalid"):
        transfer(service)
    assert service._projection is previous
    assert store.get_last_global_sequence() == len(before)
    assert store.get_by_idempotency(service._PRINCIPAL, "transfer:one") is None


def test_stale_candidate_cannot_commit_over_concurrent_writer(monkeypatch):
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    assert grant(service).committed
    service.projection()
    append_batch = store.append_batch
    appended = False

    def concurrent_append(batch):
        nonlocal appended
        if not appended:
            appended = True
            assert transfer(OwnershipAuthorityService(store=store)).committed
        return append_batch(batch)

    monkeypatch.setattr(store, "append_batch", concurrent_append)
    rejected = grant(service, "two")
    assert not rejected.committed
    assert rejected.failure.error_code == "revision_conflict"
    assert store.get_last_global_sequence() == 2
    assert service.projection().rights["right:one"].holder_ref == "actor:bob"


def test_normal_commands_use_bounded_tail_reads_and_exact_retries(monkeypatch):
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    reads = []
    read_events = store.read_events

    def capture_read(**kwargs):
        reads.append(kwargs)
        return read_events(**kwargs)

    monkeypatch.setattr(store, "read_events", capture_read)
    assert grant(service).committed
    assert transfer(service).committed
    before_retry = list(reads)
    assert transfer(service).idempotency_status == "duplicate_replayed"
    assert reads == before_retry
    assert reads == [{"global_sequence_after": 0, "limit": 1}]
    assert service.projection().rights["right:one"].holder_ref == "actor:bob"
    assert reads[-1] == {"global_sequence_after": 1, "limit": 1}


def test_cut_excludes_concurrently_appended_events_until_next_advance(monkeypatch):
    store = GameplayEventStore()
    service = OwnershipAuthorityService(store=store)
    assert grant(service).committed
    read_events = store.read_events
    appended = False

    def append_before_read(**kwargs):
        nonlocal appended
        if not appended:
            appended = True
            assert grant(OwnershipAuthorityService(store=store), "two").committed
        return read_events(**kwargs)

    monkeypatch.setattr(store, "read_events", append_before_read)
    assert service.projection().cursor_global_sequence == 1
    assert service.projection().cursor_global_sequence == 2


def test_concurrent_projection_reads_install_monotonic_cursor():
    store = GameplayEventStore()
    writer = OwnershipAuthorityService(store=store)
    reader = OwnershipAuthorityService(store=store)
    with ThreadPoolExecutor(max_workers=4) as executor:
        for index in range(6):
            assert grant(writer, str(index)).committed
            projections = list(executor.map(lambda _: reader.projection(), range(8)))
            assert {p.cursor_global_sequence for p in projections} == {index + 1}
    assert reader.projection() == OwnershipProjector().rebuild(store.read_events())


def test_durable_reopen_and_discarded_cache_rebuild_same_digest(tmp_path):
    path = tmp_path / "ownership.db"
    store = DurableGameplayEventStore(path)
    try:
        service = OwnershipAuthorityService(store=store)
        assert grant(service).committed
        interleave_pool(store)
        assert transfer(service).committed
        expected = service.projection()
    finally:
        store.close()
    reopened = DurableGameplayEventStore(path)
    try:
        restored = OwnershipAuthorityService(store=reopened)
        assert restored.projection() == expected
        assert transfer(restored).idempotency_status == "duplicate_replayed"
        assert OwnershipAuthorityService(store=reopened).projection() == expected
    finally:
        reopened.close()
