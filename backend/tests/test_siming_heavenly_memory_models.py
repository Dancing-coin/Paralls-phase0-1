import pytest
from pydantic import ValidationError
from pydantic import TypeAdapter

from app.models.siming_heavenly_graph import HeavenlyGraphScope
from app.models.siming_heavenly_graph import GraphProvenance, GraphValidity
from app.models.siming_heavenly_memory import (
    ActorCognitionMemoryEntry,
    CausalTimelineMemoryEntry,
    ConvergenceStrategyMemoryEntry,
    InterventionOutcomeMemoryEntry,
    SimingCompiledContext,
    SimingContextRequest,
    SimingHeavenlyMemoryEntry,
    StorylineObligationMemoryEntry,
    WorldFactMemoryEntry,
)
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter
from app.services.siming_heavenly_memory import SimingHeavenlyMemoryService


def test_s5_world_fact_type_reference_roundtrips_and_validates_registration():
    values = dict(entry_id="fact:typed", world_anchor_id="obj_letter", state_key="surface",
                  state_value="removed", authority_result_ref="authority:result")
    entry = WorldFactMemoryEntry(**values, fact_type_ref="gameplay.inventory.item_instantiated@1")
    assert WorldFactMemoryEntry.model_validate_json(entry.model_dump_json()).fact_type_ref == "gameplay.inventory.item_instantiated@1"
    assert WorldFactMemoryEntry(**values).fact_type_ref is None
    with pytest.raises(ValidationError, match="fact_type_ref"):
        WorldFactMemoryEntry(**values, fact_type_ref="gameplay.inventory.undeclared")


def test_legacy_world_fact_defaults_source_fields_when_deserialized():
    values = dict(entry_id="fact:legacy", world_anchor_id="obj_letter", state_key="surface",
                  state_value="removed", authority_result_ref="authority:legacy")
    restored = WorldFactMemoryEntry.model_validate(values)
    assert restored.fact_type_ref is None
    assert restored.source_owner == ""
    assert restored.source_revision == 0


@pytest.mark.parametrize("changes, message", [
    ({"fact_type_ref": None, "source_owner": "esm", "source_revision": 1}, "fact_type_ref_required"),
    ({"fact_type_ref": "esm_result_event", "source_owner": "", "source_revision": 1}, "source_owner_required"),
    ({"fact_type_ref": "esm_result_event", "source_owner": "esm", "source_revision": 0}, "source_revision_required"),
    ({"fact_type_ref": "esm_result_event", "source_owner": "esm", "source_revision": -1}, "source_revision_required"),
])
def test_service_rejects_world_fact_without_required_source(changes, message):
    values = dict(entry_id="fact:typed", world_anchor_id="obj_letter", state_key="surface",
                  state_value="removed", authority_result_ref="authority:result",
                  fact_type_ref="esm_result_event", source_owner="esm", source_revision=1)
    values.update(changes)
    entry = WorldFactMemoryEntry(**values)
    service = SimingHeavenlyMemoryService(InMemoryHeavenlyGraphAdapter())
    with pytest.raises(ValueError, match=message):
        service.plan_write_entry(
            scope=HeavenlyGraphScope(world_id="world:demo", session_id="session:demo", story_branch_id="branch:main"),
            entry=entry, validity=GraphValidity(valid_from=1), recorded_at=1,
            revision=1, supersedes_revision=None,
            provenance=GraphProvenance(source_kind="authority_event", source_ref="authority:result",
                causation_id="authority:result", correlation_id="corr:result", producer_system="system_l6"),
            transaction_id="tx:result", idempotency_key="memory:result",
        )


def test_service_persists_world_fact_source_fields():
    entry = WorldFactMemoryEntry(
        entry_id="fact:typed", world_anchor_id="obj_letter", state_key="surface",
        state_value="removed", authority_result_ref="authority:result",
        fact_type_ref="esm_result_event", source_owner="esm", source_revision=4,
    )
    graph = InMemoryHeavenlyGraphAdapter()
    service = SimingHeavenlyMemoryService(graph)
    scope = HeavenlyGraphScope(world_id="world:demo", session_id="session:demo", story_branch_id="branch:main")
    service.write_entry(
        scope=scope, entry=entry, validity=GraphValidity(valid_from=1), recorded_at=1,
        revision=1, supersedes_revision=None,
        provenance=GraphProvenance(source_kind="authority_event", source_ref="authority:result",
            causation_id="authority:result", correlation_id="corr:result", producer_system="system_l6"),
        transaction_id="tx:result", idempotency_key="memory:result",
    )
    restored = service.get_entry(scope=scope, entry_id=entry.entry_id, valid_at=1)
    assert (restored.fact_type_ref, restored.source_owner, restored.source_revision) == (
        "esm_result_event", "esm", 4
    )


def test_world_fact_requires_authority_result_ref() -> None:
    with pytest.raises(ValidationError, match="authority_result_ref"):
        WorldFactMemoryEntry(
            entry_id="fact:letter:removed",
            world_anchor_id="obj_letter",
            state_key="surface_state",
            state_value="removed_from_surface",
            evidence_refs=["visual:letter:gone"],
        )


def test_context_request_rejects_actor_private_scope() -> None:
    with pytest.raises(ValidationError, match="siming_heavenly"):
        SimingContextRequest(
            scope=HeavenlyGraphScope(
                world_id="world:demo", session_id="session:demo", story_branch_id="branch:main",
                graph_namespace="actor_private", owner_actor_id="char_b",
            ),
            valid_at=10, recorded_at=10, seed_node_ids=["fact:letter:removed"],
            relevant_actor_ids=["char_b"],
        )


@pytest.mark.parametrize(
    "entry",
    [
        WorldFactMemoryEntry(
            entry_id="fact:letter:removed",
            world_anchor_id="obj_letter",
            state_key="surface_state",
            state_value="removed_from_surface",
            authority_result_ref="authority:letter:removed",
            evidence_refs=["visual:letter:gone"],
        ),
        CausalTimelineMemoryEntry(
            entry_id="cause:letter",
            cause_ref="fact:letter:removed",
            effect_ref="story:N3",
            relation_type="CAUSED_BY",
        ),
        ActorCognitionMemoryEntry(
            entry_id="cognition:char_b",
            actor_id="char_b",
            revision_vector={"event": "1"},
            completeness="complete",
            supporting_memory_refs=["actor_memory_surface:char_b:event:1"],
        ),
        StorylineObligationMemoryEntry(
            entry_id="obligation:O6",
            record_type="obligation",
            lifecycle="open",
        ),
        InterventionOutcomeMemoryEntry(
            entry_id="outcome:dispatch",
            stage="dispatch",
            correlation_id="corr:letter",
            authority_result_ref="siming:dispatch:letter:1",
        ),
        InterventionOutcomeMemoryEntry(
            entry_id="outcome:dispatch:pending",
            stage="dispatch",
            correlation_id="corr:letter:pending",
            dispatch_event_id="siming:dispatch:letter:pending",
            dispatch_state="sent_unconfirmed",
        ),
        ConvergenceStrategyMemoryEntry(entry_id="strategy:letter"),
    ],
)
def test_union_discriminates_all_six_domains(entry: SimingHeavenlyMemoryEntry) -> None:
    restored = TypeAdapter(SimingHeavenlyMemoryEntry).validate_python(
        entry.model_dump(mode="json")
    )

    assert restored == entry


@pytest.mark.parametrize(
    "ref",
    [
        "",
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB",
        "data:image/png;base64,AAAA",
        "file:///private/letter.png",
        "actor_private:char_b:event:secret",
    ],
)
def test_memory_refs_reject_raw_or_private_artifacts(ref: str) -> None:
    with pytest.raises(ValidationError, match="normalized public reference"):
        WorldFactMemoryEntry(
            entry_id="fact:letter:removed",
            world_anchor_id="obj_letter",
            state_key="surface_state",
            state_value="removed_from_surface",
            authority_result_ref="authority:letter:removed",
            evidence_refs=[ref],
        )


def test_actor_cognition_rejects_private_memory_reference() -> None:
    with pytest.raises(ValidationError, match="normalized public reference"):
        ActorCognitionMemoryEntry(
            entry_id="cognition:char_b",
            actor_id="char_b",
            revision_vector={"event": "1"},
            completeness="complete",
            supporting_memory_refs=["actor_private:char_b:event:secret"],
        )


def test_union_rejects_unknown_domain_tag() -> None:
    with pytest.raises(ValidationError, match="union_tag_invalid"):
        TypeAdapter(SimingHeavenlyMemoryEntry).validate_python(
            {"domain": "unknown", "entry_id": "memory:unknown"}
        )


def test_memory_models_forbid_extra_fields_and_are_frozen() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        WorldFactMemoryEntry(
            entry_id="fact:letter:removed",
            world_anchor_id="obj_letter",
            state_key="surface_state",
            state_value="removed_from_surface",
            authority_result_ref="authority:letter:removed",
            unexpected=True,
        )

    entry = WorldFactMemoryEntry(
        entry_id="fact:letter:removed",
        world_anchor_id="obj_letter",
        state_key="surface_state",
        state_value="removed_from_surface",
        authority_result_ref="authority:letter:removed",
    )
    with pytest.raises(ValidationError, match="frozen_instance"):
        entry.entry_id = "fact:other"


def test_ownerless_heavenly_scope_and_compiled_context_are_typed() -> None:
    request = SimingContextRequest(
        scope=HeavenlyGraphScope(
            world_id="world:demo",
            session_id="session:demo",
            story_branch_id="branch:main",
        ),
        valid_at=10,
        seed_node_ids=["fact:letter:removed"],
    )
    context = SimingCompiledContext(
        request=request,
        world_facts=[
            WorldFactMemoryEntry(
                entry_id="fact:letter:removed",
                world_anchor_id="obj_letter",
                state_key="surface_state",
                state_value="removed_from_surface",
                authority_result_ref="authority:letter:removed",
            )
        ],
        truncated=False,
        context_hash="a" * 64,
    )

    assert request.scope.graph_namespace == "siming_heavenly"
    assert context.world_facts[0].entry_id == "fact:letter:removed"


def test_dispatch_rejects_partially_specified_durable_state() -> None:
    with pytest.raises(ValidationError, match="identity and state"):
        InterventionOutcomeMemoryEntry(
            entry_id="outcome:dispatch:partial",
            stage="dispatch",
            correlation_id="corr:letter:partial",
            dispatch_event_id="siming:dispatch:letter:partial",
        )
