from pathlib import Path
from decimal import Decimal
from time import time

import pytest
from pydantic import ValidationError

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.pool_runtime import PoolAuthorityService, PoolDefinition
from app.gameplay.rule_pack_validator import load_pack
from app.services.gameplay_read_as_session_service import (
    GameplayReadAsRequest,
    GameplayReadAsSessionService,
)
from app.services.websocket_session_auth_service import WebSocketConnectionContext, WebSocketSessionBinding
from test_siege_information_runtime import _report_authority, _signed_report_receipt


def _publish_report(store):
    result = PoolAuthorityService(store=store, owner_ref="Production").initialize(
        definition=PoolDefinition(
            fact_type="fact:facility:east-gate:integrity", lower=Decimal(0), upper=Decimal(100),
            initial=Decimal(72),
        ),
        command_id="gate-init", idempotency_key="gate-init", causation_id="gate-init",
        correlation_id="gate-report", event_time=10,
    )
    assert result.committed
    source = store.get_event(result.committed_event_ids[0])
    receipt = _signed_report_receipt(source)
    assert _report_authority(store).publish_siege_report(receipt=receipt, world_now=15).committed
    return receipt


@pytest.fixture
def inputs():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    authority = _report_authority(store)
    receipt = _publish_report(store)
    pack = load_pack(
        Path(__file__).resolve().parents[2] / "packs/county_siege_information",
        handlers={}, owner_domains={"Information": "information"},
        command_fact_outputs={"information.update_knowledge": {"fact:information:siege:report_knowledge"}},
    )
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1", observed_at=100,
        binding=WebSocketSessionBinding(
            session_ref="session:read", principal_ref="user:reader",
            allowed_actor_refs=(receipt.recipient_ref,), lease_expires_at=200,
        ),
    )
    request = GameplayReadAsRequest(
        actor_ref=receipt.recipient_ref, scope={"report_ref": receipt.report_ref},
        as_of_tick=16, fact_types=("fact:information:siege:report",),
    )
    return store, GameplayReadAs(authority=authority, registry=pack.registry), context, request


def test_session_reader_uses_granted_character_and_performs_zero_writes(inputs):
    store, reader, context, request = inputs
    before = store.export_snapshot()
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: context.binding, world_tick_provider=lambda: 16,
    )
    result = service.read(context=context, request=request)
    assert result.principal_ref == request.actor_ref
    assert result.facts[0].value["recipient_ref"] == request.actor_ref
    assert store.export_snapshot() == before


@pytest.mark.parametrize("changes", [
    {"binding_state": "revoked"}, {"binding_state": "renewal_due"},
    {"lease_expires_at": 100}, {"lease_expires_at": 99},
    {"connection_epoch": 1}, {"principal_ref": "user:other"},
    {"session_ref": "session:other"},
])
def test_session_reader_rejects_changed_or_expired_binding(inputs, changes):
    store, reader, context, request = inputs
    before = store.export_snapshot()
    current = context.binding.model_copy(update=changes)
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: current, world_tick_provider=lambda: 16,
    )
    with pytest.raises(ValueError, match="websocket_session_renewal_required"):
        service.read(context=context, request=request)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("side", ["presented", "current"])
def test_session_reader_requires_actor_in_both_grants(inputs, side):
    store, reader, context, request = inputs
    current = context.binding
    removed = current.model_copy(update={"allowed_actor_refs": ()})
    if side == "presented":
        context.binding = removed
    else:
        current = removed
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: current, world_tick_provider=lambda: 16,
    )
    before = store.export_snapshot()
    with pytest.raises(ValueError, match="read_as_actor_unauthorized"):
        service.read(context=context, request=request)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("tick,code", [(None, "read_as_clock_unavailable"), (15, "read_as_future_tick")])
def test_session_reader_rejects_missing_clock_or_future_read(inputs, tick, code):
    store, reader, context, request = inputs
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: context.binding, world_tick_provider=lambda: tick,
    )
    before = store.export_snapshot()
    with pytest.raises(ValueError, match=code):
        service.read(context=context, request=request)
    assert store.export_snapshot() == before


@pytest.mark.parametrize("field,value", [
    ("principal", "character:other"), ("authoritative_tick", 999),
    ("as_of_tick", True), ("as_of_tick", "16"),
])
def test_session_reader_request_forbids_client_authority_fields(inputs, field, value):
    request = inputs[3].model_dump()
    request[field] = value
    with pytest.raises(ValidationError):
        GameplayReadAsRequest.model_validate(request)


def test_session_reader_does_not_leak_report_to_other_granted_actor(inputs):
    store, reader, context, request = inputs
    context.binding = context.binding.model_copy(update={"allowed_actor_refs": ("character:other",)})
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: context.binding, world_tick_provider=lambda: 16,
    )
    before = store.export_snapshot()
    result = service.read(context=context, request=request.model_copy(update={"actor_ref": "character:other"}))
    assert result.facts == ()
    assert store.export_snapshot() == before


def test_production_read_as_route_uses_session_and_clock(inputs, monkeypatch):
    from app import main
    from app.ws_protocol import Envelope

    _, _, context, request = inputs
    main.reset_runtime_state()
    store = main.gameplay_event_store
    _publish_report(store)
    monkeypatch.setattr(main.websocket_session_auth_service, "resolve_binding", lambda _: context.binding)
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: 16)
    before = store.export_snapshot()
    messages = main._handle_websocket_envelope(
        Envelope(message_type="gameplay_read_as_request", payload=request.model_dump(mode="json")), context,
    )
    assert messages[0]["payload"]["accepted"] is True
    assert messages[1]["message_type"] == "gameplay_read_as_projection"
    assert messages[1]["payload"]["principal_ref"] == request.actor_ref
    assert len(messages[1]["payload"]["facts"]) == 1
    assert store.export_snapshot() == before


@pytest.mark.parametrize("bound", [False, True])
def test_session_reader_rejects_missing_session_or_removed_binding(inputs, bound):
    _, reader, context, request = inputs
    if not bound:
        context.binding = None
    service = GameplayReadAsSessionService(
        reader=reader, binding_resolver=lambda _: None, world_tick_provider=lambda: 16,
    )
    code = "websocket_session_renewal_required" if bound else "websocket_session_required"
    with pytest.raises(ValueError, match=code):
        service.read(context=context, request=request)


def test_read_as_websocket_enrollment_private_read_and_rejections(monkeypatch):
    from fastapi.testclient import TestClient
    from app import main

    main.reset_runtime_state()
    store = main.gameplay_event_store
    receipt = _publish_report(store)
    # The transport test controls the trusted clock, never a field in the request.
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: 16)
    now = int(time())
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="user:reader", allowed_actor_refs=(receipt.recipient_ref,),
        issued_at=now, expires_at=now + 60,
    )
    request = {
        "actor_ref": receipt.recipient_ref, "scope": {"report_ref": receipt.report_ref},
        "as_of_tick": 16, "fact_types": ["fact:information:siege:report"],
    }
    before = store.export_snapshot()
    client = TestClient(main.component_app, client=("127.0.0.1", 47002))
    with client.websocket_connect("/ws") as socket:
        socket.send_json({"message_type": "gameplay_read_as_request", "payload": request})
        assert socket.receive_json()["payload"]["error_code"] == "websocket_session_required"
        socket.send_json({"message_type": "websocket_session_bind", "payload": {
            "credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1,
        }})
        assert socket.receive_json()["payload"]["accepted"] is True
        socket.receive_json()
        socket.send_json({"message_type": "gameplay_read_as_request", "payload": request})
        assert socket.receive_json()["payload"]["accepted"] is True
        projection = socket.receive_json()
        assert projection["message_type"] == "gameplay_read_as_projection"
        assert projection["payload"]["facts"][0]["value"]["recipient_ref"] == receipt.recipient_ref
        for update, code in (
            ({"actor_ref": "character:other"}, "read_as_actor_unauthorized"),
            ({"as_of_tick": 17}, "read_as_future_tick"),
        ):
            socket.send_json({"message_type": "gameplay_read_as_request", "payload": {**request, **update}})
            assert socket.receive_json()["payload"]["error_code"] == code
    assert store.export_snapshot() == before
