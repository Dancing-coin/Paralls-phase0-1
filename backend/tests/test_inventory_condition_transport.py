import pytest

from app.gameplay.event_schema_registry import (
    create_stormnight_event_schema_registry,
    register_general_inventory_platform_event_schemas,
)
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.inventory_condition_transport import (
    ConditionRecord,
    InventoryConditionTransportAuthority,
    InventoryConditionTransportError,
    TransportRecord,
)


def test_condition_and_transport_lifecycle_replays_full_and_tail():
    store = GameplayEventStore(); authority = InventoryConditionTransportAuthority(store=store)
    assert authority.record_condition(command_id="c", idempotency_key="i:c", record=ConditionRecord(asset_ref="lot:apple@1", quality_basis_points=9000, durability_basis_points=8000, policy_ref="policy:quality@1"), expected_revision=0, causation_id="cause", correlation_id="corr").committed
    transport = TransportRecord(transport_ref="transport:apple@1", asset_ref="lot:apple@1", source_container_ref="container:src@1", destination_container_ref="container:dst@1", carrier_ref="carrier:org@1", status="in_transit", delivery_window_tick=10, policy_ref="policy:delivery@1", source_revision=0)
    assert authority.begin_transport(command_id="t", idempotency_key="i:t", record=transport, expected_revision=0, causation_id="cause", correlation_id="corr").committed
    assert authority.transition_transport(command_id="td", idempotency_key="i:td", transport_ref="transport:apple@1", status="delivered", expected_revision=1, causation_id="cause", correlation_id="corr").committed
    full = authority.projector.rebuild(store.read_events()); checkpoint = authority.projector.rebuild(store.read_events()[:1]); tail = authority.projector.rebuild(store.read_events()[1:], checkpoint=checkpoint)
    assert full == tail
    assert full.transports["transport:apple@1"].status == "delivered"


def test_transport_transition_rejects_missing_state_without_write():
    store = GameplayEventStore(); authority = InventoryConditionTransportAuthority(store=store)
    before = store.export_snapshot()
    with pytest.raises(InventoryConditionTransportError, match="inventory_transport_state_invalid"):
        authority.transition_transport(command_id="bad", idempotency_key="bad", transport_ref="transport:none@1", status="lost", expected_revision=0, causation_id="cause", correlation_id="corr")
    assert store.export_snapshot() == before


@pytest.mark.parametrize("status", ["lost", "rejected"])
def test_transport_terminal_statuses_append_and_replay(status):
    store = GameplayEventStore()
    authority = InventoryConditionTransportAuthority(store=store)
    transport = TransportRecord(
        transport_ref="transport:apple@1",
        asset_ref="lot:apple@1",
        source_container_ref="container:src@1",
        destination_container_ref="container:dst@1",
        carrier_ref="carrier:org@1",
        status="in_transit",
        delivery_window_tick=10,
        policy_ref="policy:delivery@1",
        source_revision=0,
    )
    started = authority.begin_transport(
        command_id="t",
        idempotency_key="i:t",
        record=transport,
        expected_revision=0,
        causation_id="cause",
        correlation_id="corr",
    )
    assert started.committed

    result = authority.transition_transport(
        command_id=f"t:{status}",
        idempotency_key=f"i:t:{status}",
        transport_ref=transport.transport_ref,
        status=status,
        expected_revision=1,
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    events = store.read_events()
    assert events[-1].event_type == f"gameplay.inventory.transport_{status}@1"
    full = authority.projector.rebuild(events)
    checkpoint = authority.projector.rebuild(events[:1])
    tail = authority.projector.rebuild(events[1:], checkpoint=checkpoint)
    assert full == tail
    assert full.transports[transport.transport_ref].status == status


PRINCIPAL = "actor_gameplay.inventory_domain"
TRANSPORT_REF = "transport:apple@1"
STREAM = f"gameplay:inventory:platform:transport:{TRANSPORT_REF}"
DELIVER = {
    "command_id": "deliver",
    "idempotency_key": "deliver",
    "transport_ref": TRANSPORT_REF,
    "status": "delivered",
    "expected_revision": 1,
    "causation_id": "cause",
    "correlation_id": "corr",
}


def _open_store(database):
    registry = create_stormnight_event_schema_registry()
    register_general_inventory_platform_event_schemas(registry)
    return DurableGameplayEventStore(database, event_schema_registry=registry)


def _start(authority):
    record = TransportRecord(
        transport_ref=TRANSPORT_REF, asset_ref="lot:apple@1",
        source_container_ref="container:src@1", destination_container_ref="container:dst@1",
        carrier_ref="carrier:org@1", status="in_transit", delivery_window_tick=10,
        policy_ref="policy:delivery@1", source_revision=0,
    )
    assert authority.begin_transport(
        command_id="start", idempotency_key="start", record=record,
        expected_revision=0, causation_id="cause", correlation_id="corr",
    ).committed


@pytest.fixture
def reopened_delivery(tmp_path):
    database = tmp_path / "transport.sqlite"
    writer = _open_store(database)
    try:
        authority = InventoryConditionTransportAuthority(store=writer)
        _start(authority)
        original = authority.transition_transport(**DELIVER)
        assert original.committed
    finally:
        writer.close()

    reopened = _open_store(database)
    try:
        yield reopened, original
    finally:
        reopened.close()


def test_exact_terminal_retry_replays_receipt_after_reopen(reopened_delivery):
    store, original = reopened_delivery
    before = store.export_snapshot()
    replay = InventoryConditionTransportAuthority(store=store).transition_transport(**DELIVER)
    assert replay == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert store.export_snapshot() == before


@pytest.mark.parametrize("field,value", [
    ("command_id", "different-command"),
    ("status", "lost"),
])
def test_changed_terminal_retry_rejected_without_writes(reopened_delivery, field, value):
    store, _ = reopened_delivery
    before = store.export_snapshot()
    authority = InventoryConditionTransportAuthority(store=store)
    result = authority.transition_transport(**{**DELIVER, field: value})
    assert not result.committed
    assert result.failure.error_code == "idempotency_key_reused"
    assert store.export_snapshot() == before


def test_future_expected_revision_cannot_append_second_terminal_state(tmp_path, monkeypatch):
    database = tmp_path / "race.sqlite"
    first = _open_store(database)
    second = _open_store(database)
    try:
        stale = InventoryConditionTransportAuthority(store=first)
        live = InventoryConditionTransportAuthority(store=second)
        _start(stale)
        loser = {**DELIVER, "command_id": "lose", "idempotency_key": "lose",
                 "status": "lost", "expected_revision": 2}
        committed = []

        def inject_after_read(read):
            def intercepted(*args, **kwargs):
                events = read(*args, **kwargs)
                if not committed:
                    assert events[-1].stream_revision == 1
                    committed.append(live.transition_transport(**DELIVER))
                return events
            return intercepted

        with monkeypatch.context() as patch:
            patch.setattr(first, "read_events", inject_after_read(first.read_events))
            patch.setattr(first, "read_stream", inject_after_read(first.read_stream))
            result = stale.transition_transport(**loser)
        assert len(committed) == 1 and committed[0].committed
        assert not result.committed
        assert result.failure.error_code == "revision_conflict"
        assert result.failure.expected_revision == 2
        assert result.failure.actual_revision == 1
        assert result.failure.stream_id == STREAM
    finally:
        first.close()
        second.close()

    reopened = _open_store(database)
    try:
        stream = reopened.read_stream(STREAM)
        assert [event.payload["record"]["status"] for event in stream] == ["in_transit", "delivered"]
        assert reopened.get_by_idempotency(PRINCIPAL, "lose") is None
        assert reopened.get_by_idempotency(PRINCIPAL, "deliver") == committed[0]
    finally:
        reopened.close()




def test_terminal_retry_rejects_inconsistent_receipt_without_writes(reopened_delivery, monkeypatch):
    store, original = reopened_delivery
    before = store.export_snapshot()

    def inconsistent_receipt(principal_ref, idempotency_key):
        assert (principal_ref, idempotency_key) == (PRINCIPAL, DELIVER["idempotency_key"])
        return original.model_copy(update={"resulting_stream_revisions": {STREAM: 99}})

    monkeypatch.setattr(store, "get_by_idempotency", inconsistent_receipt)
    authority = InventoryConditionTransportAuthority(store=store)
    with pytest.raises(InventoryConditionTransportError, match="owner_replay_transaction_mismatch"):
        authority.transition_transport(**DELIVER)
    assert store.export_snapshot() == before
