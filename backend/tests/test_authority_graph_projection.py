from pathlib import Path
import pytest

from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.models.siming_heavenly_graph import GraphReaderContext, HeavenlyGraphScope, HeavenlyNodeQuery, NodeLookupQuery
from app.models.fact_type import FACT_TYPE_REGISTRY
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter
from app.services.sqlite_heavenly_graph import SQLiteHeavenlyGraphAdapter
from app import main
from app import config as config_module


def _scope() -> HeavenlyGraphScope:
    return HeavenlyGraphScope(
        world_id="world:authority",
        session_id="session:authority",
        story_branch_id="branch:main",
    )


def _event() -> AuthorityEvent:
    return AuthorityEvent(
        event_id="esm_result_event:1",
        event_type="esm_result_event",
        producer_ts=1,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source=AuthorityEventSource(layer="L1", system="esm", actor_id="char_b"),
        routing=AuthorityEventRouting(audience_mode="room", routing_mode="event_type", target_ids=["siming"]),
        priority="p1",
        durability="replayable",
        causation_id="cause:1",
        correlation_id="corr:1",
        payload={
            "result_id": "object:1",
            "owner_ref": "esm:world",
            "settlement_id": "settlement:1",
            "replay_ref": "global_sequence:1",
            "source_revision_vector": {"world": 4},
            "state": "open",
        },
    )


@pytest.mark.parametrize(
    ("event_type", "domain"),
    [
        ("gameplay.inventory.item_moved", "inventory"),
        ("constraint_state_event", "esm_world"),
        ("gameplay.organization.production_work_contribution_accepted", "organization"),
        ("gameplay.ownership.right_transferred", "ownership"),
        ("gameplay.economy.account_credited", "economy"),
        ("gameplay.survival.obligation_settled", "survival_body"),
        ("gameplay.resource.capability_committed", "resource_scene"),
        ("gameplay.scene.result_committed", "resource_scene"),
    ],
)
def test_authority_domain_event_maps_to_typed_projection_domain(
    tmp_path: Path, event_type: str, domain: str
) -> None:
    graph = SQLiteHeavenlyGraphAdapter(tmp_path / f"{domain}.sqlite3")
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: _scope())
    event = _event().model_copy(update={"event_id": f"{event_type}:1", "event_type": event_type})
    from app.services.authority_event_bus import InMemoryAuthorityEventBus
    bus = InMemoryAuthorityEventBus()
    bus.subscribe("*", projector.project, excluded_event_types=frozenset({"population_cadence_event"}))
    assert projector._domain_for("gameplay.inventory.future_unlisted_event") is None
    assert projector._domain_for("population_cadence_event") == "population"
    bus.publish(event)
    nodes = graph.query_nodes(
        HeavenlyNodeQuery(scope=_scope(), valid_at=1, node_types=["causal_event"])
    )
    graph.close()
    assert len(nodes) == 1
    assert nodes[0].attributes["domain"] == domain


@pytest.mark.parametrize(
    ("event_type", "domain"),
    [
        ("gameplay.credential.issued", "credential"),
        ("gameplay.credential.revoked", "credential"),
        ("gameplay.credential.superseded", "credential"),
        ("gameplay.credential.link_issued", "credential"),
        ("gameplay.credential.link_revoked", "credential"),
        ("gameplay.credential.link_superseded", "credential"),
        ("gameplay.credential.item_claimed", "credential"),
        ("gameplay.credential.item_released", "credential"),
        ("gameplay.ownership.right_granted", "ownership"),
        ("gameplay.ownership.right_transferred", "ownership"),
        ("gameplay.ownership.bond_granted", "ownership"),
        ("gameplay.ownership.bond_revoked", "ownership"),
        ("gameplay.ownership.bond_transferred", "ownership"),
        ("gameplay.ownership.bond_expired", "ownership"),
        ("gameplay.ownership.bond_superseded", "ownership"),
        ("gameplay.pool.initialized", "pool"),
        ("gameplay.pool.adjusted", "pool"),
        ("gameplay.pool.reserved", "pool"),
        ("gameplay.pool.released", "pool"),
        ("gameplay.pool.consumed", "pool"),
        ("gameplay.pool.bound_changed", "pool"),
        ("gameplay.pool.threshold_crossed", "pool"),
    ],
)
def test_domain_schema_events_are_discovered_and_projected(event_type, domain):
    graph = InMemoryHeavenlyGraphAdapter()
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: _scope())
    event = _event().model_copy(update={"event_id": f"{event_type}:1", "event_type": event_type})

    assert event_type in FACT_TYPE_REGISTRY.event_types()
    projector.project(event)

    nodes = graph.query_nodes(HeavenlyNodeQuery(scope=_scope(), valid_at=1, node_types=["causal_event"]))
    assert len(nodes) == 1
    assert nodes[0].attributes["domain"] == domain


def test_committed_esm_event_is_projected_with_owner_source_and_replay(tmp_path: Path) -> None:
    graph = SQLiteHeavenlyGraphAdapter(tmp_path / "authority.sqlite3")
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: _scope())
    projector.project(_event())

    result = graph.query_semantic(
        NodeLookupQuery(
            context=GraphReaderContext(
                reader_principal="reader:siming",
                allowed_visibility_scopes=("siming_internal",),
                world_id="world:authority",
                session_id="session:authority",
                story_branch_id="branch:main",
                valid_at=1,
                recorded_at=1,
                policy_revision="policy:authority-graph:v1",
            ),
            scope=_scope(),
            node_types=["causal_event"],
            source_refs=["esm_result_event:1"],
        )
    )
    graph.close()

    assert len(result.nodes) == 1
    node = result.nodes[0]
    assert node.attributes["domain"] == "esm_world"
    assert node.attributes["owner_ref"] == "esm:world"
    assert node.attributes["replay_ref"] == "global_sequence:1"
    assert node.attributes["source_revision_vector"] == {"world": 4}
    assert node.semantic_metadata.source_event_refs == ("esm_result_event:1",)


@pytest.mark.parametrize("vector, expected", [({"world": 4}, 4), ({}, 0)])
def test_q2_projection_revision_never_uses_clock_or_global_sequence(tmp_path, vector, expected):
    graph = SQLiteHeavenlyGraphAdapter(tmp_path / "revision.sqlite3")
    try:
        projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _: _scope())
        event = _event().model_copy(update={"producer_ts": 9000, "payload": {
            "source_revision_vector": vector, "global_sequence": 8000}})
        projector.project(event)
        node = graph.query_nodes(HeavenlyNodeQuery(scope=_scope(), valid_at=9000, node_types=["causal_event"]))[0]
        assert node.semantic_metadata.source_revision_vector.source_revision == expected
        assert node.attributes["source_revision_vector"] == vector
    finally:
        graph.close()


def test_application_authority_bus_projects_esm_event_to_shared_graph(tmp_path: Path) -> None:
    previous_path = main.settings.heavenly_graph_path
    main.settings = config_module.Settings(
        heavenly_graph_path=str(tmp_path / "application.sqlite3"),
        siming_heavenly_mode="off",
    )
    main.reset_runtime_state()
    try:
        main.authority_event_bus.publish(_event())
        result = main.heavenly_graph.query_nodes(
            HeavenlyNodeQuery(
                scope=HeavenlyGraphScope(
                    world_id="world:demo",
                    session_id="session:demo",
                    story_branch_id="branch:main",
                    room_id="room_demo",
                    scene_id="scene_demo",
                ),
                valid_at=1,
                node_types=["causal_event"],
            )
        )
        assert any(node.provenance.source_ref == "esm_result_event:1" for node in result)
    finally:
        main.close_runtime_resources()
        main.settings = config_module.Settings(heavenly_graph_path=previous_path)


def test_q2_application_subscribes_registered_gameplay_types_only(tmp_path):
    previous_settings = main.settings
    main.settings = config_module.Settings(heavenly_graph_path=str(tmp_path / "typed-subscription.sqlite3"),
                                          siming_heavenly_mode="off")
    main.reset_runtime_state()
    try:
        for event_type in ("gameplay.inventory.item_instantiated@1", "gameplay.inventory.undeclared"):
            main.authority_event_bus.publish(_event().model_copy(update={
                "event_id": f"event:{event_type}", "event_type": event_type}))
        nodes = main.heavenly_graph.query_nodes(HeavenlyNodeQuery(
            scope=main.siming_scope_for_event(_event()), valid_at=1, node_types=["causal_event"]))
        assert {node.provenance.source_ref for node in nodes} == {"event:gameplay.inventory.item_instantiated@1"}
    finally:
        main.close_runtime_resources()
        main.settings = previous_settings


def test_application_authority_bus_does_not_project_daily_rhythm_owner_events(tmp_path: Path) -> None:
    previous_path = main.settings.heavenly_graph_path
    main.settings = config_module.Settings(
        heavenly_graph_path=str(tmp_path / "daily-rhythm.sqlite3"),
        siming_heavenly_mode="off",
    )
    main.reset_runtime_state()
    try:
        from app.gameplay.daily_rhythm_runtime import DailyRhythmRuntime

        DailyRhythmRuntime(main.authority_event_bus).initialize("char_a")
        nodes = main.heavenly_graph.query_nodes(
            HeavenlyNodeQuery(
                scope=HeavenlyGraphScope(
                    world_id="world:demo",
                    session_id="session:demo",
                    story_branch_id="branch:main",
                    room_id="room:population",
                    scene_id="scene:population",
                ),
                valid_at=0,
                node_types=["causal_event"],
            )
        )
        assert all(node.provenance.source_ref != "daily_rhythm.initialized:char_a:0:0" for node in nodes)
    finally:
        main.close_runtime_resources()
        main.settings = config_module.Settings(heavenly_graph_path=previous_path)


def test_authority_correction_projection_retains_correction_lineage(tmp_path: Path) -> None:
    graph = SQLiteHeavenlyGraphAdapter(tmp_path / "authority-correction.sqlite3")
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: _scope())
    event = _event().model_copy(
        update={
            "event_id": "esm_result_event:correction:2",
            "producer_ts": 2,
            "payload": {
                **_event().payload,
                "correction_target_id": "esm_result_event:1",
                "correction_target_revision": 1,
                "correction_kind": "corrected",
                "correction_source_refs": ["authority:correction:2"],
                "source_ref_lineage": ["esm_result_event:1"],
            },
        }
    )
    projector.project(event)
    node = graph.query_nodes(
        HeavenlyNodeQuery(scope=_scope(), valid_at=2, node_types=["causal_event"])
    )[0]
    graph.close()

    assert node.attributes["correction_target_id"] == "esm_result_event:1"
    assert node.attributes["correction_kind"] == "corrected"
    assert node.attributes["correction_source_refs"] == ["authority:correction:2"]
    assert node.provenance.source_ref_lineage == ["esm_result_event:1"]


def test_application_bus_projects_all_authority_domains_to_shared_graph(tmp_path: Path) -> None:
    previous_path = main.settings.heavenly_graph_path
    main.settings = config_module.Settings(
        heavenly_graph_path=str(tmp_path / "authority-all-domains.sqlite3"),
        siming_heavenly_mode="off",
    )
    events = [
        ("esm_result_event:all", "esm_result_event", "esm_world"),
        ("gameplay.inventory.item_moved:all", "gameplay.inventory.item_moved", "inventory"),
        ("gameplay.ownership.right_transferred:all", "gameplay.ownership.right_transferred", "ownership"),
        ("gameplay.economy.account_credited:all", "gameplay.economy.account_credited", "economy"),
        ("gameplay.survival.body_changed:all", "gameplay.survival.body_changed", "survival_body"),
        ("gameplay.resource.capability_committed:all", "gameplay.resource.capability_committed", "resource_scene"),
        ("gameplay.scene.result_committed:all", "gameplay.scene.result_committed", "resource_scene"),
    ]
    main.reset_runtime_state()
    try:
        for index, (event_id, event_type, _domain) in enumerate(events, start=1):
            main.authority_event_bus.publish(
                _event().model_copy(
                    update={
                        "event_id": event_id,
                        "event_type": event_type,
                        "producer_ts": index,
                        "payload": {
                            **_event().payload,
                            "owner_ref": f"owner:{event_type}",
                            "replay_ref": f"replay:{index}",
                            "source_revision_vector": {"domain": index},
                        },
                    }
                )
            )
        nodes = main.heavenly_graph.query_nodes(
            HeavenlyNodeQuery(
                scope=HeavenlyGraphScope(
                    world_id="world:demo",
                    session_id="session:demo",
                    story_branch_id="branch:main",
                    room_id="room_demo",
                    scene_id="scene_demo",
                ),
                valid_at=10,
                node_types=["causal_event"],
                limit=None,
            )
        )
        projected = {node.provenance.source_ref: node for node in nodes}
        assert len(projected) >= len(events)
        for event_id, _event_type, domain in events:
            node = projected[event_id]
            assert node.attributes["domain"] == domain
            assert node.attributes["owner_ref"].startswith("owner:")
            assert node.attributes["replay_ref"].startswith("replay:")
            assert node.attributes["source_revision_vector"]
    finally:
        main.close_runtime_resources()
        main.settings = config_module.Settings(heavenly_graph_path=previous_path)
