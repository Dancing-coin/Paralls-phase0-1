import pytest
import json
from pathlib import Path


def test_host_accepts_actor_scoped_capability_snapshot_and_runtime_reads_same_owner():
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a",
        "runtime_id": "runtime:a:1",
        "revision": "capabilities:7",
        "expires_at": 120,
        "max_composite_steps": 2,
        "composition_operators": ["then"],
        "capabilities": [],
    })

    runtime.publish_action_capability_snapshot(
        projection,
        actor_ref="character:char_a",
        allowed_actor_refs=("character:char_a",),
        capability_tick=20,
        cancellation_generation=3,
        binding_revision="pawn-binding:4",
        connection_epoch=2,
        clock_domain="ue:scene:town",
    )

    assert runtime.read_action_capability_snapshot("char_a") == (projection, 20, 3)
    assert runtime.read_action_capability_snapshot("char_b") is None
    runtime.close()


def test_capability_snapshot_rejects_actor_scope_mismatch_without_replacing_prior_snapshot():
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a",
        "runtime_id": "runtime:a:1",
        "revision": "capabilities:7",
        "expires_at": 120,
        "max_composite_steps": 2,
        "composition_operators": ["then"],
        "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection,
        actor_ref="character:char_a",
        allowed_actor_refs=("character:char_a",),
        capability_tick=20,
        cancellation_generation=3,
        binding_revision="pawn-binding:4",
        connection_epoch=2,
        clock_domain="ue:scene:town",
    )

    with pytest.raises(ValueError, match="capability_actor_scope_denied"):
        runtime.publish_action_capability_snapshot(
            projection.model_copy(update={"revision": "capabilities:8"}),
            actor_ref="character:char_b",
            allowed_actor_refs=("character:char_a",),
            capability_tick=21,
            cancellation_generation=3,
            binding_revision="pawn-binding:5",
            connection_epoch=2,
            clock_domain="ue:scene:town",
        )

    assert runtime.read_action_capability_snapshot("char_a") == (projection, 20, 3)
    runtime.close()


@pytest.mark.parametrize(("capability_tick", "cancellation_generation"), [(-1, 3), (20, -1)])
def test_capability_snapshot_rejects_negative_tick_or_generation(capability_tick, cancellation_generation):
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })

    with pytest.raises(ValueError, match="capability_snapshot_identity_invalid"):
        runtime.publish_action_capability_snapshot(
            projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
            capability_tick=capability_tick, cancellation_generation=cancellation_generation,
            binding_revision="pawn-binding:4", connection_epoch=2, clock_domain="ue:scene:town",
        )
    assert runtime.read_action_capability_snapshot("char_a") is None
    runtime.close()


def test_capability_snapshot_rejects_stale_epoch_and_same_revision_content_change():
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town",
    )

    with pytest.raises(ValueError, match="capability_snapshot_epoch_stale"):
        runtime.publish_action_capability_snapshot(
            projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
            capability_tick=21, cancellation_generation=3, binding_revision="pawn-binding:3",
            connection_epoch=1, clock_domain="ue:scene:town",
        )
    with pytest.raises(ValueError, match="capability_snapshot_revision_conflict"):
        runtime.publish_action_capability_snapshot(
            projection.model_copy(update={"expires_at": 121}),
            actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
            capability_tick=21, cancellation_generation=3, binding_revision="pawn-binding:4",
            connection_epoch=2, clock_domain="ue:scene:town",
        )
    runtime.close()


def test_capability_snapshot_rejects_decreasing_tick_or_cancellation_generation():
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town",
    )

    with pytest.raises(ValueError, match="capability_snapshot_tick_stale"):
        runtime.publish_action_capability_snapshot(
            projection.model_copy(update={"revision": "capabilities:8"}),
            actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
            capability_tick=19, cancellation_generation=4, binding_revision="pawn-binding:4",
            connection_epoch=2, clock_domain="ue:scene:town",
        )
    with pytest.raises(ValueError, match="capability_snapshot_generation_stale"):
        runtime.publish_action_capability_snapshot(
            projection.model_copy(update={"revision": "capabilities:8"}),
            actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
            capability_tick=21, cancellation_generation=2, binding_revision="pawn-binding:4",
            connection_epoch=2, clock_domain="ue:scene:town",
        )
    assert runtime.read_action_capability_snapshot("char_a") == (projection, 20, 3)
    runtime.close()


def test_capability_snapshot_expires_with_backend_session_lease(monkeypatch):
    from app.character_agent.runtime import runtime_loop
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town", session_ref="session:a",
        session_lease_expires_at=30,
    )
    monkeypatch.setattr(runtime_loop, "time", lambda: 31)

    assert runtime.read_action_capability_snapshot("char_a") is None
    runtime.close()


def test_disconnect_invalidates_only_snapshots_published_by_that_session():
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.character_agent.models.action_capability import ActionCapabilityProjection

    runtime = CharacterAgentRuntime()
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town", session_ref="session:a",
        session_lease_expires_at=9999999999,
    )
    runtime.publish_action_capability_snapshot(
        projection.model_copy(update={"revision": "capabilities:8"}),
        actor_ref="character:char_a", allowed_actor_refs=("character:char_a",),
        capability_tick=21, cancellation_generation=3, binding_revision="pawn-binding:5",
        connection_epoch=3, clock_domain="ue:scene:town", session_ref="session:b",
        session_lease_expires_at=9999999999,
    )

    runtime.invalidate_action_capability_snapshots(session_ref="session:a")

    assert runtime.read_action_capability_snapshot("char_a")[0].revision == "capabilities:8"
    runtime.invalidate_action_capability_snapshots(session_ref="session:b")
    assert runtime.read_action_capability_snapshot("char_a") is None
    runtime.close()


def test_execution_feedback_v1_requires_contract_step_binding_and_clock_identity():
    from app.character_agent.models.character_execution import CharacterExecutionFeedback

    feedback = CharacterExecutionFeedback.model_validate({
        "feedback_id": "feedback:char_a:42",
        "execution_contract_ref": "contract:char_a:9",
        "plan_ref": "plan:char_a:9",
        "step_ref": "step:move",
        "turn_id": "turn:9",
        "actor_ref": "character:char_a",
        "binding_revision": "pawn-binding:4",
        "connection_epoch": 2,
        "clock_domain": "ue:scene:town",
        "producer_ts": 42,
        "lifecycle": "active",
    })

    assert feedback.feedback_id == "feedback:char_a:42"
    assert feedback.step_ref == "step:move"


def test_raw_fact_v1_observer_evidence_is_typed_and_versioned():
    from app.models.raw_fact import RawFactEvent

    event = RawFactEvent.model_validate({
        "event_type": "raw_fact_event",
        "fact_family": "visual",
        "fact_type": "actor_visible",
        "producer_ts": 42,
        "room_id": "room:town",
        "scene_id": "scene:town",
        "zone_id": "zone:gate",
        "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"},
        "observer_evidence": {
            "schema_version": "ue-observer.v1",
            "event_id": "observer-event:42",
            "phenomenon_ref": "phenomenon:messenger",
            "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4",
            "connection_epoch": 2,
            "sequence": 18,
            "sensor_channel": "vision",
            "sample_result": "visible",
            "source_clock_domain": "ue:scene:town",
        },
    })

    assert event.observer_evidence.schema_version == "ue-observer.v1"
    assert event.observer_evidence.sequence == 18


def test_speech_playback_receipt_carries_lease_audio_and_listener_evidence():
    from app.character_agent.models.speech_lifecycle import SpeechPlaybackReceipt

    receipt = SpeechPlaybackReceipt.model_validate({
        "speech_ref": "speech:request-1",
        "speech_lease_ref": "lease:request-1",
        "audio_ref": "audio:approved-1",
        "speaker_actor_id": "char_a",
        "receiver_actor_id": "char_b",
        "playback_observer_actor_ref": "character:char_b",
        "binding_revision": "pawn-binding:5",
        "connection_epoch": 2,
        "clock_domain": "ue:scene:town",
        "stage": "playback_started",
        "listener_reachability": "audible",
        "receipt_id": "playback:char_b:1",
        "producer_ts": 42,
    })

    assert receipt.speech_lease_ref == "lease:request-1"
    assert receipt.listener_reachability == "audible"


def test_feedback_receipt_is_persistent_and_exact_retry_is_idempotent(tmp_path):
    from app.character_agent.models.character_execution import (
        CharacterExecutionContract,
        CharacterExecutionFeedback,
    )
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    contract = CharacterExecutionContract.model_validate({
        "turn_id": "turn:char_a:1", "actor_ref": "character:char_a",
        "source_ref": "event:1", "producer_ts": 10, "semantic_intent_id": "move",
        "semantic_action_id": "action:move", "expected_revision_vector": {"session:char_a": 1},
        "idempotency_key": "contract:char_a:1", "causation_id": "cause:1",
        "correlation_id": "corr:1", "privacy_scope": "actor_private:char_a",
        "authority_scope": "world:default",
    })
    feedback = CharacterExecutionFeedback.model_validate({
        "schema_version": "character-execution-feedback.v1",
        "feedback_id": "feedback:char_a:1", "execution_contract_ref": contract.idempotency_key,
        "plan_ref": contract.idempotency_key, "step_ref": "step:single",
        "turn_id": contract.turn_id, "actor_ref": contract.actor_ref,
        "binding_revision": "pawn-binding:4", "connection_epoch": 2,
        "clock_domain": "ue:scene:town", "producer_ts": 11, "lifecycle": "completed",
        "authority_receipt_ref": "authority:1", "authority_status": "committed",
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    runtime._l4.admit_execution_contract(contract)
    runtime._append_session_event(actor_id="char_a", event_type="character_agent_execution_request",
                                  producer_ts=10, payload=contract.model_dump(mode="json"))

    identity = {"binding_revision": "pawn-binding:4", "connection_epoch": 2,
                "clock_domain": "ue:scene:town"}
    first = runtime.record_execution_feedback(contract, feedback, identity=identity)
    runtime.close()

    restored = CharacterAgentRuntime(storage_root=tmp_path)
    assert restored.record_execution_feedback(contract, feedback, identity=identity) == first
    with pytest.raises(ValueError, match="execution_feedback_receipt_conflict"):
        restored.record_execution_feedback(
            contract, feedback.model_copy(update={"reason": "changed"}), identity=identity,
        )
    restored.close()


def test_observer_admission_rejects_replayed_or_non_increasing_sequence(tmp_path):
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    event = RawFactEvent.model_validate({
        "fact_family": "visual", "fact_type": "actor_visible", "producer_ts": 42,
        "room_id": "room:town", "scene_id": "scene:town", "zone_id": "zone:gate",
        "clock_domain": "ue:scene:town",
        "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"},
        "observer_evidence": {
            "schema_version": "ue-observer.v1", "event_id": "observer-event:42",
            "phenomenon_ref": "phenomenon:messenger", "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4", "connection_epoch": 2, "sequence": 18,
            "sensor_channel": "vision", "sample_result": "visible",
            "source_clock_domain": "ue:scene:town",
        },
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    identity = {"binding_revision": "pawn-binding:4", "connection_epoch": 2}

    first = runtime.admit_observer_evidence(event, identity=identity)
    assert runtime.admit_observer_evidence(event, identity=identity) == {**first, "replayed": True}
    older = event.model_copy(update={"observer_evidence": event.observer_evidence.model_copy(
        update={"event_id": "observer-event:41", "sequence": 17},
    )})
    with pytest.raises(ValueError, match="observer_sequence_stale"):
        runtime.admit_observer_evidence(older, identity=identity)
    runtime.close()


def test_capability_websocket_ingress_uses_backend_actor_scope(monkeypatch):
    from app import main
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.services.websocket_session_auth_service import (
        WebSocketConnectionContext,
        WebSocketSessionAuthService,
        WebSocketSessionBinding,
    )

    runtime = CharacterAgentRuntime()
    binding = WebSocketSessionBinding(
        session_ref="session:ue", principal_ref="principal:ue",
        allowed_actor_refs=("character:char_a",), connection_epoch=2,
        lease_expires_at=9999999999,
    )
    auth = WebSocketSessionAuthService()
    monkeypatch.setattr(auth, "resolve_binding", lambda ref: binding)
    monkeypatch.setattr(main, "websocket_session_auth_service", auth, raising=False)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1", observed_at=20, connection_ref="ue-connection",
        binding=binding,
    )
    payload = json.loads((Path(__file__).parent / "fixtures" / "character_agent_ue"
                          / "action-capability-snapshot.v1.json").read_text())

    admitted = main._handle_envelope(
        main.Envelope(message_type="character_agent_action_capability_snapshot", payload=payload),
        connection_context=context,
    )
    denied = main._handle_envelope(
        main.Envelope(message_type="character_agent_action_capability_snapshot",
                      payload={**payload, "actor_ref": "character:char_b"}),
        connection_context=context,
    )

    assert admitted[0]["payload"]["accepted"] is True
    assert denied[0]["payload"]["error_message"] == "capability_actor_scope_denied"
    assert runtime.read_action_capability_snapshot("char_a")[0].revision == "capabilities:7"
    assert runtime.read_action_capability_snapshot("char_b") is None
    runtime.close()


def test_capability_ingress_does_not_ack_snapshot_if_session_is_revoked_during_publish(monkeypatch):
    from app import main
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.services.websocket_session_auth_service import (
        WebSocketConnectionContext,
        WebSocketSessionAuthService,
        WebSocketSessionBinding,
    )

    runtime = CharacterAgentRuntime()
    binding = WebSocketSessionBinding(
        session_ref="session:race", principal_ref="principal:race",
        allowed_actor_refs=("character:char_a",), connection_epoch=2,
        lease_expires_at=9999999999,
    )
    auth = WebSocketSessionAuthService()
    monkeypatch.setattr(auth, "resolve_binding", lambda ref: binding)
    monkeypatch.setattr(main, "websocket_session_auth_service", auth, raising=False)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    original_publish = runtime.publish_action_capability_snapshot

    def publish_then_revoke(*args, **kwargs):
        result = original_publish(*args, **kwargs)
        monkeypatch.setattr(auth, "resolve_binding", lambda ref: None)
        return result

    monkeypatch.setattr(runtime, "publish_action_capability_snapshot", publish_then_revoke)
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1", observed_at=20, connection_ref="ue-connection",
        binding=binding,
    )
    payload = json.loads((Path(__file__).parent / "fixtures" / "character_agent_ue"
                          / "action-capability-snapshot.v1.json").read_text())

    response = main._handle_envelope(
        main.Envelope(message_type="character_agent_action_capability_snapshot", payload=payload),
        connection_context=context,
    )

    assert response[0]["payload"]["error_message"] == "capability_session_stale"
    assert runtime.read_action_capability_snapshot("char_a") is None
    runtime.close()


def test_shared_v1_fixtures_validate_against_production_models():
    fixture_root = Path(__file__).parent / "fixtures" / "character_agent_ue"
    capability = json.loads((fixture_root / "action-capability-snapshot.v1.json").read_text())
    feedback = json.loads((fixture_root / "execution-feedback.v1.json").read_text())
    observer = json.loads((fixture_root / "observer-evidence.v1.json").read_text())
    speech = json.loads((fixture_root / "speech-playback-receipt.v1.json").read_text())

    from app.character_agent.models.action_capability import ActionCapabilityProjection
    from app.character_agent.models.character_execution import CharacterExecutionFeedback
    from app.character_agent.models.speech_lifecycle import SpeechPlaybackReceipt
    from app.models.raw_fact import RawFactEvent

    ActionCapabilityProjection.model_validate(capability["projection"])
    CharacterExecutionFeedback.model_validate(feedback)
    RawFactEvent.model_validate(observer)
    SpeechPlaybackReceipt.model_validate(speech)


def test_execution_feedback_websocket_resolves_contract_and_writes_original_owner_receipt(monkeypatch):
    from app import main
    from app.character_agent.models.action_capability import ActionCapabilityProjection
    from app.character_agent.models.character_execution import (
        CharacterExecutionContract,
        CharacterExecutionFeedback,
    )
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.services.websocket_session_auth_service import (
        WebSocketConnectionContext,
        WebSocketSessionAuthService,
        WebSocketSessionBinding,
    )

    runtime = CharacterAgentRuntime()
    binding = WebSocketSessionBinding(
        session_ref="session:feedback", principal_ref="principal:feedback",
        allowed_actor_refs=("character:char_a",), connection_epoch=2,
        lease_expires_at=9999999999,
    )
    auth = WebSocketSessionAuthService()
    monkeypatch.setattr(auth, "resolve_binding", lambda ref: binding)
    monkeypatch.setattr(main, "websocket_session_auth_service", auth, raising=False)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=binding.allowed_actor_refs,
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town",
    )
    contract = CharacterExecutionContract.model_validate({
        "turn_id": "turn:char_a:1", "actor_ref": "character:char_a",
        "source_ref": "event:1", "producer_ts": 10, "semantic_intent_id": "move",
        "semantic_action_id": "action:move", "expected_revision_vector": {"session:char_a": 1},
        "idempotency_key": "contract:char_a:1", "causation_id": "cause:1",
        "correlation_id": "corr:1", "privacy_scope": "actor_private:char_a",
        "authority_scope": "world:default",
    })
    runtime._l4.admit_execution_contract(contract)
    runtime._append_session_event(actor_id="char_a", event_type="character_agent_execution_request",
                                  producer_ts=10, payload=contract.model_dump(mode="json"))
    feedback = json.loads((Path(__file__).parent / "fixtures" / "character_agent_ue"
                           / "execution-feedback.v1.json").read_text())
    feedback.update({"feedback_id": "feedback:char_a:1",
                     "execution_contract_ref": contract.idempotency_key,
                     "plan_ref": contract.idempotency_key, "turn_id": contract.turn_id,
                     "producer_ts": 11, "lifecycle": "active"})
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1", observed_at=20, connection_ref="ue-feedback",
        binding=binding,
    )

    result = main._handle_envelope(
        main.Envelope(message_type="character_agent_execution_feedback", payload=feedback),
        connection_context=context,
    )

    assert result[0]["payload"]["accepted"] is True
    assert runtime._session_store.read_receipt(
        "char_a", kind="execution_feedback", key="feedback:char_a:1",
    )["lifecycle"] == "active"
    assert sum(event["event_type"] == "character_agent_execution_feedback"
               for event in runtime.get_session_timeline("char_a")) == 1
    runtime.close()


def test_observer_ingress_admits_only_the_bound_observer_and_replays_from_session_owner(monkeypatch):
    from app import main
    from app.character_agent.models.action_capability import ActionCapabilityProjection
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
    from app.services.websocket_session_auth_service import (
        WebSocketConnectionContext,
        WebSocketSessionAuthService,
        WebSocketSessionBinding,
    )

    runtime = CharacterAgentRuntime()
    binding = WebSocketSessionBinding(
        session_ref="session:observer", principal_ref="principal:observer",
        allowed_actor_refs=("character:char_a",), connection_epoch=2,
        lease_expires_at=9999999999,
    )
    auth = WebSocketSessionAuthService()
    monkeypatch.setattr(auth, "resolve_binding", lambda ref: binding)
    monkeypatch.setattr(main, "websocket_session_auth_service", auth, raising=False)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a", "runtime_id": "runtime:a:1", "revision": "capabilities:7",
        "expires_at": 120, "max_composite_steps": 2,
        "composition_operators": ["then"], "capabilities": [],
    })
    runtime.publish_action_capability_snapshot(
        projection, actor_ref="character:char_a", allowed_actor_refs=binding.allowed_actor_refs,
        capability_tick=20, cancellation_generation=3, binding_revision="pawn-binding:4",
        connection_epoch=2, clock_domain="ue:scene:town",
    )
    event = RawFactEvent.model_validate(json.loads((Path(__file__).parent / "fixtures"
        / "character_agent_ue" / "observer-evidence.v1.json").read_text()))
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1", observed_at=20, connection_ref="ue-observer", binding=binding,
    )

    first = main._admit_ue_observer_event(event, context)
    replay = main._admit_ue_observer_event(event, context)
    wrong_binding = event.model_copy(update={
        "observer_evidence": event.observer_evidence.model_copy(
            update={"binding_revision": "pawn-binding:stale"},
        ),
    })

    assert first == {"accepted": True, "event_id": "observer-event:42", "replayed": False}
    assert replay == {"accepted": True, "event_id": "observer-event:42", "replayed": True}
    assert sum(item["event_type"] == "character_agent_observer_admission"
               for item in runtime.get_session_timeline("char_a")) == 1
    with pytest.raises(ValueError, match="observer_binding_mismatch"):
        main._admit_ue_observer_event(wrong_binding, context)
    runtime.close()


def test_observer_admission_rejects_negative_declared_ttl(tmp_path):
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    event = RawFactEvent.model_validate({
        "fact_family": "visual", "fact_type": "actor_visible", "producer_ts": 42,
        "ttl_ms": -1, "clock_domain": "ue:scene:town", "room_id": "room:town",
        "scene_id": "scene:town", "zone_id": "zone:gate",
        "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"}, "observer_evidence": {
            "schema_version": "ue-observer.v1", "event_id": "observer-event:bad-ttl",
            "phenomenon_ref": "phenomenon:messenger", "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4", "connection_epoch": 2, "sequence": 18,
            "sensor_channel": "vision", "sample_result": "visible",
            "source_clock_domain": "ue:scene:town",
        },
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)

    with pytest.raises(ValueError, match="observer_ttl_invalid"):
        runtime.admit_observer_evidence(event, identity={
            "binding_revision": "pawn-binding:4", "connection_epoch": 2,
        })
    runtime.close()


def test_observer_admission_rejects_sensor_channel_family_mismatch(tmp_path):
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    event = RawFactEvent.model_validate({
        "fact_family": "visual", "fact_type": "actor_visible", "producer_ts": 42,
        "clock_domain": "ue:scene:town", "room_id": "room:town", "scene_id": "scene:town",
        "zone_id": "zone:gate", "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"}, "observer_evidence": {
            "schema_version": "ue-observer.v1", "event_id": "observer-event:channel",
            "phenomenon_ref": "phenomenon:messenger", "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4", "connection_epoch": 2, "sequence": 18,
            "sensor_channel": "hearing", "sample_result": "audible",
            "source_clock_domain": "ue:scene:town",
        },
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)

    with pytest.raises(ValueError, match="observer_sensor_channel_mismatch"):
        runtime.admit_observer_evidence(event, identity={
            "binding_revision": "pawn-binding:4", "connection_epoch": 2,
        })
    runtime.close()


def test_observer_admission_rejects_sample_result_from_another_sensor_channel(tmp_path):
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    event = RawFactEvent.model_validate({
        "fact_family": "visual", "fact_type": "actor_visible", "producer_ts": 42,
        "clock_domain": "ue:scene:town", "room_id": "room:town", "scene_id": "scene:town",
        "zone_id": "zone:gate", "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"}, "observer_evidence": {
            "schema_version": "ue-observer.v1", "event_id": "observer-event:result-channel",
            "phenomenon_ref": "phenomenon:messenger", "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4", "connection_epoch": 2, "sequence": 18,
            "sensor_channel": "vision", "sample_result": "audible",
            "source_clock_domain": "ue:scene:town",
        },
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)

    with pytest.raises(ValueError, match="observer_sample_result_mismatch"):
        runtime.admit_observer_evidence(event, identity={
            "binding_revision": "pawn-binding:4", "connection_epoch": 2,
        })
    runtime.close()


def test_observer_retry_rejects_receipt_without_its_committed_event(tmp_path):
    from app.models.raw_fact import RawFactEvent
    from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime

    event = RawFactEvent.model_validate({
        "fact_family": "visual", "fact_type": "actor_visible", "producer_ts": 42,
        "clock_domain": "ue:scene:town", "room_id": "room:town", "scene_id": "scene:town",
        "zone_id": "zone:gate", "source": {"system": "ue_character_observer", "actor_id": "char_a"},
        "targets": {"actor_id": "char_b"}, "observer_evidence": {
            "schema_version": "ue-observer.v1", "event_id": "observer-event:missing-event",
            "phenomenon_ref": "phenomenon:messenger", "observer_actor_ref": "character:char_a",
            "binding_revision": "pawn-binding:4", "connection_epoch": 2, "sequence": 18,
            "sensor_channel": "vision", "sample_result": "visible",
            "source_clock_domain": "ue:scene:town",
        },
    })
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    identity = {"binding_revision": "pawn-binding:4", "connection_epoch": 2}
    receipt = {
        "event": event.model_dump(mode="json"), "sequence": 18,
        "binding_revision": "pawn-binding:4", "connection_epoch": 2,
        "sensor_channel": "vision",
    }
    runtime._session_store.save_receipt(
        "char_a", kind="ue_observer_admission", key="observer-event:missing-event",
        receipt=receipt, event_id="event:missing",
    )

    with pytest.raises(ValueError, match="observer_receipt_corrupt"):
        runtime.admit_observer_evidence(event, identity=identity)
    runtime.close()
