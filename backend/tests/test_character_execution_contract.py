import warnings
from dataclasses import asdict

import pytest
from pydantic import ValidationError

from app.character_agent.execution.l4_adapter import CharacterAgentL4Adapter
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.models.turn_context import CharacterTurnContext
from app.models.character_agent_runtime import (
    CharacterGoalCommand,
    CharacterIntentDecision,
    CharacterInterpretation,
    CharacterPrivateWorldSnapshot,
)
from app.character_agent.models.character_execution import (
    CharacterExecutionContract,
)
from app.character_agent.models.action_capability import (
    ActionCapabilityProjection,
    CompositeActionPlan,
)
from app.character_agent.models.speech_lease import SpeechLease
from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime


def _turn() -> CharacterTurnContext:
    return CharacterTurnContext.begin(
        actor_id="char_b",
        source_event_ref="event:perception:1",
        producer_ts=10,
        causation_id="cause:1",
        correlation_id="corr:1",
        input_revision_vector={"session:char_b": 3},
        memory_revision_vector={"memory:char_b": 4},
        policy_revision="policy:char_b:1",
        snapshot_revision=5,
        branch_id="branch:main",
    )


def _speech_lease(
    target_actor_id: str | None = "char_a",
    activation_token: str | None = None,
    audience_scope: str = "target",
) -> SpeechLease:
    return SpeechLease(
        request_id="execution:turn:char_b:event:perception:1",
        actor_id="char_b",
        target_actor_id=target_actor_id,
        expires_at_monotonic=100.0,
        activation_token=activation_token,
        audience_scope=audience_scope,
    )


def _valid_contract(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "turn_id": "turn:char_b:event:perception:1",
        "actor_ref": "character:char_b",
        "source_ref": "event:perception:1",
        "producer_ts": 10,
        "target_refs": ("character:char_a",),
        "semantic_intent_id": "speak_public",
        "semantic_action_id": "open_close",
        "allowed_realization_hints": {"gesture": "present"},
        "expected_revision_vector": {"session:char_b": 3},
        "idempotency_key": "execution:turn:char_b:event:perception:1",
        "causation_id": "cause:1",
        "correlation_id": "corr:1",
        "privacy_scope": "actor_private:char_b",
        "authority_scope": "world:default",
        "expected_observation": {"semantic_effect": "door_state_changed"},
    }
    payload.update(overrides)
    return payload


def _snapshot() -> CharacterPrivateWorldSnapshot:
    return CharacterPrivateWorldSnapshot(
        actor_id="char_b",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        producer_ts=10,
        updated_at=10,
        attention_targets=["char_a"],
    )


def _interpretation() -> CharacterInterpretation:
    return CharacterInterpretation(
        actor_id="char_b",
        interpreted_summary="char_a is speaking nearby",
        interpretation_type="social_signal",
        salience_score=0.8,
        ambiguity_level="low",
        risk_level="low",
        opportunity_level="medium",
        attention_target="char_a",
    )


def _decision() -> CharacterIntentDecision:
    return CharacterIntentDecision(
        actor_id="char_b",
        selected_intent="speak_public",
        persona_passed=True,
        logic_passed=True,
        gain_loss_passed=True,
        rationale="respond",
    )


def _legacy_command() -> CharacterGoalCommand:
    return CharacterGoalCommand(
        actor_id="char_b",
        command_type="speak",
        ttl_ms=1000,
        causation_id="cause:1",
        correlation_id="corr:1",
        producer_ts=10,
        target_actor_id="char_a",
        dialogue_text="Hello.",
    )


def test_execution_contract_requires_turn_and_rejects_body_or_world_writes() -> None:
    contract = CharacterExecutionContract.model_validate(
        _valid_contract(semantic_action_id="open_close")
    )
    assert contract.semantic_action_id == "open_close"

    with pytest.raises(ValidationError, match="forbidden execution field"):
        CharacterExecutionContract.model_validate(
            _valid_contract(global_position=[1, 0, 1])
        )

    with pytest.raises(ValidationError, match="turn_id"):
        CharacterExecutionContract.model_validate(_valid_contract(turn_id=""))


def test_execution_contract_is_immutable_and_pins_turn_identity() -> None:
    turn = _turn()
    decision = _decision().model_copy(update={"target_refs": ["char_a"]})
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, turn,
        now_monotonic=10.0,
        speech_lease=_speech_lease(None, audience_scope="public"),
    )

    assert contract.turn_id == turn.turn_id
    assert contract.causation_id == turn.causation_id
    assert contract.correlation_id == turn.correlation_id
    assert dict(contract.expected_revision_vector) == dict(turn.input_revision_vector)
    with pytest.raises(ValidationError):
        contract.turn_id = "other"  # type: ignore[misc]


def test_legacy_command_translates_once_without_creating_second_request() -> None:
    adapter = CharacterAgentL4Adapter()
    result = adapter.from_legacy_command(_legacy_command(), turn_context=_turn())

    assert result.contract.turn_id == "turn:char_b:event:perception:1"
    assert result.legacy_translation is True
    assert result.contract.idempotency_key.startswith("execution:")
    replay = adapter.from_legacy_command(_legacy_command(), turn_context=_turn())
    assert replay.contract == result.contract
    with pytest.raises(ValueError, match="legacy execution translation conflict"):
        adapter.from_legacy_command(
            _legacy_command().model_copy(update={"dialogue_text": "Different"}),
            turn_context=_turn(),
        )


def test_executor_contract_keeps_realization_hints_advisory() -> None:
    decision = _decision().model_copy(update={"target_refs": ["char_a"]})
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        now_monotonic=10.0,
        speech_lease=_speech_lease(None, audience_scope="public"),
    )

    assert contract.allowed_realization_hints
    assert "settlement_result" not in contract.allowed_realization_hints
    assert "settlement_outcome" not in contract.allowed_realization_hints["skill"]
    assert contract.expected_observation


def test_executor_contract_preserves_frozen_action_and_target_choice() -> None:
    decision = _decision().model_copy(
        update={
            "selected_intent": "speak_private",
            "semantic_action_id": "action:speak.private",
            "target_refs": ["char_c"],
        }
    )
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        now_monotonic=10.0,
        speech_lease=_speech_lease("char_c"),
    )

    assert contract.semantic_action_id == "action:speak.private"
    assert contract.target_refs == ("char_c",)
    assert contract.target_ref == "char_c"
    assert tuple(contract.expected_observation["target_refs"]) == ("char_c",)


def test_executor_contract_rejects_targeted_choice_without_frozen_target_ref() -> None:
    decision = _decision().model_copy(update={
        "selected_intent": "approach",
        "semantic_action_id": "action:approach",
        "target_refs": [],
    })
    with pytest.raises(ValueError, match="target_ref required"):
        CharacterAgentL4Executor().build_execution_contract(
            _snapshot(), _interpretation(), decision, _turn()
        )


def test_execution_adapter_blocks_action_attempt_admission_without_owner_route() -> None:
    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate({
        **_valid_contract(),
        "expected_observation": {
            "candidate_digest": "sha256:candidates",
            "owner_route": "",
        },
    })
    result = adapter.admit_execution_contract(contract)
    assert result.accepted is False
    assert result.reason == "owner_admission_missing"


def test_contract_revalidates_runtime_hint_augmentation_and_default_dump_is_plain() -> None:
    contract = CharacterExecutionContract.model_validate(_valid_contract())

    with warnings.catch_warnings(record=True) as captured:
        dumped = contract.model_dump()

    assert not captured
    assert isinstance(dumped["allowed_realization_hints"], dict)
    assert isinstance(dumped["expected_revision_vector"], dict)
    with pytest.raises(ValidationError, match="forbidden execution field"):
        CharacterExecutionContract.model_validate(
            {
                **dumped,
                "allowed_realization_hints": {
                    "presentation": {"global_position": [1, 2, 3]}
                },
            }
        )


def test_canonical_execution_egress_and_authority_request_preserve_contract_pins() -> None:
    from app.main import (
        _as_character_agent_action_request_envelopes,
        _as_character_agent_execution_envelopes,
    )

    contract = CharacterExecutionContract.model_validate(
        _valid_contract(
            expected_memory_revision_vector={"memory:char_b": 4},
            expected_snapshot_revision=5,
            expected_observation={"requested_action": "approach"},
        )
    )
    command = _legacy_command().model_copy(
        update={"execution_payload": {"execution_contract": contract.model_dump()}}
    )

    emitted = _as_character_agent_execution_envelopes([command])

    assert emitted == [
        {"message_type": "character_agent_execution", "payload": contract.model_dump()}
    ]
    authority_requests = _as_character_agent_action_request_envelopes(
        emitted[0]["payload"], producer_ts=0
    )
    request = authority_requests[0]["payload"]
    assert request["request_id"] == f"{contract.idempotency_key}:0"
    assert request["turn_id"] == contract.turn_id
    assert request["idempotency_key"] == contract.idempotency_key
    assert request["causation_id"] == contract.causation_id
    assert request["correlation_id"] == contract.correlation_id
    assert request["expected_revision_vector"] == dict(contract.expected_revision_vector)
    assert request["expected_memory_revision_vector"] == dict(
        contract.expected_memory_revision_vector
    )
    assert request["expected_snapshot_revision"] == contract.expected_snapshot_revision


def test_execution_ingress_rejects_non_contract_body_authority_payload() -> None:
    from app.main import Envelope, _handle_envelope

    messages = _handle_envelope(
        Envelope(
            message_type="character_agent_execution",
            payload=_valid_contract(
                allowed_realization_hints={
                    "presentation": {"global_position": [1, 2, 3]}
                }
            ),
        )
    )

    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["route"] == "character_agent_execution_contract"




def test_contract_pins_reach_social_dialogue_settlement(monkeypatch) -> None:
    import app.main as main
    from app.character_agent.runtime import runtime_loop
    from test_character_agent_activation_handoff import active_dialogue_decision

    main.reset_runtime_state()
    monkeypatch.setattr(main, "monotonic", lambda: 10.0)
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: 10.0)
    handle, receipt = main.character_agent_runtime.begin_actor_activation(
        "char_b",
        active_dialogue_decision().model_copy(update={"actor_id": "char_b"}),
        producer_ts=10,
        deadline_monotonic=100.0,
    )
    assert handle is not None and receipt.committed
    contract = _valid_contract(
        semantic_intent_id="speak_public",
        semantic_action_id="speak_public",
        expected_memory_revision_vector={"memory:char_b": 4},
        expected_snapshot_revision=5,
        allowed_realization_hints={"presentation": {"speech_state": {
            "utterance_request": "各位，请听我说。",
            "utterance_template_id": "speak_public_neutral",
        }}},
        speech_lease=asdict(_speech_lease(
            None, activation_token=handle.token, audience_scope="public"
        )),
        expected_observation={
            "requested_action": "speak_public",
            "summary": "Internal summary must not be spoken.",
        },
    )

    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    messages = main._handle_envelope(
        main.Envelope(message_type="character_agent_execution", payload=contract)
    )

    response = next(
        message["payload"]
        for message in messages
        if message["message_type"] == "dialogue_response"
    )
    assert response["content"] == "各位，请听我说。"
    assert response["request_id"] == "execution:turn:char_b:event:perception:1:0"
    assert response["turn_id"] == contract["turn_id"]
    assert response["idempotency_key"] == contract["idempotency_key"]
    assert response["causation_id"] == contract["causation_id"]
    assert response["correlation_id"] == contract["correlation_id"]
    assert response["expected_revision_vector"] == contract["expected_revision_vector"]
    assert response["expected_memory_revision_vector"] == contract[
        "expected_memory_revision_vector"
    ]
    assert response["expected_snapshot_revision"] == contract[
        "expected_snapshot_revision"
    ]
    timeline = main.character_agent_runtime.get_session_timeline("char_b")
    memory = main.character_agent_runtime.get_memory_bundle("char_b")
    assert "character_agent_dialogue_response" in [
        row["event_type"] for row in timeline
    ]
    assert memory["episodic_memories"][-1]["summary"].startswith(
        "dialogue_response:"
    )
    main.character_agent_runtime.finish_actor_activation(handle, reason="completed")


def test_social_spatial_contract_fails_closed_without_registered_owner() -> None:
    import app.main as main

    main.reset_runtime_state()
    main.social_spatial_owner = None
    contract = _valid_contract(
        target_refs=("character:char_a",),
        semantic_intent_id="approach",
        semantic_action_id="action:approach",
        expected_observation={"requested_action": "approach"},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )

    messages = main._handle_envelope(
        main.Envelope(message_type="character_agent_execution", payload=contract)
    )

    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["route"] == "social_spatial_owner"
    assert messages[0]["payload"]["error_code"] == "owner_unavailable"
    assert not any(
        message.get("message_type") == "social_spatial_runtime_result"
        for message in messages
    )


@pytest.mark.parametrize(
    "request_type",
    ("approach", "follow_target", "seek_private_distance", "withdraw", "break_contact"),
)
def test_social_spatial_contract_without_current_target_admission_is_rejected(request_type: str) -> None:
    import app.main as main
    from app.gameplay.social_spatial_owner import SocialSpatialOwner

    main.reset_runtime_state()
    main.social_spatial_owner = SocialSpatialOwner(store=main.gameplay_event_store)
    contract = _valid_contract(
        target_refs=("character:char_a",),
        semantic_intent_id=request_type,
        semantic_action_id=f"action:{request_type}",
        expected_observation={"requested_action": request_type},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    messages = main._handle_envelope(
        main.Envelope(message_type="character_agent_execution", payload=contract)
    )
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["route"] == "social_spatial_owner"
    assert messages[0]["payload"]["error_code"] == "target_unavailable"
    assert main.social_spatial_owner.replay("char_b") == []


def test_runtime_composition_registers_social_spatial_owner_by_default() -> None:
    import app.main as main

    main.reset_runtime_state()
    assert main.social_spatial_owner is not None
    assert main.social_spatial_owner.store is main.gameplay_event_store


def test_social_spatial_ingress_rejects_unadmitted_target_without_owner_write() -> None:
    import app.main as main

    main.reset_runtime_state()
    contract = _valid_contract(
        target_refs=("character:unknown",), semantic_intent_id="approach",
        semantic_action_id="action:approach", expected_observation={"requested_action": "approach"},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    messages = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload=contract))
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "target_unavailable"
    assert main.social_spatial_owner.replay("char_b") == []


def test_social_spatial_ingress_requires_current_target_admission_digest() -> None:
    import app.main as main

    main.reset_runtime_state()
    contract = _valid_contract(
        target_refs=("character:char_a",), semantic_intent_id="approach",
        semantic_action_id="action:approach", expected_observation={"requested_action": "approach"},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    messages = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload=contract))
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "target_unavailable"
    assert main.social_spatial_owner.replay("char_b") == []


def test_social_spatial_ingress_recovers_original_owner_receipt_without_current_visibility() -> None:
    import app.main as main

    main.reset_runtime_state()
    contract = CharacterExecutionContract.model_validate(_valid_contract(
        target_refs=("character:char_a",), semantic_intent_id="approach",
        semantic_action_id="action:approach", expected_observation={"requested_action": "approach"},
    ))
    # A pre-existing owner commit must recover even when the target has left.
    original = main.social_spatial_owner.submit(
        actor_ref=contract.actor_id, target_ref="character:char_a", action_profile="approach",
        request_ref=f"{contract.idempotency_key}:0", turn_id=contract.turn_id,
        idempotency_key=contract.idempotency_key, causation_id=contract.causation_id,
        correlation_id=contract.correlation_id, producer_ts=contract.producer_ts,
        expected_revision_vector=dict(contract.expected_revision_vector),
        expected_memory_revision_vector=dict(contract.expected_memory_revision_vector),
        expected_snapshot_revision=contract.expected_snapshot_revision,
    )
    assert original.committed
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=contract.model_dump(mode="json"),
    )
    replay = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=contract.model_dump(mode="json"),
    ))
    assert replay[0]["payload"]["owner_receipt"]["idempotency_status"] == "duplicate_replayed"
    assert replay[0]["payload"]["owner_receipt"]["committed_event_ids"] == list(original.committed_event_ids)
    assert len(main.social_spatial_owner.replay("char_b")) == 1


def test_social_spatial_ingress_rejects_target_pin_mismatch_without_owner_write() -> None:
    import app.main as main

    main.reset_runtime_state()
    contract = _valid_contract(
        target_refs=("character:char_a",), semantic_intent_id="approach",
        semantic_action_id="action:approach",
        expected_observation={"requested_action": "approach", "target_refs": ["character:char_c"]},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    messages = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload=contract))
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "target_contract_mismatch"
    assert main.social_spatial_owner.replay("char_b") == []


def test_social_spatial_ingress_does_not_write_without_current_target_admission(tmp_path) -> None:
    import app.main as main
    from app.gameplay.event_store import DurableGameplayEventStore
    from app.gameplay.social_spatial_owner import SocialSpatialOwner

    main.reset_runtime_state()
    path = tmp_path / "social-ingress.json"
    store = DurableGameplayEventStore(path)
    main.social_spatial_owner = SocialSpatialOwner(store=store)
    contract = _valid_contract(
        target_refs=("character:char_a",), semantic_intent_id="approach",
        semantic_action_id="action:approach", expected_observation={"requested_action": "approach"},
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=CharacterExecutionContract.model_validate(contract).model_dump(mode="json"),
    )
    first = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload=contract))
    assert first[0]["payload"]["accepted"] is False
    assert first[0]["payload"]["error_code"] == "target_unavailable"
    store.close()

    restored_store = DurableGameplayEventStore(path)
    main.social_spatial_owner = SocialSpatialOwner(store=restored_store)
    replay = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload=contract))
    assert replay[0]["payload"]["accepted"] is False
    assert main.social_spatial_owner.replay("char_b") == []
    restored_store.close()


def test_execution_commitment_expires_and_rejects_stale_target_or_revision() -> None:
    contract = CharacterExecutionContract.model_validate(
        _valid_contract(
            commitment_ms=50,
            preconditions=("target_visible",),
            abort_conditions=("target_missing",),
            fallback="retreat",
            context_revision="snapshot:5",
            expected_target_revision_vector={"object:obj_letter": 2},
        )
    )

    assert contract.expires_at == 60
    assert contract.admission(now_ts=59).accepted is True
    assert contract.admission(now_ts=60).reason == "expired"
    assert contract.admission(current_target_refs=("character:other",)).reason == "stale_target"
    assert contract.admission(current_target_revision_vector={"object:obj_letter": 3}).reason == "stale_revision"


def test_execution_adapter_rejects_changed_retry_and_late_feedback_after_cancel() -> None:
    from app.character_agent.models.character_execution import CharacterExecutionFeedback

    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(_valid_contract())

    first = adapter.admit_execution_contract(contract)
    duplicate = adapter.admit_execution_contract(contract)
    changed = adapter.admit_execution_contract(
        contract.model_copy(update={"semantic_action_id": "different_action"})
    )
    assert first.accepted is True
    assert duplicate.accepted is True and duplicate.duplicate is True
    assert changed.accepted is False and changed.reason == "payload_mismatch"

    cancelled = adapter.cancel_execution_contract(contract, reason="target_changed")
    assert cancelled.lifecycle == "cancelled"
    assert adapter.admit_execution_contract(contract).reason == "cancelled"
    late = adapter.accept_execution_feedback(
        contract,
        CharacterExecutionFeedback(
            execution_contract_ref=contract.idempotency_key,
            turn_id=contract.turn_id,
            actor_ref=contract.actor_ref,
            producer_ts=11,
            lifecycle="completed",
            authority_receipt_ref="authority:late",
            authority_status="accepted",
        ),
    )
    assert late.accepted is False and late.reason == "late_result"


def test_execution_feedback_without_admission_is_rejected() -> None:
    from app.character_agent.models.character_execution import CharacterExecutionFeedback

    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(_valid_contract())
    feedback = CharacterExecutionFeedback(
        execution_contract_ref=contract.idempotency_key,
        turn_id=contract.turn_id,
        actor_ref=contract.actor_ref,
        producer_ts=11,
        lifecycle="active",
    )
    assert adapter.accept_execution_feedback(contract, feedback).reason == "not_admitted"


@pytest.mark.parametrize("operation", ["feedback", "cancel", "expire"])
def test_execution_lifecycle_rejects_changed_admitted_contract(operation: str) -> None:
    from app.character_agent.models.character_execution import CharacterExecutionFeedback

    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(_valid_contract())
    assert adapter.admit_execution_contract(contract).accepted
    changed = contract.model_copy(update={"producer_ts": 10000, "semantic_action_id": "different_action"})
    if operation == "feedback":
        result = adapter.accept_execution_feedback(changed, CharacterExecutionFeedback(
            execution_contract_ref=changed.idempotency_key, turn_id=changed.turn_id,
            actor_ref=changed.actor_ref, producer_ts=10001, lifecycle="completed",
            authority_receipt_ref="authority:changed", authority_status="accepted",
        ))
        assert result.accepted is False
    elif operation == "cancel":
        result = adapter.cancel_execution_contract(changed)
    else:
        result = adapter.expire_execution_contract(changed)
    assert result.reason == "payload_mismatch"
    original_feedback = adapter.accept_execution_feedback(contract, CharacterExecutionFeedback(
        execution_contract_ref=contract.idempotency_key, turn_id=contract.turn_id,
        actor_ref=contract.actor_ref, producer_ts=11, lifecycle="active",
    ))
    assert original_feedback.accepted is True


def test_expiry_before_admission_pins_original_contract_identity() -> None:
    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(_valid_contract())
    assert adapter.expire_execution_contract(contract).lifecycle == "expired"
    changed = contract.model_copy(update={"semantic_action_id": "different_action"})
    result = adapter.cancel_execution_contract(changed)
    assert result.reason == "payload_mismatch"
    assert result.lifecycle == "expired"


@pytest.mark.parametrize("operation", ["cancel", "expire"])
def test_terminal_execution_cannot_be_rewritten_by_later_lifecycle_request(operation: str) -> None:
    from app.character_agent.models.character_execution import CharacterExecutionFeedback

    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(_valid_contract())
    assert adapter.admit_execution_contract(contract).accepted
    assert adapter.accept_execution_feedback(contract, CharacterExecutionFeedback(
        execution_contract_ref=contract.idempotency_key, turn_id=contract.turn_id,
        actor_ref=contract.actor_ref, producer_ts=11, lifecycle="completed",
        authority_receipt_ref="authority:completed",
    )).accepted
    result = adapter.cancel_execution_contract(contract) if operation == "cancel" else adapter.expire_execution_contract(contract)
    assert result.lifecycle == "completed"
    assert result.reason == "already_terminal"


def test_l4_owner_gap_returns_blocked_diagnostic_without_action_attempt() -> None:
    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(
        _valid_contract(
            semantic_action_id="action:melee.unarmed_punch",
            expected_observation={"candidate_digest": "sha256:candidate", "target_refs": ["character:char_a"]},
        )
    )

    result = adapter.build_action_attempt(contract)

    assert result.status == "blocked"
    assert result.reason == "owner_admission_missing"
    assert result.action_attempt is None
    assert result.diagnostic["target_refs"] == ["character:char_a"]


def test_l4_action_attempt_requires_owner_and_physics_evidence() -> None:
    adapter = CharacterAgentL4Adapter()
    contract = CharacterExecutionContract.model_validate(
        _valid_contract(
            semantic_action_id="action:melee.unarmed_punch",
            expected_observation={
                "candidate_digest": "sha256:candidate",
                "owner_route": "esm",
                "target_refs": ["character:char_a"],
            },
        )
    )
    missing = adapter.build_action_attempt(contract, owner_admitted=True)
    assert missing.status == "blocked"
    assert missing.reason == "physics_evidence_missing"
    assert missing.action_attempt is None

    admitted = adapter.build_action_attempt(
        contract,
        owner_admitted=True,
        contact_marker_id="punch_contact_window",
        physics_tick=12,
        connection_epoch=1,
        client_sequence=1,
        physics_evidence_refs=["contact:12"],
        physics_evidence_digest="sha256:" + "a" * 64,
    )
    assert admitted.status == "admitted"
    assert admitted.action_attempt is not None
    assert admitted.action_attempt.semantic_action_id == "action:melee.unarmed_punch"


def test_contract_admission_rejects_revoked_grant() -> None:
    contract = CharacterExecutionContract.model_validate(
        _valid_contract(expected_observation={"grant_ref": "grant:combat", "target_refs": ["character:char_a"]})
    )
    assert contract.admission(revoked_grants={"grant:combat"}).reason == "revoked_grant"


def test_l4_execution_contract_carries_only_live_validated_composite_plan(tmp_path) -> None:
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_b",
        "runtime_id": "godot:runtime:1",
        "revision": "capabilities:4",
        "expires_at": 100,
        "max_composite_steps": 2,
        "composition_operators": ["then", "parallel"],
        "capabilities": [{
            "capability_ref": "capability:move",
            "semantic_action_id": "action:move",
            "action_family": "movement",
            "version": "1",
            "capability_revision": "capabilities:4",
            "activation_mode": "active",
            "effect_class": "gameplay",
            "availability": "available",
            "availability_reason": "",
            "realization_status": "ready",
            "realization_ref": "asset:move",
            "claims": ["world_motion"],
        }],
    })
    plan = CompositeActionPlan.model_validate({
        "plan_id": "plan:1",
        "actor_id": "char_b",
        "runtime_id": "godot:runtime:1",
        "capability_revision": "capabilities:4",
        "expires_at": 90,
        "cancellable_until": 80,
        "cancel_generation": 0,
        "steps": [{
            "step_id": "move",
            "capability_ref": "capability:move",
            "capability_revision": "capabilities:4",
        }],
    })

    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), _decision().model_copy(
            update={"selected_intent": "observe"}
        ), _turn(),
        composite_action_plan=plan,
        action_capability_projection=projection,
        capability_tick=10,
        cancellation_generation=0,
    )

    assert contract.composite_action_plan == plan
    assert CharacterExecutionContract.model_validate_json(
        contract.model_dump_json()
    ).composite_action_plan == plan
    assert contract.admission().reason == "composite_capability_snapshot_required"
    assert contract.admission(
        current_action_capability_projection=projection,
        action_capability_tick=10,
        cancellation_generation=0,
    ).accepted
    adapter = CharacterAgentL4Adapter()
    assert adapter.admit_execution_contract(contract).reason == (
        "composite_capability_snapshot_required"
    )
    assert adapter.admit_execution_contract(
        contract,
        current_action_capability_projection=projection,
        action_capability_tick=10,
        cancellation_generation=0,
    ).accepted
    stale_projection = projection.model_copy(update={"revision": "capabilities:5"})
    stale_admission = contract.admission(
        current_action_capability_projection=stale_projection,
        action_capability_tick=10,
        cancellation_generation=0,
    )
    assert "composite_action_capability_revision_stale" in stale_admission.reason

    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    try:
        runtime._append_session_event(
            actor_id="char_b",
            event_type="character_agent_execution_request",
            producer_ts=10,
            payload={"execution_contract": contract.model_dump(mode="json")},
        )
        before_dispatch = runtime._session_store.event_count("char_b")
        with pytest.raises(ValueError, match="composite_capability_snapshot_required"):
            runtime.offer_execution_dispatch(
                contract, process_epoch="process:1", now_ms=10,
            )
        runtime.set_action_capability_reader(
            lambda actor_id: (stale_projection, 10, 0)
        )
        with pytest.raises(ValueError, match="composite_action_capability_revision_stale"):
            runtime.offer_execution_dispatch(
                contract, process_epoch="process:1", now_ms=10,
            )
        assert runtime._session_store.event_count("char_b") == before_dispatch
        runtime.set_action_capability_reader(
            lambda actor_id: (projection, 10, 0)
        )
        dispatch = runtime.offer_execution_dispatch(
            contract, process_epoch="process:1", now_ms=10,
        )
        assert dispatch["execution_key"] == contract.idempotency_key
        assert runtime._session_store.event_count("char_b") == before_dispatch + 1
        runtime._session_store.close()
        runtime = CharacterAgentRuntime(storage_root=tmp_path)
        persisted_request = next(
            event for event in runtime.get_session_timeline("char_b")
            if event["event_type"] == "character_agent_execution_request"
        )
        persisted_contract = CharacterExecutionContract.model_validate(
            persisted_request["payload"]["execution_contract"]
        )
        assert persisted_contract.composite_action_plan == plan
    finally:
        runtime._session_store.close()
