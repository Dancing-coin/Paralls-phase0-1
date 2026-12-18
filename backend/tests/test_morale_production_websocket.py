import asyncio
from contextlib import asynccontextmanager, closing
import json
import os
from shutil import copytree
import socket

import httpx
import pytest
import uvicorn
from websockets.asyncio.client import connect
from fastapi.testclient import TestClient

import app.main as main
from app.config import GameplayMirrorTrustedLocalLaunchProfileSettings, RulePackDeploymentSettings
from app.gameplay.information_runtime import INFORMATION_KNOWLEDGE_FACT_TYPE
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    FACILITY_V1_0_1_PACK,
    FACILITY_V1_0_2_PACK,
    INFORMATION_OWNER_PACK,
    MORALE_OWNER_DOMAINS,
    M6_5_PACK,
    M6_5_RESOLVER_HANDLERS,
    OWNERSHIP_BOND_PACK,
    REFERENCE_DATA_PACK,
    build_m6_5_siege_runtime,
)
from app.gameplay.package_migration_runtime import PackageArchive, PackageRef
from app.gameplay.rule_pack_validator import load_pack
from app.gameplay.pool_runtime import PoolProjector
from app.gameplay.ownership_runtime import OwnershipAuthorityService, bond_fact_type_id
from test_morale_read_as import _append_morale_adjustment
from test_siege_information_runtime import (
    REPORT_AUTHORITY,
    REPORT_SECRET,
    _signed_report_receipt,
)
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_collection_stream,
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


def test_ownership_bond_production_websocket_read_is_private_and_historical(monkeypatch, tmp_path):
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        from test_ownership_bond_read_as import _reader_and_store

        _, store = _reader_and_store(store)
        source = store.read_events()[0]
        authority = OwnershipAuthorityService(store=store)
        assert authority.grant_bond(
            command_id="cmd:production-ws-bond-grant",
            bond_ref="bond:production-ws-private",
            subject_ref="character:production-subject",
            target_ref="character:production-target",
            bond_type="affiliation",
            scope="region:production-ws",
            term_expires_at=20,
            source_event_ref=source.event_id,
            world_tick=5,
            expected_ownership_revision=0,
            idempotency_key="bond:production-ws-private",
            causation_id=source.event_id,
            correlation_id="corr:production-ws-private",
        ).committed
        assert authority.revoke_bond(
            command_id="cmd:production-ws-bond-revoke",
            bond_ref="bond:production-ws-private",
            reason_code="party_requested",
            world_tick=10,
            expected_ownership_revision=1,
            idempotency_key="revoke:production-ws-private",
            causation_id=source.event_id,
            correlation_id="corr:production-ws-private",
        ).committed
        seeded = store.read_events()
        seeded_streams = {event.stream_id for event in seeded}
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="bond-reader",
            principal_ref="principal:bond-reader",
            allowed_actor_refs=(
                "character:production-subject",
                "character:production-target",
                "character:production-outsider",
            ),
            credential_ttl_seconds=60,
        ),
    ])

    with TestClient(main.app, client=("127.0.0.1", 47116)) as client:
        with client.websocket_connect("/ws") as socket:
            socket.send_json({"message_type": "ownership_bond_read", "payload": {
                "actor_ref": "character:production-subject",
                "fact_type_ref": bond_fact_type_id("region:production-ws"),
                "as_of_tick": 7,
            }})
            assert socket.receive_json()["payload"] == {
                "accepted": False, "error_code": "websocket_session_required",
            }
            _bind_from_http_enrollment(client, socket, "bond-reader")
            _request_bond_read(socket, actor="character:production-subject", as_of_tick=7)
            _request_bond_read(socket, actor="character:production-target", as_of_tick=7)
            _request_bond_read(
                socket,
                actor="character:production-outsider",
                as_of_tick=7,
                error_code="ownership_bond_read_unavailable",
            )
            _request_bond_read(
                socket,
                actor="character:production-subject",
                as_of_tick=10,
                error_code="ownership_bond_read_unavailable",
            )
            _request_bond_read(
                socket,
                actor="character:production-subject",
                as_of_tick=10**18,
                error_code="ownership_bond_read_unavailable",
            )
        host = main.app.state.runtime_process
    assert not host.process.is_alive()
    assert host.process.exitcode == 0
    reopened = DurableGameplayEventStore(store_path)
    try:
        assert [event for event in reopened.read_events() if event.stream_id in seeded_streams] == seeded
    finally:
        reopened.close()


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
                expected_revision=store.get_stream_head(qualification_collection_stream(ORGANIZATION)),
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


def test_morale_production_websocket_reads_scope_from_pinned_package(monkeypatch, tmp_path):
    organization = "organization:garrison:west@1"
    role = "role:garrison-scout@1"
    fact_type = "fact:unit:garrison-west:morale"
    directory = copytree(M6_5_PACK, tmp_path / "morale-pack")
    replacements = {ORGANIZATION: organization, ROLE: role, FACT: fact_type}
    for relative in ("pack.yaml", "fact_types/morale.yaml", "models/morale_resolvers.yaml", "pool_defs/morale.yaml"):
        path = directory / relative
        source = path.read_text(encoding="utf-8")
        for original, replacement in replacements.items():
            source = source.replace(original, replacement)
        path.write_text(source, encoding="utf-8")

    # The west pack can observe the east threshold without writing that FactType.
    reactions = directory / "reactions" / "reactions.yaml"
    with reactions.open("a", encoding="utf-8") as source:
        source.write(
            f'\neast_threshold_to_morale:\n'
            '  "on":\n'
            f'    fact_type_pattern: "{FACT}"\n'
            '    event_type: "gameplay.pool.threshold_crossed"\n'
            '  emit:\n'
            '    command_type: "morale.refold"\n'
            '    target:\n'
            '      scope: "group_of(subject)"\n'
        )

    refs = {
        "morale_presence": PackageRef("county_siege_morale_presence", "1.0.5"),
        "information": PackageRef("county_siege_information", "2.1.0"),
        "ownership_bonds": PackageRef("ownership_bonds", "2.0.0"),
    }
    paths = {
        refs["morale_presence"]: directory,
        refs["information"]: INFORMATION_OWNER_PACK,
        refs["ownership_bonds"]: OWNERSHIP_BOND_PACK,
        PackageRef("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
        PackageRef("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
        PackageRef("reference_data", "2.0.0"): REFERENCE_DATA_PACK,
    }
    packages = {
        ref: load_pack(
            path,
            handlers=M6_5_RESOLVER_HANDLERS,
            parent_packs={(key.pack_id, key.pack_version): value for key, value in paths.items()},
            owner_domains={**MORALE_OWNER_DOMAINS, "Information": "information"},
            command_fact_outputs={
                "morale.refold": {fact_type},
                "presence.reevaluate": {"place:gate-03:passability"},
                "information.update_knowledge": {INFORMATION_KNOWLEDGE_FACT_TYPE},
            },
        )
        for ref, path in paths.items()
    }
    hashes = {ref: pack.content_hash for ref, pack in packages.items()}
    archive = PackageArchive(tuple(packages.values()), expected_content_hashes=hashes)
    deployment = RulePackDeploymentSettings.model_validate({
        "world_ref": "world:bakery-district",
        "initial_refs": {
            consumer: {"pack_id": ref.pack_id, "pack_version": ref.pack_version}
            for consumer, ref in refs.items()
        },
        "archive_directories": {
            f"{ref.pack_id}@{ref.pack_version}": str(path) for ref, path in paths.items()
        },
        "trusted_content_hashes": {
            f"{ref.pack_id}@{ref.pack_version}": digest for ref, digest in hashes.items()
        },
    })
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    with closing(DurableGameplayEventStore(store_path)) as store:
        runtime = build_m6_5_siege_runtime(
            store=store,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            package_archive=archive,
            package_refs=refs,
            information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
        )
        initialized = runtime.morale.initialize(
            organization_ref=organization, role_ref=role,
            command_id="morale:west:init", idempotency_key="morale:west:init", event_time=0,
        )
        assert initialized.committed
        collection = qualification_collection_stream(organization)
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: 0)
        for actor in (ACTOR, OTHER_ACTOR):
            grant = authority.record(QualificationCommand(
                command_id=f"morale:west:grant:{actor}", idempotency_key=f"morale:west:grant:{actor}",
                organization_ref=organization, subject_ref=actor,
                selector="faction:zhaoling-garrison", qualification_state="granted",
                effective_from_tick=0, effective_to_tick=None,
                expected_revision=store.get_stream_head(collection),
            ))
            assert grant.committed
        for actor in (ACTOR, MISSING_QUALIFICATION):
            _publish_morale_source(
                runtime, initialized, report_ref=f"report:morale:west:{actor}", actor=actor,
            )

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "rule_pack_deployment", deployment)
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "siege_information_report_authority_secrets", {
        REPORT_AUTHORITY: REPORT_SECRET,
    })
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref="morale-reader", principal_ref="principal:morale-reader",
            allowed_actor_refs=(ACTOR, OTHER_ACTOR, MISSING_QUALIFICATION),
            credential_ttl_seconds=60,
        ),
    ])
    expected = {
        "fact_type_ref": fact_type,
        "value": {
            "organization_ref": organization,
            "role_ref": role,
            "value": "100",
            "source_revision_vector": {fact_type: 1},
        },
        "source_owner_ref": "Morale",
        "source_revision": 1,
        "event_time": 0,
        "known_time": 0,
        "freshness": 0,
        "confidence": "full",
    }
    with TestClient(main.app, client=("127.0.0.1", 47115)) as client:
        host = main.app.state.runtime_process
        assert host.process.pid != os.getpid()
        with client.websocket_connect("/ws") as socket:
            _bind_from_http_enrollment(client, socket, "morale-reader")
            _request_read(socket, organization=organization, role=role, expected_fact=expected)
            _request_read(socket, organization=organization, role=ROLE, error_code="morale_read_unavailable")
            _request_read(socket, organization=ORGANIZATION, role=role, error_code="morale_read_unavailable")
            for actor in (OTHER_ACTOR, MISSING_QUALIFICATION):
                _request_read(
                    socket, actor=actor, organization=organization, role=role,
                    error_code="morale_read_unavailable",
                )
    assert not host.process.is_alive()
    assert host.process.exitcode == 0


@pytest.mark.parametrize("qualification_state", ["granted", "revoked", "expired", "unknown"])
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
        checkpoint = PoolProjector().create_checkpoint(
            store.read_stream(FACT),
            definitions={FACT: DEFAULT_MORALE_DEFINITIONS[(ORGANIZATION, ROLE)]},
        )
        store.save_projection_checkpoint(checkpoint)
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
        if qualification_state in ("revoked", "unknown"):
            assert authority.record(grant.model_copy(update={
                "command_id": "morale:history:transition",
                "idempotency_key": "morale:history:transition",
                "qualification_state": qualification_state,
                "effective_from_tick": driver.current_tick,
                "expected_revision": 2,
                "supersedes_event_id": granted.committed_event_ids[-1],
            })).committed
        second_window = driver.tick(172800)
        assert second_window.published_cadence_ids == ("cadence:world:bakery-district:86400",)
        assert second_window.rejected_windows == ()
        assert publisher.confirmed_tick == driver.current_tick == 172800
        assert publisher.confirmed_time_pins["window_start"] == 86400
        if qualification_state == "granted":
            source = _append_morale_adjustment(store, event_time=driver.current_tick)
            receipt = _signed_report_receipt(
                source,
                receipt_id="receipt:report:morale:history:revision-2",
                report_ref="report:morale:history:revision-2",
                recipient_ref=ACTOR,
                summary="Updated garrison morale report.",
                effective_from=0,
                effective_to=259200,
            )
            published = runtime.information.publish_siege_report(
                receipt=receipt, world_now=driver.current_tick,
            )
            assert published.committed, published.error_code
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
                if qualification_state == "granted":
                    _request_read(socket, tick=86400, freshness=86400)
                    _request_read(socket, tick=172800, expected_fact={
                        "fact_type_ref": FACT,
                        "value": {
                            "organization_ref": ORGANIZATION,
                            "role_ref": ROLE,
                            "value": "75",
                            "source_revision_vector": {
                                "gameplay:character:life:character:defender-0": 1,
                                FACT: 2,
                            },
                        },
                        "source_owner_ref": "Morale",
                        "source_revision": 2,
                        "event_time": 172800,
                        "known_time": 172800,
                        "freshness": 0,
                        "confidence": "full",
                    })
                else:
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



def test_morale_production_loopback_tcp_read_and_durable_reopen(monkeypatch, tmp_path):
    from app.services import runtime_asgi

    cutoff = 86400
    readers = {
        "granted": ACTOR,
        "revoked": "character:tcp-morale-revoked",
        "expired": "character:tcp-morale-expired",
        "unknown": "character:tcp-morale-unknown",
    }
    graph_path = tmp_path / "graph.sqlite3"
    store_path = graph_path.with_name(f"{graph_path.name}.gameplay.json")
    store = DurableGameplayEventStore(store_path)
    try:
        roster = load_population_roster(main.settings.population_roster_path)
        world = WorldContinuityRuntime(
            store=store, mode=main._bakery_population_mode(),
            roster=roster,
        )
        assert world.resume().committed
        publisher = RuntimeCadencePublisher(
            world_runtime=world, event_bus=InMemoryAuthorityEventBus(),
            room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
        )
        driver = PopulationCadenceDriver(
            world_runtime=world, publish_window=publisher,
            window_size=cutoff, catch_up_limit=2,
        )
        runtime = build_m6_5_siege_runtime(
            store=store, morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
        )
        initialized = runtime.morale.initialize(
            organization_ref=ORGANIZATION, role_ref=ROLE,
            command_id="morale:tcp:init", idempotency_key="morale:tcp:init", event_time=5,
        )
        assert initialized.committed
        definition = DEFAULT_MORALE_DEFINITIONS[(ORGANIZATION, ROLE)]
        checkpoint = PoolProjector().create_checkpoint(
            store.read_stream(FACT), definitions={FACT: definition},
        )
        store.save_projection_checkpoint(checkpoint)
        authority = OrganizationQualificationAuthority(store, current_tick=lambda: driver.current_tick)
        collection_stream = qualification_collection_stream(ORGANIZATION)
        grants = {}
        for state, actor in readers.items():
            grant = QualificationCommand(
                command_id=f"morale:tcp:grant:{state}", idempotency_key=f"morale:tcp:grant:{state}",
                organization_ref=ORGANIZATION, subject_ref=actor,
                selector="faction:zhaoling-garrison", qualification_state="granted",
                effective_from_tick=driver.current_tick,
                effective_to_tick=cutoff if state == "expired" else None,
                expected_revision=store.get_stream_head(collection_stream),
            )
            granted = authority.record(grant)
            assert granted.committed, granted.error_code
            grants[state] = (grant, granted.committed_event_ids[-1])
        for state, actor in readers.items():
            _publish_morale_source(
                runtime, initialized, report_ref=f"report:morale:tcp:revision-1:{state}",
                actor=actor, tick=12, effective_to=3 * cutoff,
            )
        adjusted_source = _append_morale_adjustment(store, event_time=42)
        assert checkpoint.source_revision_vector == {FACT: 1}
        assert adjusted_source.stream_revision == 2
        for state, actor in readers.items():
            receipt = _signed_report_receipt(
                adjusted_source,
                receipt_id=f"receipt:report:morale:tcp:revision-2:{state}",
                report_ref=f"report:morale:tcp:revision-2:{state}",
                recipient_ref=actor,
                summary="Updated garrison morale report.",
                effective_from=0,
                effective_to=3 * cutoff,
            )
            publication = runtime.information.publish_siege_report(receipt=receipt, world_now=45)
            assert publication.committed, publication.error_code

        first_window = driver.tick(cutoff)
        assert first_window.published_cadence_ids == ("cadence:world:bakery-district:0",)
        assert first_window.rejected_windows == ()
        for state in ("revoked", "unknown"):
            grant, granted_event_id = grants[state]
            transition = authority.record(grant.model_copy(update={
                "command_id": f"morale:tcp:transition:{state}",
                "idempotency_key": f"morale:tcp:transition:{state}",
                "qualification_state": state,
                "effective_from_tick": driver.current_tick,
                "expected_revision": store.get_stream_head(collection_stream),
                "supersedes_event_id": granted_event_id,
            }))
            assert transition.committed, transition.error_code
        second_window = driver.tick(2 * cutoff)
        assert second_window.published_cadence_ids == ("cadence:world:bakery-district:86400",)
        assert second_window.rejected_windows == ()
        assert publisher.confirmed_tick == driver.current_tick == 2 * cutoff
        seeded = store.read_events()
        # The production startup initializes the bakery fixture and resumes its cadence.
        restart_events = {
            ("population.cadence.admitted", publisher.stream_id),
            ("gameplay.inventory.container_created", "gameplay:inventory:character:char_c"),
            ("gameplay.pool.initialized", "fact:facility:gate-03:durability"),
            ("gameplay.pool.initialized", "fact:facility:gate-03:integrity"),
            ("gameplay.pool.initialized", "fact:facility:gate-03:latch-durability"),
        }
        restart_events.update(
            (event_type, f"daily-rhythm:{actor_id}")
            for actor_id in roster.actor_ids
            for event_type in ("daily_rhythm.initialized", "daily_rhythm.state_updated")
        )
    finally:
        store.close()

    monkeypatch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
    monkeypatch.setattr(main.settings, "gameplay_mirror_launcher_bootstrap_secret", "controlled-test-value")
    monkeypatch.setattr(main.settings, "siege_information_report_authority_secrets", {
        REPORT_AUTHORITY: REPORT_SECRET,
    })
    monkeypatch.setattr(main.settings, "gameplay_mirror_trusted_local_launch_profiles", [
        GameplayMirrorTrustedLocalLaunchProfileSettings(
            profile_ref=f"tcp-morale-reader:{state}",
            principal_ref=f"principal:tcp-morale-reader:{state}",
            allowed_actor_refs=(actor,), credential_ttl_seconds=60,
        )
        for state, actor in readers.items()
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

        async def read(
            ws, *, actor=ACTOR, role=ROLE, tick=0, error_code=None,
            value="100", source_revision=1, event_time=0, known_time=0, freshness=0,
            source_revision_vector=None,
        ):
            if source_revision_vector is None:
                source_revision_vector = {FACT: source_revision}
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
                              "value": value, "source_revision_vector": source_revision_vector},
                    "source_owner_ref": "Morale", "source_revision": source_revision,
                    "event_time": event_time, "known_time": known_time,
                    "freshness": freshness, "confidence": "full",
                }]}

        child_pids = []
        previous_events = seeded
        async with httpx.AsyncClient(trust_env=False, timeout=10) as http:
            for _ in range(2):
                async with server() as (port, host):
                    child_pids.append(host.process.pid)
                    assert host.process.pid != os.getpid()
                    health = await http.get(f"http://127.0.0.1:{port}/health")
                    assert health.status_code == 200
                    assert health.json()["child_pid"] == host.process.pid
                    for state, actor in readers.items():
                        async with connect(f"ws://127.0.0.1:{port}/ws", compression=None, proxy=None) as ws:
                            await read(ws, actor=actor, error_code="websocket_session_required")
                            enrollment = await http.post(
                                f"http://127.0.0.1:{port}/internal/trusted-local-gameplay-mirror-enrollment",
                                headers={"X-Gameplay-Mirror-Launcher-Secret": "controlled-test-value"},
                                json={"launch_profile_ref": f"tcp-morale-reader:{state}"},
                            )
                            assert enrollment.status_code == 200, enrollment.text
                            await ws.send(json.dumps({
                                "message_type": "websocket_session_bind", "payload": enrollment.json(),
                            }))
                            ack = json.loads(await asyncio.wait_for(ws.recv(), 5))
                            assert ack["message_type"] == "ack" and ack["payload"]["accepted"], ack
                            assert json.loads(await asyncio.wait_for(ws.recv(), 5))["message_type"] == "websocket_session_bound"

                            await read(
                                ws, actor=actor, tick=44, value="100", source_revision=1,
                                event_time=5, known_time=12, freshness=32,
                            )
                            await read(ws, actor=OTHER_ACTOR, tick=44, error_code="morale_read_unavailable")
                            await read(
                                ws, actor=actor, role="role:other@1", tick=44,
                                error_code="morale_read_unavailable",
                            )
                            await read(ws, actor=actor, tick=10**18, error_code="morale_read_unavailable")
                            revision_two = {
                                "value": "75", "source_revision": 2, "event_time": 42, "known_time": 45,
                                "source_revision_vector": {
                                    "gameplay:character:life:character:defender-0": 1,
                                    FACT: 2,
                                },
                            }
                            for tick in (49, cutoff, 2 * cutoff, cutoff - 1):
                                if state == "granted" or tick < cutoff:
                                    await read(ws, actor=actor, tick=tick, freshness=tick - 45, **revision_two)
                                else:
                                    await read(ws, actor=actor, tick=tick, error_code="morale_read_unavailable")
                assert host.process.exitcode == 0 and not host.process.is_alive()
                assert host.snapshot()["execution_credit"]["current"] == 0
                reopened = DurableGameplayEventStore(store_path)
                try:
                    events = reopened.read_events()
                    assert events[:len(previous_events)] == previous_events
                    added = {(event.event_type, event.stream_id) for event in events[len(previous_events):]}
                    assert added <= restart_events
                    previous_events = events
                    assert reopened.get_projection_checkpoint(checkpoint.checkpoint_id) == checkpoint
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


def _request_read(
    socket, *, actor=ACTOR, organization=ORGANIZATION, role=ROLE, tick=0, freshness=0,
    error_code=None, expected_fact=None,
):
    socket.send_json({"message_type": "morale_read", "payload": {
        "actor_ref": actor,
        "organization_ref": organization,
        "role_ref": role,
        "as_of_tick": tick,
    }})
    response = socket.receive_json()
    assert response["message_type"] == "morale_read_result", response
    if error_code is not None:
        assert response["payload"] == {"accepted": False, "error_code": error_code}
    elif expected_fact is not None:
        assert response["payload"] == {"accepted": True, "facts": [expected_fact]}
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


def _request_bond_read(socket, *, actor, as_of_tick, error_code=None):
    socket.send_json({"message_type": "ownership_bond_read", "payload": {
        "actor_ref": actor,
        "fact_type_ref": bond_fact_type_id("region:production-ws"),
        "as_of_tick": as_of_tick,
    }})
    response = socket.receive_json()
    assert response["message_type"] == "ownership_bond_read_result", response
    if error_code is not None:
        assert response["payload"] == {"accepted": False, "error_code": error_code}
        return
    assert response["payload"]["accepted"] is True
    facts = response["payload"]["facts"]
    assert len(facts) == 1
    assert facts[0]["value"] == {
        "bond_ref": "bond:production-ws-private",
        "subject_ref": "character:production-subject",
        "target_ref": "character:production-target",
        "bond_type": "affiliation",
        "scope": "region:production-ws",
        "term_expires_at": 20,
        "attributes": {},
        "status": "active",
    }


def _publish_morale_source(runtime, result, *, report_ref, actor=ACTOR, tick=0, effective_to=259200):
    source_event = next(
        runtime.morale.store.get_event(event_id)
        for event_id in result.committed_event_ids
        if runtime.morale.store.get_event(event_id).event_type == "gameplay.pool.initialized"
    )
    receipt = _signed_report_receipt(
        source_event,
        receipt_id=f"receipt:{report_ref}",
        report_ref=report_ref,
        recipient_ref=actor,
        summary="Garrison morale is reported to the defender.",
        effective_from=0,
        effective_to=effective_to,
    )
    publication = runtime.information.publish_siege_report(receipt=receipt, world_now=tick)
    assert publication.committed, publication.error_code
