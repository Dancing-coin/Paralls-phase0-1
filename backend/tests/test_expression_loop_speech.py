import pytest

from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from test_character_execution_contract import _decision, _interpretation, _snapshot, _turn


def _build_active_speech_contract(main, monkeypatch, snapshot, interpretation, decision, turn):
    from test_model_speech_lifecycle import _begin_active_speaker

    now = [2.0]
    _begin_active_speaker(main, monkeypatch, now)
    lease = main.character_agent_runtime._speech_lease_for_turn(
        decision.actor_id, decision, turn
    )
    return CharacterAgentL4Executor().build_execution_contract(
        snapshot,
        interpretation,
        decision,
        turn,
        now_monotonic=now[0],
        speech_lease=lease,
    )


def test_targetless_speak_public_builds_action_without_changing_execution_contract(monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    snapshot = _snapshot().model_copy(update={"attention_targets": []})
    interpretation = _interpretation().model_copy(update={"attention_target": "char_a"})
    decision = _decision().model_copy(update={
        "selected_intent": "speak_public",
        "semantic_action_id": "action:speak.public",
        "target_refs": [],
    })
    executor = CharacterAgentL4Executor()

    plan = executor.build_execution_plan(
        snapshot=snapshot, interpretation=interpretation, decision=decision
    )
    contract = _build_active_speech_contract(
        main, monkeypatch, snapshot, interpretation, decision, _turn()
    )

    actions = plan["action_request_bundle"]["requested_actions"]
    assert len(actions) == 1
    assert actions[0]["request_type"] == "speak_public"
    assert actions[0].get("target_actor_id", "") == ""
    assert contract.semantic_intent_id == "speak_public"
    assert contract.target_refs == ()
    assert contract.target_ref is None


@pytest.mark.parametrize(
    ("intent", "facts"),
    [
        ("speak_public", {}),
        ("speak_private", {}),
        ("withhold", {"topic": "粮秣调度"}),
    ],
)
def test_each_communication_intent_composes_a_template_utterance(intent, facts):
    from app.character_agent.expression.utterance_composer import compose_utterance

    result = compose_utterance(
        intent=intent,
        target="char_b",
        perceived_facts=facts,
        expression_style={"register": "neutral"},
    )

    assert result.utterance
    assert result.template_id
    assert result.reason_code is None


@pytest.mark.parametrize(
    ("intent", "target_refs", "expected_template"),
    [
        ("speak_public", [], "speak_public_neutral"),
        ("speak_private", ["char_a"], "speak_private_neutral"),
        ("share_info", ["char_a"], ""),
        ("withhold", ["char_a"], "withhold_generic"),
    ],
)
def test_execution_actions_use_composed_utterance_for_each_communication_intent(
    intent, target_refs, expected_template
):
    snapshot = _snapshot().model_copy(update={
        "attention_targets": [],
        "recent_world_changes": ["信使已经抵达"],
    })
    interpretation = _interpretation().model_copy(update={
        "attention_target": None,
        "interpreted_summary": "model cognition unavailable; continuity floor active",
    })
    decision = _decision().model_copy(update={
        "selected_intent": intent,
        "semantic_action_id": f"action:{intent}",
        "target_refs": target_refs,
    })

    plan = CharacterAgentL4Executor().build_execution_plan(
        snapshot=snapshot, interpretation=interpretation, decision=decision
    )

    actions = plan["action_request_bundle"]["requested_actions"]
    if intent == "share_info":
        assert actions == []
        assert plan["speech_channel"]["utterance_request"] == ""
        assert plan["speech_channel"]["rejection_reason_code"] == "required_facts_unavailable"
        return

    assert len(actions) == 1
    assert actions[0]["content"] == plan["presentation_plan"]["speech_state"]["utterance_request"]
    assert actions[0]["content"] != interpretation.interpreted_summary
    assert plan["speech_channel"]["utterance_template_id"] == expected_template
    assert "model cognition unavailable" not in actions[0]["content"]


@pytest.mark.parametrize("intent", ["share_info", "withhold"])
@pytest.mark.parametrize("change", [
    "dialogue_response:各位，请听我说。",
    "active_perception_request:probe_1",
    "object_state_result",
])
def test_mixed_snapshot_change_entries_are_not_verbalized_as_facts(intent, change):
    snapshot = _snapshot().model_copy(update={"recent_world_changes": [change]})
    decision = _decision().model_copy(update={
        "selected_intent": intent, "target_refs": ["char_a"],
    })

    plan = CharacterAgentL4Executor().build_execution_plan(
        snapshot=snapshot, interpretation=_interpretation(), decision=decision,
    )

    actions = plan["action_request_bundle"]["requested_actions"]
    if intent == "share_info":
        assert actions == []
        assert plan["speech_channel"]["rejection_reason_code"] == "required_facts_unavailable"
    else:
        assert len(actions) == 1
        assert change not in actions[0]["content"]


def test_composer_suppresses_share_info_without_source_backed_content():
    from app.character_agent.expression.utterance_composer import compose_utterance

    result = compose_utterance(intent="share_info", target="char_b", perceived_facts={})
    unsafe = compose_utterance(
        intent="share_info", target="char_b", perceived_facts={"fact": "fallback"}
    )

    assert result.template_id is None
    assert result.utterance is None
    assert result.reason_code == "required_facts_unavailable"
    assert unsafe.utterance is None
    assert unsafe.reason_code == "source_evidence_unavailable"


def test_targeted_intent_is_rejected_without_frozen_target():
    from app.character_agent.expression.utterance_composer import compose_utterance

    result = compose_utterance(intent="share_info", perceived_facts={"fact": "消息"})

    assert result.utterance is None
    assert result.reason_code == "target_unavailable"


def test_expression_style_selects_matching_public_template():
    from app.character_agent.expression.utterance_composer import compose_utterance

    result = compose_utterance(
        intent="speak_public", expression_style={"register": "formal"}
    )

    assert result.template_id == "speak_public_formal"


def test_composer_rejects_when_only_fact_specific_template_is_available(tmp_path, monkeypatch):
    import app.character_agent.expression.utterance_composer as composer

    template_path = tmp_path / "templates.yaml"
    template_path.write_text(
        """contract: utterance_templates.v1
templates:
  - template_id: share_info_fact
    intent: speak_public
    language: zh
    body: '我确认了{fact}。'
    required_facts: [fact]
    status: example
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(composer, "UTTERANCE_TEMPLATE_PATH", template_path)

    result = composer.compose_utterance(
        intent="share_info", target="char_b", perceived_facts={}
    )

    assert result.utterance is None
    assert result.template_id is None
    assert result.reason_code == "required_facts_unavailable"


def test_forbidden_utterance_markers_are_all_rejected():
    from app.character_agent.expression.utterance_safety import (
        FORBIDDEN_UTTERANCE_MARKERS,
        utterance_rejection_reason,
    )

    assert FORBIDDEN_UTTERANCE_MARKERS
    for marker in FORBIDDEN_UTTERANCE_MARKERS:
        assert utterance_rejection_reason(f"请记住 {marker}。"), marker
    assert utterance_rejection_reason("observe。")
    assert utterance_rejection_reason("观察")
    assert utterance_rejection_reason("observe_target")
    assert utterance_rejection_reason("speak_private:char_b")
    assert utterance_rejection_reason("我想和你谈谈。") is None


def test_tts_path_receives_composed_content_instead_of_continuity_summary(monkeypatch):
    import app.main as main
    main.reset_runtime_state()

    snapshot = _snapshot().model_copy(update={"attention_targets": []})
    interpretation = _interpretation().model_copy(update={
        "attention_target": None,
        "interpreted_summary": "model cognition unavailable; continuity floor active",
    })
    decision = _decision().model_copy(update={
        "selected_intent": "speak_public",
        "semantic_action_id": "action:speak.public",
        "target_refs": [],
    })
    turn = _turn()
    plan = CharacterAgentL4Executor().build_execution_plan(
        snapshot=snapshot, interpretation=interpretation, decision=decision
    )
    action = plan["action_request_bundle"]["requested_actions"][0]
    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda actor, text: calls.append(text) or None)
    monkeypatch.setattr(main.character_agent_runtime, "record_dialogue_response", lambda **_: None)

    contract = _build_active_speech_contract(
        main, monkeypatch, snapshot, interpretation, decision, turn
    )
    action = main._semantic_action_from_execution_contract(contract)
    response = main._handle_character_agent_speech_action(
        actor_id="char_b", action=action, producer_ts=10, execution_contract=contract
    )

    assert calls == [action["content"]]
    assert response.content == action["content"]
    assert "model cognition unavailable" not in response.content
    assert "continuity floor active" not in response.content


def test_tts_exit_rejects_internal_text_before_synthesis(monkeypatch, caplog):
    import app.main as main
    from app.character_agent.expression.utterance_safety import UtteranceRejected
    main.reset_runtime_state()

    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda actor, text: calls.append(text))

    with pytest.raises(UtteranceRejected) as rejected:
        main._handle_character_agent_speech_action(
            actor_id="char_b",
            action={"request_type": "speak_public", "content": "fallback"},
            producer_ts=10,
        )

    assert rejected.value.reason_code
    assert calls == []
    assert any(getattr(record, "reason_code", "") == rejected.value.reason_code for record in caplog.records)


def test_contract_projection_never_uses_summary_as_speech():
    import app.main as main
    from app.character_agent.models.character_execution import CharacterExecutionContract
    from test_character_execution_contract import _valid_contract

    contract = CharacterExecutionContract.model_validate(_valid_contract(
        target_refs=(),
        expected_observation={"requested_action": "speak_public", "summary": "普通摘要也不能当台词。"},
    ))

    action = main._semantic_action_from_execution_contract(contract)

    assert action["content"] == ""


def test_composer_rejection_survives_contract_and_blocks_tts(monkeypatch):
    import app.main as main
    from app.character_agent.expression.utterance_composer import UtteranceComposition
    from app.character_agent.expression.utterance_safety import UtteranceRejected

    main.reset_runtime_state()
    monkeypatch.setattr(
        "app.character_agent.execution.l4_executor.compose_utterance",
        lambda **_: UtteranceComposition(None, None, "required_facts_unavailable"),
    )
    executor = CharacterAgentL4Executor()
    contract = executor.build_execution_contract(_snapshot(), _interpretation(), _decision(), _turn())
    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda *args: calls.append(args))

    action = main._semantic_action_from_execution_contract(contract)
    with pytest.raises(UtteranceRejected, match="empty_utterance"):
        main._handle_character_agent_speech_action(actor_id="char_b", action=action, producer_ts=10)

    assert action["content"] == ""
    assert calls == []


def test_forbidden_marker_table_is_locked():
    from app.character_agent.expression.utterance_safety import FORBIDDEN_UTTERANCE_MARKERS

    assert FORBIDDEN_UTTERANCE_MARKERS == (
        "cognition_unavailable", "continuity_floor", "diagnostic", "fallback",
        "truncated", "unknown", "none", "model cognition unavailable", "continuity floor",
        "local_only_stub", "reasoning_trace", "candidate", "owner_route",
    )


@pytest.mark.parametrize("intent", [
    "withdraw", "seek_private_distance", "break_contact", "finish_use",
    "short_punch", "unarmed_punch", "sword_slash", "ask_probe", "pause", "defer", "stay_silent",
])
def test_remaining_planner_intents_are_rejected_as_whole_utterances(intent):
    from app.character_agent.expression.utterance_safety import utterance_rejection_reason

    assert utterance_rejection_reason(f"{intent}。") == f"internal_intent:{intent}"


@pytest.mark.parametrize("intent", ["speak_public", "speak_private", "share_info", "withhold"])
def test_composer_refusal_suppresses_commands_and_contract_dialogue_requests(intent, monkeypatch):
    import app.main as main
    from app.character_agent.expression.utterance_composer import UtteranceComposition
    from app.character_agent.execution.l4_adapter import CharacterAgentL4Adapter

    main.reset_runtime_state()
    monkeypatch.setattr(
        "app.character_agent.execution.l4_executor.compose_utterance",
        lambda **_: UtteranceComposition(None, None, "required_facts_unavailable"),
    )
    decision = _decision().model_copy(update={
        "selected_intent": intent, "target_refs": [] if intent == "speak_public" else ["char_a"],
    })
    executor = CharacterAgentL4Executor()
    plan = executor.build_execution_plan(snapshot=_snapshot(), interpretation=_interpretation(), decision=decision)
    contract = executor.build_execution_contract(_snapshot(), _interpretation(), decision, _turn())
    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda *args: calls.append(args))

    assert CharacterAgentL4Adapter().build_commands_from_execution_plan(plan) == []
    assert main._as_character_agent_contract_action_request_envelopes(contract, producer_ts=10) == []
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=contract.model_dump(mode="json"),
    )
    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=contract.model_dump(mode="json"),
    ))
    assert [message["message_type"] for message in messages] == ["ack"]
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "required_facts_unavailable"
    assert calls == []


@pytest.mark.parametrize("body, required", [
    ("{secret}", ["fact"]),
    ("{fact.value}", ["fact.value"]),
    ("{fact[0]}", ["fact[0]"]),
    ("{fact!r}", ["fact"]),
    ("{fact:{width}}", ["fact", "width"]),
])
def test_template_rejects_undeclared_or_nonliteral_fact_formatting(tmp_path, monkeypatch, body, required):
    import yaml
    import app.character_agent.expression.utterance_composer as composer

    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump({"contract": "utterance_templates.v1", "templates": [{
        "template_id": "test", "intent": "share_info", "language": "zh",
        "body": body, "required_facts": required, "status": "example",
    }]}), encoding="utf-8")
    monkeypatch.setattr(composer, "UTTERANCE_TEMPLATE_PATH", path)

    with pytest.raises(ValueError, match="fact"):
        composer.compose_utterance(intent="speak_public", perceived_facts={"fact": "现有消息"})


@pytest.mark.parametrize("intent, expected", [
    ("speak_public", "各位，请听我说。"),
    ("speak_private", "我有件事想单独和你谈谈。"),
    ("withhold", "这件事我暂时不能告诉你。"),
])
def test_contract_egress_delivers_composer_text_to_tts(intent, expected, monkeypatch):
    import app.main as main

    main.reset_runtime_state()
    decision = _decision().model_copy(update={
        "selected_intent": intent, "target_refs": [] if intent == "speak_public" else ["char_a"],
    })
    interpretation = _interpretation().model_copy(update={
        "interpreted_summary": "model cognition unavailable; continuity floor active",
    })
    contract = _build_active_speech_contract(
        main, monkeypatch, _snapshot(), interpretation, decision, _turn()
    )
    calls = []
    monkeypatch.setattr(main.character_service.tts, "synthesize", lambda actor, text: calls.append(text) or None)
    main.character_agent_runtime.record_execution_request(
        actor_id="char_b", producer_ts=10, payload=contract.model_dump(mode="json"),
    )

    messages = main._handle_envelope(main.Envelope(
        message_type="character_agent_execution", payload=contract.model_dump(mode="json"),
    ))

    response = next(message["payload"] for message in messages if message["message_type"] == "dialogue_response")
    assert response["content"] == expected
    assert calls == [expected]
    assert response["target_actor_id"] == ("" if intent == "speak_public" else "char_a")
