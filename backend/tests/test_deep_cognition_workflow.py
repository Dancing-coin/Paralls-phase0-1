import hashlib
import json

import pytest

from app.character_agent.models.deep_cognition import (
    DeepCognitionBudget,
    DeepCognitionJob,
    DeepCognitionProposal,
    DeepCognitionTurnResult,
    DeepModelConfiguration,
    DeepReadOnlyToolCall,
)
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.gateway.model_provider import CharacterModelProvider


def digest(value):
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode()).hexdigest()


def model_config(role, *, model_ref="model-a", effort="standard"):
    return DeepModelConfiguration(
        role=role,
        provider_kind="deepseek",
        model_ref=model_ref,
        reasoning_effort=effort,
    )


def job_payload():
    read_set = {"timeline": "timeline-r4", "goal": "goal-r2"}
    return dict(
        job_id="deep-job-1",
        actor_id="actor-a",
        source_refs=("event-1", "event-2"),
        target_question="Reassess the current goal after repeated failure.",
        frozen_context_json=json.dumps({
            "actor_id": "actor-a",
            "evidence_refs": ["event-1", "event-2"],
            "evidence": ["event-1", "event-2"],
        }),
        base_read_set=read_set,
        read_set_digest=digest(read_set),
        allowed_tools=("read_frozen_evidence", "read_frozen_goal_history"),
        budget=DeepCognitionBudget(max_model_calls=3, max_tool_calls=2, max_output_tokens=1200),
        ordinary_model=model_config("ordinary"),
        deep_model=model_config("deep", effort="deep"),
        created_at=10.0,
        expires_at=20.0,
    )


def test_deep_job_rejects_a_read_set_that_does_not_match_the_frozen_digest():
    payload = job_payload()
    payload["base_read_set"]["goal"] = "goal-r3"

    with pytest.raises(ValueError, match="read_set_digest"):
        DeepCognitionJob.model_validate(payload)


def test_deep_job_rejects_an_invalid_expiry_interval():
    payload = job_payload()
    payload["created_at"] = 20.0

    with pytest.raises(ValueError, match="deep_job_interval_invalid"):
        DeepCognitionJob.model_validate(payload)


def test_ordinary_and_deep_roles_remain_distinct_for_shared_and_separate_models():
    job = DeepCognitionJob.model_validate(job_payload())

    assert (job.ordinary_model.model_ref, job.deep_model.model_ref) == ("model-a", "model-a")
    assert job.ordinary_model.reasoning_effort != job.deep_model.reasoning_effort
    separate = job.model_copy(update={
        "deep_model": model_config("deep", model_ref="model-b", effort="deep"),
    })
    assert separate.ordinary_model.model_ref != separate.deep_model.model_ref
    assert separate.ordinary_model.role == "ordinary"
    assert separate.deep_model.role == "deep"


def test_gateway_freezes_each_logical_model_role_and_its_effort():
    payload = job_payload()
    payload["ordinary_model"] = model_config("ordinary", effort="low").model_dump()
    payload["deep_model"] = model_config("deep", effort="high").model_dump()
    payload["ordinary_model"]["provider_kind"] = "openai_compatible"
    payload["deep_model"]["provider_kind"] = "openai_compatible"
    job = DeepCognitionJob.model_validate(payload)

    request = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )
    frozen = CharacterModelGateway._restore_prepared_request(
        CharacterModelGateway.freeze_prepared_request(request),
    )

    assert frozen["context"]["model_role"] == "deep"
    assert frozen["context"]["model_configuration"]["reasoning_effort"] == "high"
    assert frozen["context"]["model_configuration"]["model_ref"] == "model-a"


def test_gateway_uses_remaining_output_budget_after_prior_model_rounds():
    job = DeepCognitionJob.model_validate(job_payload())
    request = CharacterModelGateway().prepare_deep_cognition_request(
        job,
        model_role="deep",
        round_history=(
            {"model_evidence": {"usage_output_tokens": 700}},
        ),
    )

    assert request["policy"]["max_tokens"] == 500


def test_noncompact_deepseek_prompt_limits_goal_supporting_evidence_to_frozen_refs():
    job = DeepCognitionJob.model_validate(job_payload())
    request = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )

    instruction = request["prompt"]["system_instruction"]
    assert "Every goal_portfolio supporting_evidence ref must exactly match one of job.source_refs" in instruction
    assert "Do not copy historical goal sources or supporting_evidence unless they appear in job.source_refs" in instruction


def test_deepseek_v4_deep_round_uses_the_explicit_remaining_job_budget():
    payload = job_payload()
    payload["deep_model"] = model_config("deep", model_ref="deepseek-v4-pro", effort="high")
    payload["budget"] = DeepCognitionBudget(max_model_calls=3, max_tool_calls=2, max_output_tokens=6500)
    request = CharacterModelGateway().prepare_deep_cognition_request(
        DeepCognitionJob.model_validate(payload), model_role="deep",
        round_history=({"model_evidence": {"usage_output_tokens": 500}},),
    )
    assert request["policy"]["max_tokens"] == 6000


def test_model_call_evidence_keeps_unreported_model_and_effort_unknown():
    from app.character_agent.models.deep_cognition import DeepModelCallEvidence

    evidence = DeepModelCallEvidence(
        role="deep",
        requested_provider_kind="openai_compatible",
        requested_model_ref="pinned-model",
        requested_reasoning_effort="high",
        call_provider_kind="openai_compatible",
        submitted_model_ref="pinned-model",
        transport_succeeded=True,
        usage_output_tokens=410,
    )

    assert evidence.usage_output_tokens == 410
    assert evidence.usage_reasoning_tokens is None
    assert evidence.actual_model_ref is None
    assert evidence.actual_reasoning_effort is None


def test_deep_job_rejects_recursive_delegation_and_unregistered_tools():
    payload = job_payload()
    payload["allowed_tools"] = ("start_deep_job",)

    with pytest.raises(ValueError, match="tool_not_registered"):
        DeepCognitionJob.model_validate(payload)

    with pytest.raises(ValueError, match="tool_not_allowed"):
        DeepReadOnlyToolCall(
            call_id="tool-call-1",
            tool_id="read_frozen_evidence",
            arguments={"evidence_ref": "event-1"},
        ).validate_for(())


def job_and_proposal():
    job = DeepCognitionJob.model_validate(job_payload())
    proposal = DeepCognitionProposal.model_validate_json(json.dumps({
        "proposal_id": "deep-proposal-1",
        "job_id": job.job_id,
        "actor_id": job.actor_id,
        "source_refs": ["event-1", "event-2"],
        "base_read_set": job.base_read_set,
        "read_set_digest": job.read_set_digest,
        "evidence_refs": ["event-1", "event-2"],
        "hypothesis_comparison": [{
            "hypothesis": "The current route is blocked.",
            "supporting_evidence_refs": ["event-1"],
            "contradicting_evidence_refs": ["event-2"],
            "disposition": "retain",
        }, {
            "hypothesis": "The current route is clear.",
            "supporting_evidence_refs": ["event-2"],
            "contradicting_evidence_refs": ["event-1"],
            "disposition": "reject",
        }],
        "interpretation": {
            "actor_id": "actor-a",
            "interpreted_summary": "The route may be blocked.",
            "interpretation_type": "environmental_change",
            "salience_score": 0.8,
            "ambiguity_level": "medium",
            "risk_level": "medium",
            "opportunity_level": "low",
            "belief_deltas": [{
                "proposition_key": "route:blocked",
                "proposition": "The route may be blocked.",
                "state": "suspected",
                "confidence": 0.7,
            }],
            "social_deltas": [],
            "higher_order_deltas": [],
            "dynamic_state_delta": {},
            "goal_hints": [],
        },
        "active_goal_frame": {
            "primary_goal": "find another route",
            "goal_portfolio": [],
            "dominant_goal_id": "",
            "preserved_goal_ids": [],
            "suppressed_goal_ids": [],
        },
        "strategy_reassessment": "Use the eastern path and preserve the original rescue goal.",
        "action_proposals": [{
            "proposal_id": "action-proposal-1",
            "semantic_action": "move_then_guard",
            "capability_refs": ["capability:move", "capability:guard"],
            "step_refs": ["capability:move", "capability:guard"],
            "evidence_refs": ["event-1"],
        }],
    }))

    return job, proposal


@pytest.mark.parametrize("disposition", ["retain", "reject", "uncertain"])
def test_deep_final_requires_citations_for_resolved_hypotheses(disposition):
    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["hypothesis_comparison"][0].update(
        disposition=disposition, supporting_evidence_refs=[], contradicting_evidence_refs=[],
    )
    turn = final_turn(job, payload)

    if disposition == "uncertain":
        assert turn.validate_for(job) is turn
    else:
        with pytest.raises(ValueError, match="deep_resolved_hypothesis_evidence_required"):
            turn.validate_for(job)


@pytest.mark.parametrize("hypotheses", [[], [{
    "hypothesis": "The current route is blocked.",
    "disposition": "uncertain",
    "supporting_evidence_refs": [],
    "contradicting_evidence_refs": [],
}]])
def test_deep_final_requires_a_comparison_between_at_least_two_hypotheses(hypotheses):
    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["hypothesis_comparison"] = hypotheses

    parsed = DeepCognitionProposal.model_validate_json(json.dumps(payload))

    with pytest.raises(ValueError, match="deep_hypothesis_comparison_insufficient"):
        parsed.validate_for(job)


def test_deep_final_requires_distinct_hypotheses():
    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    duplicate = payload["hypothesis_comparison"][0].copy()
    duplicate["supporting_evidence_refs"] = []
    duplicate["contradicting_evidence_refs"] = []
    duplicate["disposition"] = "uncertain"
    payload["hypothesis_comparison"] = [payload["hypothesis_comparison"][0], duplicate]

    parsed = DeepCognitionProposal.model_validate_json(json.dumps(payload))

    with pytest.raises(ValueError, match="deep_hypothesis_comparison_not_distinct"):
        parsed.validate_for(job)


@pytest.mark.parametrize("hypotheses", [[], [{
    "hypothesis": "The current route may be blocked.",
    "disposition": "uncertain",
    "supporting_evidence_refs": [],
    "contradicting_evidence_refs": [],
}]])
def test_deep_proposal_model_can_read_legacy_receipt_comparison(hypotheses):
    _, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["hypothesis_comparison"] = hypotheses

    restored = DeepCognitionProposal.model_validate_json(json.dumps(payload), strict=True)

    assert len(restored.hypothesis_comparison) == len(hypotheses)


@pytest.mark.parametrize("refs", [[], ["event-1"]])
def test_deep_final_requires_citations_for_subjective_assessments(refs):
    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["subjective_assessments"] = [
        {"domain": "affect", "interpretation": "The actor feels uncertain.",
         "confidence": 0.5, "evidence_refs": refs},
    ]
    turn = final_turn(job, payload)

    if refs:
        assert turn.validate_for(job) is turn
    else:
        with pytest.raises(ValueError, match="deep_subjective_assessment_evidence_required"):
            turn.validate_for(job)


def test_deep_final_rejects_relationship_baseline_without_structured_target():
    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["subjective_assessments"] = [{
        "domain": "relationship",
        "interpretation": "char_b may be withholding information.",
        "confidence": 0.6,
        "evidence_refs": ["event-1"],
    }]
    payload["interpretation"]["social_deltas"] = [{
        "entity_id": "char_b",
        "trust_baseline": 0.45,
        "suspicion_baseline": 0.55,
    }]
    turn = final_turn(job, payload)

    with pytest.raises(ValueError, match="deep_relationship_target_unavailable"):
        turn.validate_for(job)


def test_deep_final_rejects_relationship_baseline_without_prior_context():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["evidence_by_ref"] = {"event-2": {"target_actor_id": "char_b"}}
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    payload["interpretation"]["social_deltas"] = [{
        "entity_id": "char_b",
        "trust_baseline": 0.45,
        "suspicion_baseline": 0.55,
    }]
    turn = final_turn(job, payload)

    with pytest.raises(ValueError, match="deep_relationship_baseline_requires_context"):
        turn.validate_for(job)


def test_deep_final_keeps_subjective_relationship_assessment_without_prior_context():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["evidence_by_ref"] = {"event-2": {"target_actor_id": "char_b"}}
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    payload["subjective_assessments"] = [{
        "domain": "relationship",
        "interpretation": "char_b may be withholding information.",
        "confidence": 0.6,
        "evidence_refs": ["event-2"],
    }]
    turn = final_turn(job, payload)

    assert turn.validate_for(job).proposal.subjective_assessments[0].domain == "relationship"


def test_deep_final_accepts_relationship_card_with_frozen_source_refs():
    job, proposal = job_and_proposal()
    social_memory_ref = "social_memory:actor-a:char_b"
    context = json.loads(job.frozen_context_json)
    context["evidence_refs"].append(social_memory_ref)
    context["context"] = {"frame": {"memory_evidence": {"cards": [{
        "factor_type": "relationship_context",
        "source_refs": [social_memory_ref, "event-1"],
        "payload": {"top_target": "char_b", "target_count": 1},
    }]}}}
    job = job.model_copy(update={
        "source_refs": (*job.source_refs, social_memory_ref),
        "frozen_context_json": json.dumps(context),
    })
    proposal = proposal.model_copy(update={
        "source_refs": (*proposal.source_refs, social_memory_ref),
    })
    payload = proposal.model_dump(mode="json")
    payload["interpretation"]["social_deltas"] = [{"entity_id": "char_b"}]
    turn = final_turn(job, payload)

    assert turn.validate_for(job).proposal.interpretation.social_deltas[0].entity_id == "char_b"


def test_deep_final_rejects_relationship_card_without_owner_memory_source():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["evidence_by_ref"] = {"event-1": {"target_actor_id": "char_b"}}
    context["context"] = {"frame": {"memory_evidence": {"cards": [{
        "factor_type": "relationship_context",
        "source_refs": ["event-1"],
        "payload": {"top_target": "char_b", "target_count": 1},
    }]}}}
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    payload["interpretation"]["social_deltas"] = [{"entity_id": "char_b"}]
    turn = final_turn(job, payload)

    with pytest.raises(ValueError, match="deep_relationship_baseline_requires_context"):
        turn.validate_for(job)


def test_deep_final_does_not_use_relationship_target_outside_job_source_refs():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["evidence_by_ref"] = {"unrelated-event": {"target_actor_id": "char_b"}}
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    payload["interpretation"]["social_deltas"] = [{"entity_id": "char_b"}]
    turn = final_turn(job, payload)

    with pytest.raises(ValueError, match="deep_relationship_target_unavailable"):
        turn.validate_for(job)


def test_deep_final_does_not_use_relationship_card_with_unrelated_source_refs():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["context"] = {"frame": {"memory_evidence": {"cards": [{
        "factor_type": "relationship_context",
        "source_refs": ["unrelated-event"],
        "payload": {"top_target": "char_b"},
    }]}}}
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    payload["interpretation"]["social_deltas"] = [{"entity_id": "char_b"}]
    turn = final_turn(job, payload)

    with pytest.raises(ValueError, match="deep_relationship_target_unavailable"):
        turn.validate_for(job)


@pytest.mark.parametrize(
    "refs",
    [["event-1"], ["continuity_floor"], ["event-1", "event-1"]],
)
def test_deep_gateway_validates_goal_portfolio_evidence(refs):
    from app.character_agent.gateway.output_validator import CharacterStructuredOutputValidator

    job, proposal = job_and_proposal()
    payload = proposal.model_dump(mode="json")
    payload["active_goal_frame"]["goal_portfolio"] = [{
        "goal_id": "find-route",
        "goal": "find another route",
        "horizon": "short",
        "source": "continuity_floor",
        "supporting_evidence": refs,
    }]
    request = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )
    output = final_turn(job, payload).model_dump(mode="json")
    validator = CharacterStructuredOutputValidator()
    arguments = {
        "task_kind": request["task_kind"],
        "output_contract": request["output_contract"],
        "request_context": request["context"],
        "allowed_evidence_refs": list(job.source_refs),
    }
    if refs == ["event-1"]:
        result = validator.validate(output=output, **arguments)
        assert result["proposal"]["active_goal_frame"]["goal_portfolio"][0]["supporting_evidence"] == refs
    else:
        with pytest.raises(ValueError, match="goal proposal evidence refs"):
            validator.validate(output=output, **arguments)


def final_turn(job, proposal):
    return DeepCognitionTurnResult.model_validate_json(json.dumps({
        "job_id": job.job_id,
        "actor_id": job.actor_id,
        "round_id": job.job_id + ":round:0",
        "model_role": "deep",
        "status": "final",
        "analysis_summary": "Compare the reported changes to the route.",
        "proposal": proposal,
    }))


def test_deep_proposal_keeps_full_interpretation_goal_and_composite_action_evidence():
    _, proposal = job_and_proposal()
    assert proposal.interpretation.belief_deltas[0].proposition_key == "route:blocked"
    assert proposal.action_proposals[0].proposal_id == "action-proposal-1"


def test_deep_final_rejects_action_draft_without_frozen_capabilities():
    job, proposal = job_and_proposal()
    context = json.loads(job.frozen_context_json)
    context["action_capability_projection"] = None
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    with pytest.raises(ValueError, match="deep_action_capability_projection_unavailable"):
        proposal.validate_for(job)
    assert proposal.model_copy(update={"action_proposals": ()}).validate_for(job)


def test_deep_final_accepts_only_available_refs_from_the_frozen_actor_projection():
    from test_composite_action_plan import _projection

    job, proposal = job_and_proposal()
    projection = _projection().model_copy(update={"actor_id": job.actor_id})
    context = json.loads(job.frozen_context_json)
    context["action_capability_projection"] = projection.model_dump(mode="json")
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    assert proposal.validate_for(job) is proposal

    invented_action = proposal.action_proposals[0].model_copy(update={"capability_refs": ("capability:invented",)})
    with pytest.raises(ValueError, match="deep_action_capability_ref_unavailable"):
        proposal.model_copy(update={"action_proposals": (invented_action,)}).validate_for(job)


def test_deep_proposal_rejects_evidence_outside_its_frozen_job():
    job = DeepCognitionJob.model_validate(job_payload())
    payload = {
        "job_id": job.job_id,
        "actor_id": job.actor_id,
        "source_refs": ["event-1", "event-2"],
        "base_read_set": job.base_read_set,
        "read_set_digest": job.read_set_digest,
        "evidence_refs": ["hidden-event"],
        "hypothesis_comparison": [],
        "interpretation": {},
        "active_goal_frame": {},
        "action_proposals": [],
    }

    with pytest.raises(ValueError, match="evidence_refs"):
        DeepCognitionProposal.model_validate(payload)


@pytest.mark.parametrize("speed, tick, generation, error", [
    (1.0, 20, 0, None),
    (3.0, 20, 0, "action_parameter_out_of_range"),
    (1.0, 90, 0, "composite_action_expired"),
    (1.0, 20, 1, "composite_action_cancelled"),
])
def test_deep_composite_draft_reuses_action_validation(speed, tick, generation, error):
    from test_composite_action_plan import _plan, _projection

    job, proposal = job_and_proposal()
    projection = _projection().model_copy(update={"actor_id": job.actor_id})
    context = json.loads(job.frozen_context_json)
    context.update(action_capability_projection=projection.model_dump(mode="json"),
                   action_capability_tick=tick, action_cancel_generation=generation)
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    plan = _plan(speed=speed).model_copy(update={"actor_id": job.actor_id})
    payload["action_proposals"][0].update(step_refs=[step.step_id for step in plan.steps],
                                          composite_plan=plan.model_dump(mode="json"))
    parsed = DeepCognitionProposal.model_validate_json(json.dumps(payload))
    if error:
        with pytest.raises(ValueError, match=error):
            parsed.validate_for(job)
    else:
        assert parsed.validate_for(job).action_proposals[0].composite_plan == plan


def test_deep_composite_draft_derives_omitted_step_refs_from_its_frozen_plan():
    from test_composite_action_plan import _plan, _projection

    job, proposal = job_and_proposal()
    projection = _projection().model_copy(update={"actor_id": job.actor_id})
    context = json.loads(job.frozen_context_json)
    context.update(action_capability_projection=projection.model_dump(mode="json"),
                   action_capability_tick=20, action_cancel_generation=0)
    job = job.model_copy(update={"frozen_context_json": json.dumps(context)})
    payload = proposal.model_dump(mode="json")
    plan = _plan().model_copy(update={"actor_id": job.actor_id})
    payload["action_proposals"][0].pop("step_refs")
    payload["action_proposals"][0]["composite_plan"] = plan.model_dump(mode="json")

    parsed = DeepCognitionProposal.model_validate_json(json.dumps(payload)).validate_for(job)

    assert parsed.action_proposals[0].step_refs == tuple(step.step_id for step in plan.steps)
    mismatched_refs = parsed.action_proposals[0].model_copy(update={"step_refs": ("unbound-step",)})
    with pytest.raises(ValueError, match="deep_action_composite_plan_refs_mismatch"):
        parsed.model_copy(update={"action_proposals": (mismatched_refs,)}).validate_for(job)


def test_deep_round_only_allows_final_proposals_from_the_deep_role():
    job = DeepCognitionJob.model_validate(job_payload())
    partial = DeepCognitionTurnResult.model_validate_json(json.dumps({
        "job_id": job.job_id,
        "actor_id": job.actor_id,
        "round_id": "deep-job-1:round:0",
        "model_role": "ordinary",
        "status": "partial",
        "analysis_summary": "The failed route may be blocked.",
    }))
    assert partial.status == "partial"

    with pytest.raises(ValueError, match="deep_final_role_required"):
        DeepCognitionTurnResult.model_validate_json(json.dumps({
            "job_id": job.job_id,
            "actor_id": job.actor_id,
            "round_id": "deep-job-1:round:0",
            "model_role": "ordinary",
            "status": "final",
            "analysis_summary": "The route is blocked.",
            "tool_calls": [],
        }))


def test_deep_round_rejects_duplicate_tool_call_ids():
    job = DeepCognitionJob.model_validate(job_payload())
    with pytest.raises(ValueError, match="deep_tool_call_id_duplicate"):
        DeepCognitionTurnResult.model_validate({
            "job_id": job.job_id,
            "actor_id": job.actor_id,
            "round_id": f"{job.job_id}:round:0",
            "model_role": "ordinary",
            "status": "partial",
            "analysis_summary": "Read the frozen evidence.",
            "tool_calls": (
                {"call_id": "same-call", "tool_id": "read_frozen_evidence", "arguments": {"evidence_ref": "event-1"}},
                {"call_id": "same-call", "tool_id": "read_frozen_evidence", "arguments": {"evidence_ref": "event-2"}},
            ),
        }).validate_for(job)


def test_deep_final_turn_cannot_discard_its_proposal_while_requesting_tools():
    job, proposal = job_and_proposal()
    payload = final_turn(job, proposal.model_dump(mode="json")).model_dump()
    payload["tool_calls"] = ({
        "call_id": "read-more",
        "tool_id": "read_frozen_evidence",
        "arguments": {"evidence_ref": "event-1"},
    },)

    with pytest.raises(ValueError, match="deep_final_tool_calls_forbidden"):
        DeepCognitionTurnResult.model_validate(payload)


def test_provider_uses_the_frozen_model_and_requested_reasoning_effort():
    provider = CharacterModelProvider(
        provider_kind="openai_compatible",
        endpoint_url="https://models.example/v1",
        api_key="test-key",
        model_name="default-model",
    )
    request = {
        "task_kind": "l3_planning",
        "output_contract": "deep_cognition:v1",
        "route": {"provider_kind": "openai_compatible", "route_mode": "deep_cognition"},
        "context": {
            "model_configuration": {
                "role": "deep",
                "provider_kind": "openai_compatible",
                "model_ref": "pinned-model",
                "reasoning_effort": "high",
            },
        },
        "prompt": {"required_output_keys": [], "system_instruction": "", "user_instruction": ""},
        "policy": {"max_tokens": 64},
    }

    body = provider._build_deepseek_request(request)

    assert body["model"] == "pinned-model"
    assert body["reasoning_effort"] == "high"


@pytest.mark.parametrize("provider_kind", ["deepseek", "qwen", "seed_doubao", "openai_compatible"])
def test_deep_provider_request_keeps_the_frozen_model_and_requested_effort(provider_kind):
    provider = CharacterModelProvider(
        provider_kind=provider_kind,
        endpoint_url="https://models.example/v1",
        api_key="test-key",
        model_name="default-model",
    )
    request = {
        "task_kind": "l3_planning",
        "output_contract": "deep_cognition:v1",
        "route": {"provider_kind": provider_kind, "route_mode": "deep_cognition"},
        "context": {
            "model_configuration": {
                "role": "deep",
                "provider_kind": provider_kind,
                "model_ref": "pinned-model",
                "reasoning_effort": "high",
            },
        },
        "prompt": {"required_output_keys": [], "system_instruction": "", "user_instruction": ""},
        "policy": {"max_tokens": 64},
    }

    body = provider._build_deepseek_request(request)

    assert body["model"] == "pinned-model"
    assert body["reasoning_effort"] == "high"
    assert body["response_format"] == {"type": "json_object"}


@pytest.mark.parametrize("variant", ["compact", "legacy", "conflict"])
def test_deepseek_v4_binds_compact_reply_to_the_frozen_request(monkeypatch, variant):
    job, proposal = job_and_proposal()
    job = job.model_copy(update={
        "deep_model": model_config("deep", model_ref="deepseek-v4-pro", effort="high"),
    })
    turn = final_turn(job, proposal.model_dump(mode="json")).model_dump(mode="json")
    for field in ("job_id", "actor_id", "source_refs", "base_read_set", "read_set_digest"):
        del turn["proposal"][field]
    if variant == "conflict":
        turn["proposal"]["actor_id"] = "other"
    sent = []

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps({
                "model": "deepseek-v4-pro",
                "usage": {
                    "completion_tokens": 70,
                    "completion_tokens_details": {"reasoning_tokens": 17},
                },
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(turn)}}],
            }).encode()

    def urlopen(request, **_kwargs):
        sent.append(json.loads(request.data))
        return Response()

    monkeypatch.setattr("app.character_agent.gateway.model_provider.urlopen", urlopen)
    gateway = CharacterModelGateway(provider=CharacterModelProvider(
        provider_kind="deepseek", endpoint_url="https://models.example/v1", api_key="test-key",
    ))
    request = gateway.prepare_deep_cognition_request(job, model_role="deep", round_history=())
    if variant == "legacy":
        request["context"].pop("deepseek_v4_compact", None)
    frozen = gateway.freeze_prepared_request(request)
    if variant != "compact":
        with pytest.raises(ValueError):
            gateway.complete_prepared_request(frozen)
        assert sent[0]["thinking"]["type"] == ("disabled" if variant == "legacy" else "enabled")
        return
    result = gateway.complete_prepared_request(frozen)
    assert sent[0]["thinking"] == {"type": "enabled"}
    assert result["model_evidence"]["usage_reasoning_tokens"] == 17
    assert result["model_evidence"]["actual_reasoning_effort"] is None
    assert job.read_set_digest not in sent[0]["messages"][1]["content"]
    assert '"proposition_key"' in sent[0]["messages"][0]["content"]
    from app.character_agent.models.knowledge_state import KnowledgeState

    states = ", ".join(state.value for state in KnowledgeState)
    assert f"Allowed belief states: {states}." in sent[0]["messages"][0]["content"]
    assert result["turn"]["proposal"]["base_read_set"] == job.base_read_set
    assert result["turn"]["proposal"]["interpretation"]["belief_deltas"]


def test_gateway_keeps_provider_reported_usage_separate_from_model_output(monkeypatch):
    payload = job_payload()
    payload["ordinary_model"] = model_config("ordinary", effort="low").model_dump()
    payload["deep_model"] = model_config("deep", effort="high").model_dump()
    payload["ordinary_model"]["provider_kind"] = "openai_compatible"
    payload["deep_model"]["provider_kind"] = "openai_compatible"
    job = DeepCognitionJob.model_validate(payload)
    turn = {
        "job_id": job.job_id,
        "actor_id": job.actor_id,
        "round_id": "deep-job-1:round:0",
        "model_role": "ordinary",
        "status": "partial",
        "analysis_summary": "Compare the latest route evidence.",
    }

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        @staticmethod
        def read():
            return json.dumps({
                "model": "provider-reported-model",
                "usage": {"completion_tokens": 73},
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(turn)}}],
            }).encode()

    monkeypatch.setattr("app.character_agent.gateway.model_provider.urlopen", lambda *_args, **_kwargs: Response())
    provider = CharacterModelProvider(
        provider_kind="openai_compatible",
        endpoint_url="https://models.example/v1",
        api_key="test-key",
        model_name="default-model",
    )
    gateway = CharacterModelGateway(provider=provider)
    request = gateway.prepare_deep_cognition_request(job, model_role="ordinary", round_history=())

    result = gateway.complete_prepared_request(gateway.freeze_prepared_request(request))

    evidence = result["model_evidence"]
    assert evidence["usage_output_tokens"] == 73
    assert evidence["actual_model_ref"] == "provider-reported-model"
    assert evidence["actual_reasoning_effort"] is None

@pytest.mark.parametrize("role", ["ordinary", "deep"])
def test_deep_prompt_sends_frozen_evidence_once_and_keeps_the_original_job(role):
    job = DeepCognitionJob.model_validate(job_payload())
    gateway = CharacterModelGateway()
    request = gateway.prepare_deep_cognition_request(job, model_role=role, round_history=())
    prompt_context = json.loads(request["prompt"]["user_instruction"])
    frozen = json.loads(job.frozen_context_json)
    assert prompt_context["evidence"] == frozen["evidence"]
    assert "frozen_context_json" not in prompt_context["job"]
    assert prompt_context["job"]["base_read_set"] == job.base_read_set
    assert request["context"]["job"]["frozen_context_json"] == job.frozen_context_json


def test_ordinary_deep_workflow_prompt_only_advertises_partial_outputs():
    job = DeepCognitionJob.model_validate(job_payload())
    gateway = CharacterModelGateway()

    ordinary = gateway.prepare_deep_cognition_request(
        job, model_role="ordinary", round_history=(),
    )["prompt"]
    instruction = ordinary["system_instruction"]
    assert "share_info_draft" not in instruction
    assert "Output schema:" not in instruction
    assert 'status "partial"' in instruction
    assert "proposal null" in instruction
    assert "Each tool call has call_id, tool_id and arguments" in instruction
    assert {"job_id", "actor_id", "round_id"} <= set(ordinary["required_output_keys"])

    deep = gateway.prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )["prompt"]["system_instruction"]
    assert "DeepCognitionProposal" in deep
    assert "share_info_draft" in deep


def test_deep_prompt_requires_complete_cognition_proposal_not_one_action():
    job = DeepCognitionJob.model_validate(job_payload())
    instruction = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )["prompt"]["system_instruction"]

    assert "proposal must be a complete DeepCognitionProposal" in instruction
    assert "hypothesis_comparison" in instruction
    assert "interpretation" in instruction
    assert "active_goal_frame" in instruction
    assert "strategy_reassessment" in instruction
    assert "action_proposals may be empty" in instruction
    assert "For status final, proposal must be a non-null complete DeepCognitionProposal object." in instruction
    assert "For status partial, proposal must be null." in instruction
    assert "Copy proposal job_id, actor_id, source_refs, base_read_set and read_set_digest from the job." in instruction
    assert "Include proposal_id, evidence_refs, hypothesis_comparison, interpretation, active_goal_frame" in instruction
    assert "at least two distinct hypotheses" in instruction
    assert "Do not return partial only because one assessment domain lacks evidence" in instruction
    assert "Mark unsupported hypotheses uncertain and omit unsupported subjective assessments." in instruction
    assert "A recorded failure domain does not by itself exclude other possible causes." in instruction
    assert "Distinguish the observed outcome from inferred causes; cite separate evidence before ruling alternatives out." in instruction
    assert "When primary_goal matches a goal_portfolio entry, keep their urgency values consistent." in instruction
    assert "Only emit interpretation.social_deltas for an entity_id with a frozen relationship-context card" in instruction
    assert "include the owner's social_memory:<actor_id>:<entity_id> record, with target_count greater than zero" in instruction
    assert "A structured actor target in a single observation identifies the person but does not establish a numeric relationship baseline." in instruction
    assert "Without prior relationship context, keep any supported relationship assessment subjective and omit numeric social_deltas." in instruction


def test_compact_deep_prompt_includes_full_proposal_schema_without_action_capabilities():
    payload = job_payload()
    payload["deep_model"] = model_config("deep", model_ref="deepseek-v4-pro", effort="high")
    context = json.loads(payload["frozen_context_json"])
    context["action_capability_projection"] = None
    payload["frozen_context_json"] = json.dumps(context)
    job = DeepCognitionJob.model_validate(payload)
    instruction = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=(),
    )["prompt"]["system_instruction"]

    assert '"action_proposals":{' in instruction
    assert "No action capability projection is available. Return action_proposals as an empty array." in instruction


@pytest.mark.parametrize("role", ["ordinary", "deep"])
def test_deep_prompt_spells_out_only_the_job_tools_and_their_argument_shapes(role):
    payload = job_payload()
    payload["allowed_tools"] = ("read_frozen_evidence",)
    job = DeepCognitionJob.model_validate(payload)
    gateway = CharacterModelGateway()

    instruction = gateway.prepare_deep_cognition_request(
        job, model_role=role, round_history=(),
    )["prompt"]["system_instruction"]
    assert 'read_frozen_evidence arguments: {"evidence_ref":"<source ref>"}' in instruction
    assert "read_frozen_goal_history arguments:" not in instruction

    history_job = job.model_copy(update={"allowed_tools": ("read_frozen_goal_history",)})
    instruction = gateway.prepare_deep_cognition_request(
        history_job, model_role=role, round_history=(),
    )["prompt"]["system_instruction"]
    assert "read_frozen_goal_history arguments: {}" in instruction
    assert "read_frozen_evidence arguments:" not in instruction

    no_tools = job.model_copy(update={"allowed_tools": ()})
    instruction = gateway.prepare_deep_cognition_request(
        no_tools, model_role=role, round_history=(),
    )["prompt"]["system_instruction"]
    assert "Use an empty tool_calls array" in instruction
    assert "read_frozen_evidence arguments:" not in instruction


def test_last_deep_round_does_not_solicit_another_tool_round():
    payload = job_payload()
    payload["budget"] = DeepCognitionBudget(max_model_calls=2, max_tool_calls=2, max_output_tokens=1200)
    job = DeepCognitionJob.model_validate(payload)
    request = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=({
            "model_role": "ordinary", "model_evidence": {"usage_output_tokens": 100},
        },),
    )
    instruction = request["prompt"]["system_instruction"]
    assert "Use an empty tool_calls array" in instruction
    assert "request an available read-only tool" not in instruction
    assert request["context"]["job"]["allowed_tools"] == list(job.allowed_tools)


@pytest.mark.parametrize("remaining_tools", [0, 1])
def test_deep_prompt_respects_remaining_tool_budget(remaining_tools):
    payload = job_payload()
    payload["budget"] = DeepCognitionBudget(max_model_calls=4, max_tool_calls=1, max_output_tokens=1200)
    job = DeepCognitionJob.model_validate(payload)
    history = ({
        "model_role": "ordinary",
        "model_evidence": {"usage_output_tokens": 100},
        "tool_results": [{"call_id": "first"}] if remaining_tools == 0 else [],
    },)
    instruction = CharacterModelGateway().prepare_deep_cognition_request(
        job, model_role="deep", round_history=history,
    )["prompt"]["system_instruction"]
    if remaining_tools == 0:
        assert "Use an empty tool_calls array." in instruction
        assert "Allowed tools and exact argument shapes" not in instruction
    else:
        assert "At most 1 tool call(s) remain." in instruction
