from app.character_agent.cognition.capability_envelope import CapabilityEnvelope
from app.character_agent.cognition.cognition_policy import CognitionPolicy
from app.models.character_perceived import CharacterPerceivedEvent
from app.services.character_agent_runtime import CharacterAgentRuntime


def test_char_c_event_freezes_registered_candidates_and_profile_cognition_limits(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("CHARACTER_LAYA_ENDPOINT", raising=False)
    runtime = CharacterAgentRuntime(storage_root=tmp_path / "runtime")
    captured: dict[str, object] = {}
    original_prepare = runtime._l3.prepare_intent_plan

    def capture_prepare(*args, **kwargs):
        prepared = original_prepare(*args, **kwargs)
        captured["prepared"] = prepared
        captured["kwargs"] = kwargs
        return prepared

    runtime._l3.prepare_intent_plan = capture_prepare
    try:
        runtime.set_control_mode("char_c", "agent_full_auto")
        event = CharacterPerceivedEvent(
            actor_id="char_c",
            percept_channel="auditory",
            producer_ts=302,
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            perceived_summary="auditory_fact/speaker_active",
            source_candidate_event_id="auditory_fact:302:char_c",
            source_actor_id="char_a",
            target_actor_id="char_b",
            clarity_score=0.81,
            certainty_score=0.69,
        )

        runtime.ingest_character_perceived_event(event)

        prepared = captured["prepared"]
        context = captured["kwargs"]
        candidates = prepared.frozen_candidates
        assert len(candidates) > 0
        action_families = {str(item.get("action_family", "")) for item in candidates}
        assert action_families <= {"communication", "movement", "observation"}
        assert not action_families.intersection({"combat", "protection", "procedure"})

        profile = context["effective_profile"]
        cognition_layer = profile["cognitive_capability_layer"]
        assert cognition_layer["compute_defaults"]["preferred_effort"] == "fast"
        assert cognition_layer["compute_defaults"]["maximum_effort"] == "balanced"
        envelope = CapabilityEnvelope.model_validate(context["capability_envelope"])
        assert envelope.cognitive_limits.confidence_ceiling_without_evidence == 0.5
        policy = CognitionPolicy.model_validate(context["cognition_policy"])
        assert policy.provider_thinking_effort == "low"

        deep_request_policy = CognitionPolicy.resolve(
            envelope=envelope,
            profile=profile,
            requested_tier="deep",
            requested_effort="deep",
            event_complexity={"risk": 1.0},
        )
        assert deep_request_policy.provider_thinking_effort == "medium"
    finally:
        runtime.close()
