from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.holdings_runtime import (
    HoldingsAuthorityService,
    HoldingsDefinition,
    HoldingsError,
    HoldingsItemDefinition,
)


FACT_TYPE = "fact:inventory:store-01:holdings"
ITEM = "item:grain:wheat@1"


def build_service(store: DurableGameplayEventStore) -> HoldingsAuthorityService:
    return HoldingsAuthorityService(
        store=store,
        definitions={FACT_TYPE: HoldingsDefinition(FACT_TYPE, Decimal("100"))},
        item_definitions={ITEM: HoldingsItemDefinition(
            item_ref=ITEM,
            unit_ref="unit:bushel@1",
            specification_ref="spec:wheat@1",
        )},
    )


def test_exact_create_retry_returns_original_receipt_after_durable_reopen(tmp_path):
    path = tmp_path / "holdings.db"
    store = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    service = build_service(store)
    first = service.create_lot(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        item_ref=ITEM,
        quantity=Decimal("10"),
        container_ref="container:store-01",
        command_id="holdings:create-lot",
        idempotency_key="create-lot",
        expected_revision=0,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    store.close()

    reopened = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    try:
        retry = build_service(reopened).create_lot(
            fact_type=FACT_TYPE,
            lot_ref="lot:wheat-01",
            item_ref=ITEM,
            quantity=Decimal("10"),
            container_ref="container:store-01",
            command_id="holdings:create-lot",
            idempotency_key="create-lot",
            expected_revision=0,
            causation_id="event:seed",
            correlation_id="corr:holdings",
        )

        assert retry.idempotency_status == "duplicate_replayed"
        assert retry.transaction_id == first.transaction_id
        assert retry.committed_event_ids == first.committed_event_ids
        assert retry.resulting_stream_revisions == first.resulting_stream_revisions
        assert len(reopened.read_stream(FACT_TYPE)) == 1
    finally:
        reopened.close()


def test_changed_create_retry_is_rejected_after_durable_reopen(tmp_path):
    path = tmp_path / "holdings-changed-retry.db"
    store = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    build_service(store).create_lot(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        item_ref=ITEM,
        quantity=Decimal("10"),
        container_ref="container:store-01",
        command_id="holdings:create-lot",
        idempotency_key="create-lot",
        expected_revision=0,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    store.close()

    reopened = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    try:
        before = reopened.read_stream(FACT_TYPE)

        with pytest.raises(HoldingsError, match="idempotency_key_reused"):
            build_service(reopened).create_lot(
                fact_type=FACT_TYPE,
                lot_ref="lot:wheat-01",
                item_ref=ITEM,
                quantity=Decimal("11"),
                container_ref="container:store-01",
                command_id="holdings:create-lot",
                idempotency_key="create-lot",
                expected_revision=0,
                causation_id="event:seed",
                correlation_id="corr:holdings",
            )

        assert reopened.read_stream(FACT_TYPE) == before
    finally:
        reopened.close()


def test_reserved_lot_and_receipt_survive_durable_reopen(tmp_path):
    path = tmp_path / "holdings-reservation.db"
    store = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    service = build_service(store)
    service.create_lot(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        item_ref=ITEM,
        quantity=Decimal("10"),
        container_ref="container:store-01",
        command_id="holdings:create-lot",
        idempotency_key="create-lot",
        expected_revision=0,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    reserved = service.reserve(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        reservation_ref="reservation:wheat-01",
        amount=Decimal("4"),
        command_id="holdings:reserve",
        idempotency_key="reserve-wheat-01",
        expected_revision=1,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    store.close()

    reopened = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    try:
        reopened_service = build_service(reopened)
        projection = reopened_service.project(FACT_TYPE)
        lot = projection.lots["lot:wheat-01"]
        retry = reopened_service.reserve(
            fact_type=FACT_TYPE,
            lot_ref="lot:wheat-01",
            reservation_ref="reservation:wheat-01",
            amount=Decimal("4"),
            command_id="holdings:reserve",
            idempotency_key="reserve-wheat-01",
            expected_revision=1,
            causation_id="event:seed",
            correlation_id="corr:holdings",
        )

        assert lot.quantity == Decimal("6")
        assert lot.reserved_quantity == Decimal("4")
        assert lot.available_quantity == Decimal("6")
        assert projection.total_quantity == Decimal("10")
        assert retry.idempotency_status == "duplicate_replayed"
        assert retry.transaction_id == reserved.transaction_id
        assert retry.committed_event_ids == reserved.committed_event_ids
        assert retry.resulting_stream_revisions == reserved.resulting_stream_revisions
        assert len(reopened.read_stream(FACT_TYPE)) == 2
    finally:
        reopened.close()


def test_changed_reserve_retry_is_rejected_after_durable_reopen(tmp_path):
    path = tmp_path / "holdings-reserve-changed-retry.db"
    store = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    service = build_service(store)
    service.create_lot(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        item_ref=ITEM,
        quantity=Decimal("10"),
        container_ref="container:store-01",
        command_id="holdings:create-lot",
        idempotency_key="create-lot",
        expected_revision=0,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    service.reserve(
        fact_type=FACT_TYPE,
        lot_ref="lot:wheat-01",
        reservation_ref="reservation:wheat-01",
        amount=Decimal("4"),
        command_id="holdings:reserve",
        idempotency_key="reserve-wheat-01",
        expected_revision=1,
        causation_id="event:seed",
        correlation_id="corr:holdings",
    )
    store.close()

    reopened = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry(),
    )
    try:
        before = reopened.read_stream(FACT_TYPE)
        reopened_service = build_service(reopened)

        with pytest.raises(HoldingsError, match="idempotency_key_reused"):
            reopened_service.reserve(
                fact_type=FACT_TYPE,
                lot_ref="lot:wheat-01",
                reservation_ref="reservation:wheat-01",
                amount=Decimal("5"),
                command_id="holdings:reserve",
                idempotency_key="reserve-wheat-01",
                expected_revision=1,
                causation_id="event:seed",
                correlation_id="corr:holdings",
            )

        assert reopened.read_stream(FACT_TYPE) == before
        projection = reopened_service.project(FACT_TYPE)
        lot = projection.lots["lot:wheat-01"]
        assert projection.total_quantity == Decimal("10")
        assert lot.reserved_quantity == Decimal("4")
        assert lot.available_quantity == Decimal("6")
    finally:
        reopened.close()
