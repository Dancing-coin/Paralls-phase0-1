import pytest

from app.character_agent.cognition.capability_envelope import CapabilityEnvelope
from app.character_agent.cognition.cognition_policy import CognitionPolicy
from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.models.character_perceived import CharacterPerceivedEvent


def resolve(compute=None, *, requested_effort=None, requested_tier="fast"):
    profile = {} if compute is None else {"cognitive_capability_layer": {"compute_defaults": compute}}
    envelope = CapabilityEnvelope.compile(actor_id="char_a", turn_id="turn:1", profile=profile)
    return CognitionPolicy.resolve(envelope=envelope, profile=profile, requested_tier=requested_tier,
                                   requested_effort=requested_effort)


# R6-2 后翻转：这些断言钉住当前过渡行为。
def test_current_behavior_missing_layer_uses_invalid_default_without_missing_marker():
    policy = resolve()
    assert policy.provider_thinking_effort == "medium"
    assert "unknown_requested_effort" in policy.reasons
    assert not any("missing" in reason for reason in policy.reasons)


@pytest.mark.parametrize("maximum", ["balanced", "fast"])
def test_current_behavior_tier_maximum_is_ignored(maximum):
    assert resolve({"maximum_effort": maximum}, requested_effort="deep").provider_thinking_effort == "deep"
    assert resolve({"maximum_effort": "medium"}, requested_effort="deep").provider_thinking_effort == "medium"


def test_current_behavior_real_turn_reports_unknown_default():
    runtime = CharacterAgentRuntime()
    original = runtime._freeze_turn_cognition_contract
    policies = []
    def capture(*args, **kwargs):
        value = original(*args, **kwargs)
        policies.append(value["cognition_policy"])
        return value
    runtime._freeze_turn_cognition_contract = capture
    runtime.ingest_character_perceived_event(CharacterPerceivedEvent(actor_id="char_a", percept_channel="visual",
        producer_ts=10, room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
        target_object_id="obj_letter", perceived_summary="letter visible", source_candidate_event_id="p1:turn"))
    assert "unknown_requested_effort" in policies[0]["reasons"]
    runtime.close()
