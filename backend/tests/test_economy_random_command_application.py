"""Explicit typed application boundary with real authored bakery source/Durable."""
import asyncio
import json
from copy import deepcopy
from pathlib import Path
from time import time

import pytest

from app import main
from app.gameplay.economy_random_registry import EconomyRandomPolicyRegistry
from app.gameplay.economy_runtime import EconomyRuntimeError
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore
from app.population_continuity.economy_random_caller import PopulationEconomyRandomCaller
from app.population_continuity.roster import PopulationRoster
from app.population_continuity.runtime_publication import RuntimeCadencePublisher
from app.population_continuity.world import WorldContinuityRuntime
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.runtime_execution import RuntimeExecution
from app.services.websocket_session_auth_service import WebSocketConnectionContext
from app.world_runtime.population_driver import PopulationCadenceDriver
from app.world_runtime.simulation_clock import population_clock_profile
from app.ws_protocol import Envelope
from app.services.embodied_controller_auth_service import EmbodiedControllerAuthService, EmbodiedControllerEnrollment
from test_economy_random_command_service import _auth
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import _rebuild_after_checkpoint_deletion, capture, tail_call


POLICIES = Path(__file__).resolve().parents[2] / "assets/gameplay/economy_random"


def _request(tick):
    return Envelope(message_type="economy_random_command", payload={
        "request_id": "explicit-bakery-draw-1", "actor_ref": "char_a",
        "policy_ref": "policy:economy_bakery_lottery@1",
        "world_ref": "world:bakery-district",
        "timeline_ref": "population:world:bakery-district", "world_tick": tick,
    })


def _route(execution, request, connection="connection"):
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=1,
                                         connection_ref=connection)
    return execution.submit(lambda: main._handle_envelope(
        request, connection_context=context)[0]["payload"]).result(timeout=10)


def test_typed_explicit_bakery_demand_real_source_and_durable_reopen(tmp_path, monkeypatch):
    path = tmp_path / "bakery-random.db"
    store = DurableGameplayEventStore(path)
    execution = RuntimeExecution()
    registry = EconomyRandomPolicyRegistry.from_directory(POLICIES)
    source = registry.source("policy:economy_bakery_lottery@1")
    assert source.world_scope == ("world:bakery-district",)
    assert source.timeline_scope == ("population:world:bakery-district",)
    assert registry.source("policy:economy_lottery@1").world_scope == ("world:main",)
    create_stormnight_event_schema_registry().require("economy.random.command.requested@1", 1)
    mode = main._bakery_population_mode()
    world = WorldContinuityRuntime(store=store, mode=mode, roster=PopulationRoster(actor_ids=("char_a",)))
    assert world.resume().committed
    publisher = RuntimeCadencePublisher(world_runtime=world, event_bus=InMemoryAuthorityEventBus(),
        room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery")
    window = int(population_clock_profile(main.settings.population_runtime_profile)["window_ticks"])
    driver = PopulationCadenceDriver(world_runtime=world, publish_window=publisher,
        window_size=window, catch_up_limit=mode.catch_up_limit)
    driver.require_temporal_authorization = True
    caller = PopulationEconomyRandomCaller(store=store, registry=registry, population_driver=driver)
    monkeypatch.setattr(main, "gameplay_event_store", store, raising=False)
    monkeypatch.setattr(main, "economy_random_caller", caller)
    monkeypatch.setattr(main, "embodied_controller_auth_service", _auth(), raising=False)
    reopened = None
    try:
        assert execution.submit(lambda: driver.tick(window)).result(timeout=10).published_cadence_ids
        assert not store.read_stream("gameplay:economy")  # cadence did not create a draw
        response = _route(execution, _request(window))
        assert response["accepted"], response
        assert response["result_ref"] and response["candidate_ref"]
        assert "seed" not in str(response)
        trigger_id = response["trigger_receipt"]["committed_event_ids"][0]
        result_id = response["economy_receipt"]["committed_event_ids"][0]
        trigger = store.get_event(trigger_id)
        result = store.get_event(result_id)
        assert result.causation_id == trigger.event_id
        assert result.payload["source_digest"] == source.source_digest
        assert trigger.payload["request"]["policy_ref"] == source.demand_ref
        count = len(store.read_events())
        store.close()
        reopened = DurableGameplayEventStore(path)
        monkeypatch.setattr(main, "gameplay_event_store", reopened)
        monkeypatch.setattr(main, "economy_random_caller",
            PopulationEconomyRandomCaller(store=reopened, registry=registry))
        monkeypatch.setattr(main, "embodied_controller_auth_service", _auth())
        duplicate = _route(execution, _request(window))
        assert duplicate["accepted"], duplicate
        assert duplicate["economy_receipt"]["committed_event_ids"] == [result_id]
        assert duplicate["economy_receipt"]["idempotency_status"] == "duplicate_replayed"
        assert len(reopened.read_events()) == count
        missing = _route(execution, _request(window), connection="unbound")
        assert not missing["accepted"] and missing["error_code"] == "controller_binding_required"
        changed = _request(window)
        changed.payload["world_tick"] += 1
        conflict = _route(execution, changed)
        assert not conflict["accepted"] and conflict["error_code"] == "economy_random_trigger_identity_conflict"
        assert len(reopened.read_events()) == count
    finally:
        assert execution.stop(timeout_seconds=2)
        if reopened is not None:
            reopened.close()
        else:
            store.close()


def test_real_fastapi_websocket_controller_bind_then_random_command(tmp_path, monkeypatch):
    """Controlled loopback websocket boundary: bind and explicit draw share one connection."""
    from fastapi.testclient import TestClient
    from contextlib import nullcontext

    main.reset_runtime_state()
    execution = RuntimeExecution()
    store = DurableGameplayEventStore(tmp_path / "network-bakery.db")
    registry = EconomyRandomPolicyRegistry.from_directory(POLICIES)
    mode = main._bakery_population_mode()
    world = WorldContinuityRuntime(store=store, mode=mode, roster=PopulationRoster(actor_ids=("char_a",)))
    assert world.resume().committed
    publisher = RuntimeCadencePublisher(world_runtime=world, event_bus=InMemoryAuthorityEventBus(),
        room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery")
    window = int(population_clock_profile(main.settings.population_runtime_profile)["window_ticks"])
    driver = PopulationCadenceDriver(world_runtime=world, publish_window=publisher,
        window_size=window, catch_up_limit=mode.catch_up_limit)
    driver.require_temporal_authorization = True
    assert driver.tick(window).published_cadence_ids
    auth = EmbodiedControllerAuthService()
    issued_at = int(time())
    secret = auth.create_trusted_local_launch_credential(
        actor_id="char_a", controller_instance_id="controller:network", issued_at=issued_at, expires_at=issued_at + 1000)
    monkeypatch.setattr(main, "gameplay_event_store", store, raising=False)
    monkeypatch.setattr(main, "economy_random_caller",
        PopulationEconomyRandomCaller(store=store, registry=registry, population_driver=driver), raising=False)
    monkeypatch.setattr(main, "embodied_controller_auth_service", auth, raising=False)
    monkeypatch.setattr(main, "runtime_execution", execution, raising=False)
    monkeypatch.setattr(main, "_mirror_transport_accepting", True, raising=False)
    try:
        # Explicitly assembled real runtime, so do not also invoke application lifespan.
        with nullcontext(TestClient(main.component_app, client=("127.0.0.1", 47072))) as client:
            with client.websocket_connect("/ws") as websocket:
                websocket.send_json({"message_type": "embodied_controller_bind", "payload": {
                    "credential_kind": "trusted_local_launch", "credential": secret,
                    "actor_id": "char_a", "controller_instance_id": "controller:network",
                    "protocol_version": 1,
                }})
                bind_ack = websocket.receive_json()
                assert bind_ack["payload"]["accepted"], bind_ack
                bind_result = websocket.receive_json()
                assert bind_ack["payload"]["accepted"]
                assert bind_result["message_type"] == "embodied_controller_bound"
                websocket.send_json({"message_type": "economy_random_command", "payload": {
                    "request_id": "network-draw-1", "actor_ref": "char_a",
                    "policy_ref": "policy:economy_bakery_lottery@1",
                    "world_ref": "world:bakery-district",
                    "timeline_ref": "population:world:bakery-district", "world_tick": window,
                }})
                response = websocket.receive_json()
                assert response["message_type"] == "economy_random_command_result"
                assert response["payload"]["accepted"]
                assert response["payload"]["economy_receipt"]["committed_event_ids"]
                assert "seed" not in str(response)
        # A new connection with no controller bind is rejected before any append.
        before = len(store.read_events())
        with nullcontext(TestClient(main.component_app, client=("127.0.0.1", 47073))) as client:
            with client.websocket_connect("/ws") as websocket:
                websocket.send_json({"message_type": "economy_random_command", "payload": {
                    "request_id": "network-unbound", "actor_ref": "char_a",
                    "policy_ref": "policy:economy_bakery_lottery@1",
                    "world_ref": "world:bakery-district",
                    "timeline_ref": "population:world:bakery-district", "world_tick": window,
                }})
                rejected = websocket.receive_json()
                assert not rejected["payload"]["accepted"]
                assert rejected["payload"]["error_code"] == "controller_binding_required"
        assert len(store.read_events()) == before
    finally:
        assert execution.stop(timeout_seconds=2)
        store.close()


@pytest.mark.asyncio
async def test_authored_random_command_receipts_after_application_sqlite_checkpoint_deletion(
    application, record_property,
):
    main, startup, advance = application

    async def start():
        await startup()
        auth = main.embodied_controller_auth_service
        secret = auth.create_trusted_local_launch_credential(
            actor_id="char_a", controller_instance_id="controller", issued_at=0, expires_at=5,
        )
        binding = auth.bind_controller(EmbodiedControllerEnrollment(
            credential_kind="trusted_local_launch", credential=secret, actor_id="char_a",
            controller_instance_id="controller", protocol_version=1,
        ), remote_host="127.0.0.1", now=1, connection_ref="connection")
        assert binding.accepted

    await start()
    first_store = main.gameplay_event_store
    assert isinstance(first_store, DurableGameplayEventStore)
    path = first_store._snapshot_path
    checkpoint_ref = "replay:economy-random-explicit"
    policy_ref = "policy:economy_bakery_lottery@1"

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    async def dispatch(request, connection="connection"):
        context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=1,
                                             connection_ref=connection)
        response, = await execute(lambda: main._handle_envelope(request, connection_context=context))
        assert response["message_type"] == "economy_random_command_result"
        return response["payload"]

    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts
    assert main._population_runtime_driver.require_temporal_authorization
    assert not await execute(lambda: main.gameplay_event_store.read_stream("gameplay:economy"))

    first = _request(86400)
    assert first.payload["policy_ref"] == policy_ref
    original_first = await dispatch(first)
    assert original_first["accepted"], original_first
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    assert cut.checkpoint.state["participants"]["economy_random"]["result_count"] == 1

    await advance(172800)
    second = _request(172800)
    second.payload["request_id"] = "explicit-bakery-draw-2"
    original_second = await dispatch(second)
    assert original_second["accepted"], original_second
    requests = (first, second)
    originals = (original_first, original_second)
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    random = tail.payload["participants"]["economy_random"]
    assert random["result_count"] == 2

    def owner_views():
        store = main.gameplay_event_store
        caller = main.economy_random_caller
        source = caller.registry.source(policy_ref)
        assert caller.store is store and caller.authority._store is store
        receipts, event_refs, anchor_refs, windows = [], [], [], []
        for request, response in zip(requests, originals, strict=True):
            operation = response["operation_ref"]
            receipt = caller.authority.lookup_random_business_receipt(idempotency_key=operation, scope="authority")
            assert receipt.model_dump(mode="json") == response["economy_receipt"]
            with pytest.raises(EconomyRuntimeError, match="economy_random_receipt_scope_denied"):
                caller.authority.lookup_random_business_receipt(idempotency_key=operation, scope="actor")
            event_id, = receipt.committed_event_ids
            event = store.get_event(event_id)
            trigger_id, = response["trigger_receipt"]["committed_event_ids"]
            trigger = store.get_event(trigger_id)
            assert trigger.event_type == "economy.random.command.requested@1"
            assert trigger.payload["request"] == request.payload
            assert event.event_type == "gameplay.economy.random_result_committed@1"
            assert event.visibility_policy == trigger.visibility_policy == "authority_only"
            assert event.causation_id == trigger.event_id and trigger.global_sequence < event.global_sequence
            assert event.payload["source_digest"] == source.source_digest
            assert event.payload["world_tick"] == request.payload["world_tick"]
            assert event.payload["anchor_ref"]
            assert event.payload["seed"] not in json.dumps(response) and event.payload["seed"] not in json.dumps(random)
            assert event.payload["result_ref"] not in json.dumps(random)
            receipts.append(receipt)
            event_refs.append(event_id)
            anchor_refs.append(event.payload["anchor_ref"])
            windows.append(event.payload["window_ref"])
        return receipts, event_refs, anchor_refs, windows

    baseline = await execute(owner_views)
    assert len(set(baseline[2])) == len(set(baseline[3])) == 2
    assert [row["event_id"] for row in random["event_refs"] if row["event_type"].endswith("result_committed@1")] == baseline[1]
    await main._stop_population_runtime_on_shutdown()
    await start()
    assert main.gameplay_event_store is not first_store and main.gameplay_event_store._snapshot_path == path
    replayed = await tail_call(main, tail.payload, checkpoint_ref=checkpoint_ref)
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == tail.payload["result_digest"]
    assert replayed.result["participants"]["economy_random"] == random
    assert await execute(owner_views) == baseline

    restarted = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert restarted.status == "verified", restarted.diagnostics
    assert restarted.payload["to_sequence"] == tail.payload["to_sequence"]
    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert rebuilt == restarted.payload["participants"]
    assert rebuilt["economy_random"] == random
    assert await execute(owner_views) == baseline

    stable = await execute(main.gameplay_event_store.export_snapshot)
    for request, original in zip(requests, originals, strict=True):
        expected = deepcopy(original)
        expected["economy_receipt"]["idempotency_status"] = "duplicate_replayed"
        assert await dispatch(request) == expected
    denied = await dispatch(first, connection="unbound")
    assert not denied["accepted"] and denied["error_code"] == "controller_binding_required"
    changed = deepcopy(first)
    changed.payload["world_tick"] += 1
    conflict = await dispatch(changed)
    assert not conflict["accepted"] and conflict["error_code"] == "economy_random_trigger_identity_conflict"
    assert await execute(main.gameplay_event_store.export_snapshot) == stable

    record_property("economy_random_rebuild", json.dumps({
        "policy_ref": policy_ref,
        "from_sequence": cut.checkpoint.last_global_sequence,
        "to_sequence": restarted.payload["to_sequence"],
        "historical_digest": tail.payload["result_digest"],
        "restart_digest": restarted.payload["result_digest"],
        "random_digest": random["view_digest"],
        "result_ids": baseline[1],
        "window_refs": baseline[3],
        "zero_write_original_command_retries": len(requests),
        "rejected_read_and_reroute": ["economy_random_receipt_scope_denied", denied["error_code"], conflict["error_code"]],
    }))
