import pytest

from app.character_agent.expression.utterance_composer import compose_utterance
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.models.speech_lease import SpeechLease
from test_character_execution_contract import _decision, _interpretation, _snapshot, _turn


def _share_info_proposal(**overrides):
    proposal = {
        "proposal_id": "speech:1",
        "actor_id": "char_b",
        "target_actor_id": "char_a",
        "producer": "ordinary_model",
        "task_ref": "dialogue_generation:1",
        "model_ref": None,
        "text": "信使已经抵达",
        "claim_kind": "inference",
        "source_refs": ("percept:messenger",),
        "recipient_relevance_refs": ("goal:char_a:exit",),
        "revision_pins": ({"revision_ref": "session:char_b", "revision": 3},),
        "created_at_monotonic": 1.0,
        "expires_at_monotonic": 5.0,
    }
    proposal.update(overrides)
    return proposal


def _speech_lease(*, expires_at_monotonic=5.0, activation_token=None):
    return SpeechLease(
        request_id="execution:turn:char_b:event:perception:1",
        actor_id="char_b",
        target_actor_id="char_a",
        expires_at_monotonic=expires_at_monotonic,
        activation_token=activation_token,
    )


def _begin_active_speaker(main, monkeypatch, now):
    from app.character_agent.runtime import runtime_loop
    from test_character_agent_activation_handoff import active_dialogue_decision

    monkeypatch.setattr(main, "monotonic", lambda: now[0])
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: now[0])
    handle, receipt = main.character_agent_runtime.begin_actor_activation(
        "char_b",
        active_dialogue_decision().model_copy(update={"actor_id": "char_b"}),
        producer_ts=10,
        deadline_monotonic=5.0,
    )
    assert handle is not None and receipt.committed
    return handle


def test_share_info_without_a_source_backed_fact_produces_no_utterance():
    result = compose_utterance(
        intent="share_info",
        target="char_a",
        perceived_facts={},
    )

    assert result.utterance is None
    assert result.reason_code == "required_facts_unavailable"


def test_share_info_does_not_treat_unstructured_text_as_source_evidence():
    result = compose_utterance(
        intent="share_info",
        target="char_a",
        perceived_facts={"fact": "信使已经抵达"},
    )

    assert result.utterance is None
    assert result.reason_code == "source_evidence_unavailable"


def test_share_info_inference_is_uncertainty_marked_and_source_checked():
    for producer in ("ordinary_model", "deep_model"):
        result = compose_utterance(
            intent="share_info",
            target="char_a",
            share_info_proposal=_share_info_proposal(producer=producer),
            actor_id="char_b",
            now_monotonic=2.0,
            available_source_refs={"percept:messenger"},
            available_recipient_relevance_refs={"goal:char_a:exit"},
            current_revision_pins={"session:char_b": 3},
        )

        assert result.utterance == "我怀疑信使已经抵达。"
        assert result.template_id == "share_info_source_backed"
        assert result.reason_code is None


def test_share_info_rejects_generic_content_even_when_refs_are_present():
    for text in ("我有一件事需要告诉你", "小心点", "……！"):
        result = compose_utterance(
            intent="share_info",
            target="char_a",
            share_info_proposal=_share_info_proposal(text=text),
            actor_id="char_b",
            now_monotonic=2.0,
            available_source_refs={"percept:messenger"},
            available_recipient_relevance_refs={"goal:char_a:exit"},
            current_revision_pins={"session:char_b": 3},
        )

        assert result.utterance is None
        assert result.reason_code == "share_info_content_not_specific"


def test_share_info_rejects_expired_or_stale_proposals():
    common = {
        "intent": "share_info",
        "target": "char_a",
        "actor_id": "char_b",
        "available_source_refs": {"percept:messenger"},
        "available_recipient_relevance_refs": {"goal:char_a:exit"},
    }
    expired = compose_utterance(
        **common,
        share_info_proposal=_share_info_proposal(),
        now_monotonic=5.0,
        current_revision_pins={"session:char_b": 3},
    )
    stale = compose_utterance(
        **common,
        share_info_proposal=_share_info_proposal(),
        now_monotonic=2.0,
        current_revision_pins={"session:char_b": 4},
    )
    unavailable_relevance = compose_utterance(
        **{key: value for key, value in common.items()
           if key != "available_recipient_relevance_refs"},
        share_info_proposal=_share_info_proposal(),
        now_monotonic=2.0,
        current_revision_pins={"session:char_b": 3},
        available_recipient_relevance_refs=set(),
    )

    assert expired.reason_code == "share_info_proposal_expired"
    assert stale.reason_code == "share_info_revision_stale"
    assert unavailable_relevance.reason_code == "recipient_relevance_unavailable"


def test_l4_routes_only_a_valid_source_backed_share_info_proposal():
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    plan = CharacterAgentL4Executor().build_execution_plan(
        snapshot=_snapshot(),
        interpretation=_interpretation(),
        decision=decision,
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=2.0,
        revision_pins={"session:char_b": 3},
    )

    actions = plan["action_request_bundle"]["requested_actions"]
    assert len(actions) == 1
    assert actions[0]["content"] == "我怀疑信使已经抵达。"


def test_l4_rejects_speech_execution_without_the_turn_speech_lease():
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })

    with pytest.raises(ValueError, match="speech_lease_required"):
        CharacterAgentL4Executor().build_execution_contract(
            _snapshot(), _interpretation(), decision, _turn(),
            share_info_proposal=_share_info_proposal(),
            available_source_refs={"percept:messenger"},
            available_recipient_relevance_refs={"goal:char_a:exit"},
            now_monotonic=2.0,
        )


def test_l4_rejects_expired_speech_lease_before_building_execution_contract():
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })

    with pytest.raises(ValueError, match="speech_lease_invalid"):
        CharacterAgentL4Executor().build_execution_contract(
            _snapshot(), _interpretation(), decision, _turn(),
            share_info_proposal=_share_info_proposal(expires_at_monotonic=10.0),
            available_source_refs={"percept:messenger"},
            available_recipient_relevance_refs={"goal:char_a:exit"},
            now_monotonic=5.0,
            speech_lease=_speech_lease(),
        )


def test_public_speech_uses_a_public_scope_bound_to_the_current_activation(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "speak_public",
        "semantic_action_id": "action:speak.public",
        "target_refs": [],
    })

    lease = main.character_agent_runtime._speech_lease_for_turn(
        "char_b", decision, _turn()
    )

    assert lease is not None
    assert lease.audience_scope == "public"
    assert lease.target_actor_id is None
    assert lease.activation_token == handle.token
    assert lease.permits(
        now_monotonic=now[0],
        actor_id="char_b",
        target_actor_id=None,
        audience_scope="public",
        request_id=f"execution:{_turn().turn_id}",
    )
    assert not lease.permits(
        now_monotonic=now[0],
        actor_id="char_b",
        target_actor_id="char_a",
        audience_scope="target",
        request_id=f"execution:{_turn().turn_id}",
    )

    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        now_monotonic=now[0], speech_lease=lease,
    )

    assert contract.speech_lease == lease


def test_speech_lease_rejects_an_unknown_audience_scope():
    with pytest.raises(ValueError, match="audience scope"):
        SpeechLease(
            request_id="execution:turn:char_b:event:perception:1",
            actor_id="char_b",
            target_actor_id=None,
            expires_at_monotonic=5.0,
            audience_scope="anyone",
        )


def test_validated_share_info_content_reaches_the_existing_tts_path(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(),
        _interpretation(),
        decision,
        _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append(text) or None,
    )
    monkeypatch.setattr(main, "monotonic", lambda: 2.0)
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b",
        producer_ts=10,
        payload=contract.model_dump(mode="json"),
    )

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution",
        payload=contract.model_dump(mode="json"),
    ))

    response = next(
        message["payload"] for message in messages
        if message["message_type"] == "dialogue_response"
    )
    assert response["content"] == "我怀疑信使已经抵达。"
    assert calls == [response["content"]]


def test_speech_action_cannot_replace_the_l4_reviewed_utterance(monkeypatch):
    import app.main as main
    from app.character_agent.expression.utterance_safety import UtteranceRejected

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(),
        _interpretation(),
        decision,
        _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    action = main._semantic_action_from_execution_contract(contract)
    action["content"] = "敌人正在靠近。"
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append((actor, text)),
    )

    with pytest.raises(UtteranceRejected, match="speech_content_contract_mismatch"):
        main._handle_character_agent_speech_action(
            actor_id="char_b",
            action=action,
            producer_ts=10,
            execution_contract=contract,
        )

    assert calls == []
    assert not [
        row for row in main.character_agent_runtime.get_session_timeline("char_b")
        if row["event_type"] == "character_agent_dialogue_response"
    ]


def test_l4_omits_speech_lease_when_no_valid_utterance_is_produced():
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })

    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs=set(),
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=2.0,
        speech_lease=_speech_lease(),
    )

    assert contract.allowed_realization_hints["presentation"]["speech_state"]["utterance_request"] == ""
    assert contract.speech_lease is None


def test_expired_turn_speech_lease_blocks_tts_after_contract_admission(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(),
        _interpretation(),
        decision,
        _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda actor, text: calls.append(text))
    payload = contract.model_dump(mode="json")
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=payload,
    )
    now[0] = 5.0

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=payload,
    ))

    assert messages[0]["payload"]["error_code"] == "speech_lease_expired"
    assert calls == []


def test_synthesized_audio_expiring_during_tts_is_not_recorded(monkeypatch):
    import app.main as main
    from app.models.dialogue_audio import DialogueAudio

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    audio = DialogueAudio(mode="stub", status="stub", provider="test", voice_id="char_b")
    calls = []

    def synthesize(actor_id, content):
        calls.append((actor_id, content))
        now[0] = 5.0
        return audio

    monkeypatch.setattr(main.character_service.tts, "synthesize", synthesize)
    payload = contract.model_dump(mode="json")
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=payload,
    )

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=payload,
    ))

    assert messages[0]["payload"]["error_code"] == "speech_lease_expired"
    assert calls == [("char_b", "我怀疑信使已经抵达。")]
    assert not any(
        row["event_type"] == "character_agent_dialogue_response"
        for row in main.character_agent_runtime.get_session_timeline("char_b")
    )


def test_cancellation_during_tts_prevents_response_commit(monkeypatch):
    import app.main as main
    from app.character_agent.expression.utterance_safety import UtteranceRejected
    from app.models.dialogue_audio import DialogueAudio

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(),
        _interpretation(),
        decision,
        _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    action = main._semantic_action_from_execution_contract(contract)
    audio = DialogueAudio(mode="stub", status="stub", provider="test", voice_id="char_b")
    calls = []

    def cancel_during_synthesis(actor_id, content):
        calls.append((actor_id, content))
        main.character_agent_runtime.finish_actor_activation(handle, reason="cancelled")
        return audio

    monkeypatch.setattr(main.character_service.tts, "synthesize", cancel_during_synthesis)

    with pytest.raises(UtteranceRejected, match="speech_lease_activation_invalid"):
        main._handle_character_agent_speech_action(
            actor_id="char_b",
            action=action,
            producer_ts=10,
            execution_contract=contract,
        )

    assert calls == [("char_b", "我怀疑信使已经抵达。")]
    assert not any(
        row["event_type"] == "character_agent_dialogue_response"
        for row in main.character_agent_runtime.get_session_timeline("char_b")
    )


def test_exact_speech_replay_after_lease_expiry_reuses_recorded_audio(monkeypatch):
    import app.main as main
    from app.models.dialogue_audio import DialogueAudio

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    audio = DialogueAudio(mode="stub", status="stub", provider="test", voice_id="char_b")
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor_id, content: calls.append((actor_id, content)) or audio,
    )
    payload = contract.model_dump(mode="json")
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=payload,
    )

    first = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=payload,
    ))
    now[0] = 5.0
    replay = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=payload,
    ))

    first_response = next(message["payload"] for message in first
                          if message["message_type"] == "dialogue_response")
    replay_response = next(message["payload"] for message in replay
                           if message["message_type"] == "dialogue_response")
    assert first_response["audio"] == replay_response["audio"] == audio.model_dump()
    assert calls == [("char_b", "我怀疑信使已经抵达。")]


def test_persisted_speech_replays_after_response_delivery_crash(monkeypatch):
    import app.main as main
    from app.models.dialogue_audio import DialogueAudio

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(),
        _interpretation(),
        decision,
        _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    action = main._semantic_action_from_execution_contract(contract)
    audio = DialogueAudio(mode="stub", status="stub", provider="test", voice_id="char_b")
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append((actor, text)) or audio,
    )
    record_response = main.character_agent_runtime.record_dialogue_response

    def record_then_crash(**kwargs):
        record_response(**kwargs)
        raise RuntimeError("response delivery interrupted")

    with monkeypatch.context() as crash_patch:
        crash_patch.setattr(
            main.character_agent_runtime,
            "record_dialogue_response",
            record_then_crash,
        )
        with pytest.raises(RuntimeError, match="response delivery interrupted"):
            main._handle_character_agent_speech_action(
                actor_id="char_b",
                action=action,
                producer_ts=10,
                execution_contract=contract,
            )

    replay = main._handle_character_agent_speech_action(
        actor_id="char_b",
        action=action,
        producer_ts=10,
        execution_contract=contract,
    )

    assert replay.audio == audio
    assert calls == [("char_b", "我怀疑信使已经抵达。")]
    assert sum(
        row["event_type"] == "character_agent_dialogue_response"
        for row in main.character_agent_runtime.get_session_timeline("char_b")
    ) == 1


def test_cancelled_activation_blocks_speech_before_tts(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    now = [2.0]
    handle = _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })
    contract = CharacterAgentL4Executor().build_execution_contract(
        _snapshot(), _interpretation(), decision, _turn(),
        share_info_proposal=_share_info_proposal(),
        available_source_refs={"percept:messenger"},
        available_recipient_relevance_refs={"goal:char_a:exit"},
        now_monotonic=now[0],
        speech_lease=_speech_lease(activation_token=handle.token),
    )
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append(text),
    )
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10,
        payload=contract.model_dump(mode="json"),
    )
    main.character_agent_runtime.finish_actor_activation(handle, reason="cancelled")

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution",
        payload=contract.model_dump(mode="json"),
    ))

    assert messages[0]["payload"]["error_code"] == "speech_lease_activation_invalid"
    assert calls == []


def test_legacy_share_info_is_rejected_before_tts_or_execution_receipt(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append((actor, text)) or None,
    )
    payload = {
        "actor_id": "char_b",
        "producer_ts": 10,
        "action_request_bundle": {
            "requested_actions": [{
                "request_type": "share_info",
                "actor_id": "char_b",
                "target_actor_id": "char_a",
                "content": "我有一条消息。",
                "room_id": "room_demo",
            }],
        },
    }

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution",
        payload=payload,
    ))

    assert messages[0]["payload"]["error_code"] == "source_evidence_unavailable"
    assert calls == []
    assert not [
        event for event in main.character_agent_runtime.get_session_timeline("char_b")
        if event["event_type"] == "character_agent_execution_request"
    ]


def test_l4_does_not_turn_world_change_summary_into_share_info_content():
    snapshot = _snapshot().model_copy(update={
        "attention_targets": [],
        "recent_world_changes": ["信使已经抵达"],
    })
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "semantic_action_id": "action:speak",
        "target_refs": ["char_a"],
    })

    plan = CharacterAgentL4Executor().build_execution_plan(
        snapshot=snapshot,
        interpretation=_interpretation(),
        decision=decision,
    )

    assert plan["speech_channel"]["utterance_request"] == ""
    assert plan["action_request_bundle"]["requested_actions"] == []
