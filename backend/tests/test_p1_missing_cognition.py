import pytest

from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.models.character_perceived import CharacterPerceivedEvent


def event(actor="char_a"):
    return CharacterPerceivedEvent(actor_id=actor, percept_channel="visual", producer_ts=10,
        room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus", target_object_id="obj_letter",
        perceived_summary="letter visible", source_candidate_event_id=f"p1:missing:{actor}")


def without_layer(runtime):
    registry = runtime._profile_registry
    registry._profiles_by_actor_id["char_a"] = registry.get("char_a").model_copy(update={"cognitive_capability_layer": None})


def test_missing_layer_reaches_cognition_unavailable(monkeypatch):
    monkeypatch.delenv("CHARACTER_MODEL_REQUIRE_ONLINE", raising=False)
    runtime = CharacterAgentRuntime()
    without_layer(runtime)
    stages = []
    original = runtime._queue_observatory_stage_event
    def capture(**kwargs):
        stages.append(kwargs)
        return original(**kwargs)
    runtime._queue_observatory_stage_event = capture
    runtime.ingest_character_perceived_event(event())
    failure = next(stage for stage in stages if stage["stage"] == "cognition_unavailable")
    assert "cognition_capability_layer_missing:char_a" in failure["detail"]["error"]
    runtime.close()


def test_missing_layer_raises_when_online_is_required(monkeypatch):
    monkeypatch.setenv("CHARACTER_MODEL_REQUIRE_ONLINE", "1")
    runtime = CharacterAgentRuntime()
    without_layer(runtime)
    with pytest.raises(ValueError, match="cognition_capability_layer_missing:char_a"):
        runtime.ingest_character_perceived_event(event())
    runtime.close()


@pytest.mark.parametrize("actor", ["char_a", "char_b", "char_c"])
def test_authored_actor_turn_runs(actor):
    runtime = CharacterAgentRuntime()
    calls = []
    original = runtime._freeze_turn_cognition_contract
    def capture(*args, **kwargs):
        result = original(*args, **kwargs)
        calls.append(result)
        return result
    runtime._freeze_turn_cognition_contract = capture
    runtime.ingest_character_perceived_event(event(actor))
    assert calls and calls[0]["effective_profile"]["cognitive_capability_layer"]
    runtime.close()


def test_durable_missing_layer_is_stale_without_model_call(tmp_path):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    from test_character_agent_activation_handoff import active_dialogue_decision
    from test_character_cognition_coordinator import setup

    runtime, admissions, coordinator, child, handle = setup(tmp_path)
    runtime.finish_actor_activation(handle, reason="setup")
    without_layer(runtime)
    calls = []
    runtime._l2._gateway.complete_prepared_request = lambda *args: calls.append(args)
    runtime._l3._gateway.complete_prepared_request = lambda *args: calls.append(args)
    driver = CharacterCognitionDriver(coordinator=coordinator, owner_call=None, slots=None,
        begin_activation=lambda entry: runtime.begin_actor_activation(entry.actor_id, active_dialogue_decision(), producer_ts=entry.producer_ts)[0],
        on_completed=lambda *args: None, clock=lambda: 120.)
    assert driver._prepare(child.child_key) is None
    progress = admissions.read_progress(child.child_key)
    assert progress.status == "stale"
    assert "cognition_capability_layer_missing:char_a" in progress.reason
    assert not calls
    assert not any(event["event_type"] == "l2_reasoning_request" for event in runtime.get_session_timeline("char_a"))
    runtime.close()
