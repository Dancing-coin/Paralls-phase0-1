from functools import partial

import pytest

from app.gameplay.construction_production_runtime import (
    ConstructionProductionAuthority,
    Facility,
    Plot,
    Recipe,
)
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.recipe_production_family import RecipeProductionFailureIntent


def _commit_run_command(store, operation):
    authority = ConstructionProductionAuthority(store=store)
    facility = Facility(
        facility_ref="facility:receipt", plot_ref="plot:receipt",
        facility_kind="bakery", condition=1, slot_capacity=2,
    )
    recipe = Recipe(
        recipe_ref="recipe:receipt", inputs={}, output_item="bread", duration_ticks=1,
        failure_policy_mode="terminal", failure_policy_revision="policy:failure@1",
    )
    assert authority.settle_facility_acquisition(
        plot=Plot(plot_ref="plot:receipt", jurisdiction_ref="jurisdiction:local", owner_ref="organization:bakery"),
        facility=facility, command_id="acquire", idempotency_key="acquire",
        causation_id="cause:acquire", correlation_id="corr:receipt",
    ).committed
    start = partial(
        authority.settle_start_run,
        facility=facility, recipe=recipe, run_ref="run:receipt", tick=0,
        command_id="start", idempotency_key="start",
        causation_id="cause:start", correlation_id="corr:receipt",
    )
    started = start()
    assert started.committed
    if operation == "start":
        return authority, start, started
    run = authority.projector().runs["run:receipt"]
    if operation == "finish":
        retry = partial(
            authority.settle_finish_run, run,
            recipe=recipe, tick=1, command_id="finish", idempotency_key="finish",
            causation_id="cause:finish", correlation_id="corr:receipt",
        )
    else:
        projection = authority.projector()
        retry = partial(
            authority.settle_recipe_production_failure,
            intent=RecipeProductionFailureIntent(
                facility_ref=facility.facility_ref, run_ref=run.run_ref, tick=1,
                expected_stream_revision=store.get_stream_head("gameplay:construction_production:facility:receipt"),
                expected_facility_revision=projection.facilities[facility.facility_ref].revision,
                failure_reason="test:loss", command_id="failure",
                causation_id="cause:failure", correlation_id="corr:receipt",
            ),
        )
    result = retry()
    assert result.committed
    return authority, retry, result


@pytest.mark.parametrize("operation", ["start", "finish", "failure"])
@pytest.mark.parametrize("mutation", [
    {"resulting_stream_revisions": {}},
    {"global_sequence_range": (0, 0)},
    {"transaction_id": "transaction:wrong"},
    {"command_id": "wrong-command"},
    {"committed": False},
], ids=["revisions", "sequence", "transaction", "command", "uncommitted"])
def test_run_retry_rejects_corrupted_receipt_without_writes(monkeypatch, operation, mutation):
    store = GameplayEventStore()
    authority, retry, original = _commit_run_command(store, operation)
    events = store.read_events()
    stream = events[-1].stream_id
    revision = store.get_stream_head(stream)
    transaction = store.get_transaction(original.transaction_id)
    snapshot = store.export_snapshot()
    original_lookup = store.get_by_idempotency

    def corrupted_lookup(principal, key):
        result = original_lookup(principal, key)
        if result is not None and result.command_id == original.command_id:
            return result.model_copy(update=mutation, deep=True)
        return result

    monkeypatch.setattr(store, "get_by_idempotency", corrupted_lookup)
    result = retry()

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "owner_replay_transaction_mismatch"
    assert store.read_events() == events
    assert store.get_stream_head(stream) == revision
    assert store.get_transaction(original.transaction_id) == transaction
    assert store.export_snapshot() == snapshot
    assert authority.projector().runs["run:receipt"].status == {
        "start": "started", "finish": "completed", "failure": "failed",
    }[operation]


@pytest.mark.parametrize("operation", ["start", "finish", "failure"])
def test_run_exact_retry_survives_later_stream_activity(operation):
    store = GameplayEventStore()
    authority, retry, original = _commit_run_command(store, operation)
    facility = Facility(
        facility_ref="facility:receipt", plot_ref="plot:receipt", facility_kind="bakery", condition=1, slot_capacity=2,
    )
    assert authority.settle_start_run(
        facility=facility,
        recipe=Recipe(recipe_ref="recipe:later", inputs={}, output_item="bread", duration_ticks=1),
        run_ref="run:later", tick=2, command_id="later", idempotency_key="later",
        causation_id="cause:later", correlation_id="corr:later",
    ).committed
    before = store.read_events()

    replayed = retry()

    assert replayed == original.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
    assert store.read_events() == before


@pytest.mark.parametrize("operation", ["start", "finish", "failure"])
def test_run_exact_retry_survives_durable_reopen(tmp_path, operation):
    path = tmp_path / "runs.sqlite"
    store = DurableGameplayEventStore(path)
    authority, retry, original = _commit_run_command(store, operation)
    before = store.read_events()
    store.close()
    reopened = DurableGameplayEventStore(path)
    try:
        reopened_authority = ConstructionProductionAuthority(store=reopened)
        reopened_retry = partial(
            getattr(reopened_authority, retry.func.__name__), *retry.args, **retry.keywords,
        )
        replayed = reopened_retry()
        assert replayed == original.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
        assert reopened.read_events() == before
    finally:
        reopened.close()
