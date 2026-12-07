from decimal import Decimal

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.pool_runtime import (
    PoolAuthorityService, PoolDefinition, PoolError, PoolProjector, PoolThreshold,
)
from test_pool_runtime import FACT_TYPE, PRINCIPAL, service_with_pool


def _history(store):
    store, service, definition = service_with_pool(store=store)
    service.reserve(
        fact_type=FACT_TYPE, reservation_ref="reservation:checkpoint", amount=Decimal("5"),
        holder_ref="character:char-pool", purpose_code="action_cost", command_id="cp:reserve",
        idempotency_key="cp:reserve", expected_revision=1, causation_id="evt:seed",
        correlation_id="corr:checkpoint",
    )
    service.adjust(
        fact_type=FACT_TYPE, delta=Decimal("-25"), reason_code="integrate", command_id="cp:adjust",
        idempotency_key="cp:adjust", expected_revision=2, causation_id="evt:seed",
        correlation_id="corr:checkpoint", window_ref="window:checkpoint",
    )
    service.consume(
        fact_type=FACT_TYPE, reservation_ref="reservation:checkpoint", actual=Decimal("3"),
        reason_code="action_cost", command_id="cp:consume", idempotency_key="cp:consume",
        expected_revision=4, causation_id="evt:seed", correlation_id="corr:checkpoint",
    )
    service.adjust(
        fact_type=FACT_TYPE, delta=Decimal("20"), reason_code="heal", command_id="cp:heal",
        idempotency_key="cp:heal", expected_revision=5, causation_id="evt:seed",
        correlation_id="corr:checkpoint",
    )
    return store, service, definition


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_pool_checkpoint_every_split_matches_continuous_projection(tmp_path, kind):
    store = GameplayEventStore() if kind == "memory" else DurableGameplayEventStore(tmp_path / "pool.db")
    try:
        store, _, definition = _history(store)
        events = store.read_stream(FACT_TYPE)
        definitions = {FACT_TYPE: definition}
        projector = PoolProjector()
        expected = projector.rebuild(events, definitions=definitions)
        before = store.export_snapshot()
        for split in range(1, len(events) + 1):
            checkpoint = projector.create_checkpoint(events[:split], definitions=definitions)
            actual = projector.rebuild(events, definitions=definitions, checkpoint=checkpoint)
            assert actual == expected
            assert checkpoint.source_revision_vector == {FACT_TYPE: split}
            assert checkpoint.applied_event_ids == [event.event_id for event in events[:split]]
        assert expected.value == Decimal("42")
        assert expected.reservations == {}
        assert expected.integrated_windows == {"window:checkpoint"}
        assert expected.active_thresholds == set()
        assert store.export_snapshot() == before
    finally:
        if kind == "sqlite":
            store.close()


@pytest.mark.parametrize("field", ["state", "source", "version", "position", "event_ids"])
def test_pool_checkpoint_conflicting_source_or_snapshot_is_rejected(field):
    store, _, definition = _history(GameplayEventStore())
    events = store.read_stream(FACT_TYPE)
    definitions = {FACT_TYPE: definition}
    projector = PoolProjector()
    checkpoint = projector.create_checkpoint(events[:3], definitions=definitions)
    if field == "state":
        checkpoint.state["value"] = "999"
    elif field == "source":
        events[0] = events[0].model_copy(update={"payload": {**events[0].payload, "initial": "51"}})
    elif field == "version":
        checkpoint.projector_version = "2"
    elif field == "position":
        checkpoint.last_global_sequence += 1
    else:
        checkpoint.applied_event_ids = []
    with pytest.raises(PoolError):
        projector.rebuild(events, definitions=definitions, checkpoint=checkpoint)


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_pool_checkpoint_consume_threshold_release_and_bounds_at_every_split(tmp_path, kind):
    store = GameplayEventStore() if kind == "memory" else DurableGameplayEventStore(tmp_path / "bounds.db")
    try:
        store, service, definition = service_with_pool(store=store)
        common = dict(fact_type=FACT_TYPE, causation_id="evt:seed", correlation_id="corr:split")
        service.reserve(
            **common, reservation_ref="reservation:consume", amount=Decimal("30"),
            holder_ref="character:char-pool", purpose_code="action_cost", command_id="split:reserve",
            idempotency_key="split:reserve", expected_revision=1,
        )
        service.consume(
            **common, reservation_ref="reservation:consume", actual=Decimal("25"),
            reason_code="action_cost", command_id="split:consume", idempotency_key="split:consume",
            expected_revision=2,
        )
        service.reserve(
            **common, reservation_ref="reservation:release", amount=Decimal("5"),
            holder_ref="character:char-pool", purpose_code="action_cost", command_id="split:reserve2",
            idempotency_key="split:reserve2", expected_revision=4,
        )
        service.release(
            **common, reservation_ref="reservation:release", command_id="split:release",
            idempotency_key="split:release", expected_revision=5,
        )
        service.set_bound(
            **common, new_lower=Decimal("10"), new_upper=Decimal("90"), authority_ref=PRINCIPAL,
            command_id="split:bound", idempotency_key="split:bound", expected_revision=6,
        )
        projector = PoolProjector()
        events = store.read_stream(FACT_TYPE)
        definitions = {FACT_TYPE: definition}
        expected = projector.rebuild(events, definitions=definitions)
        before = store.export_snapshot()
        for split in range(1, len(events) + 1):
            checkpoint = projector.create_checkpoint(events[:split], definitions=definitions)
            assert projector.rebuild(events, definitions=definitions, checkpoint=checkpoint) == expected
        assert expected.value == Decimal("25")
        assert (expected.lower, expected.upper) == (Decimal("10"), Decimal("90"))
        assert expected.reservations == {}
        assert expected.active_thresholds == {"exhausted"}
        assert store.export_snapshot() == before
    finally:
        if kind == "sqlite":
            store.close()


def test_pool_checkpoint_reopen_consumes_saved_snapshot_and_preserves_writer_results(tmp_path, monkeypatch):
    path = tmp_path / "reopen.db"
    store, _, definition = _history(DurableGameplayEventStore(path))
    definitions = {FACT_TYPE: definition}
    projector = PoolProjector()
    expected = projector.rebuild(store.read_stream(FACT_TYPE), definitions=definitions)
    checkpoint = projector.create_checkpoint(store.read_stream(FACT_TYPE)[:3], definitions=definitions)
    store.save_projection_checkpoint(checkpoint)
    store.close()
    reopened = DurableGameplayEventStore(path)
    seen = []
    rebuild = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        seen.append(checkpoint)
        return rebuild(self, events, definitions=definitions, checkpoint=checkpoint)

    monkeypatch.setattr(PoolProjector, "rebuild", observe)
    try:
        before = reopened.export_snapshot()
        actual = projector.rebuild_from_store(reopened, FACT_TYPE, definitions=definitions)
        assert actual == expected
        assert checkpoint in seen
        assert reopened.export_snapshot() == before
        without = {**before, "projection_checkpoints": []}
        restored = GameplayEventStore.from_snapshot(without)
        assert projector.rebuild_from_store(restored, FACT_TYPE, definitions=definitions) == expected
        service = PoolAuthorityService(store=reopened, definitions=(definition,), owner_ref=PRINCIPAL)
        request = dict(
            fact_type=FACT_TYPE, delta=Decimal("1"), reason_code="heal", command_id="cp:after-reopen",
            idempotency_key="cp:after-reopen", expected_revision=expected.source_revision,
            causation_id="evt:seed", correlation_id="corr:checkpoint",
        )
        result = service.adjust(**request)
        assert result.committed
        assert checkpoint in seen
        after_write = reopened.export_snapshot()
        duplicate = service.adjust(**request)
        assert duplicate.idempotency_status == "duplicate_replayed"
        assert duplicate.committed_event_ids == result.committed_event_ids
        assert reopened.export_snapshot() == after_write
        with pytest.raises(PoolError, match="^revision_conflict$"):
            service.adjust(**{**request, "command_id": "cp:stale", "idempotency_key": "cp:stale"})
        assert reopened.export_snapshot() == after_write
        assert projector.rebuild_from_store(reopened, FACT_TYPE).value == Decimal("43")
    finally:
        reopened.close()


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_pool_checkpoint_consumption_retains_exact_previous_decimal(tmp_path, kind):
    store = GameplayEventStore() if kind == "memory" else DurableGameplayEventStore(tmp_path / "precision.db")
    value = Decimal("30.000000000000000000000000001")
    definition = PoolDefinition(
        fact_type=FACT_TYPE, lower=Decimal("0"), upper=Decimal("100"), initial=value,
        thresholds=(PoolThreshold("precise", value, Decimal("35")),),
    )
    service = PoolAuthorityService(store=store, owner_ref=PRINCIPAL)
    try:
        common = dict(causation_id="evt:seed", correlation_id="corr:precision")
        service.initialize(
            **common, definition=definition, command_id="precise:init", idempotency_key="precise:init",
        )
        service.reserve(
            **common, fact_type=FACT_TYPE, reservation_ref="reservation:precise", amount=Decimal("5"),
            holder_ref="character:char-pool", purpose_code="action_cost", command_id="precise:reserve",
            idempotency_key="precise:reserve", expected_revision=1,
        )
        service.consume(
            **common, fact_type=FACT_TYPE, reservation_ref="reservation:precise", actual=Decimal("5"),
            reason_code="action_cost", command_id="precise:consume", idempotency_key="precise:consume",
            expected_revision=2,
        )
        events = store.read_stream(FACT_TYPE)
        definitions = {FACT_TYPE: definition}
        projector = PoolProjector()
        expected = projector.rebuild(events, definitions=definitions)
        assert expected.active_thresholds == {"precise"}
        checkpoint = projector.create_checkpoint(events[:3], definitions=definitions)
        store.save_projection_checkpoint(checkpoint)
        if kind == "sqlite":
            store.close()
            store = DurableGameplayEventStore(tmp_path / "precision.db")
        before = store.export_snapshot()
        assert projector.rebuild_from_store(store, FACT_TYPE, definitions=definitions) == expected
        assert store.export_snapshot() == before
    finally:
        if kind == "sqlite":
            store.close()
