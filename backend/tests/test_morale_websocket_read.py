import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    build_m6_5_siege_runtime,
)
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
)
from test_siege_information_runtime import REPORT_AUTHORITY, REPORT_SECRET, _signed_report_receipt


ORGANIZATION = "organization:garrison:east@1"
ROLE = "role:garrison-defender@1"
ACTOR = "character:garrison-reader"
FACT = "fact:unit:garrison-east:morale"


@pytest.mark.parametrize(
    ("case", "as_of_tick", "error_code"),
    [
        ("granted", 8, None),
        ("unbound", 8, "websocket_session_required"),
        ("other_actor", 8, "morale_read_unavailable"),
        ("wrong_faction", 8, "morale_read_unavailable"),
        ("missing", 8, "morale_read_unavailable"),
        ("expired", 8, "morale_read_unavailable"),
        ("revoked_history", 7, None),
        ("revoked", 8, "morale_read_unavailable"),
        ("future", 11, "morale_read_unavailable"),
        ("clock_unknown", 8, "morale_read_unavailable"),
    ],
)
def test_morale_read_over_component_websocket(monkeypatch, case, as_of_tick, error_code):
    main.reset_runtime_state()
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        world_tick_provider=lambda: 10,
        information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
    )
    initialized = runtime.morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:websocket:init",
        idempotency_key="morale:websocket:init",
        event_time=5,
    )
    assert initialized.committed
    source_event = store.get_event(initialized.committed_event_ids[0])
    receipt = _signed_report_receipt(
        source_event,
        receipt_id="receipt:morale:websocket",
        report_ref="report:morale:websocket",
        recipient_ref=ACTOR,
        effective_from=5,
        effective_to=20,
    )
    assert runtime.information.publish_siege_report(receipt=receipt, world_now=5).committed
    if case != "missing":
        grant = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(
            QualificationCommand(
                command_id="morale:websocket:grant",
                idempotency_key="morale:websocket:grant",
                organization_ref=ORGANIZATION,
                subject_ref=ACTOR,
                selector="faction:other" if case == "wrong_faction" else "faction:zhaoling-garrison",
                qualification_state="granted",
                effective_from_tick=5,
                effective_to_tick=8 if case == "expired" else None,
                expected_revision=0,
            )
        )
        assert grant.committed
        if case in ("revoked", "revoked_history"):
            assert OrganizationQualificationAuthority(store, current_tick=lambda: 8).record(
                QualificationCommand(
                    command_id="morale:websocket:revoke",
                    idempotency_key="morale:websocket:revoke",
                    organization_ref=ORGANIZATION,
                    subject_ref=ACTOR,
                    selector="faction:zhaoling-garrison",
                    qualification_state="revoked",
                    effective_from_tick=8,
                    effective_to_tick=None,
                    expected_revision=2,
                    supersedes_event_id=grant.committed_event_ids[-1],
                )
            ).committed
    monkeypatch.setattr(main, "m6_5_siege_runtime", runtime)
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: None if case == "clock_unknown" else 10)
    before = store.export_snapshot()
    with TestClient(main.component_app, client=("127.0.0.1", 47114)).websocket_connect("/ws") as websocket:
        if case != "unbound":
            credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
                principal_ref="principal:morale-reader",
                allowed_actor_refs=(ACTOR,),
                issued_at=0,
                expires_at=int(main.time()) + 60,
            )
            websocket.send_json({"message_type": "websocket_session_bind", "payload": {
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 2,
                "capability_offer": main.GameplayMirrorCapabilityOffer(
                    protocol_version=2,
                    supports_snapshot=True,
                    supports_receipt=True,
                    projection_schemas=("gameplay_runtime_state.godot.v1",),
                ).model_dump(),
            }})
            bound = websocket.receive_json()
            assert bound["payload"]["accepted"] is True, bound
            assert websocket.receive_json()["message_type"] == "websocket_session_bound"
        websocket.send_json({"message_type": "morale_read", "payload": {
            "actor_ref": "character:other" if case == "other_actor" else ACTOR,
            "organization_ref": ORGANIZATION,
            "role_ref": ROLE,
            "as_of_tick": as_of_tick,
        }})
        response = websocket.receive_json()
    assert response["message_type"] == "morale_read_result"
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
                "event_time": 5,
                "known_time": 5,
                "freshness": as_of_tick - 5,
                "confidence": "full",
            }],
        }
    assert store.export_snapshot() == before
