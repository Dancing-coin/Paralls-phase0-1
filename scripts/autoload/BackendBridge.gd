extends Node

# 仅供表现验收记录实际收到的公开mirror包；不包含enrollment或其它业务消息。
signal gameplay_mirror_packet_observed(raw_text: String, packet_bytes: int)

var ws := WebSocketPeer.new()
var last_ready_state := WebSocketPeer.STATE_CLOSED
var last_requested_url := ""
var transport_barrier_sequence := 0
var action_connection_epoch := 0
var action_client_sequence := 0
var action_snapshot_ready := false
var action_resync_marker := ""
var action_snapshot_digest := ""
var _embodied_controller_enrollment: Dictionary = {}
var _embodied_controller_bind_sent := false

const TRANSPORT_BUFFER_SIZE := 8 * 1024 * 1024

func _ready() -> void:
    ws.inbound_buffer_size = TRANSPORT_BUFFER_SIZE
    ws.outbound_buffer_size = TRANSPORT_BUFFER_SIZE
    load_embodied_controller_enrollment_from_environment()
    var bus := _get_bus()
    if bus and bus.has_signal("character_actor_status_emitted"):
        bus.character_actor_status_emitted.connect(_on_character_actor_status_emitted)
    if bus and bus.has_signal("embodied_phase_event_emitted"):
        bus.embodied_phase_event_emitted.connect(_on_embodied_phase_event_emitted)
    if bus and bus.has_signal("embodied_local_outcome_emitted"):
        bus.embodied_local_outcome_emitted.connect(_on_embodied_local_outcome_emitted)
    if bus and bus.has_signal("embodied_presentation_observed_emitted"):
        bus.embodied_presentation_observed_emitted.connect(_on_embodied_presentation_observed_emitted)
    if bus and bus.has_signal("embodied_resync_request_emitted"):
        bus.embodied_resync_request_emitted.connect(_on_embodied_resync_request_emitted)

func is_backend_open() -> bool:
    return ws.get_ready_state() == WebSocketPeer.STATE_OPEN

func connect_to_backend(url: String) -> int:
    if ws.get_ready_state() == WebSocketPeer.STATE_CONNECTING and last_requested_url == url:
        return OK
    last_requested_url = url
    transport_barrier_sequence = 0
    if ws.get_ready_state() != WebSocketPeer.STATE_CLOSED:
        ws.close()
        ws = WebSocketPeer.new()
        ws.inbound_buffer_size = TRANSPORT_BUFFER_SIZE
        ws.outbound_buffer_size = TRANSPORT_BUFFER_SIZE

    var err := ws.connect_to_url(url)
    if err == OK:
        _bus_log("backend_connect_requested:%s" % url)
        _bus_log("backend_connecting")
        last_ready_state = WebSocketPeer.STATE_CONNECTING
    else:
        _bus_log("backend_connect_failed:%s:%s" % [url, err])
        _bus_emit("backend_connection_failed", [url, err])
        last_ready_state = WebSocketPeer.STATE_CLOSED
    return err

func send_envelope(envelope: Dictionary) -> int:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        _bus_log("backend_send_skipped:not_open")
        return ERR_UNCONFIGURED

    var err := ws.send_text(JSON.stringify(envelope))
    if err == OK:
        _bus_log("backend_send:%s" % envelope.get("message_type", "unknown"))
        var payload_value: Variant = envelope.get("payload", {})
        if payload_value is Dictionary:
            var request_id := str((payload_value as Dictionary).get("request_id", ""))
            if not request_id.is_empty():
                _bus_log("phase0_transport_request_sent:%s:%s" % [str(envelope.get("message_type", "")), request_id])
    else:
        _bus_log("backend_send_failed:%s" % err)
    return err

func next_action_transport_context() -> Dictionary:
    if action_connection_epoch < 1 or ws.get_ready_state() != WebSocketPeer.STATE_OPEN or not action_snapshot_ready:
        return {"connection_epoch": 0, "client_sequence": 0, "snapshot_ready": false}
    action_client_sequence += 1
    return {
        "connection_epoch": action_connection_epoch,
        "client_sequence": action_client_sequence,
        "snapshot_ready": action_snapshot_ready,
        "resync_marker": action_resync_marker,
        "snapshot_digest": action_snapshot_digest,
    }

func action_transport_state() -> Dictionary:
    return {
        "connection_epoch": action_connection_epoch,
        "client_sequence": action_client_sequence,
        "snapshot_ready": action_snapshot_ready,
        "resync_marker": action_resync_marker,
        "snapshot_digest": action_snapshot_digest,
    }

func send_transport_barrier() -> Dictionary:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return {}
    transport_barrier_sequence += 1
    var producer_ts: int = Time.get_ticks_msec()
    var request_id: String = "transport_barrier:%s:%s" % [producer_ts, transport_barrier_sequence]
    var err: int = send_envelope(
        {
            "message_type": "transport_barrier",
            "payload": {
                "request_id": request_id,
                "producer_ts": producer_ts,
            },
        }
    )
    if err != OK:
        return {}
    return {"request_id": request_id, "producer_ts": producer_ts}

func close_backend_connection() -> void:
    if ws.get_ready_state() == WebSocketPeer.STATE_CLOSED:
        return
    ws.close()
    _handle_state_transition()

func set_embodied_controller_enrollment(enrollment: Dictionary) -> void:
    _embodied_controller_enrollment = enrollment.duplicate(true)
    _embodied_controller_bind_sent = false

func has_pending_embodied_controller_enrollment() -> bool:
    return not _embodied_controller_enrollment.is_empty() and not _embodied_controller_bind_sent

func load_embodied_controller_enrollment_from_environment() -> int:
    var raw_enrollment := OS.get_environment("PARALLS_EMBODIED_CONTROLLER_ENROLLMENT_JSON")
    if raw_enrollment.is_empty():
        return ERR_UNCONFIGURED
    var parsed: Variant = JSON.parse_string(raw_enrollment)
    if typeof(parsed) != TYPE_DICTIONARY:
        return ERR_INVALID_DATA
    var enrollment: Dictionary = parsed
    if enrollment.size() != 5:
        return ERR_INVALID_DATA
    if str(enrollment.get("credential_kind", "")) != "trusted_local_launch":
        return ERR_INVALID_DATA
    if str(enrollment.get("credential", "")).is_empty():
        return ERR_INVALID_DATA
    if str(enrollment.get("actor_id", "")).is_empty():
        return ERR_INVALID_DATA
    if str(enrollment.get("controller_instance_id", "")).is_empty():
        return ERR_INVALID_DATA
    if int(enrollment.get("protocol_version", 0)) < 1:
        return ERR_INVALID_DATA
    set_embodied_controller_enrollment(enrollment)
    return OK

func _process(_delta: float) -> void:
    ws.poll()
    if ws.get_ready_state() == WebSocketPeer.STATE_CLOSED and last_ready_state == WebSocketPeer.STATE_CLOSED:
        return

    while ws.get_available_packet_count() > 0:
        var packet := ws.get_packet()
        _dispatch_message(packet.get_string_from_utf8(), packet.size())

    _handle_state_transition()

func _handle_state_transition() -> void:
    var state := ws.get_ready_state()
    if state == last_ready_state:
        return

    last_ready_state = state
    match state:
        WebSocketPeer.STATE_CONNECTING:
            _bus_log("backend_connecting")
        WebSocketPeer.STATE_OPEN:
            action_connection_epoch += 1
            action_client_sequence = 0
            action_snapshot_ready = false
            action_resync_marker = ""
            action_snapshot_digest = ""
            _emit_pending_embodied_controller_bind()
            _bus_log("backend_connected:%s" % last_requested_url)
            _bus_emit("backend_connected", [last_requested_url])
            call_deferred("_request_street_action_snapshot")
            call_deferred("_request_generic_action_snapshot")
        WebSocketPeer.STATE_CLOSING:
            _bus_log("backend_closing")
        WebSocketPeer.STATE_CLOSED:
            action_snapshot_ready = false
            action_resync_marker = ""
            action_snapshot_digest = ""
            _bus_log("backend_closed:%s" % ws.get_close_code())
            _bus_emit("backend_disconnected", [ws.get_close_code()])

func _request_street_action_snapshot() -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN or action_connection_epoch < 1:
        return
    send_envelope({
        "message_type": "street_combat_recovery_snapshot_request",
        "payload": {"connection_epoch": action_connection_epoch},
    })

func _request_generic_action_snapshot() -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN or action_connection_epoch < 1:
        return
    send_envelope({
        "message_type": "unified_character_action_recovery_snapshot_request",
        "payload": {"connection_epoch": action_connection_epoch},
    })

func _dispatch_message(raw_text: String, packet_bytes: int = -1) -> void:
    _bus_log("backend_message_raw:%s" % raw_text)
    var parsed: Variant = JSON.parse_string(raw_text)
    if typeof(parsed) != TYPE_DICTIONARY:
        _bus_log("backend_message_raw:%s" % raw_text)
        _bus_log("backend_message_parse_failed")
        return

    var parsed_dict: Dictionary = parsed
    var message_type: String = str(parsed_dict.get("message_type", ""))
    if packet_bytes >= 0 and message_type in ["gameplay_mirror_delivery", "gameplay_runtime_state_projection", "gameplay_mirror_resync_required", "government_drought_advisory_delivery"]:
        gameplay_mirror_packet_observed.emit(raw_text, packet_bytes)
    var payload: Dictionary = parsed_dict.get("payload", {})
    if message_type == "dialogue_response":
        var sanitized_payload := payload.duplicate(true)
        var audio_value: Variant = sanitized_payload.get("audio", {})
        if audio_value is Dictionary and (audio_value as Dictionary).has("payload"):
            var audio := audio_value as Dictionary
            var encoded_audio := str(audio.get("payload", ""))
            audio["payload"] = "<omitted:%s_chars>" % encoded_audio.length()
            sanitized_payload["audio"] = audio
            _bus_log(
                "backend_message_raw_truncated:dialogue_response:audio_payload:%s" % encoded_audio.length()
            )
        _bus_log("backend_message_raw:%s" % JSON.stringify({"message_type": message_type, "payload": sanitized_payload}))
    else:
        _bus_log("backend_message_raw:%s" % raw_text)
    _bus_log("backend_message_type:%s" % message_type)

    match message_type:
        "street_combat_recovery_snapshot":
            _bus_emit("street_combat_recovery_snapshot_received", [payload])
            _bus_log("street_combat_recovery_snapshot:%s" % JSON.stringify(payload))
        "unified_character_action_recovery_snapshot":
            action_snapshot_ready = bool(payload.get("accepted", false))
            action_resync_marker = str(payload.get("resync_marker", ""))
            action_snapshot_digest = str(payload.get("snapshot_digest", ""))
            _bus_emit("unified_character_action_recovery_snapshot_received", [payload])
            _bus_log("unified_character_action_recovery_snapshot:%s" % JSON.stringify(payload))
        "ack":
            _bus_emit("backend_ack_received", [payload])
            _bus_log("backend_ack")
        "dialogue_response":
            _bus_emit("dialogue_received", [payload])
        "dialogue_stream_start":
            _bus_emit("dialogue_stream_started", [payload])
        "dialogue_stream_delta":
            _bus_emit("dialogue_stream_delta_received", [payload])
        "dialogue_stream_end":
            _bus_emit("dialogue_stream_ended", [payload])
        "action_request":
            _bus_log("action_request:%s" % JSON.stringify(payload))
            _bus_emit("action_request_received", [payload])
        "focus_state":
            _bus_log("focus_state:%s" % JSON.stringify(payload))
            _bus_emit("focus_state_received", [payload])
        "conversation_candidate_event":
            _bus_log("conversation_candidate_event:%s" % JSON.stringify(payload))
            _bus_emit("conversation_candidate_received", [payload])
        "character_runtime_state_snapshot":
            _bus_log("character_runtime_state_snapshot:%s" % JSON.stringify(payload))
            _bus_emit("character_runtime_state_snapshot_received", [payload])
        "character_runtime_state_delta":
            _bus_log("character_runtime_state_delta:%s" % JSON.stringify(payload))
            _bus_emit("character_runtime_state_delta_received", [payload])
        "character_agent_output":
            _bus_log("character_agent_output:%s" % JSON.stringify(payload))
            _bus_emit("character_agent_output_received", [payload])
        "character_agent_execution":
            _bus_log("character_agent_execution:%s" % JSON.stringify(payload))
            _bus_emit("character_agent_execution_received", [payload])
        "character_agent_debug_snapshot":
            _bus_log("character_agent_debug_snapshot:%s" % JSON.stringify(payload))
            _bus_emit("character_agent_debug_snapshot_received", [payload])
        "character_agent_debug_event":
            _bus_log("character_agent_debug_event:%s" % JSON.stringify(payload))
            _bus_emit("character_agent_debug_event_received", [payload])
        "siming_debug_snapshot":
            _bus_log("siming_debug_snapshot:%s" % JSON.stringify(payload))
            _bus_emit("siming_debug_snapshot_received", [payload])
        "siming_debug_event":
            _bus_log("siming_debug_event:%s" % JSON.stringify(payload))
            _bus_emit("siming_debug_event_received", [payload])
        "world_outcome_trace":
            _bus_log("world_outcome_trace:%s" % JSON.stringify(payload))
            _bus_emit("world_outcome_trace_received", [payload])
        "scheduling_round_trace":
            _bus_log("scheduling_round_trace:%s" % JSON.stringify(payload))
            _bus_emit("scheduling_round_trace_received", [payload])
        "script_beat_event":
            _bus_log("script_beat_event:%s" % JSON.stringify(payload))
            _bus_emit("script_beat_event_received", [payload])
        "state_machine_transition":
            _bus_log("state_machine_transition:%s" % JSON.stringify(payload))
            _bus_emit("state_machine_transition_received", [payload])
        "world_result":
            _bus_emit("world_result_received", [payload])
        "siming_output":
            _bus_emit("siming_output_received", [payload])
        "authority_event":
            _dispatch_authority_event(payload)
        "embodied_controller_bound":
            _bus_log("embodied_controller_bound:%s" % JSON.stringify(payload))
            _embodied_controller_enrollment.clear()
            _bus_emit("embodied_controller_bound_received", [payload])
        "embodied_action_request":
            _bus_log("embodied_action_request:%s" % JSON.stringify(payload))
            _bus_emit("embodied_action_request_received", [payload])
        "embodied_settlement_result":
            _bus_log("embodied_settlement_result:%s" % JSON.stringify(payload))
            _bus_emit("embodied_settlement_result_received", [payload])
        "unified_character_action_foundation_result":
            _bus_log("unified_character_action_foundation_result:%s" % JSON.stringify(payload))
            _bus_emit("unified_character_action_foundation_result_received", [payload])
        "street_combat_pose_result":
            _bus_emit("street_combat_pose_result_received", [payload])
        "street_combat_result":
            _bus_emit("street_combat_result_received", [payload])
        "embodied_cancel_directive":
            _bus_log("embodied_cancel_directive:%s" % JSON.stringify(payload))
            _bus_emit("embodied_cancel_directive_received", [payload])
        "embodied_resync_projection":
            _bus_log("embodied_resync_projection:%s" % JSON.stringify(payload))
            _bus_emit("embodied_resync_projection_received", [payload])
        "embodied_interaction_session_event":
            _bus_log("embodied_interaction_session_event:%s" % JSON.stringify(payload))
            _bus_emit("embodied_interaction_session_event_received", [payload])
        "embodied_interaction_session_projection_denied":
            _bus_log("embodied_interaction_session_projection_denied:%s" % JSON.stringify(payload))
            _bus_emit("embodied_interaction_session_projection_denied_received", [payload])
        "embodied_handoff_event":
            _bus_log("embodied_handoff_event:%s" % JSON.stringify(payload))
            _bus_emit("embodied_handoff_event_received", [payload])
        "embodied_carry_place_event":
            _bus_log("embodied_carry_place_event:%s" % JSON.stringify(payload))
            _bus_emit("embodied_carry_place_event_received", [payload])
        "embodied_pickup_result":
            _bus_log("embodied_pickup_result:%s" % JSON.stringify(payload))
            _bus_emit("embodied_pickup_result_received", [payload])
        "embodied_inventory_stow_result":
            _bus_log("embodied_inventory_stow_result:%s" % JSON.stringify(payload))
            _bus_emit("embodied_inventory_stow_result_received", [payload])
        "embodied_inventory_retrieve_result":
            _bus_log("embodied_inventory_retrieve_result:%s" % JSON.stringify(payload))
            _bus_emit("embodied_inventory_retrieve_result_received", [payload])
        "websocket_session_bound":
            _bus_log("websocket_session_bound:%s" % JSON.stringify(payload))
            _bus_emit("websocket_session_bound_received", [payload])
        "websocket_session_revoked":
            _bus_log("websocket_session_revoked:%s" % JSON.stringify(payload))
            _bus_emit("websocket_session_revoked_received", [payload])
            send_envelope({"message_type": "websocket_session_revocation_received", "payload": payload.duplicate(true)})
        "websocket_session_renewal_enrollment":
            _bus_emit("websocket_session_renewal_enrollment_received", [payload])
        "gameplay_runtime_state_projection":
            var projection := parsed_dict.duplicate(true)
            projection.erase("message_type")
            _bus_log("gameplay_runtime_state_projection:%s" % JSON.stringify(projection))
            _bus_emit("gameplay_runtime_state_projection_received", [projection])
        "gameplay_mirror_delivery":
            _bus_log("gameplay_mirror_delivery")
            _bus_emit("gameplay_mirror_delivery_received", [payload])
        "gameplay_mirror_resync_required":
            _bus_log("gameplay_mirror_resync_required")
            _bus_emit("gameplay_mirror_resync_required_received", [payload])
        "stormnight_case_projection":
            _bus_log("stormnight_case_projection")
            _bus_emit("stormnight_case_projection_received", [payload])
        "government_drought_advisory_projection":
            _bus_log("government_drought_advisory_projection")
            _bus_emit("government_drought_advisory_projection_received", [payload])
        "government_drought_advisory_delivery":
            _bus_log("government_drought_advisory_delivery")
            _bus_emit("government_drought_advisory_delivery_received", [payload])
        _:
            _bus_log("backend_message:%s" % message_type)

func _dispatch_authority_event(payload: Dictionary) -> void:
    _bus_emit("authority_event_received", [payload])
    var event_type := str(payload.get("event_type", ""))
    match event_type:
        "siming.staging_request":
            _bus_log("siming_staging_request:%s" % JSON.stringify(payload))
            _bus_emit("siming_staging_requested", [payload])
        "siming.visual_observability_request":
            _bus_log("siming_visual_observability_request:%s" % JSON.stringify(payload))
            _bus_emit("siming_visual_observability_requested", [payload])
        _:
            _bus_log("authority_event_unhandled:%s" % event_type)
            _bus_emit("authority_event_unhandled", [payload])

func _on_character_actor_status_emitted(payload: Dictionary) -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    send_envelope(
        {
            "message_type": "character_actor_status",
            "payload": payload,
        }
    )

func _on_embodied_phase_event_emitted(payload: Dictionary) -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    send_envelope(
        {
            "message_type": "embodied_phase_event",
            "payload": payload,
        }
    )

func _on_embodied_local_outcome_emitted(payload: Dictionary) -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    send_envelope(
        {
            "message_type": "embodied_local_outcome",
            "payload": payload,
        }
    )

func _on_embodied_presentation_observed_emitted(payload: Dictionary) -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    send_envelope(
        {
            "message_type": "embodied_presentation_observed",
            "payload": payload,
        }
    )

func _on_embodied_resync_request_emitted(payload: Dictionary) -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    send_envelope(
        {
            "message_type": "embodied_resync_request",
            "payload": payload,
        }
    )

func _emit_pending_embodied_controller_bind() -> void:
    if ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
        return
    if _embodied_controller_enrollment.is_empty() or _embodied_controller_bind_sent:
        return
    var err := send_envelope(
        {
            "message_type": "embodied_controller_bind",
            "payload": _embodied_controller_enrollment.duplicate(true),
        }
    )
    if err == OK:
        _embodied_controller_bind_sent = true

func _get_bus() -> Node:
    return get_node_or_null("/root/LocalPresentationBus")

func _bus_log(message: String) -> void:
    var bus := _get_bus()
    if bus and bus.has_method("log_debug"):
        bus.log_debug(message)

func _bus_emit(signal_name: StringName, args: Array = []) -> void:
    var bus := _get_bus()
    if bus and bus.has_signal(signal_name):
        bus.emit_signal(signal_name, args[0]) if args.size() == 1 else bus.emit_signal(signal_name, args[0], args[1])
