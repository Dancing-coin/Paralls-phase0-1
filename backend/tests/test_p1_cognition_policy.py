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


def test_missing_layer_uses_valid_default_without_missing_marker():
    policy = resolve()
    assert policy.provider_thinking_effort == "medium"
    assert "unknown_requested_effort" not in policy.reasons
    assert not any("missing" in reason for reason in policy.reasons)


@pytest.mark.parametrize(("maximum", "effort"), [("balanced", "medium"), ("fast", "low"), ("deep", "high")])
def test_tier_maximum_clamps_effort(maximum, effort):
    assert resolve({"maximum_effort": maximum}, requested_effort="deep").provider_thinking_effort == effort


def test_real_turn_uses_valid_default():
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
    assert "unknown_requested_effort" not in policies[0]["reasons"]
    runtime.close()


@pytest.mark.parametrize("field", ["preferred_effort", "maximum_effort"])
def test_invalid_profile_effort_rejected(field):
    with pytest.raises(ValueError, match=f"cognition_effort_invalid:{field}=medium"):
        resolve({field: "medium"})


def test_explicit_unknown_request_still_falls_back():
    policy = resolve(requested_effort="unknown")
    assert policy.provider_thinking_effort == "medium"
    assert "unknown_requested_effort" in policy.reasons
