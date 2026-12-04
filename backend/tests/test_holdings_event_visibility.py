from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.models.fact_type import FACT_TYPE_REGISTRY
from app.models.siming_heavenly_graph import HeavenlyGraphScope, HeavenlyNodeQuery
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter


def test_holdings_events_are_registered_and_reach_graph_projection():
    from app.gameplay.holdings_event_schema import HOLDINGS_EVENT_TYPES

    graph = InMemoryHeavenlyGraphAdapter()
    scope = HeavenlyGraphScope(
        world_id="world:holdings",
        session_id="session:holdings",
        story_branch_id="branch:main",
    )
    projector = HeavenlyAuthorityEventProjector(graph, scope_resolver=lambda _event: scope)

    for index, event_type in enumerate(HOLDINGS_EVENT_TYPES, start=1):
        fact_type = FACT_TYPE_REGISTRY.from_event_type(event_type)
        assert fact_type is not None
        assert FACT_TYPE_REGISTRY.domain_for(fact_type) == "holdings"
        event = AuthorityEvent(
            event_id=f"holdings:{index}",
            event_type=event_type,
            producer_ts=index,
            room_id="room:holdings",
            scene_id="scene:holdings",
            zone_id="zone:holdings",
            source=AuthorityEventSource(layer="L1", system="holdings", actor_id="owner:inventory"),
            routing=AuthorityEventRouting(
                audience_mode="room", routing_mode="event_type", target_ids=["siming"],
            ),
            priority="p1",
            durability="replayable",
            causation_id=f"cause:{index}",
            correlation_id="holdings:visibility",
            payload={"source_revision": index},
        )
        projector.project(event)

    nodes = graph.query_nodes(
        HeavenlyNodeQuery(scope=scope, valid_at=len(HOLDINGS_EVENT_TYPES), node_types=["causal_event"])
    )
    assert len(nodes) == len(HOLDINGS_EVENT_TYPES)
    assert {node.attributes["domain"] for node in nodes} == {"holdings"}
