import hashlib
import json

import pytest

from app.character_agent.gateway.output_validator import CharacterStructuredOutputValidator
from app.character_agent.models.deep_cognition import DeepCognitionProposal
from app.models.character_agent_runtime import CharacterSpeechContentDraft
from app.character_agent.reasoning.l2_reasoner import CharacterAgentL2Service
from app.models.character_agent_runtime import CharacterInterpretation
from test_character_execution_contract import _decision, _interpretation, _snapshot, _turn
from test_model_speech_lifecycle import _begin_active_speaker


def _l2_output():
    return {
        "interpreted_summary": "角色看见门边的信使",
        "interpretation_type": "observation",
        "salience_score": 0.7,
        "ambiguity_level": "low",
        "risk_level": "low",
        "opportunity_level": "medium",
        "attention_target": "char_a",
        "inner_prompt_candidate": None,
        "belief_deltas": [],
        "social_deltas": [],
        "higher_order_deltas": [],
        "dynamic_state_delta": {},
        "goal_hints": [],
        "reasoning_trace_summary": "",
        "share_info_draft": {
            "text": "信使已经抵达门边",
            "claim_kind": "perceived_fact",
            "evidence_refs": ["percept:messenger"],
            "recipient_relevance_refs": ["goal:char_a:exit"],
            "producer": "deep_model",
        },
    }


def test_ordinary_l2_speech_draft_is_typed_and_retained():
    output = _l2_output()

    validated = CharacterStructuredOutputValidator().validate(
        task_kind="l2_reasoning",
        output=output,
        allowed_evidence_refs=["percept:messenger", "goal:char_a:exit"],
    )
    interpretation = CharacterAgentL2Service().map_reasoning_output(
        actor_id="char_b", output=validated,
    )

    assert interpretation.share_info_draft.text == "信使已经抵达门边"
    assert interpretation.share_info_draft.evidence_refs == ("percept:messenger",)
    assert interpretation.share_info_draft.producer == "ordinary_model"
    assert set(interpretation.share_info_draft.frozen_evidence_refs) == {
        "percept:messenger", "goal:char_a:exit",
    }


def test_speech_draft_round_trips_through_the_existing_json_persistence_shape():
    validated = CharacterStructuredOutputValidator().validate(
        task_kind="l2_reasoning",
        output=_l2_output(),
        allowed_evidence_refs=["percept:messenger", "goal:char_a:exit"],
    )
    interpretation = CharacterAgentL2Service().map_reasoning_output(
        actor_id="char_b", output=validated,
    )
    persisted = json.loads(interpretation.model_dump_json())

    restored = CharacterInterpretation.model_validate(persisted)

    assert restored.share_info_draft == interpretation.share_info_draft


def test_ordinary_l2_speech_draft_rejects_evidence_outside_the_turn():
    output = _l2_output()
    output["share_info_draft"]["evidence_refs"] = ["percept:other-actor"]

    with pytest.raises(ValueError, match="speech_draft_evidence_outside_turn"):
        CharacterStructuredOutputValidator().validate(
            task_kind="l2_reasoning",
            output=output,
            allowed_evidence_refs=["percept:messenger"],
        )


def test_ordinary_l2_cannot_author_its_host_model_or_task_refs():
    output = _l2_output()
    output["share_info_draft"]["producer_task_ref"] = "model-invented-task"
    output["share_info_draft"]["model_ref"] = "model-invented-provider/model"

    validated = CharacterStructuredOutputValidator().validate(
        task_kind="l2_reasoning",
        output=output,
        allowed_evidence_refs=["percept:messenger", "goal:char_a:exit"],
    )
    draft = CharacterAgentL2Service().map_reasoning_output(
        actor_id="char_b", output=validated,
    ).share_info_draft

    assert draft.producer_task_ref is None
    assert draft.model_ref is None


def test_deep_speech_draft_evidence_must_belong_to_the_frozen_job():
    read_set = {"percept:messenger": "r1"}
    proposal = {
        "schema_version": 1,
        "proposal_id": "proposal:1",
        "job_id": "job:1",
        "actor_id": "char_b",
        "source_refs": ("percept:messenger", "goal:char_a:exit"),
        "base_read_set": read_set,
        "read_set_digest": hashlib.sha256(json.dumps(
            read_set, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")).hexdigest(),
        "evidence_refs": ("percept:messenger",),
        "hypothesis_comparison": (),
        "interpretation": {
            "actor_id": "char_b",
            "interpreted_summary": "角色看见信使",
            "interpretation_type": "observation",
            "salience_score": 0.7,
            "ambiguity_level": "low",
            "risk_level": "low",
            "opportunity_level": "medium",
            "share_info_draft": {
                "text": "信使已经抵达门边",
                "claim_kind": "perceived_fact",
                "evidence_refs": ["percept:other-actor"],
                "recipient_relevance_refs": ["goal:char_a:exit"],
            },
        },
        "active_goal_frame": {"primary_goal": "notify ally"},
        "strategy_reassessment": "告知同伴",
    }

    with pytest.raises(ValueError, match="evidence_refs_outside_frozen_job"):
        DeepCognitionProposal.model_validate_json(json.dumps(proposal, ensure_ascii=False))


@pytest.mark.parametrize("target_ref", ["char_a", "character:char_a"])
def test_ordinary_speech_draft_reaches_l4_only_with_current_target_evidence(monkeypatch, target_ref):
    import app.main as main
    from app.character_agent.runtime import runtime_loop

    now = [2.0]
    main.reset_runtime_state()
    _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "target_refs": [target_ref],
    })
    snapshot = _snapshot().model_copy(update={
        "visible_target_sources": {"char_a": ["goal:char_a:exit"]},
        "recent_perception_source_lineage": ["percept:messenger"],
    })
    interpretation = _interpretation().model_copy(update={
        "share_info_draft": CharacterSpeechContentDraft(
            text="信使已经抵达门边",
            claim_kind="perceived_fact",
            evidence_refs=("percept:messenger",),
            recipient_relevance_refs=("goal:char_a:exit",),
            producer_task_ref="cognition:turn:source-l2",
            model_ref="provider-a/model-v3",
        ),
    })
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: now[0])

    plan = main.character_agent_runtime._build_execution_plan(
        "char_b", snapshot, interpretation, decision, turn_context=_turn(),
    )
    validation = main.character_agent_runtime._share_info_validation(
        snapshot, interpretation, decision, _turn(),
    )

    assert plan["speech_channel"]["utterance_request"] == "我观察到信使已经抵达门边。"
    assert plan["speech_channel"]["rejection_reason_code"] == ""
    assert plan["action_request_bundle"]["requested_actions"][0]["target_actor_id"] == "char_a"
    assert validation["proposal"].task_ref == "cognition:turn:source-l2"
    assert validation["proposal"].model_ref == "provider-a/model-v3"


def test_legacy_speech_draft_without_producer_task_is_not_sent(monkeypatch):
    import app.main as main
    from app.character_agent.runtime import runtime_loop

    now = [2.0]
    main.reset_runtime_state()
    _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "target_refs": ["char_a"],
    })
    snapshot = _snapshot().model_copy(update={
        "visible_target_sources": {"char_a": ["goal:char_a:exit"]},
        "recent_perception_source_lineage": ["percept:messenger"],
    })
    interpretation = _interpretation().model_copy(update={
        "share_info_draft": CharacterSpeechContentDraft(
            text="信使已经抵达门边",
            claim_kind="perceived_fact",
            evidence_refs=("percept:messenger",),
            recipient_relevance_refs=("goal:char_a:exit",),
        ),
    })
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: now[0])

    plan = main.character_agent_runtime._build_execution_plan(
        "char_b", snapshot, interpretation, decision, turn_context=_turn(),
    )

    assert plan["speech_channel"]["utterance_request"] == ""
    assert plan["speech_channel"]["rejection_reason_code"]


def test_speech_draft_with_unavailable_recipient_relevance_is_rejected_at_l4(monkeypatch):
    import app.main as main
    from app.character_agent.runtime import runtime_loop

    now = [2.0]
    main.reset_runtime_state()
    _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "target_refs": ["char_a"],
    })
    snapshot = _snapshot().model_copy(update={
        "visible_target_sources": {"char_a": ["goal:char_a:exit"]},
        "recent_perception_source_lineage": ["percept:messenger"],
    })
    interpretation = _interpretation().model_copy(update={
        "share_info_draft": CharacterSpeechContentDraft(
            text="信使已经抵达门边",
            claim_kind="perceived_fact",
            evidence_refs=("percept:messenger",),
            recipient_relevance_refs=("goal:char:other-goal",),
            producer_task_ref="cognition:turn:source-l2",
        ),
    })
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: now[0])

    plan = main.character_agent_runtime._build_execution_plan(
        "char_b", snapshot, interpretation, decision, turn_context=_turn(),
    )

    assert plan["speech_channel"]["utterance_request"] == ""
    assert plan["speech_channel"]["rejection_reason_code"] == "recipient_relevance_unavailable"


def test_memory_speech_draft_retains_the_l2_frozen_evidence_at_l4(monkeypatch):
    import app.main as main
    from app.character_agent.runtime import runtime_loop

    now = [2.0]
    main.reset_runtime_state()
    _begin_active_speaker(main, monkeypatch, now)
    decision = _decision().model_copy(update={
        "selected_intent": "share_info",
        "target_refs": ["char_a"],
    })
    snapshot = _snapshot().model_copy(update={
        "visible_target_sources": {"char_a": ["goal:char_a:exit"]},
    })
    interpretation = _interpretation().model_copy(update={
        "share_info_draft": CharacterSpeechContentDraft(
            text="我之前答应在北门接应你",
            claim_kind="committed_memory",
            evidence_refs=("memory:promise:north-gate",),
            recipient_relevance_refs=("goal:char_a:exit",),
            frozen_evidence_refs=("memory:promise:north-gate", "goal:char_a:exit"),
            producer_task_ref="cognition:turn:source-l2",
            model_ref="provider-a/model-v3",
        ),
    })
    monkeypatch.setattr(runtime_loop, "monotonic", lambda: now[0])

    plan = main.character_agent_runtime._build_execution_plan(
        "char_b", snapshot, interpretation, decision, turn_context=_turn(),
    )

    assert plan["speech_channel"]["utterance_request"] == "我记得我之前答应在北门接应你。"
    assert plan["speech_channel"]["rejection_reason_code"] == ""
