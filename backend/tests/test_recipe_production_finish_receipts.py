import pytest

from app.gameplay.recipe_production_family import RecipeProductionFinishIntent
from test_recipe_production_construction import _authority, _intent


def _finish_package_run():
    store, authority, facility = _authority()
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    run = authority.projector().runs["run:bakery:1"]
    intent = RecipeProductionFinishIntent(
        facility_ref=facility.facility_ref,
        run_ref=run.run_ref,
        tick=run.finish_tick,
        expected_stream_revision=store.get_stream_head(
            f"gameplay:construction_production:{facility.facility_ref}"
        ),
        expected_facility_revision=facility.revision,
        command_id="command:package-finish-receipt",
        causation_id="cause:package-finish-receipt",
        correlation_id="corr:package-finish-receipt",
    )
    result = authority.settle_recipe_production_finish(intent=intent)
    assert result.committed
    return store, authority, intent, result


@pytest.mark.parametrize("mutation", [
    {"resulting_stream_revisions": {}},
    {"global_sequence_range": (0, 0)},
    {"transaction_id": "transaction:wrong"},
    {"command_id": "command:wrong"},
    {"committed": False},
], ids=["revisions", "sequence", "transaction", "command", "uncommitted"])
def test_package_finish_retry_rejects_corrupted_receipt_without_writes(monkeypatch, mutation):
    store, authority, intent, original = _finish_package_run()
    before = store.export_snapshot()
    lookup = store.get_by_idempotency

    def corrupted_lookup(principal, key):
        result = lookup(principal, key)
        if result is not None and result.command_id == original.command_id:
            return result.model_copy(update=mutation, deep=True)
        return result

    monkeypatch.setattr(store, "get_by_idempotency", corrupted_lookup)
    result = authority.settle_recipe_production_finish(intent=intent)

    assert not result.committed
    assert result.failure.error_code == "owner_replay_transaction_mismatch"
    assert store.export_snapshot() == before


def test_package_finish_retry_rejects_wrong_transaction_event_type_without_writes(monkeypatch):
    store, authority, intent, original = _finish_package_run()
    before = store.export_snapshot()
    event = store.get_event(original.committed_event_ids[0])
    changed_event = event.model_copy(update={
        "event_type": "gameplay.construction_production.run_started",
    }, deep=True)
    transaction = store.get_transaction(original.transaction_id)
    transaction_lookup = store.get_transaction
    event_lookup = store.get_event
    monkeypatch.setattr(store, "get_transaction", lambda ref: (
        transaction.model_copy(update={"events": [changed_event]}, deep=True)
        if ref == original.transaction_id else transaction_lookup(ref)
    ))
    monkeypatch.setattr(store, "get_event", lambda ref: (
        changed_event if ref == event.event_id else event_lookup(ref)
    ))

    result = authority.settle_recipe_production_finish(intent=intent)

    assert not result.committed
    assert result.failure.error_code == "owner_replay_transaction_mismatch"
    assert store.export_snapshot() == before


@pytest.mark.parametrize("missing_field", ["facility_ref", "run_ref"])
def test_package_finish_retry_rejects_incomplete_legacy_payload_without_writes(monkeypatch, missing_field):
    store, authority, intent, original = _finish_package_run()
    transaction = store.get_transaction(original.transaction_id)
    event = transaction.events[0]
    payload = dict(event.payload)
    payload.pop(missing_field)
    corrupted_event = event.model_copy(update={"payload": payload}, deep=True)
    corrupted_transaction = transaction.model_copy(update={"events": [corrupted_event]}, deep=True)
    get_transaction = store.get_transaction
    before = store.export_snapshot()

    monkeypatch.setattr(store, "get_transaction", lambda transaction_id: (
        corrupted_transaction if transaction_id == original.transaction_id else get_transaction(transaction_id)
    ))

    result = authority.settle_recipe_production_finish(intent=intent)

    assert not result.committed
    assert result.failure.error_code == "owner_replay_transaction_mismatch"
    assert store.export_snapshot() == before


def test_package_finish_retry_preserves_valid_receipt_and_changed_tick_rejection():
    store, authority, intent, original = _finish_package_run()
    before = store.export_snapshot()

    result = authority.settle_recipe_production_finish(intent=intent)
    changed = authority.settle_recipe_production_finish(
        intent=intent.model_copy(update={"tick": intent.tick + 1}, deep=True)
    )

    assert result == original.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
    assert not changed.committed
    assert changed.failure.error_code == "recipe_production_finish_idempotency_reused"
    assert store.export_snapshot() == before
