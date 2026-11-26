from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.character_agent.models.action_capability import CompositeActionPlan
from app.character_agent.models.decision_context import LayaEvidence

from app.character_agent.models.cognition_delta import (
    CharacterBeliefDelta,
    CharacterDynamicStateDelta,
    CharacterHigherOrderDelta,
    CharacterSocialDelta,
)
from app.character_agent.models.goal_runtime import CharacterActiveGoalFrame, CharacterGoalHint

CHARACTER_ACTOR_AUTONOMY_MODES = (
    "human_controlled",
    "agent_controlled",
    "idle_autonomous",
    "away_conservative_takeover",
    "scripted_test",
)

CHARACTER_AGENT_CONTROL_MODES = (
    "agent_full_auto",
    "player_priority_assisted",
    "away_conservative_takeover",
    "scripted_override",
)

SHARED_CHARACTER_COMMANDS = (
    "look_at",
    "go_to",
    "approach",
    "observe",
    "interact",
    "speak",
)


class CharacterPrivateWorldSnapshot(BaseModel):
    visible_target_refs: list[str] = Field(default_factory=list)
    visible_target_sources: dict[str, list[str]] = Field(default_factory=dict)
    target_catalog: list[dict[str, object]] = Field(default_factory=list)
    local_coordination_signals: list[dict[str, object]] = Field(default_factory=list)
    actor_id: str
    room_id: str
    scene_id: str
    zone_id: str
    producer_ts: int
    visible_entities: list[str] = Field(default_factory=list)
    audible_entities: list[str] = Field(default_factory=list)
    olfactory_entities: list[str] = Field(default_factory=list)
    thermal_entities: list[str] = Field(default_factory=list)
    tactile_entities: list[str] = Field(default_factory=list)
    unresolved_signals: list[str] = Field(default_factory=list)
    active_anomalies: list[str] = Field(default_factory=list)
    attention_targets: list[str] = Field(default_factory=list)
    current_attention_targets: list[str] = Field(default_factory=list)
    short_horizon_social_presence: list[str] = Field(default_factory=list)
    local_spatial_confidence_map: dict[str, float] = Field(default_factory=dict)
    recent_world_changes: list[str] = Field(default_factory=list)
    recent_constraint_results: list[str] = Field(default_factory=list)
    recent_perception_identity: dict[str, object] = Field(default_factory=dict)
    recent_perception_source_lineage: list[str] = Field(default_factory=list)
    body_state_hints: list[str] = Field(default_factory=list)
    last_siming_catalyst: str | None = None
    vigilance_level: str = "baseline"
    distraction_level: str = "baseline"
    bias_tags: list[str] = Field(default_factory=list)
    partial_observations: list[str] = Field(default_factory=list)
    distorted_details: list[str] = Field(default_factory=list)
    missed_details: list[str] = Field(default_factory=list)
    salience_tags: list[str] = Field(default_factory=list)
    evidence_tags: list[str] = Field(default_factory=list)
    capability_tags: list[str] = Field(default_factory=list)
    affordance_tags: list[str] = Field(default_factory=list)
    attention_pressure: float = Field(default=0.0, ge=0.0, le=1.0)
    clarity_score: float = 1.0
    certainty_score: float = 1.0
    updated_at: int


class CharacterSpeechContentDraft(BaseModel):
    """Model-authored content whose evidence is checked by the host before use."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    text: str = Field(min_length=1)
    claim_kind: Literal["perceived_fact", "committed_memory", "inference"]
    evidence_refs: tuple[str, ...]
    recipient_relevance_refs: tuple[str, ...]
    frozen_evidence_refs: tuple[str, ...] = ()
    producer: Literal["ordinary_model", "deep_model"] = "ordinary_model"
    producer_task_ref: str | None = None
    model_ref: str | None = None

    @field_validator("evidence_refs", "recipient_relevance_refs", mode="before")
    @classmethod
    def tuple_from_json_sequence(cls, value: object) -> object:
        if isinstance(value, list):
            return tuple(value)
        return value

    @field_validator("frozen_evidence_refs", mode="before")
    @classmethod
    def tuple_from_frozen_evidence_sequence(cls, value: object) -> object:
        if isinstance(value, list):
            return tuple(value)
        return value

    @field_validator("text")
    @classmethod
    def require_nonblank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("speech_draft_text_invalid")
        return value

    @field_validator("evidence_refs")
    @classmethod
    def require_unique_evidence_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or any(not ref.strip() for ref in value) or len(set(value)) != len(value):
            raise ValueError("speech_draft_evidence_refs_invalid")
        return value

    @field_validator("recipient_relevance_refs")
    @classmethod
    def require_unique_relevance_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or any(not ref.strip() for ref in value) or len(set(value)) != len(value):
            raise ValueError("speech_draft_relevance_refs_invalid")
        return value

    @field_validator("frozen_evidence_refs")
    @classmethod
    def require_unique_frozen_evidence_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not ref.strip() for ref in value) or len(set(value)) != len(value):
            raise ValueError("speech_draft_frozen_evidence_refs_invalid")
        return value

    @field_validator("producer_task_ref", "model_ref")
    @classmethod
    def validate_producer_evidence_ref(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("speech_draft_producer_evidence_ref_invalid")
        return value


class CharacterInterpretation(BaseModel):
    actor_id: str
    interpreted_summary: str
    interpretation_type: str
    salience_score: float
    ambiguity_level: str
    risk_level: str
    opportunity_level: str
    attention_target: str | None = None
    inner_prompt_candidate: str | None = None
    belief_deltas: list[CharacterBeliefDelta] = Field(default_factory=list)
    social_deltas: list[CharacterSocialDelta] = Field(default_factory=list)
    higher_order_deltas: list[CharacterHigherOrderDelta] = Field(default_factory=list)
    dynamic_state_delta: CharacterDynamicStateDelta = Field(default_factory=CharacterDynamicStateDelta)
    goal_hints: list[CharacterGoalHint] = Field(default_factory=list)
    share_info_draft: CharacterSpeechContentDraft | None = None
    reasoning_trace_summary: str | None = None
    cognition_status: Literal["model", "continuity_floor"] = "model"
    fallback_mode: str | None = None


class CharacterIntentDecision(BaseModel):
    actor_id: str
    selected_intent: str
    persona_passed: bool
    logic_passed: bool
    gain_loss_passed: bool
    rationale: str
    primary_goal: str = ""
    long_term_goal: str = ""
    mid_term_strategy: str = ""
    immediate_goal: str = ""
    supporting_goals: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    goal_sources: list[str] = Field(default_factory=list)
    evidence_tags: list[str] = Field(default_factory=list)
    capability_tags: list[str] = Field(default_factory=list)
    affordance_tags: list[str] = Field(default_factory=list)
    constraint_tags: list[str] = Field(default_factory=list)
    urgency: Literal["low", "medium", "high"] = "low"
    active_goal_frame: CharacterActiveGoalFrame | None = None
    planning_status: Literal["model", "continuity_floor"] = "model"
    fallback_mode: str | None = None
    # Optional frozen choice from the canonical L3 choice stage.  Legacy
    # decisions omit these fields and continue through the derived bridge.
    semantic_action_id: str | None = None
    target_refs: list[str] = Field(default_factory=list)
    candidate_id: str | None = None
    candidate_digest: str | None = None
    candidate_revision_pins: dict[str, object] = Field(default_factory=dict)
    deep_action_proposal_ref: str | None = None
    deep_action_proposal_expires_at: float | None = None
    deep_base_candidate_id: str | None = None
    composite_action_plan: CompositeActionPlan | None = None
    owner_route: str = ""
    admission_status: Literal["admit", "admit_limited", "preserve_commitment", "reject"] | None = None
    admission_contract_ref: str | None = None
    commitment_revision: str | None = None
    laya_evidence: LayaEvidence | None = None


class CharacterSuggestionPacket(BaseModel):
    actor_id: str
    control_mode: Literal["player_priority_assisted"]
    producer_ts: int
    causation_id: str
    correlation_id: str
    suggestion_ref: str = ""
    source_cognition_task_ref: str | None = None
    expires_at_server_epoch_s: int | None = Field(default=None, ge=0)
    candidate_id: str | None = None
    candidate_digest: str | None = None
    candidate_revision_pins: dict[str, object] = Field(default_factory=dict)
    owner_route: str = ""
    admission_status: Literal["admit", "admit_limited", "preserve_commitment", "reject"] | None = None
    admission_contract_ref: str | None = None
    recommended_intents: list[str] = Field(default_factory=list)
    risk_notes: list[str] = Field(default_factory=list)
    primary_goal: str = ""
    long_term_goal: str = ""
    mid_term_strategy: str = ""
    supporting_goals: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    goal_sources: list[str] = Field(default_factory=list)
    urgency: Literal["low", "medium", "high"] = "low"
    transition_kind: str = ""
    transition_reason_tags: list[str] = Field(default_factory=list)
    belief_cues: list[str] = Field(default_factory=list)
    higher_order_cues: list[str] = Field(default_factory=list)
    dynamic_pressure: str = ""
    urge_vector: str = ""
    social_read: str = ""
    why_this_now: str = ""
    role_consistency_hint: str = ""
    reasoning_trace_summary: str = ""
    planning_status: Literal["model", "continuity_floor"] = "model"
    fallback_mode: str | None = None


class CharacterSuggestionDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str = Field(min_length=1)
    suggestion_ref: str = Field(min_length=1)
    decision: Literal["accepted", "rejected"]
    request_id: str = Field(min_length=1)
    candidate_id: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_candidate(self) -> "CharacterSuggestionDecision":
        if self.decision == "accepted" and self.candidate_id is None:
            raise ValueError("suggestion_candidate_required")
        if self.decision == "rejected" and self.candidate_id is not None:
            raise ValueError("suggestion_candidate_for_rejection_forbidden")
        return self


class CharacterSuggestionLifecycleReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    actor_id: str = Field(min_length=1)
    suggestion_ref: str = Field(min_length=1)
    status: Literal["pending", "accepted", "rejected", "expired", "superseded"]
    packet_digest: str = Field(min_length=1)
    created_producer_ts: int = Field(ge=0)
    expires_at_server_epoch_s: int | None = Field(default=None, ge=0)
    source_cognition_task_ref: str | None = None
    request_id: str | None = None
    accepted_candidate_id: str | None = None
    decided_at_server_epoch_s: int | None = Field(default=None, ge=0)
    reason: str = ""
    l3_revalidated: bool = False
    l4_revalidated: bool = False
    revalidated_candidate_digest: str | None = None
    revalidated_candidate_revision_pins: dict[str, object] | None = None
    execution_contract_digest: str | None = None


class CharacterGoalCommand(BaseModel):
    actor_id: str
    command_type: Literal["look_at", "go_to", "approach", "observe", "interact", "speak"]
    ttl_ms: int
    causation_id: str
    correlation_id: str
    producer_ts: int | None = None
    target_actor_id: str | None = None
    target_object_id: str | None = None
    target_environment_id: str | None = None
    target_position: list[float] | None = None
    dialogue_text: str | None = None
    role_state_hint: str | None = None
    physiology_hint: str | None = None
    # Compatibility metadata only.  New production execution is represented by
    # CharacterExecutionContract; these pins let legacy readers retain the
    # canonical identity while they are migrated behind the adapter.
    turn_id: str | None = None
    idempotency_key: str | None = None
    execution_payload: dict[str, object] | None = None


class CharacterIntentFrame(BaseModel):
    actor_id: str
    controller_source: Literal["human", "agent", "scripted"]
    ttl_ms: int
    causation_id: str
    correlation_id: str
    move_local: list[float] | None = None
    look_local: list[float] | None = None
    gait: str | None = None
    stance: str | None = None
    action: str | None = None
