import pytest
from pydantic import ValidationError

from app.character_agent.profile.models import CharacterProfile
from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.models.character_perceived import CharacterPerceivedEvent


@pytest.fixture
def profile_data():
    runtime = CharacterAgentRuntime()
    data = runtime._profile_registry.get("char_a").model_dump(mode="json")
    runtime.close()
    return data


def test_missing_cognitive_layer_is_optional(profile_data):
    profile_data.pop("cognitive_capability_layer", None)
    assert CharacterProfile.model_validate(profile_data).cognitive_capability_layer is None


@pytest.mark.parametrize("layer", [
    {"general_facets": {}},
    {"compute_defaults": {"preferred_effort": "medium"}},
    {"compute_defaults": {"preferred_effort": "deep", "maximum_effort": "fast"}},
    {"hard_limits": {"max_context_items": -1}},
    {"expression_constraints": {"vocabulary_band": "wide"}},
])
def test_invalid_cognitive_layer_rejected(profile_data, layer):
    profile_data["cognitive_capability_layer"] = layer
    with pytest.raises(ValidationError):
        CharacterProfile.model_validate(profile_data)


def test_authored_cognitive_layer_reaches_real_turn(profile_data):
    profile_data["cognitive_capability_layer"] = {
        "hard_limits": {"max_context_items": 4, "planning_horizon": "immediate"},
        "compute_defaults": {"preferred_effort": "fast", "maximum_effort": "balanced"},
        "expression_constraints": {"explanation_depth": "concrete"},
    }
    profile = CharacterProfile.model_validate(profile_data)
    runtime = CharacterAgentRuntime()
    runtime._profile_registry._profiles_by_actor_id["char_a"] = profile
    original = runtime._freeze_turn_cognition_contract
    captured = []
    def capture(*args, **kwargs):
        result = original(*args, **kwargs)
        captured.append(result)
        return result
    runtime._freeze_turn_cognition_contract = capture
    runtime.ingest_character_perceived_event(CharacterPerceivedEvent(actor_id="char_a", percept_channel="visual",
        producer_ts=10, room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
        target_object_id="obj_letter", perceived_summary="letter visible", source_candidate_event_id="p1:schema"))
    assert captured[0]["effective_profile"]["cognitive_capability_layer"]["hard_limits"]["max_context_items"] == 4
    assert captured[0]["capability_envelope"]["cognitive_limits"]["max_context_items"] == 4
    assert captured[0]["cognition_policy"]["provider_thinking_effort"] == "low"
    runtime.close()
