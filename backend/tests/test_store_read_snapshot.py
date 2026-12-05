from concurrent.futures import ThreadPoolExecutor

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.owner_runtime_base import StoreReadSnapshot
from app.gameplay.ownership_runtime import OwnershipAuthorityService


def grant(store, name="one"):
    return OwnershipAuthorityService(store=store).grant_initial_title(
        command_id=f"cmd:grant:{name}", asset_ref=f"asset:{name}",
        holder_ref="actor:alice", right_id=f"right:{name}",
        idempotency_key=f"grant:{name}", causation_id="cause", correlation_id="corr",
    )


def test_snapshot_reuses_empty_and_populated_head(monkeypatch):
    store = GameplayEventStore()
    snapshot = StoreReadSnapshot(store=store)
    read = store.read_events
    calls = []

    def capture(**kwargs):
        calls.append(kwargs)
        return read(**kwargs)

    monkeypatch.setattr(store, "read_events", capture)
    empty = snapshot.read_events()
    assert empty == ()
    assert snapshot.read_events() is empty
    assert calls == [{"limit": 0}]
    assert grant(store).committed
    calls.clear()
    events = snapshot.read_events()
    assert len(events) == 1
    assert snapshot.read_events() is events
    assert calls == [{"limit": 1}]
    assert grant(store, "two").committed
    assert len(snapshot.read_events()) == 2
    assert len(events) == 1
    assert store.get_last_global_sequence() == 2


def test_snapshot_keeps_captured_cut_when_append_races(monkeypatch):
    store = GameplayEventStore()
    assert grant(store).committed
    snapshot = StoreReadSnapshot(store=store)
    get_head = store.get_last_global_sequence
    appended = False

    def capture_then_append():
        nonlocal appended
        cut = get_head()
        if not appended:
            appended = True
            assert grant(store, "two").committed
        return cut

    monkeypatch.setattr(store, "get_last_global_sequence", capture_then_append)
    first = snapshot.read_events()
    assert [event.global_sequence for event in first] == [1]
    assert [event.global_sequence for event in snapshot.read_events()] == [1, 2]
    assert len(first) == 1


def test_failed_read_does_not_install_new_head(monkeypatch):
    store = GameplayEventStore()
    assert grant(store).committed
    snapshot = StoreReadSnapshot(store=store)
    first = snapshot.read_events()
    assert grant(store, "two").committed
    read = store.read_events

    def fail(**kwargs):
        raise OSError("snapshot read interrupted")

    monkeypatch.setattr(store, "read_events", fail)
    with pytest.raises(OSError, match="snapshot read interrupted"):
        snapshot.read_events()
    monkeypatch.setattr(store, "read_events", read)
    assert len(snapshot.read_events()) == 2
    assert len(first) == 1


def test_snapshot_concurrent_readers_share_one_history_read(monkeypatch):
    store = GameplayEventStore()
    assert grant(store).committed
    snapshot = StoreReadSnapshot(store=store)
    read = store.read_events
    calls = []

    def capture(**kwargs):
        calls.append(kwargs)
        return read(**kwargs)

    monkeypatch.setattr(store, "read_events", capture)
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: snapshot.read_events(), range(20)))
    assert all(events is results[0] for events in results)
    assert calls == [{"limit": 1}]


def test_snapshot_detached_from_store_and_rebuilt_after_reopen(tmp_path):
    path = tmp_path / "events.sqlite"
    store = DurableGameplayEventStore(path)
    other = DurableGameplayEventStore(path)
    try:
        assert grant(store).committed
        snapshot = StoreReadSnapshot(store=store)
        original = snapshot.read_events()
        assert grant(other, "two").committed
        current = snapshot.read_events()
        assert len(current) == 2
        assert len(original) == 1
        assert list(current) == store.read_events()
        # Borrowed events are mutable models, isolated from stored source events.
        current[0].payload["holder_ref"] = "actor:tampered"
        assert store.get_event(current[0].event_id).payload["holder_ref"] == "actor:alice"
    finally:
        other.close()
        store.close()
    reopened = DurableGameplayEventStore(path)
    try:
        restored = StoreReadSnapshot(store=reopened).read_events()
        assert len(restored) == 2
        assert restored[0].payload["holder_ref"] == "actor:alice"
        assert list(restored) == reopened.read_events()
    finally:
        reopened.close()


def test_snapshot_does_not_cache_rolled_back_group_events(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "rollback.sqlite")
    try:
        assert grant(store).committed
        snapshot = StoreReadSnapshot(store=store)
        before = snapshot.read_events()
        with pytest.raises(RuntimeError, match="abort group"):
            with store.group_commit():
                assert grant(store, "aborted").committed
                assert len(snapshot.read_events()) == 2
                raise RuntimeError("abort group")
        assert grant(store, "committed").committed
        current = snapshot.read_events()
        assert list(current) == store.read_events()
        assert current[-1].payload["asset_ref"] == "asset:committed"
        assert len(before) == 1
    finally:
        store.close()
