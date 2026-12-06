from __future__ import annotations

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.information_runtime import INFORMATION_REPORT_EVENT
from app.gameplay.settlement_plan import build_atomic_event_batch
from test_morale_refold_runtime import ORGANIZATION, ROLE, _authority, _seed_garrison
from test_siege_information_runtime import _report_authority, _signed_report_receipt


RECIPIENT = "character:defender-1"


def _source(store, *, event_time=5):
    _seed_garrison(store, members=tuple(f"character:defender-{i}" for i in range(4)))
    result = _authority(store).initialize(
        organization_ref=ORGANIZATION, role_ref=ROLE, command_id="report-read:init",
        idempotency_key="report-read:init", event_time=event_time,
    )
    assert result.committed
    return store.get_event(result.committed_event_ids[0])


def _publish(authority, source, *, name="arbitrary", tick=12, end=60):
    receipt = _signed_report_receipt(
        source, receipt_id=f"receipt:{name}", report_ref=f"report:{name}",
        effective_from=10, effective_to=end,
    )
    result = authority.publish_siege_report(receipt=receipt, world_now=tick)
    assert result.committed, result.error_code
    return receipt


@pytest.mark.parametrize("reopen", [False, True])
def test_source_report_discovers_arbitrary_reference_and_historical_delivery(tmp_path, reopen):
    schemas = create_stormnight_event_schema_registry()
    database = tmp_path / "reports.sqlite"
    store = DurableGameplayEventStore(database, event_schema_registry=schemas)
    try:
        source = _source(store)
        authority = _report_authority(store)
        _publish(authority, source)
        if reopen:
            store.close()
            store = DurableGameplayEventStore(database, event_schema_registry=schemas)
            authority = _report_authority(store)
        before = store.export_snapshot()
        for tick, principal, expected in (
            (11, RECIPIENT, None), (12, RECIPIENT, (12, 0)),
            (44, RECIPIENT, (12, 32)), (60, RECIPIENT, None),
            (12, "character:other", None),
        ):
            view = authority.read_report_for_source(
                recipient_ref=principal, source_event_id=source.event_id, as_of_tick=tick,
            )
            actual = None if view is None else (view.known_time, view.freshness)
            assert actual == expected
            if view is not None:
                assert view.report_ref == "report:arbitrary"
        assert store.export_snapshot() == before
    finally:
        store.close()


def test_source_report_selects_earliest_visible_delivery_and_respects_expiry():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source, name="z-first", end=20)
    _publish(authority, source, name="a-second", tick=15)
    before = store.export_snapshot()
    for tick, name, known in ((15, "z-first", 12), (20, "a-second", 15)):
        view = authority.read_report_for_source(
            recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=tick,
        )
        assert (view.report_ref, view.known_time) == (f"report:{name}", known)
    assert store.export_snapshot() == before


def test_source_report_requires_matching_committed_source_and_delivery():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    before = store.export_snapshot()
    for source_id in (source.event_id, "event:missing"):
        assert authority.read_report_for_source(
            recipient_ref=RECIPIENT, source_event_id=source_id, as_of_tick=15,
        ) is None
    assert store.export_snapshot() == before


@pytest.mark.parametrize("changes", [
    {"recipient_ref": "authority:other"}, {"source_event_id": ""},
    {"as_of_tick": -1}, {"as_of_tick": True},
])
def test_source_report_rejects_invalid_read_input(changes):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    authority = _report_authority(store)
    arguments = dict(recipient_ref=RECIPIENT, source_event_id="event:missing", as_of_tick=15)
    arguments.update(changes)
    before = store.export_snapshot()
    with pytest.raises(ValueError, match="^information_report_read_input_invalid$"):
        authority.read_report_for_source(**arguments)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("event_time", [None, 25])
def test_source_report_requires_provable_source_time_before_delivery(event_time):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store, event_time=event_time)
    authority = _report_authority(store)
    _publish(authority, source)
    before = store.export_snapshot()
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=30,
    ) is None
    assert store.export_snapshot() == before


def test_source_report_ignores_reports_for_another_source():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source)
    batch = build_atomic_event_batch(
        command_id="source-read:other", principal_ref="authority:character:life-state",
        stream_id="gameplay:character:life:character:other", expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": "character:other", "from_state": "alive", "to_state": "dead",
        }),), idempotency_key="source-read:other", causation_id="event:other",
        correlation_id="correlation:other",
    )
    batch = batch.model_copy(update={"events": [
        batch.events[0].model_copy(update={"event_time": 5})
    ]}, deep=True)
    other = store.append_batch(batch)
    assert other.committed
    before = store.export_snapshot()
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=other.committed_event_ids[0], as_of_tick=15,
    ) is None
    assert store.export_snapshot() == before


@pytest.mark.parametrize("same_stream", [False, True])
def test_candidate_cannot_borrow_another_sources_valid_report(same_stream):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source)
    report, = store.read_events(event_type=INFORMATION_REPORT_EVENT)
    other_batch = build_atomic_event_batch(
        command_id="binding:source", principal_ref="authority:character:life-state",
        stream_id="gameplay:character:life:character:other", expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": "character:other", "from_state": "alive", "to_state": "dead",
        }),), idempotency_key="binding:source", causation_id="event:other",
        correlation_id="correlation:other",
    )
    other_batch = other_batch.model_copy(update={"events": [
        other_batch.events[0].model_copy(update={"event_time": 5})
    ]}, deep=True)
    result = store.append_batch(other_batch)
    assert result.committed
    other = store.get_event(result.committed_event_ids[0])
    payload = {**report.payload, "source_event_id": other.event_id,
               "source_stream_id": other.stream_id, "source_revision": other.stream_revision}
    fake = build_atomic_event_batch(
        command_id="binding:untrusted", principal_ref="authority:untrusted",
        stream_id=report.stream_id if same_stream else "gameplay:information:untrusted",
        expected_revision=1 if same_stream else 0,
        event_specs=((INFORMATION_REPORT_EVENT, payload),),
        idempotency_key="binding:untrusted", causation_id=other.event_id,
        correlation_id="correlation:untrusted",
    )
    fake = fake.model_copy(update={"events": [fake.events[0].model_copy(update={
        "event_time": 12, "visibility_policy": f"actor:{RECIPIENT}",
    })]}, deep=True)
    assert store.append_batch(fake).committed
    before = store.export_snapshot()
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=other.event_id, as_of_tick=15,
    ) is None
    assert store.export_snapshot() == before
