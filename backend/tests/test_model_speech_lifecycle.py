from app.character_agent.expression.utterance_composer import compose_utterance
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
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
    for text in ("我有一件事需要告诉你", "小心点"):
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


def test_validated_share_info_content_reaches_the_existing_tts_path(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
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
        now_monotonic=2.0,
    )
    calls = []
    monkeypatch.setattr(
        main.character_service.tts,
        "synthesize",
        lambda actor, text: calls.append(text) or None,
    )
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
