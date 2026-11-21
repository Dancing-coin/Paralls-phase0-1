from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import time

from fastapi.testclient import TestClient
import app.main as main

from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.planning.l3_planner import CharacterAgentL3Service
from app.character_agent.reasoning.l2_reasoner import CharacterAgentL2Service
from app.main import (
    _handle_envelope,
    component_app as app,
    reset_runtime_state,
)
from app.debug_stream import debug_stream
from app.models.authority_event import AuthorityEvent
from app.models.player_input import FocusTargetChange
from app.models.raw_fact import RawFactEvent
from app.models.runtime_state import CharacterRuntimeStateSnapshot
from app.models.visual_fact import VisualFactEvent
from app.services.character_agent_runtime import CharacterAgentRuntime
from app.services.character_runtime_state_service import CharacterRuntimeStateService
from app.services.conversation_relation_service import ConversationRelationService
from app.ws_protocol import Envelope


class _LocalGateway:
    def __init__(self) -> None:
        self._gateway = CharacterModelGateway()

    def run_task(
        self,
        *,
        task_kind: str,
        context: dict[str, object],
        route_override: str | None = None,
    ) -> dict[str, object]:
        return self._gateway.run_task(
            task_kind=task_kind,
            context=context,
            route_override=route_override or "local_only",
        )

    def prepare_run_request(
        self,
        *,
        task_kind: str,
        context: dict[str, object],
        route_override: str | None = None,
        prepared_recall=None,
    ) -> dict[str, object]:
        return self._gateway.prepare_run_request(
            task_kind=task_kind,
            context=context,
            route_override=route_override or "local_only",
            prepared_recall=prepared_recall,
        )

    def complete_prepared_request(self, request_json):
        return self._gateway.complete_prepared_request(request_json)


def _reset_runtime_state_with_local_character_model() -> None:
    reset_runtime_state()
    runtime = CharacterAgentRuntime()
    local_gateway = _LocalGateway()
    runtime._l2 = CharacterAgentL2Service(gateway=local_gateway, profile_registry=runtime._profile_registry)
    runtime._l3 = CharacterAgentL3Service(gateway=local_gateway)
    main.character_agent_runtime = runtime
    main.siming_event_pipeline._character_dispatch_adapter._runtime = runtime


def test_visual_fact_event_shape() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=123,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )
    assert event.fact_type == "fixed_gaze_on_target"
    assert event.target_actor_id == "char_a"


def test_concurrent_raw_fact_handlers_do_not_duplicate_character_memory_events() -> None:
    reset_runtime_state()
    runtime = main.character_agent_runtime
    local_gateway = _LocalGateway()
    runtime._l2 = CharacterAgentL2Service(gateway=local_gateway, profile_registry=runtime._profile_registry)
    runtime._l3 = CharacterAgentL3Service(gateway=local_gateway)
    main.siming_event_pipeline._character_dispatch_adapter._runtime = runtime
    append_event = runtime._session_store.append_event

    def delayed_append_event(*args: object, **kwargs: object) -> dict[str, object]:
        time.sleep(0.01)
        return append_event(*args, **kwargs)

    runtime._session_store.append_event = delayed_append_event  # type: ignore[method-assign]

    def envelope(index: int) -> Envelope:
        event = RawFactEvent(
            fact_family="visual_fact",
            fact_type="fixed_gaze_on_target",
            relation_type="actor_looks_at_actor",
            producer_ts=700,
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            source={"system": "godot.raw_fact_emitter", "actor_id": "char_c"},
            targets={"actor_id": "char_b"},
            causation_id=f"concurrent:{index}",
            correlation_id="concurrent:batch",
        )
        return Envelope(message_type="raw_fact_event", payload=event.model_dump())

    errors: list[BaseException] = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(_handle_envelope, envelope(index)) for index in range(16)]
        for future in as_completed(futures):
            try:
                future.result()
            except BaseException as exc:  # pragma: no cover - asserted below
                errors.append(exc)

    assert errors == []


def test_visual_fact_event_model_dump_supports_environment_state_subject_key() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=900,
        fact_type="light_level_drop",
        relation_type="environment_light_drop",
        target_environment_id="env_lamp",
        effect_kind="set",
        subject_key="environment_state/env_lamp",
    )

    payload = event.model_dump()

    assert payload["effect_kind"] == "set"
    assert payload["subject_key"] == "environment_state/env_lamp"


def test_fact_reveal_bridge_does_not_degrade_into_role_conclusion_payload() -> None:
    _reset_runtime_state_with_local_character_model()
    event = AuthorityEvent.model_validate(
        {
            "event_id": "siming:fact_reveal:702:cause:1",
            "event_type": "siming.fact_reveal",
            "producer_ts": 702,
            "room_id": "room_demo",
            "scene_id": "scene_demo",
            "zone_id": "zone_focus",
            "source": {"layer": "L2", "system": "siming.dispatcher", "actor_id": None},
            "routing": {
                "audience_mode": "targeted",
                "routing_mode": "event_type",
                "target_ids": ["char_b"],
            },
            "priority": "p1",
            "ttl": 5000,
            "durability": "replayable",
            "causation_id": "cause:1",
            "correlation_id": "corr:1",
            "payload": {
                "message_id": "msg:702",
                "presentation_hint": "surface established fact",
                "target_environment_id": "env_lamp",
            },
        }
    )
    adapter = main.FrontendSimingCharacterDispatchAdapter(runtime=main.character_agent_runtime)
    result = adapter.dispatch(event)

    delivery = result.delivery_inputs[0]
    delivery_payload = delivery.model_dump(exclude_none=True)
    timeline = main.character_agent_runtime.get_session_timeline("char_b")
    event_types = [entry["event_type"] for entry in timeline]

    assert delivery.band == "fact_reveal"
    assert delivery.input_type == "siming_high_level_message"
    assert delivery_payload["target_actor_id"] == "char_b"
    assert "believe_X_now" not in delivery_payload
    assert "choose_Y_now" not in delivery_payload
    assert "go_to_position" not in delivery_payload
    assert "siming_output_event" in event_types
    assert "l2_reasoning_request" in event_types
    assert "character_interpretation_event" in event_types
    assert "character_agent_execution_request" in event_types
    assert "relational_belief_event" not in event_types


def test_relation_service_projects_environment_visual_fact_to_runtime_state() -> None:
    service = ConversationRelationService()
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=150,
            fact_type="light_level_drop",
            relation_type="environment_light_drop",
            target_environment_id="env_lamp",
        )
    )

    projection = service.project_runtime_state("char_c")

    assert projection is not None
    assert projection["current_attention_source"] == "visual_fact"
    assert projection["current_focus_target"] == "env_lamp"
    assert projection["nearby_environment_refs"] == ["env_lamp"]


def test_websocket_environment_visual_fact_emits_runtime_delta_without_candidate() -> None:
    _reset_runtime_state_with_local_character_model()
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        websocket.send_json(
            {
                "message_type": "visual_fact_event",
                "payload": {
                    "actor_id": "char_c",
                    "room_id": "room_demo",
                    "scene_id": "scene_demo",
                    "zone_id": "zone_focus",
                    "producer_ts": 151,
                    "fact_type": "light_level_drop",
                    "relation_type": "environment_light_drop",
                    "target_environment_id": "env_lamp",
                },
            }
        )
        ack = websocket.receive_json()
        runtime_snapshot = websocket.receive_json()
        runtime_delta = websocket.receive_json()
        remaining = [websocket.receive_json() for _ in range(5)]

    direct_siming_output = next(
        message
        for message in remaining
        if message["message_type"] == "siming_output"
        and message["payload"].get("target_actor_id") == "char_b"
    )
    candidate_event = next(
        message for message in remaining if message["message_type"] == "conversation_candidate_event"
    )
    candidate_runtime_delta = next(
        message
        for message in remaining
        if message["message_type"] == "character_runtime_state_delta"
        and message["payload"].get("conversation_candidate_refs") == ["cand_env_lamp"]
    )
    siming_output = next(
        message
        for message in remaining
        if message["message_type"] == "siming_output"
        and message["payload"].get("target_actor_id") is None
    )
    suggestion_packet = next(
        message for message in remaining if message["message_type"] == "character_agent_suggestion"
    )

    assert ack["message_type"] == "ack"
    assert ack["payload"]["route"] == "authority_visual_fact"
    assert runtime_snapshot["message_type"] == "character_runtime_state_snapshot"
    assert runtime_delta["message_type"] == "character_runtime_state_delta"
    assert runtime_delta["payload"]["current_attention_source"] == "visual_fact"
    assert runtime_delta["payload"]["current_focus_target"] == "env_lamp"
    assert runtime_delta["payload"]["nearby_environment_refs"] == ["env_lamp"]
    assert direct_siming_output["message_type"] == "siming_output"
    assert direct_siming_output["payload"]["target_environment_id"] == "env_lamp"
    assert candidate_event["message_type"] == "conversation_candidate_event"
    assert candidate_event["payload"]["candidate_object_ids"] == []
    assert candidate_event["payload"]["candidate_environment_ids"] == ["env_lamp"]
    assert candidate_runtime_delta["message_type"] == "character_runtime_state_delta"
    assert candidate_runtime_delta["payload"]["conversation_candidate_refs"] == ["cand_env_lamp"]
    assert siming_output["message_type"] == "siming_output"
    assert siming_output["payload"]["target_actor_id"] is None
    assert siming_output["payload"]["target_environment_id"] == "env_lamp"
    assert suggestion_packet["message_type"] == "character_agent_suggestion"
    assert suggestion_packet["payload"]["actor_id"] == "char_c"
    assert suggestion_packet["payload"]["control_mode"] == "player_priority_assisted"


def test_handle_envelope_raw_visual_fact_matches_legacy_visual_fact_runtime_messages() -> None:
    import re

    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=152,
        fact_type="light_level_drop",
        relation_type="environment_light_drop",
        target_environment_id="env_lamp",
    )

    _reset_runtime_state_with_local_character_model()
    legacy_messages = _handle_envelope(
        Envelope(
            message_type="visual_fact_event",
            payload=event.to_legacy_payload(),
        )
    )

    _reset_runtime_state_with_local_character_model()
    raw_messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    assert legacy_messages[0]["message_type"] == "ack"
    assert raw_messages[0]["message_type"] == "ack"
    assert legacy_messages[0]["payload"]["accepted"] is True
    assert raw_messages[0]["payload"]["accepted"] is True
    assert legacy_messages[0]["payload"]["route"] == "authority_visual_fact"
    assert raw_messages[0]["payload"]["route"] == "authority_visual_fact"
    # Each new runtime has random event IDs, so its digests cannot be compared across runtimes.
    def normalize_runtime_digests(value: object) -> dict[str, int]:
        counts = {"candidate_digest": 0, "frame_digest": 0, "suggestion_ref": 0, "turn_id": 0}
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "candidate_digest":
                    assert isinstance(item, str)
                    assert re.fullmatch(r"sha256:[0-9a-f]{64}", item)
                    value[key] = "<runtime-digest>"
                    counts[key] += 1
                elif key == "frame_digest":
                    assert isinstance(item, str)
                    assert re.fullmatch(r"[0-9a-f]{64}", item)
                    value[key] = "<runtime-digest>"
                    counts[key] += 1
                elif key == "suggestion_ref":
                    assert isinstance(item, str)
                    assert re.fullmatch(r"suggestion:[0-9a-f]{64}", item)
                    value[key] = "<runtime-suggestion-ref>"
                    counts[key] += 1
                elif key == "turn_id":
                    assert isinstance(item, str)
                    assert item.startswith("turn:")
                    value[key] = "<runtime-turn-id>"
                    counts[key] += 1
                else:
                    nested_counts = normalize_runtime_digests(item)
                    for nested_key, nested_count in nested_counts.items():
                        counts[nested_key] += nested_count
        elif isinstance(value, list):
            for item in value:
                nested_counts = normalize_runtime_digests(item)
                for nested_key, nested_count in nested_counts.items():
                    counts[nested_key] += nested_count
        return counts

    for messages in (legacy_messages, raw_messages):
        counts = normalize_runtime_digests(messages)
        assert counts["candidate_digest"] >= 2
        assert counts["frame_digest"] >= 2
        assert counts["suggestion_ref"] >= 1
        assert counts["turn_id"] >= 1
    assert legacy_messages[1:] == raw_messages[1:]


def test_handle_envelope_raw_visual_fact_still_routes_after_candidate_compilation_integration() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=400,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )

    _reset_runtime_state_with_local_character_model()
    messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["route"] == "authority_visual_fact"


def test_raw_visual_fact_updates_character_perceived_input_path() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=601,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )

    _reset_runtime_state_with_local_character_model()
    _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    perceived = main.character_perceived_input_service.get_latest("char_c")
    target_perceived = main.character_perceived_input_service.get_latest("char_a")

    assert perceived is not None
    assert perceived.actor_id == "char_c"
    assert perceived.percept_channel == "visual"
    assert perceived.clarity_score == 1.0
    assert perceived.certainty_score == 1.0
    assert target_perceived is None


def test_raw_visual_fact_for_observer_emits_character_agent_execution() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=602,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )

    _reset_runtime_state_with_local_character_model()
    messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    output_messages = [message for message in messages if message["message_type"] == "character_agent_output"]
    execution_messages = [message for message in messages if message["message_type"] == "character_agent_execution"]

    assert output_messages == []
    assert execution_messages
    perceived = main.character_perceived_input_service.get_latest("char_c")
    assert perceived is not None
    assert perceived.target_actor_id == "char_a"
    assert execution_messages[0]["payload"]["turn_id"]
    assert "actor_control_frames" not in execution_messages[0]["payload"]
    assert "presentation" in execution_messages[0]["payload"]["allowed_realization_hints"]


def test_raw_thermal_fact_for_char_a_emits_character_agent_execution() -> None:
    _reset_runtime_state_with_local_character_model()
    messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload={
                "event_type": "raw_fact_event",
                "fact_family": "thermal_fact",
                "fact_type": "thermal_proximity_changed",
                "relation_type": "thermal_proximity_changed",
                "producer_ts": 603,
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "source": {
                    "layer": "L1",
                    "system": "godot.raw_fact_emitter",
                    "actor_id": "char_c",
                    "object_id": "",
                    "environment_id": "",
                },
                "targets": {
                    "actor_id": "char_a",
                    "object_id": "obj_letter",
                    "environment_id": "",
                },
                "world": {},
                "observability": {"visual": False, "auditory": False, "occluded": False},
                "acoustics": {},
                "effect_kind": "pulse",
                "subject_key": "",
                "causation_id": "therm:603",
                "correlation_id": "therm:603",
            },
        )
    )

    execution_messages = [message for message in messages if message["message_type"] == "character_agent_execution"]
    perceived = main.character_perceived_input_service.get_latest("char_a")

    assert execution_messages
    assert execution_messages[0]["payload"]["actor_ref"] == "character:char_a"
    assert perceived is not None
    assert perceived.percept_channel == "thermal"
    assert perceived.target_object_id == "obj_letter"


def test_raw_tactile_fact_for_char_a_updates_character_perceived_input_path() -> None:
    _reset_runtime_state_with_local_character_model()
    _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload={
                "event_type": "raw_fact_event",
                "fact_family": "tactile_fact",
                "fact_type": "contact_started",
                "relation_type": "contact_started",
                "producer_ts": 604,
                "clock_domain": "godot_ticks",
                "monotonic_tick": 604,
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "source": {
                    "layer": "L1",
                    "system": "godot.raw_fact_emitter",
                    "actor_id": "char_c",
                    "object_id": "",
                    "environment_id": "",
                },
                "targets": {
                    "actor_id": "char_a",
                    "object_id": "",
                    "environment_id": "",
                },
                "world": {"state_after": "light"},
                "observability": {"visual": False, "auditory": False, "occluded": False},
                "acoustics": {},
                "effect_kind": "pulse",
                "subject_key": "",
                "ttl_ms": 1500,
                "causation_id": "tact:604",
                "correlation_id": "tact:604",
            },
        )
    )

    perceived = main.character_perceived_input_service.get_latest("char_a")

    assert perceived is not None
    assert perceived.percept_channel == "tactile"
    assert perceived.tactile_intensity_band == "light"
    assert perceived.tactile_expires_at == 2104

    private_percept = main.character_agent_runtime._external_percept_snapshots["char_a"][-1]
    assert private_percept.actor_id == "char_a"
    assert private_percept.intensity_band == "light"
    assert private_percept.knowability == "known"
    assert private_percept.clock_domain == "godot_ticks"
    assert private_percept.expires_at == 2104
    assert private_percept.freshness == "current"

    from app.character_agent.models.private_percept_projection import project_tactile_percept_for_player

    projection = project_tactile_percept_for_player(
        private_percept, viewer_actor_id="char_a", now=2103, clock_domain="godot_ticks",
    )
    assert projection is not None
    assert projection.model_dump(mode="json") == {
        "intensity_band": "light",
        "knowability": "known",
    }
    assert project_tactile_percept_for_player(
        private_percept, viewer_actor_id="char_a", now=2104, clock_domain="godot_ticks",
    ) is None

    admission = main.character_agent_runtime._session_store.read_receipt(
        "char_a", kind="cognition_turn_admission", key=perceived.source_candidate_event_id,
    )
    assert admission["payload"]["tactile_intensity_band"] == "light"
    assert admission["payload"]["tactile_expires_at"] == 2104


def test_interact_world_result_updates_self_body_perceived_input_path() -> None:
    _reset_runtime_state_with_local_character_model()
    _handle_envelope(
        Envelope(
            message_type="player_input",
            payload={
                "player_id": "p1",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": "char_c",
                "intent_type": "interact_intent",
                "producer_ts": 456,
                "target_object_id": "obj_letter",
                "interaction_type": "inspect",
            },
        )
    )

    perceived = main.character_perceived_input_service.get_latest_self_body("char_c")

    assert perceived is not None
    assert perceived.actor_id == "char_c"
    assert perceived.body_state_class == "interaction_strain"


def test_websocket_raw_visual_fact_event_emits_same_runtime_alignment_messages_as_legacy_path() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=153,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_object",
        target_object_id="obj_letter",
    )

    _reset_runtime_state_with_local_character_model()
    from websocket_test_support import CompletingWebSocketApp

    tracked_app = CompletingWebSocketApp(app)
    client = TestClient(tracked_app)
    with client.websocket_connect("/ws") as websocket:
        websocket.send_json(
            {
                "message_type": "raw_fact_event",
                "payload": event.model_dump(),
            }
        )
        ack = websocket.receive_json()
        runtime_snapshot = websocket.receive_json()
        runtime_delta = websocket.receive_json()
        candidate_event = websocket.receive_json()
        candidate_runtime_delta = websocket.receive_json()
        siming_output = websocket.receive_json()
        tracked_app.close_and_wait(websocket)

    assert ack["message_type"] == "ack"
    assert ack["payload"]["accepted"] is True
    assert ack["payload"]["route"] == "authority_visual_fact"
    assert ack["payload"]["source_type"] == "raw_fact_event"
    assert ack["payload"]["fact_key"] == "actor_looks_at_object"
    assert ack["payload"]["fact_type"] == "fixed_gaze_on_target"
    assert ack["payload"]["relation_type"] == "actor_looks_at_object"
    assert runtime_snapshot["message_type"] == "character_runtime_state_snapshot"
    assert runtime_snapshot["payload"]["actor_id"] == "char_c"
    assert runtime_delta["message_type"] == "character_runtime_state_delta"
    assert runtime_delta["payload"]["current_attention_source"] == "visual_fact"
    assert runtime_delta["payload"]["current_focus_target"] == "obj_letter"
    assert candidate_event["message_type"] == "conversation_candidate_event"
    assert candidate_event["payload"]["candidate_object_ids"] == ["obj_letter"]
    assert candidate_runtime_delta["message_type"] == "character_runtime_state_delta"
    assert candidate_runtime_delta["payload"]["conversation_candidate_refs"] == ["cand_obj_letter"]
    assert siming_output["message_type"] == "siming_output"
    assert siming_output["payload"]["target_object_id"] == "obj_letter"


def test_relation_service_builds_candidate_for_visual_fact_actor_look() -> None:
    service = ConversationRelationService()
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=124,
            fact_type="fixed_gaze_on_target",
            relation_type="actor_looks_at_actor",
            target_actor_id="char_a",
        )
    )

    event = service.build_candidate_event(
        actor_id="char_c",
        causation_id="visual_fact:124",
        correlation_id="visual_fact:124",
    )

    assert event is not None
    assert event.candidate_actor_ids == ["char_a"]
    assert event.candidate_object_ids == []


def test_relation_service_suppresses_mirrored_visual_fact_when_focus_matches() -> None:
    service = ConversationRelationService()
    service.apply_focus_state(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        target_actor_id="char_a",
        target_object_id="",
        producer_ts=200,
    )
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=200,
            fact_type="fixed_gaze_on_target",
            relation_type="actor_looks_at_actor",
            target_actor_id="char_a",
        )
    )

    event = service.build_candidate_event(
        actor_id="char_c",
        causation_id="visual_fact:200",
        correlation_id="visual_fact:200",
    )

    assert event is None


def test_relation_service_builds_candidate_for_visual_fact_near_object() -> None:
    service = ConversationRelationService()
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=201,
            fact_type="spatial_relation",
            relation_type="actor_near_object",
            target_object_id="obj_letter",
        )
    )

    event = service.build_candidate_event(
        actor_id="char_c",
        causation_id="visual_fact:201",
        correlation_id="visual_fact:201",
    )

    assert event is not None
    assert event.candidate_object_ids == ["obj_letter"]


def test_relation_service_projects_mirrored_object_visual_fact_to_focus_state() -> None:
    service = ConversationRelationService()
    service.apply_focus_state(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        target_actor_id="",
        target_object_id="obj_letter",
        producer_ts=205,
    )
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=205,
            fact_type="fixed_gaze_on_target",
            relation_type="actor_looks_at_object",
            target_object_id="obj_letter",
        )
    )

    projection = service.project_runtime_state("char_c")

    assert projection is not None
    assert projection["current_attention_source"] == "focus_state"
    assert projection["current_focus_target"] == "obj_letter"


def test_relation_service_suppresses_duplicate_candidate_signature_within_window() -> None:
    service = ConversationRelationService()
    service.apply_visual_fact(
        VisualFactEvent(
            actor_id="char_c",
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=210,
            fact_type="spatial_relation",
            relation_type="actor_near_object",
            target_object_id="obj_letter",
        )
    )
    first = service.build_candidate_event(
        actor_id="char_c",
        causation_id="visual_fact:210",
        correlation_id="visual_fact:210",
    )
    assert first is not None
    assert service.should_emit_candidate(first) is True

    service.apply_world_result(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        target_object_id="obj_letter",
        result_type="action_resolution_result",
        producer_ts=260,
    )
    second = service.build_candidate_event(
        actor_id="char_c",
        causation_id="world:260",
        correlation_id="world:260",
    )

    assert second is not None
    assert service.should_emit_candidate(second) is False


def test_runtime_state_service_suppresses_mirrored_visual_fact_after_focus() -> None:
    service = CharacterRuntimeStateService()
    service.get_or_create_snapshot(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=300,
    )
    service.apply_focus_state(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=300,
        target_actor_id="char_a",
        target_object_id=None,
    )

    delta = service.apply_visual_fact(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=300,
        target_actor_id="char_a",
        target_object_id=None,
        relation_type="actor_looks_at_actor",
    )

    assert delta is None


def test_handle_envelope_visual_fact_mirror_after_focus_returns_ack_only() -> None:
    _reset_runtime_state_with_local_character_model()
    focus_messages = _handle_envelope(
        Envelope(
            message_type="player_input",
            payload=FocusTargetChange(
                player_id="p1",
                room_id="room_demo",
                scene_id="scene_demo",
                zone_id="zone_focus",
                actor_id="char_c",
                intent_type="focus_target_change",
                producer_ts=301,
                target_actor_id="char_a",
            ).model_dump(),
        )
    )
    assert any(message["message_type"] == "conversation_candidate_event" for message in focus_messages)

    visual_messages = _handle_envelope(
        Envelope(
            message_type="visual_fact_event",
            payload=VisualFactEvent(
                actor_id="char_c",
                room_id="room_demo",
                scene_id="scene_demo",
                zone_id="zone_focus",
                producer_ts=301,
                fact_type="fixed_gaze_on_target",
                relation_type="actor_looks_at_actor",
                target_actor_id="char_a",
            ).model_dump(),
        )
    )

    assert visual_messages[0]["message_type"] == "ack"
    assert visual_messages[0]["payload"]["route"] == "authority_visual_fact"
    assert not any(message["message_type"] == "character_agent_execution" for message in visual_messages[1:])
    assert not any(message["message_type"] == "siming_output" for message in visual_messages[1:])
    assert any(message["message_type"] == "siming_debug_snapshot" for message in visual_messages[1:])


def test_handle_envelope_raw_visual_fact_mirror_after_focus_matches_legacy_ack_only() -> None:
    _reset_runtime_state_with_local_character_model()
    focus_messages = _handle_envelope(
        Envelope(
            message_type="player_input",
            payload=FocusTargetChange(
                player_id="p1",
                room_id="room_demo",
                scene_id="scene_demo",
                zone_id="zone_focus",
                actor_id="char_c",
                intent_type="focus_target_change",
                producer_ts=302,
                target_actor_id="char_a",
            ).model_dump(),
        )
    )
    assert any(message["message_type"] == "conversation_candidate_event" for message in focus_messages)

    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=302,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )

    legacy_messages = _handle_envelope(
        Envelope(
            message_type="visual_fact_event",
            payload=event.to_legacy_payload(),
        )
    )
    raw_messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    assert not any(message["message_type"] == "character_agent_execution" for message in legacy_messages[1:])
    assert not any(message["message_type"] == "character_agent_execution" for message in raw_messages[1:])
    assert legacy_messages[1:] == raw_messages[1:]
    assert legacy_messages[0]["message_type"] == "ack"
    assert legacy_messages[0]["payload"]["accepted"] is True
    assert legacy_messages[0]["payload"]["source_type"] == "visual_fact_event"
    assert legacy_messages[0]["payload"]["route"] == "authority_visual_fact"
    assert legacy_messages[0]["payload"]["fact_key"] == "actor_looks_at_actor"
    assert legacy_messages[0]["payload"]["fact_type"] == "fixed_gaze_on_target"
    assert legacy_messages[0]["payload"]["relation_type"] == "actor_looks_at_actor"

    assert raw_messages[0]["message_type"] == "ack"
    assert raw_messages[0]["payload"]["accepted"] is True
    assert raw_messages[0]["payload"]["source_type"] == "raw_fact_event"
    assert raw_messages[0]["payload"]["route"] == "authority_visual_fact"
    assert raw_messages[0]["payload"]["fact_key"] == "actor_looks_at_actor"
    assert raw_messages[0]["payload"]["fact_type"] == "fixed_gaze_on_target"
    assert raw_messages[0]["payload"]["relation_type"] == "actor_looks_at_actor"


def test_handle_envelope_unsupported_raw_fact_family_returns_negative_ack_only() -> None:
    messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=RawFactEvent(
                fact_family="unsupported_fact",
                fact_type="anything",
                relation_type="",
                producer_ts=400,
                room_id="room_demo",
                scene_id="scene_demo",
                zone_id="zone_focus",
                source={
                    "layer": "L1",
                    "system": "godot.raw_fact_emitter",
                    "actor_id": "char_c",
                },
                targets={},
            ).model_dump(),
        )
    )

    assert messages == [
        {
            "message_type": "ack",
            "payload": {
                "accepted": False,
                "source_type": "raw_fact_event",
                "route": "unknown_raw_fact_family",
            },
        }
    ]


def test_websocket_visual_fact_event_emits_runtime_alignment_messages() -> None:
    _reset_runtime_state_with_local_character_model()
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        websocket.send_json(
            {
                "message_type": "visual_fact_event",
                "payload": {
                    "actor_id": "char_c",
                    "room_id": "room_demo",
                    "scene_id": "scene_demo",
                    "zone_id": "zone_focus",
                    "producer_ts": 125,
                    "fact_type": "fixed_gaze_on_target",
                    "relation_type": "actor_looks_at_object",
                    "target_object_id": "obj_letter",
                },
            }
        )
        ack = websocket.receive_json()
        runtime_snapshot = websocket.receive_json()
        runtime_delta = websocket.receive_json()
        candidate_event = websocket.receive_json()
        candidate_runtime_delta = websocket.receive_json()
        siming_output = websocket.receive_json()

    assert ack["message_type"] == "ack"
    assert ack["payload"]["accepted"] is True
    assert ack["payload"]["route"] == "authority_visual_fact"
    assert runtime_snapshot["message_type"] == "character_runtime_state_snapshot"
    assert runtime_snapshot["payload"]["actor_id"] == "char_c"
    assert runtime_delta["message_type"] == "character_runtime_state_delta"
    assert runtime_delta["payload"]["current_attention_source"] == "visual_fact"
    assert runtime_delta["payload"]["current_focus_target"] == "obj_letter"
    assert candidate_event["message_type"] == "conversation_candidate_event"
    assert candidate_event["payload"]["candidate_object_ids"] == ["obj_letter"]
    assert candidate_runtime_delta["message_type"] == "character_runtime_state_delta"
    assert candidate_runtime_delta["payload"]["conversation_candidate_refs"] == ["cand_obj_letter"]
    assert siming_output["message_type"] == "siming_output"
    assert siming_output["payload"]["target_object_id"] == "obj_letter"


def test_interact_success_emits_visual_evidence_projection_raw_fact() -> None:
    project_root = Path(__file__).resolve().parents[2]
    controller_source = (project_root / "scripts" / "phase0" / "MainDemoController.gd").read_text(
        encoding="utf-8"
    )

    assert "evidence_projection_emitter" in controller_source
    assert 'result_type == "object_state_result"' in controller_source
    assert 'str(payload.get("target_object_id", "")) == "obj_letter"' in controller_source
    assert 'str(payload.get("current_state", "")) == "visible"' in controller_source
    assert 'emit_visual_evidence_projection("obj_letter")' in controller_source


def test_raw_fact_event_debug_trace_exposes_l1_to_l2_transition_order_without_replacing_authority_ack() -> None:
    event = VisualFactEvent(
        actor_id="char_c",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=999,
        fact_type="fixed_gaze_on_target",
        relation_type="actor_looks_at_actor",
        target_actor_id="char_a",
    )

    _reset_runtime_state_with_local_character_model()
    debug_stream.clear()
    messages = _handle_envelope(
        Envelope(
            message_type="raw_fact_event",
            payload=event.model_dump(),
        )
    )

    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["route"] == "authority_visual_fact"

    stages = [entry["stage"] for entry in debug_stream.history()]

    assert "l1_raw_fact_ingress" in stages
    assert "candidate_percept_compiled" in stages
    assert "character_perceived_applied" in stages
    assert stages.index("l1_raw_fact_ingress") < stages.index("candidate_percept_compiled")
    assert stages.index("candidate_percept_compiled") < stages.index("character_perceived_applied")


def test_raw_fact_followup_filter_drops_duplicate_fast_authority_ack_only() -> None:
    authority_ack = {
        "message_type": "ack",
        "payload": {
            "accepted": True,
            "source_type": "raw_fact_event",
            "route": "authority_visual_fact",
            "fact_family": "visual_fact",
            "fact_type": "light_level_drop",
            "relation_type": "environment_light_drop",
            "fact_key": "environment_light_drop",
        },
    }
    followups = [
        authority_ack,
        {"message_type": "character_runtime_state_delta", "payload": {"actor_id": "char_c"}},
    ]

    assert main._drop_matching_authority_ack(followups, authority_ack) == followups[1:]

    different_ack = {
        "message_type": "ack",
        "payload": {
            **authority_ack["payload"],
            "fact_key": "actor_looks_at_object",
        },
    }
    assert main._drop_matching_authority_ack([different_ack], authority_ack) == [different_ack]


def test_actor_local_sampling_emits_standard_visual_fact_shape() -> None:
    text = (Path(__file__).resolve().parents[2] / "scripts" / "character" / "CharacterActor.gd").read_text(
        encoding="utf-8"
    )

    assert "emit_fixed_gaze_on_target" in text
    assert 'message_type": "visual_fact_event"' not in text


def test_social_spatial_settlement_result_is_projected_back_into_runtime_outputs() -> None:
    event = AuthorityEvent.model_validate(
        {
            "event_id": "esm_result:approach:1",
            "event_type": "esm_result_event",
            "producer_ts": 901,
            "room_id": "room_demo",
            "scene_id": "scene_demo",
            "zone_id": "zone_focus",
            "source": {"layer": "L1", "system": "esm", "actor_id": "char_a"},
            "routing": {
                "audience_mode": "room",
                "routing_mode": "event_type",
                "target_ids": ["presentation"],
            },
            "priority": "p1",
            "ttl": None,
            "durability": "replayable",
            "causation_id": "character_agent:0:char_a",
            "correlation_id": "character_agent:0:char_a",
            "payload": {
                "result_id": "action_resolution:character_agent:0:char_a:approach",
                "result_type": "action_resolution_result",
                "actor_id": "char_a",
                "target_actor_id": "char_b",
                "action_profile": "approach",
                "settlement_status": "accepted",
                "producer_ts": 1,
            },
        }
    )

    projector = main.FrontendAuthorityEventProjector()
    projector.handle_event(event)
    projected = projector.drain()

    social_spatial_results = [
        message for message in projected if message["message_type"] == "social_spatial_runtime_result"
    ]

    assert social_spatial_results
    assert social_spatial_results[0]["payload"]["actor_id"] == "char_a"
    assert social_spatial_results[0]["payload"]["target_actor_id"] == "char_b"
    assert social_spatial_results[0]["payload"]["action_profile"] == "approach"
