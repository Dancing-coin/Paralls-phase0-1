"""ESM owner receipts and source cuts in common replay."""
import asyncio
from copy import deepcopy
import json

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.settlement_plan import build_multi_stream_atomic_event_batch
from app.models.player_input import InteractIntent
from app.services.esm_service import ESMService
from app.world_runtime import replay_participants
from test_esm_durable_object_settlement import command, settle, state
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import (
    _rebuild_after_checkpoint_deletion,
    capture,
    tail_call,
)


def _settle(store, key="esm:1", action="use", *, with_source=False):
    reads = {}
    if with_source:
        source = build_multi_stream_atomic_event_batch(command_id="source:esm",
            principal_ref="authority:test:esm-source", expected_revisions={"source:esm": 0},
            event_specs={"source:esm": (("gameplay.test.esm_source", {"fact": "pinned"}),)},
            idempotency_key="source:esm", causation_id="source:esm", correlation_id="source:esm")
        assert store.append_batch(source).committed
        reads = {"source:esm": 1}
    service = ESMService(store=store)
    event = InteractIntent(player_id="character_agent", room_id="room_demo", scene_id="scene_demo",
        zone_id="zone_focus", actor_id="char_a", intent_type="interact_intent", producer_ts=10,
        target_object_id="obj_worktable", interaction_type=action, turn_id="turn:esm",
        execution_contract_ref=key)
    request = service.build_action_request(event)
    result, receipt = service.settle_object_interaction(
        event, action_request=request, actor_position=(-0.9, 0.85, -2.0),
        read_stream_revisions=reads)
    assert result.settlement_status == "committed" and receipt.committed
    return result, receipt


def _participant(store, **kwargs):
    return replay_participants._esm_participant(store, **kwargs)


def test_empty_esm_participant_is_explicit_and_read_only():
    store = GameplayEventStore()
    before = store.export_snapshot()
    saved = _participant(store)
    assert saved["event_refs"] == [] and saved["source_refs"] == []
    replay_participants._validate_esm_participant(store, saved)
    assert store.export_snapshot() == before


def test_esm_participant_captures_durable_owner_receipts_and_reopens(tmp_path):
    path = tmp_path / "esm-replay.sqlite3"
    store = DurableGameplayEventStore(path)
    _settle(store, with_source=True)
    saved = _participant(store)
    assert len(saved["event_refs"]) == 1
    transaction = store.get_transaction(saved["event_refs"][0]["transaction_id"])
    assert transaction.idempotency_record.principal_ref == "authority:esm:object"
    assert saved["event_refs"][0]["transaction_digest"]
    assert saved["event_refs"][0]["receipt_digest"]
    assert saved["source_refs"]
    assert "current_state" not in repr(saved)
    replay_participants._validate_esm_participant(store, saved)
    store.close()

    reopened = DurableGameplayEventStore(path)
    try:
        assert _participant(reopened) == saved
        replay_participants._validate_esm_participant(reopened, saved)
    finally:
        reopened.close()


def test_esm_participant_historical_cut_excludes_later_owner_event():
    store = GameplayEventStore()
    _settle(store)
    first_sequence = store.get_last_global_sequence()
    first = _participant(store, boundary_sequence=first_sequence)
    _settle(store, key="esm:2", action="finish_use")
    assert _participant(store, boundary_sequence=first_sequence) == first
    replay_participants._validate_esm_participant(store, first, boundary_sequence=first_sequence)
    assert len(_participant(store)["event_refs"]) == 2


def test_esm_is_manifest_versioned_and_missing_history_fails_closed():
    from app.world_runtime.replay_checkpoint import _manifest

    store = GameplayEventStore()
    base = dict(schema_version=1, versions={"participant_manifest": 1, "batch_input": 1,
        "batch_operation": 1, "population_recovery": 1, "status_events": 1, "migration_events": 1},
        timeline={}, profile={}, mapping={}, confirmed_tick=0, window_ticks=1, owner_revisions={},
        batches={"batch:esm": {}}, external_dependencies={}, random_context={},
        population={"schema_version": 1}, status={"schema_version": 1, "actors": {}},
        migration={"schema_version": 1})
    assert "esm" not in _manifest(base, {"batch:esm"})["versions"]
    _settle(store)
    esm = _participant(store)
    with pytest.raises(ValueError, match="replay_saved_esm_projection_mismatch"):
        replay_participants._validate_esm_participant(store, None)
    current = deepcopy(base)
    current["versions"]["esm"] = 1
    current["esm"] = esm
    assert _manifest(current, {"batch:esm"})["esm"] == esm


@pytest.mark.parametrize("fault", ["event", "transaction", "receipt", "source", "omitted"])
def test_esm_participant_rejects_tampering_without_writes(fault):
    store = GameplayEventStore()
    _settle(store)
    saved = _participant(store)
    bad = deepcopy(saved)
    if fault == "event":
        bad["event_refs"][0]["event_digest"] = "forged"
    elif fault == "transaction":
        bad["event_refs"][0]["transaction_digest"] = "forged"
    elif fault == "receipt":
        bad["event_refs"][0]["receipt_digest"] = "forged"
    elif fault == "source":
        store = GameplayEventStore()
        _settle(store, with_source=True)
        saved = _participant(store)
        bad = deepcopy(saved)
        bad["source_refs"][0]["event_digest"] = "forged"
    else:
        bad["event_refs"] = []
    before = store.export_snapshot()
    with pytest.raises(ValueError):
        replay_participants._validate_esm_participant(store, bad)
    assert store.export_snapshot() == before


@pytest.mark.asyncio
async def test_esm_object_application_rebuilds_after_checkpoint_deletion(application, record_property):
    main, start, advance = application

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    def apply(key, action):
        service = main.esm_service
        assert service._object_store is main.gameplay_event_store
        event, request = command(service, key=key, action=action)
        result, receipt = settle(service, event, request)
        assert result.settlement_status == "committed" and receipt.committed
        assert result.settlement_id == receipt.transaction_id
        return event, request, (result, receipt)

    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    assert isinstance(main.gameplay_event_store, DurableGameplayEventStore)
    assert await execute(lambda: state(main.esm_service)) == "ready"

    use = await execute(lambda: apply("esm:application:use", "use"))
    _, _, (_, use_receipt) = use
    (use_event_id,) = use_receipt.committed_event_ids
    use_event = main.gameplay_event_store.get_event(use_event_id)
    object_stream = use_event.stream_id
    assert use_event.event_type == "gameplay.esm.object_settled"
    assert use_event.visibility_policy == "authority_only" and use_event.stream_revision == 1
    assert await execute(lambda: state(main.esm_service)) == "engaged"

    checkpoint_ref = "replay:esm-after-use"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    cut_esm = cut.checkpoint.state["participants"]["esm"]
    assert [row["event_id"] for row in cut_esm["event_refs"]] == [use_event_id]
    assert cut_esm["streams"][object_stream]["revision"] == 1
    assert [row["state"] for row in cut_esm["streams"][object_stream]["transitions"]] == ["engaged"]

    finish = await execute(lambda: apply("esm:application:finish-use", "finish_use"))
    _, _, (_, finish_receipt) = finish
    (finish_event_id,) = finish_receipt.committed_event_ids
    finish_event = main.gameplay_event_store.get_event(finish_event_id)
    assert finish_event.event_type == use_event.event_type
    assert finish_event.stream_id == object_stream and finish_event.stream_revision == 2
    assert finish_event.visibility_policy == "authority_only"
    assert await execute(lambda: state(main.esm_service)) == "ready"

    await main._stop_population_runtime_on_shutdown()
    await start()
    assert main.esm_service._object_store is main.gameplay_event_store
    stable_tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert stable_tail.status == "verified", stable_tail.diagnostics
    assert [row["event_id"] for row in stable_tail.payload["events"]] == [finish_event_id]
    stable_esm = stable_tail.payload["participants"]["esm"]
    assert [row["event_id"] for row in stable_esm["event_refs"]] == [use_event_id, finish_event_id]
    assert all(
        row["event_digest"] and row["transaction_digest"] and row["receipt_digest"]
        for row in stable_esm["event_refs"]
    )
    projection = stable_esm["streams"][object_stream]
    assert projection["revision"] == 2
    assert [row["state"] for row in projection["transitions"]] == ["engaged", "ready"]
    stable_state = await execute(lambda: state(main.esm_service))
    assert stable_state == projection["transitions"][-1]["state"] == "ready"
    stable_service, stable_store = main.esm_service, main.gameplay_event_store

    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert main.esm_service is not stable_service and main.gameplay_event_store is not stable_store
    assert main.esm_service._object_store is main.gameplay_event_store
    assert rebuilt["esm"] == stable_esm
    assert await execute(lambda: state(main.esm_service)) == stable_state
    reopened = main.gameplay_event_store
    before_retry = await execute(reopened.export_snapshot)
    for event, request, original in (use, finish):
        replayed = await execute(lambda: settle(main.esm_service, event, request, actor_position=None))
        assert replayed == original
    assert await execute(reopened.export_snapshot) == before_retry
    assert await execute(lambda: state(main.esm_service)) == stable_state
    assert reopened.get_last_global_sequence() == stable_tail.payload["to_sequence"]
    record_property("esm_object_r3", json.dumps({
        "head": stable_tail.payload["to_sequence"],
        "event_ids": [use_event_id, finish_event_id],
        "esm_digest": stable_esm["view_digest"],
        "application_digest": stable_tail.payload["result_digest"],
        "object_state": stable_state,
        "exact_receipts_no_write": True,
    }))
