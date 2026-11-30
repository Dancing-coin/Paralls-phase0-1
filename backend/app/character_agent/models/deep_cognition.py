from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer, model_validator

from app.character_agent.models.action_capability import (
    ActionCapabilityProjection,
    CompositeActionPlan,
    validate_composite_action_plan,
)
from app.character_agent.models.goal_runtime import CharacterActiveGoalFrame
from app.models.character_agent_runtime import CharacterInterpretation


_READ_ONLY_TOOLS = frozenset({"read_frozen_evidence", "read_frozen_goal_history"})
_GENERATIVE_PROVIDERS = frozenset({"deepseek", "qwen", "seed_doubao", "openai_compatible"})
DEEP_COGNITION_CONTRACT = "deep_cognition:v1"


def _digest(value: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


class DeepModelConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    role: Literal["ordinary", "deep"]
    provider_kind: str
    model_ref: str | None = None
    reasoning_effort: str | None = None

    @field_validator("provider_kind")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        if value not in _GENERATIVE_PROVIDERS:
            raise ValueError("deep_model_provider_unsupported")
        return value

    @field_validator("model_ref", "reasoning_effort")
    @classmethod
    def validate_optional_identity(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("deep_model_configuration_invalid")
        return value


class DeepCognitionBudget(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    max_model_calls: int = Field(ge=1)
    max_tool_calls: int = Field(ge=0)
    max_output_tokens: int = Field(ge=1)


class DeepReadOnlyToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    call_id: str = Field(min_length=1)
    tool_id: str = Field(min_length=1)
    arguments: dict[str, Any]

    def validate_for(self, allowed_tools: tuple[str, ...]) -> "DeepReadOnlyToolCall":
        if self.tool_id not in _READ_ONLY_TOOLS:
            raise ValueError("tool_not_registered")
        if self.tool_id not in allowed_tools:
            raise ValueError("tool_not_allowed")
        return self


class DeepCognitionJob(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[1] = 1
    job_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    source_refs: tuple[str, ...]
    target_question: str = Field(min_length=1)
    frozen_context_json: str = Field(min_length=2)
    base_read_set: dict[str, str]
    read_set_digest: str = Field(min_length=1)
    allowed_tools: tuple[str, ...] = ()
    budget: DeepCognitionBudget
    ordinary_model: DeepModelConfiguration
    deep_model: DeepModelConfiguration
    attention_reservation_ref: str | None = None
    created_at: float
    expires_at: float
    cancel_generation: int = Field(default=0, ge=0)

    @field_validator("source_refs")
    @classmethod
    def validate_source_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or any(not ref.strip() for ref in value) or len(set(value)) != len(value):
            raise ValueError("deep_job_source_refs_invalid")
        return value

    @field_validator("allowed_tools")
    @classmethod
    def validate_allowed_tools(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("deep_job_tools_invalid")
        if any(tool not in _READ_ONLY_TOOLS for tool in value):
            raise ValueError("tool_not_registered")
        return value

    @field_validator("frozen_context_json")
    @classmethod
    def validate_frozen_context(cls, value: str) -> str:
        try:
            context = json.loads(value, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        except (ValueError, TypeError):
            raise ValueError("deep_job_context_invalid") from None
        if not isinstance(context, dict):
            raise ValueError("deep_job_context_invalid")
        return value

    @field_validator("attention_reservation_ref")
    @classmethod
    def validate_reservation_ref(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("deep_job_reservation_ref_invalid")
        return value

    @model_validator(mode="after")
    def validate_contract(self) -> "DeepCognitionJob":
        if not self.base_read_set or any(not key or not value for key, value in self.base_read_set.items()):
            raise ValueError("deep_job_read_set_invalid")
        if _digest(self.base_read_set) != self.read_set_digest:
            raise ValueError("read_set_digest_mismatch")
        if (not math.isfinite(self.created_at) or not math.isfinite(self.expires_at)
                or self.created_at >= self.expires_at):
            raise ValueError("deep_job_interval_invalid")
        if self.ordinary_model.role != "ordinary" or self.deep_model.role != "deep":
            raise ValueError("deep_job_model_roles_invalid")
        context = json.loads(self.frozen_context_json)
        if context.get("actor_id") != self.actor_id:
            raise ValueError("deep_job_context_actor_mismatch")
        context_refs = context.get("evidence_refs")
        if (not isinstance(context_refs, list)
                or any(ref not in context_refs for ref in self.source_refs)):
            raise ValueError("deep_job_context_sources_mismatch")
        return self


class DeepHypothesisComparison(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    hypothesis: str = Field(min_length=1)
    supporting_evidence_refs: tuple[str, ...] = ()
    contradicting_evidence_refs: tuple[str, ...] = ()
    disposition: Literal["retain", "reject", "uncertain"]


class DeepSubjectiveAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    domain: Literal["affect", "need", "belief", "relationship", "higher_order_belief"]
    interpretation: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_refs: tuple[str, ...]


class DeepActionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    proposal_id: str = Field(min_length=1)
    semantic_action: str = Field(min_length=1)
    capability_refs: tuple[str, ...]
    parameters: dict[str, Any] = Field(default_factory=dict)
    step_refs: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...]
    execution_authorized: Literal[False] = False
    composite_plan: CompositeActionPlan | None = None

    @model_validator(mode="after")
    def bind_composite_step_refs(self) -> "DeepActionProposal":
        if self.composite_plan is None or self.step_refs:
            return self
        return self.model_copy(update={
            "step_refs": tuple(step.step_id for step in self.composite_plan.steps),
        })

    @model_serializer(mode="wrap")
    def serialize_proposal(self, handler):
        payload = handler(self)
        if self.composite_plan is None:
            payload.pop("composite_plan", None)
        return payload


class DeepCognitionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[1] = 1
    proposal_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    source_refs: tuple[str, ...]
    base_read_set: dict[str, str]
    read_set_digest: str = Field(min_length=1)
    evidence_refs: tuple[str, ...]
    hypothesis_comparison: tuple[DeepHypothesisComparison, ...]
    subjective_assessments: tuple[DeepSubjectiveAssessment, ...] = ()
    interpretation: CharacterInterpretation
    active_goal_frame: CharacterActiveGoalFrame
    strategy_reassessment: str = Field(min_length=1)
    action_proposals: tuple[DeepActionProposal, ...] = ()

    @model_validator(mode="after")
    def validate_contract(self) -> "DeepCognitionProposal":
        if not self.source_refs or len(set(self.source_refs)) != len(self.source_refs):
            raise ValueError("deep_proposal_source_refs_invalid")
        if not self.base_read_set or _digest(self.base_read_set) != self.read_set_digest:
            raise ValueError("deep_proposal_read_set_digest_mismatch")
        allowed = set(self.source_refs)
        if any(ref not in allowed for ref in self.evidence_refs):
            raise ValueError("evidence_refs_outside_frozen_job")
        for hypothesis in self.hypothesis_comparison:
            refs = (*hypothesis.supporting_evidence_refs, *hypothesis.contradicting_evidence_refs)
            if any(ref not in allowed for ref in refs):
                raise ValueError("evidence_refs_outside_frozen_job")
        for assessment in self.subjective_assessments:
            if any(ref not in allowed for ref in assessment.evidence_refs):
                raise ValueError("evidence_refs_outside_frozen_job")
        if self.interpretation.share_info_draft is not None:
            draft_refs = (
                *self.interpretation.share_info_draft.evidence_refs,
                *self.interpretation.share_info_draft.recipient_relevance_refs,
            )
            if any(ref not in allowed for ref in draft_refs):
                raise ValueError("evidence_refs_outside_frozen_job")
        for action in self.action_proposals:
            if any(ref not in allowed for ref in action.evidence_refs):
                raise ValueError("evidence_refs_outside_frozen_job")
        if self.interpretation.actor_id != self.actor_id:
            raise ValueError("deep_proposal_actor_mismatch")
        return self

    def validate_for(self, job: DeepCognitionJob) -> "DeepCognitionProposal":
        if (self.job_id != job.job_id or self.actor_id != job.actor_id
                or self.source_refs != job.source_refs
                or self.base_read_set != job.base_read_set
                or self.read_set_digest != job.read_set_digest):
            raise ValueError("deep_proposal_job_mismatch")
        if len(self.hypothesis_comparison) < 2:
            raise ValueError("deep_hypothesis_comparison_insufficient")
        normalized_hypotheses = {
            " ".join(hypothesis.hypothesis.split()).casefold()
            for hypothesis in self.hypothesis_comparison
        }
        if len(normalized_hypotheses) < 2:
            raise ValueError("deep_hypothesis_comparison_not_distinct")
        allowed = set(job.source_refs)
        if any(ref not in allowed for ref in self.evidence_refs):
            raise ValueError("evidence_refs_outside_frozen_job")
        for hypothesis in self.hypothesis_comparison:
            if (hypothesis.disposition != "uncertain"
                    and not hypothesis.supporting_evidence_refs
                    and not hypothesis.contradicting_evidence_refs):
                raise ValueError("deep_resolved_hypothesis_evidence_required")
        if any(not item.evidence_refs for item in self.subjective_assessments):
            raise ValueError("deep_subjective_assessment_evidence_required")
        structured_relationship_targets = set()
        relationship_context_targets = set()
        context = json.loads(job.frozen_context_json)
        evidence_by_ref = context.get("evidence_by_ref")
        if isinstance(evidence_by_ref, dict):
            for evidence_ref, evidence in evidence_by_ref.items():
                if evidence_ref in allowed and isinstance(evidence, dict):
                    target_actor_id = evidence.get("target_actor_id")
                    if isinstance(target_actor_id, str) and target_actor_id.strip():
                        structured_relationship_targets.add(target_actor_id)
        goal_context = context.get("context")
        frame = goal_context.get("frame") if isinstance(goal_context, dict) else None
        if isinstance(frame, dict):
            memory_evidence = frame.get("memory_evidence")
            cards = memory_evidence.get("cards", []) if isinstance(memory_evidence, dict) else []
            if isinstance(cards, list):
                for card in cards:
                    if not isinstance(card, dict) or card.get("factor_type") != "relationship_context":
                        continue
                    card_refs = card.get("source_refs")
                    payload = card.get("payload")
                    target_actor_id = payload.get("top_target") if isinstance(payload, dict) else None
                    target_count = payload.get("target_count") if isinstance(payload, dict) else None
                    owner_memory_ref = (
                        f"social_memory:{job.actor_id}:{target_actor_id}"
                        if isinstance(target_actor_id, str) and target_actor_id.strip() else None
                    )
                    if (isinstance(card_refs, list) and card_refs
                            and all(isinstance(ref, str) and ref in allowed for ref in card_refs)
                            and owner_memory_ref in card_refs
                            and type(target_count) is int and target_count > 0):
                        relationship_context_targets.add(target_actor_id)
        if any(delta.entity_id not in structured_relationship_targets | relationship_context_targets
               for delta in self.interpretation.social_deltas):
            raise ValueError("deep_relationship_target_unavailable")
        if any(delta.entity_id not in relationship_context_targets
               for delta in self.interpretation.social_deltas):
            raise ValueError("deep_relationship_baseline_requires_context")
        if self.action_proposals:
            # Existing durable jobs have no capability field in their frozen request.
            if "action_capability_projection" in context:
                raw_projection = context["action_capability_projection"]
                if raw_projection is None:
                    raise ValueError("deep_action_capability_projection_unavailable")
                projection = ActionCapabilityProjection.model_validate(raw_projection)
                if projection.actor_id != job.actor_id:
                    raise ValueError("deep_action_capability_actor_mismatch")
                available = {
                    item.capability_ref for item in projection.available_capabilities
                    if item.activation_mode == "active"
                }
                if any(not action.capability_refs or not available.issuperset(action.capability_refs)
                       for action in self.action_proposals):
                    raise ValueError("deep_action_capability_ref_unavailable")
                for action in self.action_proposals:
                    plan = action.composite_plan
                    if plan is None:
                        continue
                    if (set(action.capability_refs) != {step.capability_ref for step in plan.steps}
                            or action.step_refs != tuple(step.step_id for step in plan.steps)):
                        raise ValueError("deep_action_composite_plan_refs_mismatch")
                    tick = context.get("action_capability_tick")
                    generation = context.get("action_cancel_generation")
                    if type(tick) is not int or type(generation) is not int or min(tick, generation) < 0:
                        raise ValueError("deep_action_composite_snapshot_missing")
                    result = validate_composite_action_plan(
                        plan, projection, now=tick, cancellation_generation=generation,
                    )
                    if not result.accepted:
                        raise ValueError("deep_action_composite_plan_invalid:" + ",".join(result.errors))
            elif any(action.composite_plan is not None for action in self.action_proposals):
                raise ValueError("deep_action_capability_projection_unavailable")
        return self


class DeepCognitionTurnResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[1] = 1
    job_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    round_id: str = Field(min_length=1)
    model_role: Literal["ordinary", "deep"]
    status: Literal["partial", "final"]
    analysis_summary: str = Field(min_length=1)
    tool_calls: tuple[DeepReadOnlyToolCall, ...] = ()
    proposal: DeepCognitionProposal | None = None

    @model_validator(mode="after")
    def validate_terminal_shape(self) -> "DeepCognitionTurnResult":
        if self.status == "final" and self.model_role != "deep":
            raise ValueError("deep_final_role_required")
        if self.status == "final" and self.tool_calls:
            raise ValueError("deep_final_tool_calls_forbidden")
        if (self.status == "final") != (self.proposal is not None):
            raise ValueError("deep_turn_proposal_status_mismatch")
        return self

    def validate_for(self, job: DeepCognitionJob) -> "DeepCognitionTurnResult":
        if self.job_id != job.job_id or self.actor_id != job.actor_id:
            raise ValueError("deep_turn_job_mismatch")
        call_ids = [call.call_id for call in self.tool_calls]
        if len(call_ids) != len(set(call_ids)):
            raise ValueError("deep_tool_call_id_duplicate")
        for tool_call in self.tool_calls:
            tool_call.validate_for(job.allowed_tools)
        if self.proposal is not None:
            self.proposal.validate_for(job)
        return self


class DeepModelCallEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    role: Literal["ordinary", "deep"]
    requested_provider_kind: str
    requested_model_ref: str
    requested_reasoning_effort: str
    call_provider_kind: str
    submitted_model_ref: str
    transport_succeeded: bool
    actual_model_ref: str | None = None
    actual_reasoning_effort: str | None = None
    usage_output_tokens: int | None = Field(default=None, ge=0)
    usage_reasoning_tokens: int | None = Field(default=None, ge=0)


__all__ = [
    "DeepActionProposal",
    "DeepCognitionBudget",
    "DeepCognitionJob",
    "DeepCognitionProposal",
    "DeepCognitionTurnResult",
    "DeepHypothesisComparison",
    "DeepModelConfiguration",
    "DeepModelCallEvidence",
    "DeepReadOnlyToolCall",
    "DeepSubjectiveAssessment",
    "DEEP_COGNITION_CONTRACT",
]
