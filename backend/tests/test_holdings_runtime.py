from decimal import Decimal

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.holdings_runtime import (
    HoldingsAuthorityService,
    HoldingsDefinition,
    HoldingsError,
    HoldingsProjector,
    aggregate_holdings,
)
from app.gameplay.models import GameplayEvent


FACT_TYPE = "fact:inventory:wheat:quantity"


def _service(store=None):
    store = store if store is not None else GameplayEventStore()
    definition = HoldingsDefinition(
        fact_type=FACT_TYPE,
        item_ref="item:wheat@1",
        unit_ref="unit:bushel@1",
        container_capacities={"container:granary@1": Decimal("100")},
    )
    service = HoldingsAuthorityService(
        store=store,
        definition=definition,
        principal_ref="authority:inventory",
    )
    return store, service, definition


def test_holdings_reservation_transfer_and_retry_preserve_total_quantity():
    store, service, definition = _service()
    first = service.create_lot(
        lot_ref="lot:wheat:a",
        quantity=Decimal("10"),
        container_ref="container:granary@1",
        command_id="holdings:create:a",
        idempotency_key="create:a",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:test",
    )
    assert first.committed
    assert service.reserve(
        lot_ref="lot:wheat:a",
        reservation_ref="reservation:wheat:a",
        amount=Decimal("4"),
        command_id="holdings:reserve:a",
        idempotency_key="reservation:wheat:a",
        expected_revision=1,
        causation_id=first.committed_event_ids[0],
        correlation_id="holdings:test",
    ).committed
    assert service.create_lot(
        lot_ref="lot:wheat:b",
        quantity=Decimal("3"),
        container_ref="container:granary@1",
        command_id="holdings:create:b",
        idempotency_key="create:b",
        expected_revision=2,
        causation_id=first.committed_event_ids[0],
        correlation_id="holdings:test",
    ).committed

    transfer = dict(
        source_lot_ref="lot:wheat:a",
        destination_lot_ref="lot:wheat:b",
        amount=Decimal("2"),
        step_ref="step:transfer:a-b",
        command_id="holdings:transfer:a-b",
        idempotency_key="transfer:a-b",
        expected_revision=3,
        causation_id="holdings:create:b",
        correlation_id="holdings:test",
    )
    assert service.transfer(**transfer).committed
    assert service.transfer(**transfer).idempotency_status == "duplicate_replayed"

    projection = HoldingsProjector().rebuild(store.read_stream(FACT_TYPE), definition=definition)
    assert projection.total_quantity == Decimal("13")
    assert projection.total_reserved == Decimal("4")
    assert projection.lots["lot:wheat:a"].quantity == Decimal("8")
    assert projection.lots["lot:wheat:a"].available_quantity == Decimal("4")
    assert projection.lots["lot:wheat:b"].quantity == Decimal("5")
    assert store.get_stream_head(FACT_TYPE) == 4
    assert projection.total_available + projection.total_reserved == projection.total_quantity
    ordered = HoldingsDefinition(
        fact_type=FACT_TYPE,
        item_ref="item:wheat@1",
        unit_ref="unit:bushel@1",
        aggregation_mode="ordered",
    )
    assert aggregate_holdings(projection, definition=ordered) == (
        ("lot:wheat:a", Decimal("8")),
        ("lot:wheat:b", Decimal("5")),
    )

    with pytest.raises(HoldingsError, match="holdings_insufficient_available"):
        service.transfer(
            **{**transfer, "amount": Decimal("5"), "command_id": "holdings:transfer:reject",
               "idempotency_key": "transfer:reject", "expected_revision": 4}
        )
    assert store.get_stream_head(FACT_TYPE) == 4


def test_holdings_projection_reopens_from_durable_events(tmp_path):
    database_path = tmp_path / "holdings.db"
    store, service, definition = _service(DurableGameplayEventStore(database_path))
    service.create_lot(
        lot_ref="lot:wheat:durable",
        quantity=Decimal("12.5"),
        container_ref="container:granary@1",
        command_id="holdings:create:durable",
        idempotency_key="create:durable",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:durable",
    )
    store.close()

    reopened = DurableGameplayEventStore(database_path)
    projection = HoldingsProjector().rebuild(reopened.read_stream(FACT_TYPE), definition=definition)
    assert projection.total_quantity == Decimal("12.5")
    assert projection.source_revision == 1
    reopened.close()


def test_holdings_split_merge_and_reservation_transfer_keep_units_and_total():
    store, service, definition = _service()
    service.create_lot(
        lot_ref="lot:wheat:source",
        quantity=Decimal("10"),
        container_ref="container:granary@1",
        command_id="holdings:create:source",
        idempotency_key="create:source",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:transform",
    )
    service.split(
        source_lot_ref="lot:wheat:source",
        result_lot_ref="lot:wheat:part-a",
        amount=Decimal("4"),
        command_id="holdings:split:source",
        idempotency_key="split:source",
        expected_revision=1,
        causation_id="holdings:create:source",
        correlation_id="holdings:transform",
    )
    split_projection = HoldingsProjector().rebuild(
        store.read_stream(FACT_TYPE), definition=definition
    )
    assert split_projection.total_quantity == Decimal("10")
    assert split_projection.lots["lot:wheat:source"].quantity == Decimal("6")
    assert split_projection.lots["lot:wheat:part-a"].quantity == Decimal("4")

    service.merge(
        source_lot_refs=("lot:wheat:source", "lot:wheat:part-a"),
        result_lot_ref="lot:wheat:merged",
        command_id="holdings:merge:parts",
        idempotency_key="merge:parts",
        expected_revision=2,
        causation_id="holdings:split:source",
        correlation_id="holdings:transform",
    )
    service.create_lot(
        lot_ref="lot:wheat:destination",
        quantity=Decimal("5"),
        container_ref="container:granary@1",
        command_id="holdings:create:destination",
        idempotency_key="create:destination",
        expected_revision=3,
        causation_id="holdings:merge:parts",
        correlation_id="holdings:transform",
    )
    service.reserve(
        lot_ref="lot:wheat:merged",
        reservation_ref="reservation:wheat:move",
        amount=Decimal("3"),
        command_id="holdings:reserve:move",
        idempotency_key="reservation:wheat:move",
        expected_revision=4,
        causation_id="holdings:create:destination",
        correlation_id="holdings:transform",
    )
    service.transfer_reservation(
        reservation_ref="reservation:wheat:move",
        destination_lot_ref="lot:wheat:destination",
        command_id="holdings:reservation-transfer",
        idempotency_key="reservation-transfer",
        expected_revision=5,
        causation_id="holdings:reserve:move",
        correlation_id="holdings:transform",
    )

    projection = HoldingsProjector().rebuild(store.read_stream(FACT_TYPE), definition=definition)
    assert projection.total_quantity == Decimal("15")
    assert projection.total_reserved == Decimal("3")
    assert projection.lots["lot:wheat:merged"].quantity == Decimal("10")
    assert projection.lots["lot:wheat:destination"].reserved_quantity == Decimal("3")
    assert aggregate_holdings(projection, definition=definition) == Decimal("15")


def test_holdings_release_settlement_and_losses_are_explicit_sinks():
    store, service, definition = _service()
    service.create_lot(
        lot_ref="lot:wheat:sink",
        quantity=Decimal("10"),
        container_ref="container:granary@1",
        command_id="holdings:create:sink",
        idempotency_key="create:sink",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:sink",
    )
    service.reserve(
        lot_ref="lot:wheat:sink",
        reservation_ref="reservation:wheat:settle",
        amount=Decimal("4"),
        command_id="holdings:reserve:settle",
        idempotency_key="reservation:wheat:settle",
        expected_revision=1,
        causation_id="holdings:create:sink",
        correlation_id="holdings:sink",
    )
    service.settle_reservation(
        reservation_ref="reservation:wheat:settle",
        amount=Decimal("1"),
        reason_code="consumed",
        command_id="holdings:settle",
        idempotency_key="settle",
        expected_revision=2,
        causation_id="holdings:reserve:settle",
        correlation_id="holdings:sink",
    )
    service.reserve(
        lot_ref="lot:wheat:sink",
        reservation_ref="reservation:wheat:release",
        amount=Decimal("2"),
        command_id="holdings:reserve:release",
        idempotency_key="reservation:wheat:release",
        expected_revision=3,
        causation_id="holdings:settle",
        correlation_id="holdings:sink",
    )
    service.release(
        reservation_ref="reservation:wheat:release",
        command_id="holdings:release",
        idempotency_key="release",
        expected_revision=4,
        causation_id="holdings:reserve:release",
        correlation_id="holdings:sink",
    )
    service.consume(
        lot_ref="lot:wheat:sink",
        amount=Decimal("2"),
        reason_code="consumed",
        command_id="holdings:consume",
        idempotency_key="consume",
        expected_revision=5,
        causation_id="holdings:release",
        correlation_id="holdings:sink",
    )
    service.lose(
        lot_ref="lot:wheat:sink",
        amount=Decimal("1"),
        reason_code="spoilage",
        command_id="holdings:lost",
        idempotency_key="lost",
        expected_revision=6,
        causation_id="holdings:consume",
        correlation_id="holdings:sink",
    )
    projection = HoldingsProjector().rebuild(store.read_stream(FACT_TYPE), definition=definition)
    assert projection.total_quantity == Decimal("6")
    assert projection.total_reserved == Decimal("0")


def test_holdings_capacity_and_incompatible_merge_are_zero_write():
    store, service, definition = _service()
    service.create_lot(
        lot_ref="lot:wheat:full",
        quantity=Decimal("100"),
        container_ref="container:granary@1",
        command_id="holdings:create:full",
        idempotency_key="create:full",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:capacity",
    )
    with pytest.raises(HoldingsError, match="holdings_capacity_exceeded"):
        service.create_lot(
            lot_ref="lot:wheat:overflow",
            quantity=Decimal("0.1"),
            container_ref="container:granary@1",
            command_id="holdings:create:overflow",
            idempotency_key="create:overflow",
            expected_revision=1,
            causation_id="holdings:create:full",
            correlation_id="holdings:capacity",
        )
    assert store.get_stream_head(FACT_TYPE) == 1
    service.create_lot(
        lot_ref="lot:wheat:other-container",
        quantity=Decimal("1"),
        container_ref="container:cart@1",
        command_id="holdings:create:other",
        idempotency_key="create:other",
        expected_revision=1,
        causation_id="holdings:create:full",
        correlation_id="holdings:capacity",
    )
    with pytest.raises(HoldingsError, match="holdings_merge_incompatible"):
        service.merge(
            source_lot_refs=("lot:wheat:full", "lot:wheat:other-container"),
            result_lot_ref="lot:wheat:bad-merge",
            command_id="holdings:merge:incompatible",
            idempotency_key="merge:incompatible",
            expected_revision=2,
            causation_id="holdings:create:other",
            correlation_id="holdings:capacity",
        )
    assert store.get_stream_head(FACT_TYPE) == 2


def test_holdings_reservation_ref_is_the_idempotency_key():
    store, service, _ = _service()
    service.create_lot(
        lot_ref="lot:wheat:reservation-key",
        quantity=Decimal("5"),
        container_ref="container:granary@1",
        command_id="holdings:create:reservation-key",
        idempotency_key="create:reservation-key",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:reservation-key",
    )

    with pytest.raises(HoldingsError, match="holdings_reservation_idempotency_key_mismatch"):
        service.reserve(
            lot_ref="lot:wheat:reservation-key",
            reservation_ref="reservation:wheat:required-key",
            amount=Decimal("2"),
            command_id="holdings:reserve:wrong-key",
            idempotency_key="reserve:wrong-key",
            expected_revision=1,
            causation_id="holdings:create:reservation-key",
            correlation_id="holdings:reservation-key",
        )
    assert store.get_stream_head(FACT_TYPE) == 1


def test_holdings_transfer_requires_step_reference_without_writing():
    store, service, _ = _service()
    for suffix, revision in (("source", 0), ("destination", 1)):
        service.create_lot(
            lot_ref=f"lot:wheat:step:{suffix}",
            quantity=Decimal("5"),
            container_ref="container:granary@1",
            command_id=f"holdings:create:step:{suffix}",
            idempotency_key=f"create:step:{suffix}",
            expected_revision=revision,
            causation_id="seed" if revision == 0 else "holdings:create:step:source",
            correlation_id="holdings:step",
        )

    with pytest.raises(HoldingsError, match="holdings_step_ref_invalid"):
        service.transfer(
            source_lot_ref="lot:wheat:step:source",
            destination_lot_ref="lot:wheat:step:destination",
            amount=Decimal("1"),
            command_id="holdings:transfer:missing-step",
            idempotency_key="transfer:missing-step",
            expected_revision=2,
            causation_id="holdings:create:step:destination",
            correlation_id="holdings:step",
        )
    assert store.get_stream_head(FACT_TYPE) == 2


def test_holdings_projector_rejects_transfer_event_without_step_reference():
    _, _, definition = _service()
    event_data = (
        (
            "gameplay.holdings.lot_created",
            {"lot_ref": "lot:wheat:source", "item_ref": "item:wheat@1",
             "quantity": "5", "container_ref": "container:granary@1"},
        ),
        (
            "gameplay.holdings.lot_created",
            {"lot_ref": "lot:wheat:destination", "item_ref": "item:wheat@1",
             "quantity": "5", "container_ref": "container:granary@1"},
        ),
        (
            "gameplay.holdings.transferred",
            {"src": "lot:wheat:source", "dst": "lot:wheat:destination", "amount": "1"},
        ),
    )
    events = [
        GameplayEvent(
            event_id=f"evt:holdings:history:{revision}",
            event_type=event_type,
            schema_version=1,
            stream_id=FACT_TYPE,
            stream_revision=revision,
            global_sequence=revision,
            transaction_id=f"tx:holdings:history:{revision}",
            command_id=f"cmd:holdings:history:{revision}",
            causation_id="seed",
            correlation_id="holdings:history",
            visibility_policy="authority_only",
            payload=payload,
        )
        for revision, (event_type, payload) in enumerate(event_data, start=1)
    ]

    with pytest.raises(HoldingsError, match="holdings_transfer_invalid"):
        HoldingsProjector().rebuild(events, definition=definition)


def test_holdings_distribution_requires_registered_refold_inputs():
    store, service, definition = _service()
    service.create_lot(
        lot_ref="lot:wheat:distribution",
        quantity=Decimal("8"),
        container_ref="container:granary@1",
        command_id="holdings:create:distribution",
        idempotency_key="create:distribution",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:distribution",
    )
    projection = HoldingsProjector().rebuild(store.read_stream(FACT_TYPE), definition=definition)
    distribution = HoldingsDefinition(
        fact_type=FACT_TYPE,
        item_ref="item:wheat@1",
        unit_ref="unit:bushel@1",
        aggregation_mode="distribution",
        refold_model_ref="wheat_stock_distribution@1",
    )
    refold_calls = []

    def refold(model_ref, members, trigger, revisions):
        refold_calls.append((model_ref, members, trigger, revisions))
        return sum((amount for _, amount in members), Decimal(0))

    with pytest.raises(HoldingsError, match="holdings_refold_resolver_required"):
        aggregate_holdings(projection, definition=distribution)
    result = aggregate_holdings(
        projection,
        definition=distribution,
        refold=refold,
        trigger="merge",
        input_revision_vector={FACT_TYPE: projection.source_revision},
    )
    assert result == Decimal("8")
    assert refold_calls[0][0] == "wheat_stock_distribution@1"


def test_holdings_exact_retries_replay_before_state_dependent_validation():
    store, service, _ = _service()
    create = dict(
        lot_ref="lot:wheat:retry",
        quantity=Decimal("10"),
        container_ref="container:granary@1",
        command_id="holdings:create:retry",
        idempotency_key="create:retry",
        expected_revision=0,
        causation_id="seed",
        correlation_id="holdings:retry",
    )
    first_create = service.create_lot(**create)
    assert first_create.committed
    assert service.create_lot(**create).idempotency_status == "duplicate_replayed"
    with pytest.raises(HoldingsError, match="idempotency_key_reused"):
        service.create_lot(**(create | {"quantity": Decimal("9")}))
    assert store.get_stream_head(FACT_TYPE) == 1

    reserve = dict(
        lot_ref="lot:wheat:retry",
        reservation_ref="reservation:wheat:retry",
        amount=Decimal("4"),
        command_id="holdings:reserve:retry",
        idempotency_key="reservation:wheat:retry",
        expected_revision=1,
        causation_id="holdings:create:retry",
        correlation_id="holdings:retry",
    )
    first_reservation = service.reserve(**reserve)
    assert first_reservation.committed
    assert service.reserve(**reserve).idempotency_status == "duplicate_replayed"
    settle = dict(
        reservation_ref="reservation:wheat:retry",
        amount=Decimal("1"),
        reason_code="consumed",
        command_id="holdings:settle:retry",
        idempotency_key="settle:retry",
        expected_revision=2,
        causation_id="holdings:reserve:retry",
        correlation_id="holdings:retry",
    )
    first_settlement = service.settle_reservation(**settle)
    assert first_settlement.committed
    assert service.settle_reservation(**settle).idempotency_status == "duplicate_replayed"

    service.reserve(
        lot_ref="lot:wheat:retry",
        reservation_ref="reservation:wheat:release-retry",
        amount=Decimal("1"),
        command_id="holdings:reserve:release-retry",
        idempotency_key="reservation:wheat:release-retry",
        expected_revision=3,
        causation_id="holdings:settle:retry",
        correlation_id="holdings:retry",
    )
    release = dict(
        reservation_ref="reservation:wheat:release-retry",
        command_id="holdings:release:retry",
        idempotency_key="release:retry",
        expected_revision=4,
        causation_id="holdings:reserve:release-retry",
        correlation_id="holdings:retry",
    )
    assert service.release(**release).committed
    assert service.release(**release).idempotency_status == "duplicate_replayed"
