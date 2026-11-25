import json

import app.main as main
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.config import settings
from app.models.character_perceived import CharacterPerceivedEvent
from app.services.dialogue_service import DialogueService
from app.ws_protocol import Envelope


class _RecordingProvider:
    def __init__(self) -> None:
        self.requests: list[dict[str, object]] = []

    def complete(self, request: dict[str, object]) -> dict[str, object]:
        self.requests.append(request)
        return {
            "content": "The profile-backed reply is available.",
            "tone": "neutral",
        }


def _player_dialogue_envelope(*, content: str = "Remember the candle.") -> Envelope:
    return Envelope(
        message_type="player_input",
        payload={
            "player_id": "p1",
            "room_id": "room_demo",
            "scene_id": "scene_demo",
            "zone_id": "zone_focus",
            "actor_id": "char_c",
            "intent_type": "dialogue_submit",
            "producer_ts": 2301,
            "target_actor_id": "char_a",
            "content": content,
        },
    )


def _agent_speech_envelope(
    *,
    request_type: str,
    content: str,
    source_ref_lineage: list[str] | None = None,
) -> Envelope:
    action: dict[str, object] = {
        "request_type": request_type,
        "actor_id": "char_b",
        "target_actor_id": "char_a",
        "content": content,
    }
    if source_ref_lineage is not None:
        action["source_ref_lineage"] = source_ref_lineage
    return Envelope(
        message_type="character_agent_execution",
        payload={
            "actor_id": "char_b",
            "action_request_bundle": {
                "requested_actions": [action],
            },
        },
    )


def test_player_dialogue_submit_ingests_target_memory_and_social_record(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()

    messages = main._handle_envelope(_player_dialogue_envelope())
    bundle = main.character_agent_runtime.get_memory_bundle("char_a")

    assert any(message["message_type"] == "dialogue_response" for message in messages)
    assert any(
        "Remember the candle." in str(entry.get("summary", ""))
        for entry in bundle["episodic_memories"]
    )
    assert any(
        entry.get("entity_id") == "char_c"
        for entry in bundle["social_memories"]
    )


def test_dialogue_service_context_provider_populates_online_prompt_context(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "online")
    monkeypatch.delenv("CHARACTER_MODEL_ROUTE_OVERRIDE", raising=False)
    provider = _RecordingProvider()
    service = DialogueService(
        gateway=CharacterModelGateway(provider=provider),
        context_provider=lambda actor_id: {
            "profile": {
                "identity_core": {
                    "character_id": actor_id,
                    "canonical_name": "Lin Yue",
                }
            },
            "effective_profile": {
                "identity_core": {
                    "character_id": actor_id,
                    "canonical_name": "Lin Yue",
                },
                "need_hierarchy_layer": {
                    "effective_weights": {
                        "safety": 0.8,
                        "esteem": 0.7,
                    }
                },
            },
            "snapshot": {"audible_entities": ["dialogue_submit:2302:char_c:char_a"]},
            "memory": {
                "working_memory": [],
                "event_memories": [{"summary": "char_c asked about the candle"}],
                "social_memories": [{"entity_id": "char_c", "trust_baseline": 0.5}],
            },
            "need_tension_state": {"dominant_need": "safety", "safety_pressure": 0.2},
        },
    )

    service.generate_reply("char_a", "Did you hear me?")

    assert provider.requests
    request = provider.requests[0]
    context = request["context"]
    user_instruction = str(request["prompt"]["user_instruction"])

    assert request["route"]["route_mode"] == "online_default"
    assert context["profile"]["identity_core"]["character_id"] == "char_a"
    assert context["effective_profile"]["need_hierarchy_layer"]["effective_weights"]["safety"] == 0.8
    assert "canonical_name=Lin Yue" in user_instruction
    assert "effective_profile_summary=" in user_instruction
    assert "need_tension_state=dominant_need=safety" in user_instruction


def test_dialogue_prompt_reads_the_speakers_committed_emotional_state(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()
    runtime = main.character_agent_runtime
    dialogue = main.character_service.dialogue

    def prepare(actor_id):
        return json.loads(dialogue.prepare_dialogue(
            actor_id=actor_id, target_actor_id="char_c", content="Where is the candle?",
        ))

    unknown = prepare("char_a")
    assert "speech_affect" not in unknown["context"]
    runtime._append_session_event("char_b", "dynamic_state_event", 2301, {
        "actor_id": "char_b", "affect_state": {"fear": 0.8}, "stress_load": 0.9,
    })
    assert "speech_affect" not in prepare("char_a")["context"]

    runtime._append_session_event("char_a", "dynamic_state_event", 2301, {
        "actor_id": "char_a", "affect_state": {"fear": 0.0, "anger": 0.7}, "stress_load": 0.45,
    })
    prepared = prepare("char_a")
    assert prepared["context"]["speech_affect"] == {"fear": 0.0, "stress_load": 0.45}
    assert "fear=0.0" in prepared["prompt"]["user_instruction"]
    assert "stress_load=0.45" in prepared["prompt"]["user_instruction"]
    assert "speech pacing and intensity" in prepared["prompt"]["system_instruction"]
    assert prepared["context"]["event"]["content"] == "Where is the candle?"

    runtime._append_session_event("char_a", "dynamic_state_event", 2302, {
        "actor_id": "char_a", "tension_state": {"stress_load": 0.0},
    })
    prepared = prepare("char_a")
    assert prepared["context"]["speech_affect"] == {"stress_load": 0.0}
    assert "fear=" not in prepared["prompt"]["user_instruction"]


def test_stub_dialogue_submit_keeps_dialogue_response_contract(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()

    messages = main._handle_envelope(_player_dialogue_envelope(content="Hello."))
    response = next(message for message in messages if message["message_type"] == "dialogue_response")
    payload = response["payload"]

    assert payload["output_type"] == "dialogue_response"
    assert payload["actor_id"] == "char_a"
    assert payload["target_actor_id"] == "char_c"
    assert isinstance(payload["content"], str)
    assert payload["tone"]
    assert payload["tts_required"] is True


def test_agent_speak_private_content_transfers_without_stub_regeneration(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()

    messages = main._handle_envelope(_agent_speech_envelope(
        request_type="speak_private",
        content="Keep this between us.",
    ))

    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "speech_lease_required"
    assert not any(message["message_type"] == "dialogue_response" for message in messages)


def test_agent_speak_private_does_not_invent_recipient_hearing(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()

    main._handle_envelope(_agent_speech_envelope(
        request_type="speak_private",
        content="The west door is unsafe.",
    ))
    timeline = main.character_agent_runtime.get_session_timeline("char_a")
    latest = main.character_perceived_input_service.get_latest("char_a")

    assert latest is None or "The west door is unsafe." not in latest.perceived_summary
    assert not any(
        entry["event_type"] == "character_perceived_event"
        and "The west door is unsafe." in str(entry.get("payload", {}).get("summary", ""))
        for entry in timeline
    )


def test_agent_speak_public_does_not_invent_other_agents_hearing(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    main.reset_runtime_state()
    main.l1_occupancy_service.apply_actor_zone_update(
        actor_id="char_a",
        previous_zone_id="",
        next_zone_id="zone_focus",
        producer_ts=1,
        source_ref="test:char_a",
    )
    main.l1_occupancy_service.apply_actor_zone_update(
        actor_id="char_b",
        previous_zone_id="",
        next_zone_id="zone_focus",
        producer_ts=1,
        source_ref="test:char_b",
    )
    main.l1_occupancy_service.apply_actor_zone_update(
        actor_id="char_c",
        previous_zone_id="",
        next_zone_id="zone_focus",
        producer_ts=1,
        source_ref="test:char_c",
    )

    main._handle_envelope(_agent_speech_envelope(
        request_type="speak_public",
        content="Everyone should watch the letter.",
    ))
    listener_timeline = main.character_agent_runtime.get_session_timeline("char_a")
    speaker_timeline = main.character_agent_runtime.get_session_timeline("char_b")
    player_shell_timeline = main.character_agent_runtime.get_session_timeline("char_c")

    assert not any(
        entry["event_type"] == "character_perceived_event"
        and "Everyone should watch the letter." in str(entry.get("payload", {}).get("summary", ""))
        for entry in listener_timeline
    )
    assert not any(
        entry["event_type"] == "character_perceived_event"
        and "Everyone should watch the letter." in str(entry.get("payload", {}).get("summary", ""))
        for entry in speaker_timeline
    )
    assert not any(
        "Everyone should watch the letter." in str(entry.get("payload", {}).get("summary", ""))
        for entry in player_shell_timeline
    )


def test_share_info_and_withhold_do_not_invent_recipient_hearing(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    cases = [
        ("share_info", "The letter has a hidden mark."),
        ("withhold", "I should not say more about the letter."),
    ]

    for request_type, content in cases:
        main.reset_runtime_state()
        main._handle_envelope(_agent_speech_envelope(
            request_type=request_type,
            content=content,
        ))
        target_timeline = main.character_agent_runtime.get_session_timeline("char_a")
        speaker_timeline = main.character_agent_runtime.get_session_timeline("char_b")

        assert not any(
            entry["event_type"] == "character_perceived_event"
            and content in str(entry.get("payload", {}).get("summary", ""))
            for entry in target_timeline
        )
        assert not any(entry["event_type"] == "character_perceived_event" for entry in speaker_timeline)


def test_agent_speech_without_playback_receipt_does_not_enter_recipient_l1(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    monkeypatch.setattr(settings, "character_dialogue_cascade_limit", 3)
    main.reset_runtime_state()

    main._handle_envelope(_agent_speech_envelope(
        request_type="speak_private",
        content="third cascade from speech",
        source_ref_lineage=["root", "reply"],
    ))
    timeline = main.character_agent_runtime.get_session_timeline("char_a")
    assert not any(entry["event_type"] == "character_perceived_event" for entry in timeline)
    assert not any(entry["event_type"] == "l2_reasoning_request" for entry in timeline)


def test_dialogue_cascade_depth_records_without_triggering_cognition(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    monkeypatch.setattr(settings, "character_dialogue_cascade_limit", 3)
    main.reset_runtime_state()
    perceived = CharacterPerceivedEvent(
        actor_id="char_a",
        percept_channel="auditory",
        producer_ts=2304,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary='char_b对你说："third cascade"',
        source_candidate_event_id="dialogue_submit:2304:char_b:char_a",
        source_actor_id="char_b",
        target_actor_id="char_a",
        source_ref_lineage=["root", "reply", "reply"],
    )

    commands = main._ingest_dialogue_perception(perceived)
    timeline = main.character_agent_runtime.get_session_timeline("char_a")
    event_types = [entry["event_type"] for entry in timeline]

    assert commands == []
    assert "character_perceived_event" in event_types
    assert "l2_reasoning_request" not in event_types


def test_dialogue_cascade_default_supports_extended_agent_conversation(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dialogue_mode", "stub")
    monkeypatch.setattr(settings, "character_dialogue_cascade_limit", 180)
    main.reset_runtime_state()
    perceived = CharacterPerceivedEvent(
        actor_id="char_a",
        percept_channel="auditory",
        producer_ts=2305,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary='char_b对你说："extended cascade"',
        source_candidate_event_id="dialogue_submit:2305:char_b:char_a",
        source_actor_id="char_b",
        target_actor_id="char_a",
        source_ref_lineage=[f"reply:{index}" for index in range(30)],
    )
    calls: list[CharacterPerceivedEvent] = []

    def record_ingest(event: CharacterPerceivedEvent) -> list[object]:
        calls.append(event)
        return []

    monkeypatch.setattr(main.character_agent_runtime, "ingest_character_perceived_event", record_ingest)

    main._ingest_dialogue_perception(perceived)

    assert calls == [perceived]
