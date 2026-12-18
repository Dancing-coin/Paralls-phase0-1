from app.main import _handle_envelope, reset_runtime_state
from app.gameplay.runtime_state import CharacterGameRuntimeStateBuilder, StateGroupDefinition, StateGroupRegistry
from app.gameplay.state_group_views import StateGroupConsumerViewPolicy, StateGroupViewProjector
from app.services.websocket_session_auth_service import WebSocketConnectionContext
from app.ws_protocol import Envelope
from app.gameplay.models import AtomicEventBatch, GameplayEvent, GameplayOutboxEntry, IdempotencyRecord


def test_ownership_bond_read_requires_bound_actor_and_preserves_private_historical_scope(monkeypatch):
    import app.main as main
    from test_ownership_bond_read_as import _reader_and_store
    from app.gameplay.ownership_runtime import OwnershipAuthorityService, bond_fact_type_id

    reset_runtime_state()
    reader, store = _reader_and_store(main.gameplay_event_store)
    source = store.read_events()[0]
    authority = OwnershipAuthorityService(store=store)
    assert authority.grant_bond(
        command_id="cmd:route-bond-grant",
        bond_ref="bond:route-private",
        subject_ref="character:subject",
        target_ref="character:target",
        bond_type="affiliation",
        scope="region:north",
        term_expires_at=20,
        source_event_ref=source.event_id,
        world_tick=5,
        expected_ownership_revision=0,
        idempotency_key="bond:route-private",
        causation_id=source.event_id,
        correlation_id="corr:route-private",
    ).committed
    assert authority.revoke_bond(
        command_id="cmd:route-bond-revoke",
        bond_ref="bond:route-private",
        reason_code="party_requested",
        world_tick=10,
        expected_ownership_revision=1,
        idempotency_key="revoke:route-private",
        causation_id=source.event_id,
        correlation_id="corr:route-private",
    ).committed
    main.m6_5_siege_runtime = type(
        "SiegeRuntimeStub", (), {"read_as": reader}
    )()
    world_tick = 12
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: world_tick)

    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:bond-reader",
        allowed_actor_refs=("character:subject", "character:target", "character:outsider"),
        issued_at=1,
        expires_at=30,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=2)
    _handle_envelope(
        Envelope(message_type="websocket_session_bind", payload={
            "credential_kind": "trusted_local_launch",
            "credential": credential,
            "protocol_version": 1,
        }),
        connection_context=context,
    )

    fact_type_ref = bond_fact_type_id("region:north")

    unbound = _handle_envelope(
        Envelope(message_type="ownership_bond_read", payload={
            "actor_ref": "character:subject",
            "fact_type_ref": fact_type_ref,
            "as_of_tick": 7,
        }),
        connection_context=WebSocketConnectionContext(
            remote_host="127.0.0.1", observed_at=2,
        ),
    )[0]["payload"]
    invalid = _handle_envelope(
        Envelope(message_type="ownership_bond_read", payload={
            "actor_ref": "character:subject",
            "fact_type_ref": fact_type_ref,
            "as_of_tick": 7,
            "scope": "region:north",
        }),
        connection_context=context,
    )[0]["payload"]

    def read(actor_ref, as_of_tick=7):
        return _handle_envelope(
            Envelope(message_type="ownership_bond_read", payload={
                "actor_ref": actor_ref,
                "fact_type_ref": fact_type_ref,
                "as_of_tick": as_of_tick,
            }),
            connection_context=context,
        )[0]["payload"]

    before_read = store.export_snapshot()
    subject = read("character:subject")
    target = read("character:target")
    outsider = read("character:outsider")
    current = read("character:subject", as_of_tick=10)
    future = read("character:subject", as_of_tick=13)
    world_tick = 7
    at_authoritative_tick = read("character:subject")

    assert subject["accepted"] is True
    assert subject["facts"][0]["value"]["bond_ref"] == "bond:route-private"
    assert target["accepted"] is True
    assert at_authoritative_tick == subject
    assert outsider == {"accepted": False, "error_code": "ownership_bond_read_unavailable"}
    assert unbound == {"accepted": False, "error_code": "websocket_session_required"}
    assert invalid == {"accepted": False, "error_code": "ownership_bond_read_input_invalid"}
    assert current == outsider
    assert future == outsider
    assert store.export_snapshot() == before_read


def _commit_project_drought_advisory(store, *, jurisdiction_ref: str) -> None:
    stream_id = f"gameplay:government:advisory:{jurisdiction_ref}"
    event = GameplayEvent(
        event_id=f"event:government:drought-advisory:{jurisdiction_ref}",
        event_type="gameplay.government.drought_advisory_issued",
        schema_version=1,
        stream_id=stream_id,
        stream_revision=0,
        global_sequence=0,
        transaction_id=f"tx:government:drought-advisory:{jurisdiction_ref}",
        command_id=f"command:government:drought-advisory:{jurisdiction_ref}",
        causation_id=f"cause:government:drought-advisory:{jurisdiction_ref}",
        correlation_id=f"corr:government:drought-advisory:{jurisdiction_ref}",
        visibility_policy="project",
        payload={
            "advisory_ref": f"advisory:drought:{jurisdiction_ref}",
            "jurisdiction_ref": jurisdiction_ref,
            "weather_ref": "weather:drought",
            "ecology_stream_id": f"gameplay:ecology:region:{jurisdiction_ref}",
            "ecology_event_revision": 2,
        },
    )
    batch = AtomicEventBatch(
        transaction_id=event.transaction_id,
        command_id=event.command_id,
        expected_stream_revisions={stream_id: 0},
        idempotency_record=IdempotencyRecord(
            principal_ref="authority:government",
            idempotency_key=f"government:drought-advisory:{jurisdiction_ref}",
            payload_digest=f"sha256:government-drought-advisory:{jurisdiction_ref}",
        ),
        events=[event],
        outbox_entries=[
            GameplayOutboxEntry(
                outbox_id=f"outbox:{event.event_id}",
                transaction_id=event.transaction_id,
                event_id=event.event_id,
                global_sequence=0,
                topic="world.government.drought_advisory_projection",
                audience="project",
                payload_projection={
                    "advisory_ref": event.payload["advisory_ref"],
                    "jurisdiction_ref": jurisdiction_ref,
                    "event_type": event.event_type,
                },
            )
        ],
        result_digest=f"sha256:government-drought-advisory:{jurisdiction_ref}",
    )
    assert store.append_batch(batch).committed


def test_websocket_session_bind_keeps_backend_granted_multi_actor_scope_on_connection() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:a", "actor:b"),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=20)

    messages = _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 1,
            },
        ),
        connection_context=context,
    )

    assert messages[0]["payload"]["accepted"] is True
    assert messages[1]["payload"]["allowed_actor_refs"] == ["actor:a", "actor:b"]
    assert context.binding is not None
    assert context.binding.allowed_actor_refs == ("actor:a", "actor:b")


def test_websocket_session_bind_rejects_non_loopback_peer_without_client_scope_fallback() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:a",),
        issued_at=10,
        expires_at=20,
    )

    messages = _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 1,
            },
        ),
        connection_context=WebSocketConnectionContext(remote_host="198.51.100.8", observed_at=11),
    )

    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "trusted_local_launch_requires_loopback"


def test_government_drought_advisory_websocket_subscription_uses_only_bound_jurisdiction_scope() -> None:
    import app.main as main

    jurisdiction_ref = "jurisdiction:websocket-advisory"
    reset_runtime_state()
    _commit_project_drought_advisory(main.gameplay_event_store, jurisdiction_ref=jurisdiction_ref)
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:advisory",
        allowed_actor_refs=("actor:unrelated",),
        allowed_government_drought_advisory_jurisdiction_refs=(jurisdiction_ref,),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1},
        ),
        connection_context=context,
    )

    accepted = _handle_envelope(
        Envelope(
            message_type="gameplay_government_drought_advisory_subscribe",
            payload={"jurisdiction_ref": jurisdiction_ref},
        ),
        connection_context=context,
    )
    foreign = _handle_envelope(
        Envelope(
            message_type="gameplay_government_drought_advisory_subscribe",
            payload={"jurisdiction_ref": "jurisdiction:foreign"},
        ),
        connection_context=context,
    )

    assert accepted[0]["payload"]["accepted"] is True
    assert accepted[1]["message_type"] == "government_drought_advisory_projection"
    assert accepted[1]["payload"]["jurisdiction_ref"] == jurisdiction_ref
    assert foreign[0]["payload"]["accepted"] is False
    assert foreign[0]["payload"]["error_code"] == "government_drought_advisory_scope_unauthorized"


def test_dispatched_government_advisory_outbox_delivers_only_to_the_bound_presentation_session() -> None:
    import app.main as main

    jurisdiction_ref = "jurisdiction:websocket-dispatch"
    reset_runtime_state()
    _commit_project_drought_advisory(main.gameplay_event_store, jurisdiction_ref=jurisdiction_ref)
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:dispatch",
        allowed_actor_refs=("actor:unrelated",),
        allowed_government_drought_advisory_jurisdiction_refs=(jurisdiction_ref,),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11, connection_ref="connection:dispatch")
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1},
        ),
        connection_context=context,
    )
    assert context.binding is not None
    _handle_envelope(
        Envelope(
            message_type="gameplay_government_drought_advisory_subscribe",
            payload={"jurisdiction_ref": jurisdiction_ref},
        ),
        connection_context=context,
    )
    sent: list[dict[str, object]] = []
    main.gameplay_mirror_connection_registry.register(
        session_ref=context.binding.session_ref,
        connection_ref=context.connection_ref,
        connection_epoch=context.binding.connection_epoch,
        deliver=sent.append,
    )

    dispatched = main.gameplay_outbox_dispatcher.dispatch_pending()

    assert dispatched.published_count == 1
    assert sent[0]["message_type"] == "government_drought_advisory_delivery"
    assert sent[0]["payload"]["jurisdiction_ref"] == jurisdiction_ref
    assert "actor_ref" not in str(sent[0])


def test_embodied_controller_bind_uses_connection_peer_host_not_default_loopback() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.embodied_controller_auth_service.create_trusted_local_launch_credential(
        actor_id="actor:a",
        controller_instance_id="controller:a",
        issued_at=10,
        expires_at=20,
    )

    messages = _handle_envelope(
        Envelope(
            message_type="embodied_controller_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "actor_id": "actor:a",
                "controller_instance_id": "controller:a",
                "protocol_version": 1,
            },
        ),
        connection_context=WebSocketConnectionContext(remote_host="198.51.100.8", observed_at=11),
    )

    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "trusted_local_launch_requires_loopback"


def test_gameplay_mirror_websocket_routes_use_backend_published_view_and_bound_scope() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:visible",),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 1,
                "capability_offer": {
                    "protocol_version": 2,
                    "supports_snapshot": True,
                    "supports_receipt": True,
                    "projection_schemas": ["gameplay_runtime_state.godot.v1"],
                },
            },
        ),
        connection_context=context,
    )
    main.gameplay_godot_projection_repository.publish(_godot_view("actor:visible"))

    subscribed = _handle_envelope(
        Envelope(
            message_type="gameplay_mirror_subscribe",
            payload={"actor_ref": "actor:visible", "requested_state_group_ids": ("core.resources",)},
        ),
        connection_context=context,
    )

    assert subscribed[0]["payload"]["accepted"] is True
    assert subscribed[1]["message_type"] == "gameplay_runtime_state_projection"
    assert subscribed[1]["actor_ref"] == "actor:visible"
    assert subscribed[1]["groups"]["core.resources"]["payload"] == {"current": 7}

    unauthorized = _handle_envelope(
        Envelope(message_type="gameplay_mirror_snapshot_request", payload={"actor_ref": "actor:hidden"}),
        connection_context=context,
    )
    assert unauthorized[0]["payload"]["error_code"] == "mirror_scope_unauthorized"

    unsubscribed = _handle_envelope(
        Envelope(message_type="gameplay_mirror_unsubscribe", payload={"actor_ref": "actor:visible"}),
        connection_context=context,
    )
    assert unsubscribed[0]["payload"]["subscription_removed"] is True
    resync = _handle_envelope(
        Envelope(message_type="gameplay_mirror_snapshot_request", payload={"actor_ref": "actor:visible"}),
        connection_context=context,
    )
    assert resync[0]["payload"]["error_code"] == "mirror_subscription_required"


def test_information_report_read_uses_bound_actor_scope_and_authoritative_world_clock(monkeypatch) -> None:
    import hashlib
    import hmac

    import app.main as main
    from app.gameplay.event_schema_registry import (
        EventSchemaRegistration,
        EventSchemaRegistry,
        register_social_delivery_event_schemas,
    )
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.information_event_schema import register_information_event_schemas
    from app.gameplay.information_runtime import (
        InformationAuthority,
        SiegeReportPublicationReceipt,
    )
    from app.gameplay.m6_5_siege_runtime import INFORMATION_PACK
    from app.gameplay.read_as import GameplayReadAs
    from app.gameplay.rule_pack_validator import load_pack

    from app.gameplay.settlement_plan import build_atomic_event_batch
    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("character:defender-1",),
        issued_at=10,
        expires_at=100,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1},
        ),
        connection_context=context,
    )
    registry = EventSchemaRegistry()
    register_social_delivery_event_schemas(registry)
    register_information_event_schemas(registry)
    registry.register(EventSchemaRegistration(
        "gameplay.social.knowledge_observed", 1, "sha256:test:information-read-source:v1"
    ))
    store = GameplayEventStore(event_schema_registry=registry)
    source_batch = build_atomic_event_batch(
        command_id="information-read:source",
        principal_ref="authority:facility:gate",
        stream_id="gameplay:facility:east-gate:integrity",
        expected_revision=0,
        event_specs=(("gameplay.social.knowledge_observed", {
            "fact_type": "fact:facility:east-gate:integrity",
            "integrity": "72",
        }),),
        idempotency_key="information-read:source",
        causation_id="event:facility-impact",
        correlation_id="correlation:east-gate",
    )
    source_result = store.append_batch(source_batch)
    assert source_result.committed
    source = store.get_event(source_result.committed_event_ids[0])
    report_secret = "fixture-key"
    receipt = SiegeReportPublicationReceipt(
        authority_ref="authority:information:report-publisher",
        receipt_id="receipt:east-gate:defender",
        report_ref="report:east-gate",
        recipient_ref="character:defender-1",
        summary="The east gate is breached.",
        source_event_id=source.event_id,
        source_stream_id=source.stream_id,
        source_revision=source.stream_revision,
        effective_from=10,
        effective_to=20,
        signature="0" * 64,
    )
    signature = hmac.new(report_secret.encode(), receipt.canonical_bytes(), hashlib.sha256).hexdigest()
    authority = InformationAuthority(
        store=store,
        report_authority_secrets={receipt.authority_ref: report_secret},
    )
    publication = authority.publish_siege_report(
        receipt=receipt.model_copy(update={"signature": signature}), world_now=15,
    )
    assert publication.committed
    information_pack = load_pack(
        INFORMATION_PACK,
        handlers={},
        owner_domains={"Information": "information"},
        command_fact_outputs={
            "information.update_knowledge": {"fact:information:siege:report_knowledge"},
        },
    )
    read_as = GameplayReadAs(authority=authority, registry=information_pack.registry)
    main.m6_5_siege_runtime = type(
        "SiegeRuntimeStub", (), {"information": authority, "read_as": read_as}
    )()
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: 16)
    read_as_calls = []
    original_read_as = read_as.read_as

    def track_read_as(**kwargs):
        read_as_calls.append(kwargs)
        return original_read_as(**kwargs)

    monkeypatch.setattr(read_as, "read_as", track_read_as)

    delivery_event_id, = publication.delivery_append_result.committed_event_ids
    knowledge = authority.update_from_delivery(
        delivery=store.get_event(delivery_event_id),
        world_now=15,
        command_id="information-read:knowledge",
        idempotency_key="information-read:knowledge",
        correlation_id="correlation:east-gate",
    )
    assert knowledge.committed
    report_event_id, = publication.report_append_result.committed_event_ids

    knowledge_result = _handle_envelope(
        Envelope(message_type="information_knowledge_read", payload={
            "actor_ref": "character:defender-1",
            "report_event_id": report_event_id,
            "as_of_tick": 16,
        }),
        connection_context=context,
    )

    assert knowledge_result[0]["payload"]["accepted"] is True
    assert knowledge_result[0]["payload"]["knowledge"] == {
        "fact_type": "fact:information:siege:report_knowledge",
        "recipient_ref": "character:defender-1",
        "report_event_id": report_event_id,
        "source_owner_ref": "Information",
        "source_revision": 1,
        "event_time": 15,
        "known_time": 15,
        "freshness": 1,
    }

    unauthorized_knowledge = _handle_envelope(
        Envelope(message_type="information_knowledge_read", payload={
            "actor_ref": "character:other",
            "report_event_id": report_event_id,
            "as_of_tick": 16,
        }),
        connection_context=context,
    )
    future_knowledge = _handle_envelope(
        Envelope(message_type="information_knowledge_read", payload={
            "actor_ref": "character:defender-1",
            "report_event_id": report_event_id,
            "as_of_tick": 17,
        }),
        connection_context=context,
    )
    assert unauthorized_knowledge[0]["payload"]["accepted"] is False
    assert future_knowledge[0]["payload"]["accepted"] is False
    assert [call["fact_types"] for call in read_as_calls] == [
        ("fact:information:siege:report_knowledge",),
    ]

    result = _handle_envelope(
        Envelope(message_type="information_report_read", payload={
            "actor_ref": "character:defender-1",
            "report_ref": "report:east-gate",
            "as_of_tick": 16,
        }),
        connection_context=context,
    )

    assert result[0]["payload"]["accepted"] is True
    assert result[0]["payload"]["report"] == {
        "fact_type": "fact:information:siege:report",
        "report_ref": "report:east-gate",
        "recipient_ref": "character:defender-1",
        "summary": "The east gate is breached.",
        "source_owner_ref": "Information",
        "source_revision": 1,
        "event_time": 15,
        "known_time": 15,
        "freshness": 1,
    }

    forbidden = _handle_envelope(
        Envelope(message_type="information_report_read", payload={
            "actor_ref": "character:other",
            "report_ref": "report:east-gate",
            "as_of_tick": 16,
        }),
        connection_context=context,
    )
    future = _handle_envelope(
        Envelope(message_type="information_report_read", payload={
            "actor_ref": "character:defender-1",
            "report_ref": "report:east-gate",
            "as_of_tick": 17,
        }),
        connection_context=context,
    )
    assert forbidden[0]["payload"] == future[0]["payload"]
    assert forbidden[0]["payload"]["accepted"] is False
    assert [call["fact_types"] for call in read_as_calls] == [
        ("fact:information:siege:report_knowledge",),
        ("fact:information:siege:report",),
    ]


def test_morale_read_uses_bound_actor_scope_and_authoritative_world_clock(monkeypatch) -> None:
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
    from app.gameplay.settlement_plan import build_atomic_event_batch
    from test_siege_information_runtime import REPORT_AUTHORITY, REPORT_SECRET, _signed_report_receipt

    reset_runtime_state()
    organization_ref = "organization:garrison:east@1"
    role_ref = "role:garrison-defender@1"
    actor_ref = "character:garrison-reader"
    fact_type = "fact:unit:garrison-east:morale"
    binding_credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=(actor_ref,),
        issued_at=10,
        expires_at=100,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": binding_credential,
                     "protocol_version": 1},
        ),
        connection_context=context,
    )

    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        world_tick_provider=lambda: 10,
        information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
    )
    morale = runtime.morale
    initialized = morale.initialize(
        organization_ref=organization_ref,
        role_ref=role_ref,
        command_id="morale:route:init",
        idempotency_key="morale:route:init",
        event_time=5,
    )
    assert initialized.committed
    source_event = store.get_event(initialized.committed_event_ids[0])
    report_receipt = _signed_report_receipt(
        source_event,
        receipt_id="receipt:morale:route",
        report_ref="report:morale:route",
        recipient_ref=actor_ref,
        effective_from=5,
        effective_to=60,
    )
    assert runtime.information.publish_siege_report(receipt=report_receipt, world_now=7).committed
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(
        QualificationCommand(
            command_id="morale:route:qualification",
            idempotency_key="morale:route:qualification",
            organization_ref=organization_ref,
            subject_ref=actor_ref,
            selector="faction:zhaoling-garrison",
            qualification_state="granted",
            effective_from_tick=5,
            effective_to_tick=None,
            expected_revision=0,
        )
    ).committed
    read_as = runtime.read_as
    main.m6_5_siege_runtime = runtime
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: 10)
    read_as_calls = []
    original_read_as = read_as.read_as

    def track_read_as(**kwargs):
        read_as_calls.append(kwargs)
        return original_read_as(**kwargs)

    monkeypatch.setattr(read_as, "read_as", track_read_as)
    payload = {
        "actor_ref": actor_ref,
        "organization_ref": organization_ref,
        "role_ref": role_ref,
        "as_of_tick": 8,
    }
    before_reads = store.export_snapshot()

    allowed = _handle_envelope(
        Envelope(message_type="morale_read", payload=payload),
        connection_context=context,
    )
    unauthorized = _handle_envelope(
        Envelope(message_type="morale_read", payload={**payload, "actor_ref": "character:other"}),
        connection_context=context,
    )
    future = _handle_envelope(
        Envelope(message_type="morale_read", payload={**payload, "as_of_tick": 11}),
        connection_context=context,
    )

    assert allowed[0]["payload"] == {
        "accepted": True,
        "facts": [{
            "fact_type_ref": fact_type,
            "value": {
                "organization_ref": organization_ref,
                "role_ref": role_ref,
                "value": "100",
                "source_revision_vector": {fact_type: 1},
            },
            "source_owner_ref": "Morale",
            "source_revision": 1,
            "event_time": 5,
            "known_time": 7,
            "freshness": 1,
            "confidence": "full",
        }],
    }
    assert unauthorized[0]["payload"] == {
        "accepted": False,
        "error_code": "morale_read_unavailable",
    }
    assert future[0]["payload"] == unauthorized[0]["payload"]
    assert store.export_snapshot() == before_reads
    assert len(read_as_calls) == 1
    assert read_as_calls[0]["authoritative_tick"] == 10

    members = (
        actor_ref,
        "character:defender-1",
        "character:defender-2",
        "character:defender-3",
    )
    organization_stream = f"gameplay:organization:{organization_ref}"
    for index, member_ref in enumerate(members):
        for stream_id, event_type, event_payload, principal in (
            (
                organization_stream,
                "gameplay.organization.membership_delegation_recorded@1",
                {
                    "organization_ref": organization_ref,
                    "member_ref": member_ref,
                    "role_ref": role_ref,
                    "provenance_ref": f"provenance:appointment-{index}@1",
                    "source_revision_pin": index,
                    "delegation_state": "active",
                },
                "actor_gameplay.organization_domain",
            ),
            (
                f"gameplay:character:life:{member_ref}",
                "gameplay.character.life_state_changed",
                {"actor_ref": member_ref, "from_state": "unknown", "to_state": "alive"},
                "authority:character:life-state:presence-admission",
            ),
        ):
            command_id = f"morale-route:seed:{index}:{event_type}"
            batch = build_atomic_event_batch(
                command_id=command_id,
                principal_ref=principal,
                stream_id=stream_id,
                expected_revision=store.get_stream_head(stream_id),
                event_specs=((event_type, event_payload),),
                idempotency_key=command_id,
                causation_id=f"cause:{command_id}",
                correlation_id="siege:garrison-east",
            )
            assert store.append_batch(batch).committed

    death_command_id = "morale-route:death"
    death_batch = build_atomic_event_batch(
        command_id=death_command_id,
        principal_ref="authority:character:life-state",
        stream_id=f"gameplay:character:life:{actor_ref}",
        expected_revision=store.get_stream_head(f"gameplay:character:life:{actor_ref}"),
        event_specs=((
            "gameplay.character.life_state_changed",
            {"actor_ref": actor_ref, "from_state": "alive", "to_state": "dead"},
        ),),
        idempotency_key=death_command_id,
        causation_id=f"cause:{death_command_id}",
        correlation_id="siege:garrison-east",
    )
    death_batch = death_batch.model_copy(update={
        "events": [death_batch.events[0].model_copy(update={"event_time": 7})]
    }, deep=True)
    assert store.append_batch(death_batch).committed
    death_transaction = store.get_transaction(death_batch.transaction_id)
    assert death_transaction is not None
    assert runtime.after_transaction_dispatched(death_transaction)[0].committed
    assert runtime.morale.projection(fact_type).value == 75
    adjusted_event = store.read_stream(fact_type)[-1]
    casualty_report = _signed_report_receipt(
        adjusted_event,
        receipt_id="receipt:morale:route:casualty",
        report_ref="report:morale:route:casualty",
        recipient_ref=actor_ref,
        effective_from=7,
        effective_to=60,
    )
    assert runtime.information.publish_siege_report(
        receipt=casualty_report, world_now=8,
    ).committed

    post_casualty = _handle_envelope(
        Envelope(message_type="morale_read", payload={**payload, "as_of_tick": 8}),
        connection_context=context,
    )
    assert post_casualty[0]["payload"]["accepted"] is True
    assert post_casualty[0]["payload"]["facts"][0]["value"]["value"] == "75.00"
    assert post_casualty[0]["payload"]["facts"][0]["event_time"] == 7


def test_presence_read_uses_bound_actor_scope_and_authoritative_world_clock(monkeypatch) -> None:
    import app.main as main
    from app.gameplay.read_as import ScopedFact, ScopedProjection

    reset_runtime_state()
    actor_ref = "character:garrison-reader"
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=(actor_ref,),
        issued_at=10,
        expires_at=100,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential,
                     "protocol_version": 1},
        ),
        connection_context=context,
    )
    fact = ScopedFact(
        fact_type_ref="fact:place:gate-03:passability",
        value={"place_ref": "gate-03", "state": "blocked"},
        source_owner_ref="Presence",
        source_revision=3,
        event_time=8,
        known_time=8,
        freshness=2,
        confidence="full",
    )
    projection = ScopedProjection(principal_ref=actor_ref, as_of_tick=10, facts=(fact,))
    read_as_calls = []

    def read_as(**kwargs):
        read_as_calls.append(kwargs)
        return projection

    main.m6_5_siege_runtime = type("SiegeRuntimeStub", (), {
        "read_as": type("ReadAsStub", (), {"read_as": staticmethod(read_as)})(),
    })()
    monkeypatch.setattr(main, "_session_world_clock_tick", lambda: 12)
    before = main.gameplay_event_store.export_snapshot()
    payload = {
        "actor_ref": actor_ref,
        "organization_ref": "organization:garrison:east@1",
        "place_ref": "gate-03",
        "as_of_tick": 10,
    }

    allowed = _handle_envelope(
        Envelope(message_type="presence_read", payload=payload),
        connection_context=context,
    )
    unauthorized = _handle_envelope(
        Envelope(message_type="presence_read", payload={**payload, "actor_ref": "character:other"}),
        connection_context=context,
    )
    future = _handle_envelope(
        Envelope(message_type="presence_read", payload={**payload, "as_of_tick": 13}),
        connection_context=context,
    )
    invalid = _handle_envelope(
        Envelope(message_type="presence_read", payload={**payload, "extra": "rejected"}),
        connection_context=context,
    )

    assert allowed[0]["payload"] == {
        "accepted": True,
        "facts": [{
            "fact_type_ref": "fact:place:gate-03:passability",
            "value": {"place_ref": "gate-03", "state": "blocked"},
            "source_owner_ref": "Presence",
            "source_revision": 3,
            "event_time": 8,
            "known_time": 8,
            "freshness": 2,
            "confidence": "full",
        }],
    }
    assert unauthorized[0]["payload"] == {
        "accepted": False,
        "error_code": "presence_read_unavailable",
    }
    assert future[0]["payload"] == unauthorized[0]["payload"]
    assert invalid[0]["payload"] == {
        "accepted": False,
        "error_code": "presence_read_input_invalid",
    }
    assert main.gameplay_event_store.export_snapshot() == before
    assert read_as_calls == [{
        "principal": actor_ref,
        "scope": {
            "organization_ref": "organization:garrison:east@1",
            "place_ref": "gate-03",
        },
        "as_of_tick": 10,
        "authoritative_tick": 12,
        "fact_types": ("fact:place:gate-03:passability",),
    }]


def test_gameplay_mirror_subscription_fails_closed_without_backend_projection() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:visible",),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1},
        ),
        connection_context=context,
    )

    messages = _handle_envelope(
        Envelope(message_type="gameplay_mirror_subscribe", payload={"actor_ref": "actor:visible"}),
        connection_context=context,
    )

    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "mirror_projection_unavailable"


def test_gameplay_mirror_resync_requires_an_existing_authorized_subscription() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:visible",),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={"credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1},
        ),
        connection_context=context,
    )
    main.gameplay_godot_projection_repository.publish(_godot_view("actor:visible"))

    unsubscribed = _handle_envelope(
        Envelope(message_type="gameplay_mirror_resync_request", payload={"actor_ref": "actor:visible"}),
        connection_context=context,
    )
    unauthorized = _handle_envelope(
        Envelope(message_type="gameplay_mirror_resync_request", payload={"actor_ref": "actor:hidden"}),
        connection_context=context,
    )

    assert unsubscribed[0]["payload"]["error_code"] == "mirror_subscription_required"
    assert unauthorized[0]["payload"]["error_code"] == "mirror_scope_unauthorized"


def test_gameplay_mirror_receipt_is_connection_local_and_does_not_mutate_authority_store() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:visible",),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11, connection_ref="connection:receipt")
    _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 1,
                "capability_offer": {
                    "protocol_version": 2,
                    "supports_snapshot": True,
                    "supports_receipt": True,
                    "projection_schemas": ["gameplay_runtime_state.godot.v1"],
                },
            },
        ),
        connection_context=context,
    )
    assert context.binding is not None
    main.gameplay_mirror_connection_registry.register(
        session_ref=context.binding.session_ref,
        connection_ref=context.connection_ref,
        connection_epoch=context.binding.connection_epoch,
        deliver=lambda _payload: None,
    )
    main.gameplay_mirror_connection_registry.deliver(
        context.binding.session_ref,
        {"actor_ref": "actor:visible", "projection_kind": "gameplay_runtime_state.godot.v1", "facade_revision": "facade:1"},
    )
    authority_snapshot = main.gameplay_event_store.export_snapshot()

    receipt = _handle_envelope(
        Envelope(
            message_type="gameplay_mirror_receipt",
            payload={"connection_epoch": context.binding.connection_epoch, "delivery_sequence": 1},
        ),
        connection_context=context,
    )

    assert receipt[0]["payload"]["accepted"] is True
    assert receipt[0]["payload"]["route"] == "gameplay_mirror_receipt"
    assert main.gameplay_event_store.export_snapshot() == authority_snapshot


def test_websocket_bind_rejects_capability_offer_without_snapshot_support_before_connection_registration() -> None:
    import app.main as main

    reset_runtime_state()
    credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
        principal_ref="principal:player:1",
        allowed_actor_refs=("actor:visible",),
        issued_at=10,
        expires_at=20,
    )
    context = WebSocketConnectionContext(remote_host="127.0.0.1", observed_at=11)

    messages = _handle_envelope(
        Envelope(
            message_type="websocket_session_bind",
            payload={
                "credential_kind": "trusted_local_launch",
                "credential": credential,
                "protocol_version": 1,
                "capability_offer": {
                    "protocol_version": 2,
                    "supports_snapshot": False,
                    "projection_schemas": ["gameplay_runtime_state.godot.v1"],
                },
            },
        ),
        connection_context=context,
    )

    assert messages[0]["payload"]["error_code"] == "mirror_capability_incompatible"
    assert context.binding is None


def _godot_view(actor_ref: str):
    registry = StateGroupRegistry()
    registry.register(StateGroupDefinition(group_id="core.resources", definition_version="1", projection_schema_version=1))
    state = CharacterGameRuntimeStateBuilder(registry).build(
        actor_ref=actor_ref,
        enabled_group_ids=("core.resources",),
        group_payloads={"core.resources": {"current": 7, "private": "hidden"}},
        source_revision_vector={actor_ref: 1},
        registry_revision="registry:v1",
        world_config_revision="world:v1",
        active_patch_set_revision="patch:v1",
    )
    return StateGroupViewProjector(
        [StateGroupConsumerViewPolicy(group_id="core.resources", godot_allowed_fields=("current",))]
    ).godot_view(state, allowed_group_ids=("core.resources",))
