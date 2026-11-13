import pytest

from app.character_agent.gateway.memory_recall import CharacterMemoryRecallPolicy
from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.models.character_agent_runtime import CharacterInterpretation
from test_character_memory_consistency_flow import observation, pending_recheck


@pytest.mark.parametrize("budget", [1200, 100, 1])
def test_verification_is_independent_of_recall_budget(budget):
    runtime = CharacterAgentRuntime()
    runtime._l1.apply_character_perceived_event(observation())
    _, result = pending_recheck(runtime)
    runtime.apply_memory_verification_result(result, producer_ts=4)
    interpretation = CharacterInterpretation(actor_id="char_a", interpreted_summary="letter unavailable",
        interpretation_type="world_signal", salience_score=.8, ambiguity_level="high", risk_level="low",
        opportunity_level="medium", attention_target="obj_letter")
    policy = CharacterMemoryRecallPolicy(token_budget=budget)
    runtime._l3._memory_recall_policy = policy
    select = policy.select
    captured = []
    def capture(*args, **kwargs):
        value = select(*args, **kwargs)
        captured.append(value)
        return value
    policy.select = capture
    plan = runtime._l3.build_intent_plan(interpretation=interpretation, control_mode="agent_full_auto",
        snapshot=runtime.get_private_snapshot("char_a").model_dump(), memory_bundle=runtime.get_memory_record_bundle("char_a"),
        unresolved_tensions=runtime.get_unresolved_tensions("char_a"))
    print(f"budget={budget} metadata={captured[0].metadata!r} recalled_knowledge={captured[0].memory['knowledge_memories']!r} verification={plan['verification']!r}")
    if budget in (100, 1):
        assert captured[0].metadata["truncated"]
        assert not captured[0].memory["knowledge_memories"]
    assert plan["verification"] == {}


def test_other_actor_evidence_cannot_clear_verification():
    runtime = CharacterAgentRuntime()
    runtime._l1.apply_character_perceived_event(observation())
    pending_recheck(runtime)
    runtime.record_character_perceived_event_without_cognition(
        observation("removed", "private:char_b", 4).model_copy(update={"actor_id": "char_b"}))
    interpretation = CharacterInterpretation(actor_id="char_a", interpreted_summary="letter unavailable",
        interpretation_type="world_signal", salience_score=.8, ambiguity_level="high", risk_level="low",
        opportunity_level="medium", attention_target="obj_letter")
    memory = runtime.get_memory_record_bundle("char_a")
    assert all(item.actor_id == "char_a" for item in memory.knowledge_memories)
    assert "private:char_b" not in memory.model_dump_json()
    plan = runtime._l3.build_intent_plan(interpretation=interpretation, control_mode="agent_full_auto",
        snapshot=runtime.get_private_snapshot("char_a").model_dump(), memory_bundle=memory,
        unresolved_tensions=runtime.get_unresolved_tensions("char_a"))
    assert plan["verification"]["reason"] == "failed_interaction"


def test_focused_retry_preserves_verification_and_actor_scope():
    from app.character_agent.gateway.memory_recall import MissingRequiredMemoryEvidence
    from app.models.character_agent_runtime import CharacterPrivateWorldSnapshot

    runtime = CharacterAgentRuntime()
    runtime.record_character_perceived_event_without_cognition(observation())
    _, result = pending_recheck(runtime)
    runtime.apply_memory_verification_result(result, producer_ts=4)
    runtime.record_character_perceived_event_without_cognition(
        observation("other private", "private:char_b", 5).model_copy(update={"actor_id": "char_b"}))
    snapshot = CharacterPrivateWorldSnapshot(actor_id="char_a", room_id="room_demo", scene_id="scene_demo",
        zone_id="zone_focus", producer_ts=5, updated_at=5, attention_targets=["obj_letter"],
        current_attention_targets=["obj_letter"])
    interpretation = CharacterInterpretation(actor_id="char_a", interpreted_summary="letter unavailable",
        interpretation_type="world_signal", salience_score=.8, ambiguity_level="high", risk_level="low",
        opportunity_level="medium", attention_target="obj_letter")
    original = runtime.get_memory_record_bundle("char_a")
    expanded = original.model_copy(deep=True)
    expanded.knowledge_memories[0].proposition += "x" * 10000
    kwargs = dict(interpretation=interpretation, control_mode="agent_full_auto", snapshot=snapshot.model_dump(),
        effective_profile={"capability_constraint_layer": {"memory_retention": "strong"}},
        unresolved_tensions=runtime.get_unresolved_tensions("char_a"))
    expected = runtime._l3.build_intent_plan(**kwargs, memory_bundle=original)["verification"]
    calls = []
    def plan(memory_override=None):
        calls.append(memory_override)
        return runtime._l3.build_intent_plan(**kwargs, memory_bundle=expanded if memory_override is None else memory_override)
    with pytest.raises(MissingRequiredMemoryEvidence):
        plan()
    calls.clear()
    actual = runtime._run_with_memory_recall("char_a", snapshot, plan)
    assert len(calls) == 2 and calls[0] is None and calls[1] is not None
    assert "private:char_b" not in calls[1].model_dump_json()
    assert all(item.actor_id == "char_a" for item in calls[1].knowledge_memories)
    assert actual["verification"] == expected == {}
