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
