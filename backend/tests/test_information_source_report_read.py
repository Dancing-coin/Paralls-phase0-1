from __future__ import annotations

import pytest

from app.gameplay.event_schema_registry import (
    EventSchemaRegistration, create_stormnight_event_schema_registry,
)
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.information_runtime import INFORMATION_REPORT_EVENT
from app.gameplay.settlement_plan import build_atomic_event_batch
from test_morale_refold_runtime import ORGANIZATION, ROLE, _authority, _seed_garrison
from test_siege_information_runtime import _report_authority, _signed_report_receipt


RECIPIENT = "character:defender-1"


@pytest.fixture(params=["memory", "sqlite", "reopen"])
def report_store(request, tmp_path):
    schemas = create_stormnight_event_schema_registry()
    schemas.register(EventSchemaRegistration(
        "gameplay.social.visibility_revoked", 1, "sha256:test:visibility-revoked:v1",
    ))
    database = tmp_path / "ordered-reports.sqlite"
    store = (GameplayEventStore(event_schema_registry=schemas) if request.param == "memory"
             else DurableGameplayEventStore(database, event_schema_registry=schemas))

    def reopen():
        nonlocal store
        if request.param == "reopen":
            store.close()
            store = DurableGameplayEventStore(database, event_schema_registry=schemas)
        return store

    try:
        yield store, reopen
    finally:
        if request.param != "memory":
            store.close()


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


def test_source_read_reuses_event_snapshot_until_store_head_changes(monkeypatch):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source)

    original_read_events = store.read_events
    unfiltered_reads = 0

    def counted_read_events(*args, **kwargs):
        nonlocal unfiltered_reads
        if kwargs.get("event_type") is None and not args:
            unfiltered_reads += 1
        return original_read_events(*args, **kwargs)

    monkeypatch.setattr(store, "read_events", counted_read_events)
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    ) is not None
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    ) is not None
    assert unfiltered_reads == 1

    unfiltered_reads = 0
    _publish(authority, source, name="newer")
    assert authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=20,
    ) is not None
    assert unfiltered_reads == 2


def test_source_fanout_validates_only_the_first_visible_receipt_pair(report_store, monkeypatch):
    store, reopen = report_store
    source = _source(store)
    authority = _report_authority(store)
    for name in ("z-tie", "a-tie", *(f"later-{i}" for i in range(14))):
        _publish(authority, source, name=name, tick=12 if name.endswith("tie") else 15)
    store = reopen()
    authority = _report_authority(store)
    get_transaction = store.get_transaction
    transaction_reads = []

    def counted_transaction(transaction_id):
        transaction_reads.append(transaction_id)
        return get_transaction(transaction_id)

    monkeypatch.setattr(store, "get_transaction", counted_transaction)
    before = store.export_snapshot()
    view = authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    )
    assert (view.report_ref, view.known_time, view.freshness) == ("report:a-tie", 12, 3)
    assert store.export_snapshot() == before
    assert len(transaction_reads) == 2


def test_source_ordering_observes_new_earlier_delivery_expiry_and_revocation(report_store):
    store, reopen = report_store
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source, name="later", tick=15)
    first = authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    )
    assert first.report_ref == "report:later"
    _publish(authority, source, name="earlier", tick=12, end=20)
    store = reopen()
    authority = _report_authority(store)
    before = store.export_snapshot()
    for tick, name in ((11, None), (12, "earlier"), (15, "earlier"), (20, "later")):
        view = authority.read_report_for_source(
            recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=tick,
        )
        assert (view.report_ref if view else None) == (f"report:{name}" if name else None)
    assert store.export_snapshot() == before
    report = next(event for event in store.read_events(event_type=INFORMATION_REPORT_EVENT)
                  if event.payload["report_ref"] == "report:earlier")
    revoked = build_atomic_event_batch(
        command_id="source-order:revoke", principal_ref="authority:p5:social",
        stream_id="gameplay:social:visibility-revocations", expected_revision=0,
        event_specs=(("gameplay.social.visibility_revoked", {
            "source_event_id": report.event_id, "recipient_ref": RECIPIENT,
        }),), idempotency_key="source-order:revoke", causation_id=report.event_id,
        correlation_id="correlation:source-order",
    )
    assert store.append_batch(revoked).committed
    store = reopen()
    authority = _report_authority(store)
    before = store.export_snapshot()
    view = authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    )
    assert (view.report_ref, view.known_time) == ("report:later", 15)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("receipt_kind", ["report", "delivery"])
def test_source_ordering_rereads_receipt_authority_at_the_same_head(receipt_kind):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    source = _source(store)
    authority = _report_authority(store)
    _publish(authority, source, name="earliest", tick=12)
    _publish(authority, source, name="later", tick=15)
    first = authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    )
    assert first.report_ref == "report:earliest"
    event_type = (INFORMATION_REPORT_EVENT if receipt_kind == "report"
                  else "gameplay.social.delivery_recorded@2")
    event = store.read_events(event_type=event_type)[0]
    head = store.get_last_global_sequence()
    index = next(i for i, batch in enumerate(store._transactions)
                 if batch.transaction_id == event.transaction_id)
    batch = store._transactions[index]
    store._transactions[index] = batch.model_copy(update={
        "idempotency_record": batch.idempotency_record.model_copy(update={
            "principal_ref": "authority:untrusted",
        }),
    }, deep=True)
    before = store.export_snapshot()
    view = authority.read_report_for_source(
        recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15,
    )
    assert (view.report_ref, view.known_time) == ("report:later", 15)
    assert store.get_last_global_sequence() == head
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
