from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.pool_runtime import PoolError
from app.gameplay.replay import GameplayProjectionReplay
from test_information_source_report_read import RECIPIENT, _publish
from test_morale_refold_runtime import (
    MORALE_FACT, ORGANIZATION, ROLE, _append, _authority, _seed_garrison,
)
from test_siege_information_runtime import _report_authority


def _same_tick_history(store, *, on_initialized=None):
    members = tuple(f"character:defender-{index}" for index in range(4))
    _seed_garrison(store, members=members)
    authority = _authority(store)
    initialized = authority.initialize(
        organization_ref=ORGANIZATION, role_ref=ROLE,
        command_id="morale:revision:init", idempotency_key="morale:revision:init",
        event_time=42,
    )
    assert initialized.committed
    if on_initialized is not None:
        on_initialized(store.get_event(initialized.committed_event_ids[0]))
    death = _append(
        store, principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{members[0]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[0], "from_state": "alive", "to_state": "dead"},
        command_id="morale:revision:death", event_time=42,
    )
    adjusted = authority.refold_after_casualty(death_event_id=death.event_id)
    assert adjusted.committed
    return initialized, adjusted


def _read(authority, *, revision=None, tick=44):
    return authority.projection_at(
        MORALE_FACT, organization_ref=ORGANIZATION, role_ref=ROLE,
        as_of_tick=tick, source_revision=revision,
    )


@pytest.mark.parametrize("reopen", [False, True])
def test_morale_exact_revision_preserves_same_tick_history_after_reopen(tmp_path, reopen):
    schemas = create_stormnight_event_schema_registry()
    database = tmp_path / "morale-revision.sqlite"
    store = DurableGameplayEventStore(database, event_schema_registry=schemas)
    try:
        _same_tick_history(store)
        if reopen:
            store.close()
            store = DurableGameplayEventStore(database, event_schema_registry=schemas)
        authority = _authority(store)
        before = store.export_snapshot()
        for revision, value in ((1, "100"), (2, "75"), (None, "75")):
            result = _read(authority, revision=revision)
            assert result is not None
            projection, event_time, vector = result
            assert projection.value == Decimal(value)
            assert projection.source_revision == (revision or 2)
            assert event_time == 42
            assert vector[MORALE_FACT] == projection.source_revision
        assert _read(authority, revision=1, tick=41) is None
        assert _read(authority, revision=2, tick=41) is None
        assert _read(authority, revision=3) is None
        assert store.export_snapshot() == before
    finally:
        store.close()


@pytest.mark.parametrize("revision", [0, -1, True, 1.5, "1"])
def test_morale_exact_revision_rejects_invalid_revision_without_writes(revision):
    store = GameplayEventStore()
    _same_tick_history(store)
    before = store.export_snapshot()
    with pytest.raises(PoolError, match="^morale_read_revision_invalid$"):
        _read(_authority(store), revision=revision)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("checkpoint_before_delivery", [True, False])
def test_source_reads_survive_checkpoint_and_nonempty_tail(tmp_path, checkpoint_before_delivery):
    schemas = create_stormnight_event_schema_registry()
    database = tmp_path / "source-recovery.sqlite"
    store = DurableGameplayEventStore(database, event_schema_registry=schemas)
    replay = GameplayProjectionReplay(projector_id="test.source-recovery", projector_version="1")
    checkpoint = None

    def publish_and_checkpoint(source):
        nonlocal checkpoint
        if checkpoint_before_delivery:
            checkpoint = replay.create_checkpoint(store.read_events())
            store.save_projection_checkpoint(checkpoint)
        _publish(_report_authority(store), source, name="recovery-old", tick=43)
        if not checkpoint_before_delivery:
            checkpoint = replay.create_checkpoint(store.read_events())
            store.save_projection_checkpoint(checkpoint)

    try:
        initialized, adjusted = _same_tick_history(store, on_initialized=publish_and_checkpoint)
        original = store.get_event(initialized.committed_event_ids[0])
        later = store.get_event(adjusted.committed_event_ids[0])
        _publish(_report_authority(store), later, name="recovery-new", tick=45)
        store.close()
        store = DurableGameplayEventStore(database, event_schema_registry=schemas)
        recovered = store.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert recovered == checkpoint
        before = store.export_snapshot()
        events = store.read_events()
        tail = [event for event in events if event.global_sequence > recovered.last_global_sequence]
        assert tail
        assert later.event_id in {event.event_id for event in tail}
        full = replay.full_replay(events)
        resumed = replay.checkpoint_plus_tail_replay(recovered, tail)
        assert full.succeeded and resumed.succeeded
        assert resumed.state == full.state
        assert resumed.source_revision_vector == full.source_revision_vector
        assert resumed.applied_event_ids == full.applied_event_ids

        reports = _report_authority(store)
        morale = _authority(store)
        for source, value, delivered_at in ((original, "100", 43), (later, "75", 45)):
            for tick in (42, 44, 45, 60):
                report = reports.read_report_for_source(
                    recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=tick,
                )
                if delivered_at <= tick < 60:
                    assert report is not None
                    assert report.known_time == delivered_at
                    assert report.report_ref == ("report:recovery-old" if value == "100" else "report:recovery-new")
                else:
                    assert report is None
                assert reports.read_report_for_source(
                    recipient_ref="character:outsider", source_event_id=source.event_id,
                    as_of_tick=tick,
                ) is None
                projection, event_time, vector = _read(
                    morale, revision=source.stream_revision, tick=tick,
                )
                assert projection.value == Decimal(value)
                assert projection.source_revision == source.stream_revision
                assert event_time == 42
                assert vector[MORALE_FACT] == source.stream_revision
        assert store.export_snapshot() == before
    finally:
        store.close()


def test_morale_exact_revision_still_requires_committed_receipt():
    store = GameplayEventStore()
    initialized, _ = _same_tick_history(store)
    key = ("actor_gameplay.morale_domain", "morale:revision:init")
    store._idempotency_results[key] = initialized.model_copy(
        update={"committed_event_ids": []}, deep=True,
    )
    before = store.export_snapshot()
    assert _read(_authority(store), revision=1) is None
    assert store.export_snapshot() == before


def test_delivered_revision_cannot_be_replaced_by_undelivered_same_tick_update():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reports = _report_authority(store)
    initialized, adjusted = _same_tick_history(
        store, on_initialized=lambda source: _publish(
            reports, source, name="revision-one", tick=43,
        ),
    )
    original = store.get_event(initialized.committed_event_ids[0])
    later = store.get_event(adjusted.committed_event_ids[0])
    before = store.export_snapshot()
    first = reports.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=original.event_id, as_of_tick=44,
    )
    assert first is not None and first.known_time == 43
    assert reports.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=later.event_id, as_of_tick=44,
    ) is None
    projection, event_time, _ = _read(_authority(store), revision=original.stream_revision)
    assert projection.value == Decimal("100")
    assert projection.source_revision == original.stream_revision
    assert event_time == 42
    assert store.export_snapshot() == before

    _publish(reports, later, name="revision-two", tick=45)
    before = store.export_snapshot()
    second = reports.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=later.event_id, as_of_tick=45,
    )
    assert second is not None and second.known_time == 45
    projection, event_time, _ = _read(_authority(store), revision=later.stream_revision, tick=45)
    assert projection.value == Decimal("75")
    assert projection.source_revision == later.stream_revision
    assert event_time == 42
    assert store.export_snapshot() == before
