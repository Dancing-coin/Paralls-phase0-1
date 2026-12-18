import asyncio
from contextlib import asynccontextmanager
import hashlib
import hmac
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
    build_facility_gate_layered_authority,
    build_m6_5_siege_runtime,
    facility_gate_profiles_from_pack,
    load_m6_5_package,
)
from app.gameplay.organization_qualification_event_schema import QUALIFICATION_EVENT
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_collection_stream,
)
from app.gameplay.siege_physical_input_runtime import (
    GateImpactReceiptV2,
    PresenceAssessmentReceiptV2,
)
from app.population_continuity.runtime_publication import RuntimeCadencePublisher
from app.population_continuity.roster import load_population_roster
from app.population_continuity.world import WorldContinuityRuntime
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.world_runtime.population_driver import PopulationCadenceDriver


ORGANIZATION = "organization:garrison:east@1"
ACTOR = "character:presence-reader"
OTHER_ACTOR = "character:other-presence-reader"
OTHER_FACTION = "character:other-faction-presence-reader"
MISSING_QUALIFICATION = "character:unqualified-presence-reader"
GATE = "gate-03"
PLACE_STREAM = "place:gate-03:passability"
FACT = "fact:place:gate-03:passability"
PHYSICS_AUTHORITY = "ue:stormnight-physics"
PHYSICS_SECRET = "fixture-key"


def _prepare_presence_authorities(monkeypatch, tmp_path, *, qualification_end_tick=None):
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        layered = build_facility_gate_layered_authority(
            store=store,
            profiles=facility_gate_profiles_from_pack(load_m6_5_package()),
        )
        assert all(result.committed for result in layered.initialize(
            gate_ref=GATE,
            command_prefix="presence:production-ws:init",
            causation_id="siege:setup",
            correlation_id="siege:east",
            event_time=0,
        ))
        runtime = build_m6_5_siege_runtime(
            store=store,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            layered_facility=layered,
            physical_authority_secrets={PHYSICS_AUTHORITY: PHYSICS_SECRET},
            world_tick_provider=lambda: 0,
        )
        # Fourteen registered ram impacts exhaust both protection layers and breach integrity.
        for index in range(14):
            impact = _signed(GateImpactReceiptV2(
                authority_ref=PHYSICS_AUTHORITY,
                receipt_id=f"impact:presence-production:{index}",
                gate_ref=GATE,
                physics_tick=index,
                impact_kind_ref="impact_kind:battering-ram@1",
                target_incarnation_ref="gate-03:incarnation-2",
                contact_source_digest="sha256:" + "a" * 64,
                expected_layer_revisions=_layer_revisions(store),
                signature="0" * 64,
            ))
            evidence, facility, _ = runtime.record_gate_impact_v2(impact)
            assert evidence.committed and facility.committed
        assert store.read_stream(PLACE_STREAM) == []
        integrity_events = store.read_stream(f"fact:facility:{GATE}:integrity")
        assert any(
            event.event_type == "gameplay.pool.threshold_crossed"
            and event.payload["threshold_ref"] == "breach"
            and event.payload["direction"] == "enter"
            for event in integrity_events
        )
        impact_id = evidence.committed_event_ids[0]
        assessment = _signed(PresenceAssessmentReceiptV2(
            authority_ref=PHYSICS_AUTHORITY,
            receipt_id="assessment:presence-production",
            gate_ref=GATE,
            physics_tick=14,
            impact_event_id=impact_id,
            target_incarnation_ref="gate-03:incarnation-2",
            assessment_ref="assessment:trusted-gate-clearance@1",
            state="passable",
            expected_layer_revisions=_layer_revisions(store),
            expected_place_revision=0,
            signature="0" * 64,
        ))
        evidence, presence = runtime.record_presence_assessment(assessment)
        assert evidence.committed and presence.committed
        place_event, = store.read_stream(PLACE_STREAM)
        assert place_event.event_time == 0
        assert place_event.payload["to_state"] == "passable"
        assert place_event.payload["source_event_ids"] == [impact_id, evidence.committed_event_ids[0]]

        authority = OrganizationQualificationAuthority(store, current_tick=lambda: 0)
        for actor, selector in (
            (ACTOR, "faction:zhaoling-garrison"),
            (OTHER_ACTOR, "faction:zhaoling-garrison"),
            (OTHER_FACTION, "faction:other"),
        ):
            assert authority.record(QualificationCommand(
                command_id=f"presence:production-ws:grant:{actor}",
                idempotency_key=f"presence:production-ws:grant:{actor}",
                organization_ref=ORGANIZATION,
                subject_ref=actor,
                selector=selector,
                qualification_state="granted",
                effective_from_tick=0,
                effective_to_tick=qualification_end_tick,
                expected_revision=store.get_stream_head(qualification_collection_stream(ORGANIZATION)),
            )).committed
        seeded = store.read_events()
        seeded_streams = {event.stream_id for event in seeded}
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="presence-reader",
            principal_ref="principal:presence-reader",
            allowed_actor_refs=(ACTOR, MISSING_QUALIFICATION),
            credential_ttl_seconds=60,
        ),
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="other-faction-presence-reader",
            principal_ref="principal:other-faction-presence-reader",
            allowed_actor_refs=(OTHER_FACTION,),
            credential_ttl_seconds=60,
        ),
    ])
    return store_path, seeded, seeded_streams


def test_presence_production_spawn_signed_source_isolation_and_durable_reopen(monkeypatch, tmp_path):
    store_path, seeded, seeded_streams = _prepare_presence_authorities(monkeypatch, tmp_path)
    for _ in range(2):
        with TestClient(main.app, client=("127.0.0.1", 47116)) as client:
            host = main.app.state.runtime_process
            assert host.process.pid != os.getpid()
            assert client.get("/health").json()["child_pid"] == host.process.pid
            with client.websocket_connect("/ws") as socket:
                _request_read(socket, error_code="websocket_session_required")
                _bind_from_http_enrollment(client, socket, "presence-reader")
                _request_read(socket)
                _request_read(socket, actor=OTHER_ACTOR, error_code="presence_read_unavailable")
                _request_read(socket, actor=MISSING_QUALIFICATION, error_code="presence_read_unavailable")
                _request_read(socket, organization="organization:garrison:other@1", error_code="presence_read_unavailable")
                _request_read(socket, place="gate-other", error_code="presence_read_unavailable")
                _request_read(socket, tick=10**18, error_code="presence_read_unavailable")
                _request_read(socket)
            with client.websocket_connect("/ws") as socket:
                _bind_from_http_enrollment(client, socket, "other-faction-presence-reader")
                _request_read(socket, actor=OTHER_FACTION, error_code="presence_read_unavailable")
        assert not host.process.is_alive()
        assert host.process.exitcode == 0
        assert host.snapshot()["execution_credit"]["current"] == 0
        reopened = DurableGameplayEventStore(store_path)
        try:
            assert [event for event in reopened.read_events() if event.stream_id in seeded_streams] == seeded
        finally:
            reopened.close()


def test_presence_production_loopback_tcp_signed_source_and_durable_reopen(monkeypatch, tmp_path):
    store_path, seeded, seeded_streams = _prepare_presence_authorities(monkeypatch, tmp_path)
    _exercise_presence_tcp(store_path, seeded, seeded_streams)


@pytest.mark.parametrize("qualification_state", ["revoked", "expired", "unknown"])
def test_presence_production_tcp_restores_historical_qualification_clock(
    monkeypatch, tmp_path, qualification_state,
):
    store_path, _, protected_streams = _prepare_presence_authorities(
        monkeypatch, tmp_path,
        qualification_end_tick=86400 if qualification_state == "expired" else None,
    )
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
        first_window = driver.tick(86400)
        assert first_window.published_cadence_ids == ("cadence:world:bakery-district:0",)
        assert first_window.rejected_windows == ()
        if qualification_state != "expired":
            grant, = [event for event in store.read_events()
                      if event.event_type == QUALIFICATION_EVENT
                      and event.payload["subject_ref"] == ACTOR]
            authority = OrganizationQualificationAuthority(store, current_tick=lambda: driver.current_tick)
            assert authority.record(QualificationCommand(
                command_id="presence:history:transition", idempotency_key="presence:history:transition",
                organization_ref=ORGANIZATION, subject_ref=ACTOR,
                selector="faction:zhaoling-garrison", qualification_state=qualification_state,
                effective_from_tick=driver.current_tick,
                expected_revision=store.get_stream_head(qualification_collection_stream(ORGANIZATION)),
                supersedes_event_id=grant.event_id,
            )).committed
        second_window = driver.tick(172800)
        assert second_window.published_cadence_ids == ("cadence:world:bakery-district:86400",)
        assert second_window.rejected_windows == ()
        assert publisher.confirmed_tick == driver.current_tick == 172800
        assert publisher.confirmed_time_pins["window_start"] == 86400
        seeded = store.read_events()
    finally:
        store.close()
    _exercise_presence_tcp(store_path, seeded, protected_streams, historical=True)


def _exercise_presence_tcp(store_path, seeded, seeded_streams, *, historical=False):
    from app.services import runtime_asgi

    protected_events = [event for event in seeded if event.stream_id in seeded_streams]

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

        async def read(ws, *, actor=ACTOR, organization=ORGANIZATION, place=GATE,
                       tick=0, error_code=None):
            await ws.send(json.dumps({"message_type": "presence_read", "payload": {
                "actor_ref": actor, "organization_ref": organization,
                "place_ref": place, "as_of_tick": tick,
            }}))
            response = json.loads(await asyncio.wait_for(ws.recv(), 5))
            assert response["message_type"] == "presence_read_result", response
            if error_code is not None:
                assert response["payload"] == {"accepted": False, "error_code": error_code}
            else:
                assert response["payload"] == {"accepted": True, "facts": [{
                    "fact_type_ref": FACT,
                    "value": {"place_ref": GATE, "state": "passable"},
                    "source_owner_ref": "Presence", "source_revision": 1,
                    "event_time": 0, "known_time": 0, "freshness": tick, "confidence": "full",
                }]}

        async def bind(http, port, ws, profile):
            enrollment = await http.post(
                f"http://127.0.0.1:{port}/internal/trusted-local-gameplay-mirror-enrollment",
                headers={"X-Gameplay-Mirror-Launcher-Secret": "controlled-test-value"},
                json={"launch_profile_ref": profile},
            )
            assert enrollment.status_code == 200
            await ws.send(json.dumps({
                "message_type": "websocket_session_bind", "payload": enrollment.json(),
            }))
            ack = json.loads(await asyncio.wait_for(ws.recv(), 5))
            assert ack["message_type"] == "ack" and ack["payload"]["accepted"], ack
            assert json.loads(await asyncio.wait_for(ws.recv(), 5))["message_type"] == "websocket_session_bound"

        child_pids = []
        async with httpx.AsyncClient(trust_env=False, timeout=10) as http:
            for lifespan_index in range(2):
                async with server() as (port, host):
                    child_pids.append(host.process.pid)
                    assert host.process.pid != os.getpid()
                    health = await http.get(f"http://127.0.0.1:{port}/health")
                    assert health.status_code == 200
                    assert health.json()["child_pid"] == host.process.pid
                    async with connect(f"ws://127.0.0.1:{port}/ws", compression=None, proxy=None) as ws:
                        await read(ws, error_code="websocket_session_required")
                        await bind(http, port, ws, "presence-reader")
                        await read(ws)
                        await read(ws, actor=OTHER_ACTOR, error_code="presence_read_unavailable")
                        await read(ws, actor=MISSING_QUALIFICATION, error_code="presence_read_unavailable")
                        await read(ws, organization="organization:garrison:other@1",
                                   error_code="presence_read_unavailable")
                        await read(ws, place="gate-other", error_code="presence_read_unavailable")
                        await read(ws, tick=10**18, error_code="presence_read_unavailable")
                        await read(ws)
                        if historical:
                            await read(ws, tick=86399)
                            await read(ws, tick=86400, error_code="presence_read_unavailable")
                            await read(ws, tick=172800, error_code="presence_read_unavailable")
                            await read(ws, tick=86399)
                    async with connect(f"ws://127.0.0.1:{port}/ws", compression=None, proxy=None) as ws:
                        await bind(http, port, ws, "other-faction-presence-reader")
                        await read(ws, actor=OTHER_FACTION, error_code="presence_read_unavailable")
                assert host.process.exitcode == 0 and not host.process.is_alive()
                assert host.snapshot()["execution_credit"]["current"] == 0
                reopened = DurableGameplayEventStore(store_path)
                try:
                    assert [event for event in reopened.read_events()
                            if event.stream_id in seeded_streams] == protected_events
                    events_by_id = {event.event_id: event for event in reopened.read_events()}
                    assert all(events_by_id[event.event_id] == event for event in seeded)
                    if historical:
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
        assert len(set(child_pids)) == 2

    asyncio.run(run())


def _signed(receipt):
    return receipt.model_copy(update={"signature": hmac.new(
        PHYSICS_SECRET.encode(), receipt.canonical_bytes(), hashlib.sha256,
    ).hexdigest()})


def _layer_revisions(store):
    return {
        f"fact:facility:{GATE}:{layer}": store.get_stream_head(f"fact:facility:{GATE}:{layer}")
        for layer in ("durability", "latch-durability", "integrity")
    }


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


def _request_read(socket, *, actor=ACTOR, organization=ORGANIZATION, place=GATE, tick=0, error_code=None):
    socket.send_json({"message_type": "presence_read", "payload": {
        "actor_ref": actor,
        "organization_ref": organization,
        "place_ref": place,
        "as_of_tick": tick,
    }})
    response = socket.receive_json()
    assert response["message_type"] == "presence_read_result", response
    if error_code is not None:
        assert response["payload"] == {"accepted": False, "error_code": error_code}
    else:
        assert response["payload"] == {
            "accepted": True,
            "facts": [{
                "fact_type_ref": FACT,
                "value": {"place_ref": GATE, "state": "passable"},
                "source_owner_ref": "Presence",
                "source_revision": 1,
                "event_time": 0,
                "known_time": 0,
                "freshness": 0,
                "confidence": "full",
            }],
        }
