from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Annotated

from pydantic import Field, StringConstraints, TypeAdapter
from typing_extensions import TypedDict

from app.contracts.owner_fact_query import FactTypeValue, OwnerFactQuery
from app.models.fact_type import FACT_TYPE_REGISTRY, FactType, FactTypeRef
from app.models.siming_runtime_state import (
    GroupSimulationBranchSnapshot,
    ObservedSimingEvent,
    StateTreeNode,
    StateTreeSnapshot,
)


@dataclass(frozen=True)
class SimingPayloadSchema:
    environment_key: str = "target_environment_id"
    actor_key: str = "target_actor_id"
    fact_key: str = "established_fact_id"
    object_key: str = "target_object_id"


_Reference = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class _CharacterEvidence(TypedDict, total=False):
    is_alive: bool
    can_act: bool
    health: Annotated[float, Field(ge=0, le=1)]


class _EnvironmentEvidence(TypedDict, total=False):
    interactive_objects: list[_Reference | dict[str, object]]
    interactive_object_refs: list[_Reference]
    hostile_unit_count: Annotated[int, Field(ge=0)]
    hostile_unit_refs: list[_Reference]
    goal_near: bool
    conflict_resolved: bool


_CHARACTER_EVIDENCE = TypeAdapter(_CharacterEvidence)
_ENVIRONMENT_EVIDENCE = TypeAdapter(_EnvironmentEvidence)


# S1: aggregate event contracts; unknown gameplay payloads require a declaration.
# Phase 2: load these bindings from Owner FactType schemas when available.
_PAYLOAD_SCHEMAS = {fact: SimingPayloadSchema() for fact in (
    FactType.WORLD_FACT, FactType.VISUAL_FACT, FactType.ESM_RESULT,
    FactType.CHARACTER_BEHAVIOR, FactType.CONVERSATION_RESOLUTION,
    FactType.CONSTRAINT_STATE, FactType.POPULATION_CADENCE,
)}


class InMemorySimingStateTree:
    def __init__(self, *, owner_query: OwnerFactQuery | None = None,
                 payload_schemas: Mapping[FactType | FactTypeRef, SimingPayloadSchema] | None = None) -> None:
        self._owner_query = owner_query
        self._latest_snapshot: StateTreeSnapshot | None = None
        self._evidence: dict[tuple[str, str, str, str], dict[str, object]] = {}
        self._payload_schemas = dict(_PAYLOAD_SCHEMAS if payload_schemas is None else payload_schemas)

    def get_state(self, actor_id: str, fact_types: Iterable[FactTypeValue]) -> dict[FactTypeValue, Mapping[str, object]]:
        if self._owner_query is None:
            raise ValueError("owner_fact_query_required")
        projections = self._owner_query.query_facts(
            fact_types, actor_refs=[actor_id], audience="siming_internal"
        )
        return {projection.fact_type: projection.payload for projection in projections}

    def update_from_observed(
        self,
        observed_events: list[ObservedSimingEvent],
        *,
        sim_tick_ts: int,
    ) -> StateTreeSnapshot:
        snapshot = self.plan_from_observed(observed_events, sim_tick_ts=sim_tick_ts)
        self.install_snapshot(snapshot)
        return snapshot

    def install_snapshot(self, snapshot: StateTreeSnapshot) -> None:
        scope = (snapshot.room_id, snapshot.scene_id, snapshot.zone_id)
        for node, fields in (
            (snapshot.character, _CharacterEvidence.__annotations__),
            (snapshot.environment, _EnvironmentEvidence.__annotations__),
        ):
            evidence = {field: node.summary[field] for field in fields if field in node.summary}
            if evidence and node.status == "fresh":
                self._evidence[(*scope, node.node_id)] = deepcopy(evidence)
        self._latest_snapshot = snapshot

    def plan_from_observed(
        self,
        observed_events: list[ObservedSimingEvent],
        *,
        sim_tick_ts: int,
    ) -> StateTreeSnapshot:
        if not observed_events:
            raise ValueError("at least one observed event is required")

        current_event = observed_events[-1]
        scope = (current_event.room_id, current_event.scene_id, current_event.zone_id)
        scoped_events = [
            event for event in observed_events if (event.room_id, event.scene_id, event.zone_id) == scope
        ]
        environment_id = self._latest_non_empty_payload_value(
            observed_events, "environment_key"
        )
        actor_id = self._latest_non_empty_payload_value(observed_events, "actor_key")
        object_id = self._latest_non_empty_payload_value(observed_events, "object_key")
        established_fact_id = self._latest_non_empty_payload_value(
            observed_events, "fact_key"
        )
        # Legacy visibility aggregates the whole batch. Actionable evidence needs a local target.
        scoped_actor = self._latest_non_empty_payload_value(scoped_events, "actor_key")
        scoped_environment = self._latest_non_empty_payload_value(scoped_events, "environment_key")
        character_evidence = {}
        environment_evidence = {}
        if actor_id and scoped_actor == actor_id:
            character_evidence = deepcopy(self._evidence.get((*scope, f"character:{actor_id}"), {}))
        if environment_id and scoped_environment == environment_id:
            environment_evidence = deepcopy(self._evidence.get((*scope, f"environment:{environment_id}"), {}))
        for event in scoped_events:
            schema = self._payload_schemas.get(FACT_TYPE_REGISTRY.from_event_type(event.event_type))
            if schema is None:
                continue
            if actor_id and event.payload.get(schema.actor_key) == actor_id:
                character_evidence.update(_CHARACTER_EVIDENCE.validate_python(event.payload, strict=True))
            if environment_id and event.payload.get(schema.environment_key) == environment_id:
                environment_evidence.update(_ENVIRONMENT_EVIDENCE.validate_python(event.payload, strict=True))

        from app.services.siming_visual_protocol import SimingVisualFactProtocol
        visual = SimingVisualFactProtocol.project(current_event.authority_event, self._latest_snapshot)
        snapshot = StateTreeSnapshot(
            source_event_id=current_event.source_event_id,
            snapshot_id=f"state_tree:{current_event.room_id}:{sim_tick_ts}",
            schema_version=1,
            producer_system="siming.state_tree",
            room_id=current_event.room_id,
            scene_id=current_event.scene_id,
            zone_id=current_event.zone_id,
            world_ts=current_event.producer_ts,
            sim_tick_ts=sim_tick_ts,
            causation_id=current_event.causation_id,
            correlation_id=current_event.correlation_id,
            environment=StateTreeNode(
                node_id=f"environment:{environment_id or 'unknown'}",
                owner_system="L1/ESM",
                authority="mirror",
                status="fresh" if environment_id else "partial",
                summary={
                    "target_environment_id": environment_id,
                    "target_object_id": object_id,
                    **environment_evidence,
                    **visual,
                    "established_fact_id": (visual["established_fact_id"]
                        if current_event.payload.get("fact_type") == "visual_evidence_projection"
                        else established_fact_id),
                },
            ),
            character=StateTreeNode(
                node_id=f"character:{actor_id or 'unknown'}",
                owner_system="character_agent",
                authority="mirror",
                status="fresh" if actor_id else "partial",
                summary={"target_actor_id": actor_id, **character_evidence},
            ),
            storyline=StateTreeNode(
                node_id="storyline:main",
                owner_system="siming",
                authority="editable",
                status="fresh",
                summary={},
            ),
            group_simulation=GroupSimulationBranchSnapshot(status="unavailable", summary={}),
        )
        return snapshot

    @property
    def latest_snapshot(self) -> StateTreeSnapshot | None:
        return self._latest_snapshot

    def _optional_payload_value(self, event: ObservedSimingEvent, key: str) -> str | None:
        value = event.payload.get(key)
        if value is None:
            return None
        text = str(value)
        return text or None

    def _latest_non_empty_payload_value(
        self,
        observed_events: list[ObservedSimingEvent],
        key: str,
    ) -> str | None:
        latest_value: str | None = None
        for event in observed_events:
            schema = self._payload_schemas.get(FACT_TYPE_REGISTRY.from_event_type(event.event_type))
            if schema is None:
                continue
            value = self._optional_payload_value(event, getattr(schema, key))
            if value is not None:
                latest_value = value
        return latest_value
