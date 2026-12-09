import asyncio
from contextlib import asynccontextmanager
import json
import os
import socket

import httpx
import pytest
import uvicorn
from websockets.asyncio.client import connect
from fastapi.testclient import TestClient

import app.main as main
from app.config import GameplayMirrorTrustedLocalLaunchProfileSettings
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    build_m6_5_siege_runtime,
)
from test_siege_information_runtime import (
    REPORT_AUTHORITY,
    REPORT_SECRET,
    _signed_report_receipt,
)
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
)
from app.population_continuity.runtime_publication import RuntimeCadencePublisher
from app.population_continuity.roster import load_population_roster
from app.population_continuity.world import WorldContinuityRuntime
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.world_runtime.population_driver import PopulationCadenceDriver


ORGANIZATION = "organization:garrison:east@1"
ROLE = "role:garrison-defender@1"
ACTOR = "character:garrison-reader"
OTHER_ACTOR = "character:other-qualified-reader"
OTHER_FACTION = "character:other-faction-reader"
MISSING_QUALIFICATION = "character:unqualified-reader"
FACT = "fact:unit:garrison-east:morale"


def test_morale_production_spawn_enrollment_isolation_and_durable_reopen(monkeypatch, tmp_path):
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        runtime = build_m6_5_siege_runtime(
            store=store,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
        )
        initialized = runtime.morale.initialize(
            organization_ref=ORGANIZATION,
            role_ref=ROLE,
            command_id="morale:production-ws:init",
            idempotency_key="morale:production-ws:init",
            event_time=0,
        )
        assert initialized.committed
        _publish_morale_source(runtime, initialized, report_ref="report:production-ws:initial")
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: 0)
        for actor, selector in (
            (ACTOR, "faction:zhaoling-garrison"),
            (OTHER_ACTOR, "faction:zhaoling-garrison"),
            (OTHER_FACTION, "faction:other"),
        ):
            assert authority.record(QualificationCommand(
                command_id=f"morale:production-ws:grant:{actor}",
                idempotency_key=f"morale:production-ws:grant:{actor}",
                organization_ref=ORGANIZATION,
                subject_ref=actor,
                selector=selector,
                qualification_state="granted",
                effective_from_tick=0,
                effective_to_tick=None,
                expected_revision=0,
            )).committed
        seeded = store.read_events()
        seeded_streams = {event.stream_id for event in seeded}
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "siege_information_report_authority_secrets", {
        REPORT_AUTHORITY: REPORT_SECRET,
    })
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="morale-reader",
            principal_ref="principal:morale-reader",
            allowed_actor_refs=(ACTOR, MISSING_QUALIFICATION),
            credential_ttl_seconds=60,
        ),
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="other-faction-reader",
            principal_ref="principal:other-faction-reader",
            allowed_actor_refs=(OTHER_FACTION,),
            credential_ttl_seconds=60,
        ),
    ])

    # Each lifespan uses the unchanged production spawn target and reopens the same ledger.
    for _ in range(2):
        with TestClient(main.app, client=("127.0.0.1", 47115)) as client:
            host = main.app.state.runtime_process
            assert host.process.pid != os.getpid()
            health = client.get("/health")
            assert health.status_code == 200
            assert health.json()["child_pid"] == host.process.pid
            with client.websocket_connect("/ws") as socket:
                _request_read(socket, error_code="websocket_session_required")
                _bind_from_http_enrollment(client, socket, "morale-reader")
                _request_read(socket)
                _request_read(socket, actor=OTHER_ACTOR, error_code="morale_read_unavailable")
                _request_read(socket, actor=MISSING_QUALIFICATION, error_code="morale_read_unavailable")
                _request_read(socket, role="role:other@1", error_code="morale_read_unavailable")
                _request_read(socket, tick=10**18, error_code="morale_read_unavailable")
                _request_read(socket)
            with client.websocket_connect("/ws") as socket:
                _bind_from_http_enrollment(client, socket, "other-faction-reader")
                _request_read(socket, actor=OTHER_FACTION, error_code="morale_read_unavailable")
        assert not host.process.is_alive()
        assert host.process.exitcode == 0
        assert host.snapshot()["execution_credit"]["current"] == 0
        reopened = DurableGameplayEventStore(store_path)
        try:
            # Startup writes its own world/Facility events. Reads must preserve the seeded streams.
            assert [event for event in reopened.read_events() if event.stream_id in seeded_streams] == seeded
        finally:
            reopened.close()


@pytest.mark.parametrize("qualification_state", ["revoked", "expired", "unknown"])
def test_morale_production_spawn_restores_historical_qualification_clock(
    monkeypatch, tmp_path, qualification_state,
):
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        world = WorldContinuityRuntime(
            store=store, mode=main._bakery_population_mode(),
            roster=load_population_roster(main.settings.population_roster_path),
        )
        assert world.resume().committed
        publisher = RuntimeCadencePublisher(
            world_runtime=world, event_bus=InMemoryAuthorityEventBus(),
            room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
        )
        driver = PopulationCadenceDriver(
            world_runtime=world, publish_window=publisher,
            window_size=86400, catch_up_limit=2,
        )
        runtime = build_m6_5_siege_runtime(
            store=store, morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
        )
        initialized = runtime.morale.initialize(
            organization_ref=ORGANIZATION, role_ref=ROLE,
            command_id="morale:history:init", idempotency_key="morale:history:init",
            event_time=driver.current_tick,
        )
        assert initialized.committed
        _publish_morale_source(
            runtime, initialized, report_ref="report:morale:history", tick=driver.current_tick,
            effective_to=259200,
        )
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: driver.current_tick)
        grant = QualificationCommand(
            command_id="morale:history:grant", idempotency_key="morale:history:grant",
            organization_ref=ORGANIZATION, subject_ref=ACTOR,
            selector="faction:zhaoling-garrison", qualification_state="granted",
            effective_from_tick=0,
            effective_to_tick=86400 if qualification_state == "expired" else None,
            expected_revision=0,
        )
        granted = authority.record(grant)
        assert granted.committed
        first_window = driver.tick(86400)
        assert first_window.published_cadence_ids == ("cadence:world:bakery-district:0",)
        assert first_window.rejected_windows == ()
        if qualification_state != "expired":
            assert authority.record(grant.model_copy(update={
                "command_id": "morale:history:transition",
                "idempotency_key": "morale:history:transition",
                "qualification_state": qualification_state,
                "effective_from_tick": driver.current_tick,
                "expected_revision": 1,
                "supersedes_event_id": granted.committed_event_ids[0],
            })).committed
        second_window = driver.tick(172800)
        assert second_window.published_cadence_ids == ("cadence:world:bakery-district:86400",)
        assert second_window.rejected_windows == ()
        assert publisher.confirmed_tick == driver.current_tick == 172800
        assert publisher.confirmed_time_pins["window_start"] == 86400
        seeded = store.read_events()
        protected_streams = {
            event.stream_id for event in seeded
            if event.event_type.startswith(("gameplay.pool.", "gameplay.organization."))
        }
        protected_events = [event for event in seeded if event.stream_id in protected_streams]
        assert protected_events
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "siege_information_report_authority_secrets", {
        REPORT_AUTHORITY: REPORT_SECRET,
    })
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="historical-morale-reader", principal_ref="principal:historical-morale-reader",
            allowed_actor_refs=(ACTOR,), credential_ttl_seconds=60,
        ),
    ])
    for lifespan_index in range(2):
        with TestClient(main.app, client=("127.0.0.1", 47116)) as client:
            host = main.app.state.runtime_process
            assert host.process.pid != os.getpid()
            with client.websocket_connect("/ws") as socket:
                _bind_from_http_enrollment(client, socket, "historical-morale-reader")
                _request_read(socket, tick=0)
                _request_read(socket, tick=86399, freshness=86399)
                _request_read(socket, tick=86400, error_code="morale_read_unavailable")
                _request_read(socket, tick=172800, error_code="morale_read_unavailable")
                _request_read(socket, tick=10**18, error_code="morale_read_unavailable")
                _request_read(socket, tick=86399, freshness=86399)
        assert not host.process.is_alive()
        assert host.process.exitcode == 0
        assert host.snapshot()["execution_credit"]["current"] == 0
        reopened = DurableGameplayEventStore(store_path)
        try:
            events = reopened.read_events()
            assert [event for event in events if event.stream_id in protected_streams] == protected_events
            events_by_id = {event.event_id: event for event in events}
            assert all(events_by_id[event.event_id] == event for event in seeded)
            restored_world = WorldContinuityRuntime(
                store=reopened, mode=main._bakery_population_mode(),
                roster=load_population_roster(main.settings.population_roster_path),
            )
            restored_publisher = RuntimeCadencePublisher(
                world_runtime=restored_world, event_bus=InMemoryAuthorityEventBus(),
                room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
            )
            assert restored_publisher.confirmed_tick >= 259200 + lifespan_index * 86400
        finally:
            reopened.close()



@pytest.mark.parametrize("qualification_state", ["granted", "revoked", "expired", "unknown"])
def test_morale_production_loopback_tcp_historical_qualification_and_durable_reopen(
    monkeypatch, tmp_path, qualification_state,
):
    from app.services import runtime_asgi

    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        world = WorldContinuityRuntime(
            store=store, mode=main._bakery_population_mode(),
            roster=load_population_roster(main.settings.population_roster_path),
        )
        assert world.resume().committed
        publisher = RuntimeCadencePublisher(
            world_runtime=world, event_bus=InMemoryAuthorityEventBus(),
            room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
        )
        driver = PopulationCadenceDriver(
            world_runtime=world, publish_window=publisher,
            window_size=86400, catch_up_limit=2,
        )
        runtime = build_m6_5_siege_runtime(
            store=store, morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
        )
        initialized = runtime.morale.initialize(
            organization_ref=ORGANIZATION, role_ref=ROLE,
            command_id="morale:tcp-history:init", idempotency_key="morale:tcp-history:init",
            event_time=driver.current_tick,
        )
        assert initialized.committed
        _publish_morale_source(
            runtime, initialized, report_ref="report:morale:tcp-history", tick=driver.current_tick,
        )
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: driver.current_tick)
        grant = QualificationCommand(
            command_id="morale:tcp-history:grant", idempotency_key="morale:tcp-history:grant",
            organization_ref=ORGANIZATION, subject_ref=ACTOR,
            selector="faction:zhaoling-garrison", qualification_state="granted",
            effective_from_tick=0,
            effective_to_tick=86400 if qualification_state == "expired" else None,
            expected_revision=0,
        )
        granted = authority.record(grant)
        assert granted.committed
        first_window = driver.tick(86400)
        assert first_window.published_cadence_ids == ("cadence:world:bakery-district:0",)
        assert first_window.rejected_windows == ()
        if qualification_state in {"revoked", "unknown"}:
            assert authority.record(grant.model_copy(update={
                "command_id": "morale:tcp-history:transition",
                "idempotency_key": "morale:tcp-history:transition",
                "qualification_state": qualification_state,
                "effective_from_tick": driver.current_tick,
                "expected_revision": 1,
                "supersedes_event_id": granted.committed_event_ids[0],
            })).committed
        second_window = driver.tick(172800)
        assert second_window.published_cadence_ids == ("cadence:world:bakery-district:86400",)
        assert second_window.rejected_windows == ()
        assert publisher.confirmed_tick == driver.current_tick == 172800
        assert publisher.confirmed_time_pins["window_start"] == 86400
        seeded = store.read_events()
        protected_streams = {
            event.stream_id for event in seeded
            if event.event_type.startswith(("gameplay.pool.", "gameplay.organization."))
        }
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "siege_information_report_authority_secrets", {
        REPORT_AUTHORITY: REPORT_SECRET,
    })
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="tcp-morale-reader", principal_ref="principal:tcp-morale-reader",
            allowed_actor_refs=(ACTOR,), credential_ttl_seconds=60,
        ),
    ])

    async def run():
        @asynccontextmanager
        async def server():
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(128)
                listener.setblocking(False)
                instance = uvicorn.Server(uvicorn.Config(
                    main.app, ws=runtime_asgi.RUNTIME_WEBSOCKET_PROTOCOL,
                    access_log=False, log_level="error", ws_per_message_deflate=False,
                ))
                task = asyncio.create_task(instance.serve(sockets=[listener]))
                try:
                    async with asyncio.timeout(20):
                        while not instance.started:
                            if task.done():
                                await task
                                raise AssertionError("production ASGI startup failed")
                            await asyncio.sleep(0.01)
                    yield listener.getsockname()[1], main.app.state.runtime_process
                finally:
                    instance.should_exit = True
                    await asyncio.wait_for(task, 20)
                    assert instance.lifespan.startup_failed is False
                    assert instance.lifespan.shutdown_failed is False

        async def read(ws, *, actor=ACTOR, role=ROLE, tick=0, error_code=None):
            await ws.send(json.dumps({"message_type": "morale_read", "payload": {
                "actor_ref": actor, "organization_ref": ORGANIZATION,
                "role_ref": role, "as_of_tick": tick,
            }}))
            response = json.loads(await asyncio.wait_for(ws.recv(), 5))
            assert response["message_type"] == "morale_read_result", response
            if error_code is not None:
                assert response["payload"] == {"accepted": False, "error_code": error_code}
            else:
                assert response["payload"] == {"accepted": True, "facts": [{
                    "fact_type_ref": FACT,
                    "value": {"organization_ref": ORGANIZATION, "role_ref": ROLE,
                              "value": "100", "source_revision_vector": {FACT: 1}},
                    "source_owner_ref": "Morale", "source_revision": 1,
                    "event_time": 0, "known_time": 0, "freshness": tick, "confidence": "full",
                }]}

        child_pids = []
        async with httpx.AsyncClient(trust_env=False, timeout=10) as http:
            for _ in range(2):
                async with server() as (port, host):
                    child_pids.append(host.process.pid)
                    assert host.process.pid != os.getpid()
                    health = await http.get(f"http://127.0.0.1:{port}/health")
                    assert health.status_code == 200
                    assert health.json()["child_pid"] == host.process.pid
                    async with connect(f"ws://127.0.0.1:{port}/ws", compression=None, proxy=None) as ws:
                        await read(ws, error_code="websocket_session_required")
                        enrollment = await http.post(
                            f"http://127.0.0.1:{port}/internal/trusted-local-gameplay-mirror-enrollment",
                            headers={"X-Gameplay-Mirror-Launcher-Secret": "controlled-test-value"},
                            json={"launch_profile_ref": "tcp-morale-reader"},
                        )
                        assert enrollment.status_code == 200
                        await ws.send(json.dumps({
                            "message_type": "websocket_session_bind", "payload": enrollment.json(),
                        }))
                        ack = json.loads(await asyncio.wait_for(ws.recv(), 5))
                        assert ack["message_type"] == "ack" and ack["payload"]["accepted"], ack
                        assert json.loads(await asyncio.wait_for(ws.recv(), 5))["message_type"] == "websocket_session_bound"
                        await read(ws)
                        await read(ws, tick=86399)
                        if qualification_state == "granted":
                            await read(ws, tick=86400)
                            await read(ws, tick=172800)
                        else:
                            await read(ws, tick=86400, error_code="morale_read_unavailable")
                            await read(ws, tick=172800, error_code="morale_read_unavailable")
                        await read(ws, actor=OTHER_ACTOR, error_code="morale_read_unavailable")
                        await read(ws, role="role:other@1", error_code="morale_read_unavailable")
                        await read(ws, tick=10**18, error_code="morale_read_unavailable")
                        await read(ws, tick=86399)
                assert host.process.exitcode == 0 and not host.process.is_alive()
                assert host.snapshot()["execution_credit"]["current"] == 0
                reopened = DurableGameplayEventStore(store_path)
                try:
                    events = reopened.read_events()
                    assert [event for event in events if event.stream_id in protected_streams] == [
                        event for event in seeded if event.stream_id in protected_streams
                    ]
                    events_by_id = {event.event_id: event for event in events}
                    assert all(events_by_id[event.event_id] == event for event in seeded)
                    restored_world = WorldContinuityRuntime(
                        store=reopened, mode=main._bakery_population_mode(),
                        roster=load_population_roster(main.settings.population_roster_path),
                    )
                    restored_publisher = RuntimeCadencePublisher(
                        world_runtime=restored_world, event_bus=InMemoryAuthorityEventBus(),
                        room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
                    )
                    assert restored_publisher.confirmed_tick >= 259200 + _ * 86400
                finally:
                    reopened.close()
        assert len(set(child_pids)) == 2

    asyncio.run(run())


def _bind_from_http_enrollment(client, socket, profile):
    enrollment = client.post(
        "/internal/trusted-local-gameplay-mirror-enrollment",
        headers={"X-Gameplay-Mirror-Launcher-Secret": "controlled-test-value"},
        json={"launch_profile_ref": profile},
    )
    assert enrollment.status_code == 200
    socket.send_json({"message_type": "websocket_session_bind", "payload": enrollment.json()})
    bound = socket.receive_json()
    assert bound["message_type"] == "ack" and bound["payload"]["accepted"], bound
    assert socket.receive_json()["message_type"] == "websocket_session_bound"


def _request_read(socket, *, actor=ACTOR, role=ROLE, tick=0, freshness=0, error_code=None):
    socket.send_json({"message_type": "morale_read", "payload": {
        "actor_ref": actor,
        "organization_ref": ORGANIZATION,
        "role_ref": role,
        "as_of_tick": tick,
    }})
    response = socket.receive_json()
    assert response["message_type"] == "morale_read_result", response
    if error_code is not None:
        assert response["payload"] == {"accepted": False, "error_code": error_code}
    else:
        assert response["payload"] == {
            "accepted": True,
            "facts": [{
                "fact_type_ref": FACT,
                "value": {
                    "organization_ref": ORGANIZATION,
                    "role_ref": ROLE,
                    "value": "100",
                    "source_revision_vector": {FACT: 1},
                },
                "source_owner_ref": "Morale",
                "source_revision": 1,
                "event_time": 0,
                "known_time": 0,
                "freshness": freshness,
                "confidence": "full",
            }],
        }


def _publish_morale_source(runtime, result, *, report_ref, tick=0, effective_to=259200):
    source_event = next(
        runtime.morale.store.get_event(event_id)
        for event_id in result.committed_event_ids
        if runtime.morale.store.get_event(event_id).event_type == "gameplay.pool.initialized"
    )
    receipt = _signed_report_receipt(
        source_event,
        receipt_id=f"receipt:{report_ref}",
        report_ref=report_ref,
        recipient_ref=ACTOR,
        summary="Garrison morale is reported to the defender.",
        effective_from=0,
        effective_to=effective_to,
    )
    publication = runtime.information.publish_siege_report(receipt=receipt, world_now=tick)
    assert publication.committed, publication.error_code
