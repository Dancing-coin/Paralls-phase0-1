import os

from fastapi.testclient import TestClient

import app.main as main
from app.config import GameplayMirrorTrustedLocalLaunchProfileSettings
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    build_m6_5_siege_runtime,
)
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
)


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
        )
        assert runtime.morale.initialize(
            organization_ref=ORGANIZATION,
            role_ref=ROLE,
            command_id="morale:production-ws:init",
            idempotency_key="morale:production-ws:init",
            event_time=0,
        ).committed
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


def _request_read(socket, *, actor=ACTOR, role=ROLE, tick=0, error_code=None):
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
                "freshness": 0,
                "confidence": "full",
            }],
        }
