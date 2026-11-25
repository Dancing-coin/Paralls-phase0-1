"""Frozen input boundary for one Laya decision request."""

from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


SEMANTIC_STATE_FIELDS = frozenset({
    "event",
    "interpretation",
    "snapshot",
    "effective_profile_summary",
    "active_goal_tags",
    "active_goal_frame",
    "current_goal_state",
    "memory",
    "semantic_cards",
    "need_tension_state",
    "dynamic_state",
    "committed_affect",
    "supervision_state",
    "background_agenda_state",
    "unresolved_tensions",
    "committed_cognition",
})


class CandidateAdmissionEvidence(BaseModel):
    """Host-authored evidence used to bound an action under weak cognition."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    candidate_id: str = Field(min_length=1)
    risk_level: Literal["unknown", "low", "high"] = "unknown"
    reversible: bool | None = None
    preserves_commitment: bool | None = None
    contract_ref: str | None = None
    contract_version: Literal["action-admission.v1"] | None = None
    action_definition_revision: str | None = None
    candidate_revision_pins: dict[str, int] = Field(default_factory=dict)
    expires_at: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def require_contract_for_admission_evidence(self) -> "CandidateAdmissionEvidence":
        needs_contract = (
            self.risk_level == "low"
            or self.reversible is True
            or self.preserves_commitment is True
        )
        if needs_contract and not self.has_versioned_contract:
            raise ValueError("versioned host admission contract is required for action admission evidence")
        return self

    @property
    def has_versioned_contract(self) -> bool:
        return bool(
            self.contract_ref
            and self.contract_version == "action-admission.v1"
            and self.action_definition_revision
            and self.candidate_revision_pins
            and self.expires_at is not None
        )

    def validate_for(
        self,
        *,
        candidate_id: str,
        action_definition_revision: str | None,
        candidate_revision_pins: Mapping[str, int],
        now_ts: int,
    ) -> bool:
        return bool(
            self.has_versioned_contract
            and self.candidate_id == candidate_id
            and self.action_definition_revision == action_definition_revision
            and all(
                candidate_revision_pins.get(key) == revision
                for key, revision in self.candidate_revision_pins.items()
            )
            and now_ts < self.expires_at
        )


class LayaMeasurementEvidence(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)

    input_received_monotonic_ns: int | None = Field(default=None, ge=0)
    decision_ready_monotonic_ns: int | None = Field(default=None, ge=0)
    l4_accepted_monotonic_ns: int | None = Field(default=None, ge=0)
    commitment_started_monotonic_ns: int | None = Field(default=None, ge=0)
    queue_wait_ms: float | None = Field(default=None, ge=0)
    local_queue_wait_ms: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_lifecycle_order(self) -> "LayaMeasurementEvidence":
        received = self.input_received_monotonic_ns
        ready = self.decision_ready_monotonic_ns
        accepted = self.l4_accepted_monotonic_ns
        started = self.commitment_started_monotonic_ns
        if received is not None and ready is not None and ready < received:
            raise ValueError("Laya decision-ready time precedes input receipt")
        if ready is not None and accepted is not None and accepted < ready:
            raise ValueError("L4 acceptance precedes Laya decision readiness")
        if accepted is not None and started is not None and started < accepted:
            raise ValueError("commitment starts before L4 acceptance")
        return self


class LayaEvidence(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)

    measurement: LayaMeasurementEvidence | None = None


class DecisionContext(BaseModel):
    """Immutable semantic input plus the revisions that identify its source."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str = Field(min_length=1)
    turn_id: str = Field(min_length=1)
    quality_status: Literal["unverified", "passed", "failed"] = "unverified"
    quality_failure_disposition: Literal["preserve_commitment_and_local_reaction"] = (
        "preserve_commitment_and_local_reaction"
    )
    source_event_refs: tuple[str, ...] = ()
    committed_cognition_revision: str | None = None
    goal_revision: str | None = None
    commitment_revision: str | None = None
    input_revision_pins_json: str
    memory_revision_pins_json: str
    policy_revision_pin: str | None = None
    snapshot_revision_pin: int | None = Field(default=None, ge=0)
    profile_revision_pin: str | None = None
    dynamic_revision_pin: str | None = None
    attention_revision_pin: str | None = None
    visible_evidence_json: str
    available_actions: tuple[str, ...] = ()
    semantic_state_json: str
    semantic_state_digest: str

    @property
    def permits_tactical_change(self) -> bool:
        return self.quality_status == "passed"

    def assess_action_admission(
        self,
        candidate: CandidateAdmissionEvidence,
        *,
        current_commitment_candidate_id: str | None = None,
        action_definition_revision: str | None = None,
        candidate_revision_pins: Mapping[str, int] | None = None,
        now_ts: int | None = None,
    ) -> Literal["admit", "admit_limited", "preserve_commitment", "reject"]:
        """Apply the quality fallback using host evidence, never action names."""
        candidate_id = candidate.candidate_id
        if candidate_id not in self.available_actions:
            return "reject"
        if self.quality_status == "passed":
            return "admit"

        if (
            candidate_revision_pins is None
            or now_ts is None
            or not candidate.validate_for(
                candidate_id=candidate_id,
                action_definition_revision=action_definition_revision,
                candidate_revision_pins=candidate_revision_pins,
                now_ts=now_ts,
            )
        ):
            return "preserve_commitment" if current_commitment_candidate_id else "reject"

        has_commitment = bool(current_commitment_candidate_id or self.commitment_revision)
        preserves_commitment = candidate.preserves_commitment is True
        if has_commitment and candidate_id != current_commitment_candidate_id and not preserves_commitment:
            return "preserve_commitment"
        if candidate.risk_level == "low" and candidate.reversible is True:
            return "admit_limited"
        return "preserve_commitment" if has_commitment else "reject"

    @field_validator("source_event_refs", "available_actions", mode="before")
    @classmethod
    def freeze_sequences(cls, value: object) -> tuple[str, ...]:
        return tuple(str(item) for item in (value or ()))

    @classmethod
    def freeze(
        cls,
        *,
        actor_id: str,
        turn_id: str,
        source_event_refs: tuple[str, ...] | list[str],
        input_revision_pins: dict[str, int],
        memory_revision_pins: dict[str, int] | None = None,
        visible_evidence: dict[str, Any],
        available_actions: tuple[str, ...] | list[str],
        semantic_state: dict[str, Any],
        quality_status: Literal["unverified", "passed", "failed"] = "unverified",
        committed_cognition_revision: str | None = None,
        goal_revision: str | None = None,
        commitment_revision: str | None = None,
        policy_revision_pin: str | None = None,
        snapshot_revision_pin: int | None = None,
        profile_revision_pin: str | None = None,
        dynamic_revision_pin: str | None = None,
        attention_revision_pin: str | None = None,
    ) -> "DecisionContext":
        unsupported_fields = set(semantic_state) - SEMANTIC_STATE_FIELDS
        if unsupported_fields:
            raise ValueError(
                "unsupported semantic state fields: " + ", ".join(sorted(unsupported_fields))
            )
        state_json = _canonical_json(semantic_state)
        return cls(
            actor_id=actor_id,
            turn_id=turn_id,
            quality_status=quality_status,
            source_event_refs=tuple(source_event_refs),
            committed_cognition_revision=committed_cognition_revision,
            goal_revision=goal_revision,
            commitment_revision=commitment_revision,
            input_revision_pins_json=_canonical_json(input_revision_pins),
            memory_revision_pins_json=_canonical_json(memory_revision_pins or {}),
            policy_revision_pin=policy_revision_pin,
            snapshot_revision_pin=snapshot_revision_pin,
            profile_revision_pin=profile_revision_pin,
            dynamic_revision_pin=dynamic_revision_pin,
            attention_revision_pin=attention_revision_pin,
            visible_evidence_json=_canonical_json(visible_evidence),
            available_actions=tuple(available_actions),
            semantic_state_json=state_json,
            semantic_state_digest=sha256(state_json.encode("utf-8")).hexdigest(),
        )

    def project_laya_state(self) -> dict[str, Any]:
        """Return a fresh semantic payload; revision/authority pins stay host-side."""
        state = json.loads(self.semantic_state_json)
        self.validate_semantic_state(state)
        return state

    @staticmethod
    def validate_semantic_state(state: Mapping[str, Any]) -> None:
        unsupported_fields = set(state) - SEMANTIC_STATE_FIELDS
        if unsupported_fields:
            raise ValueError(
                "unsupported semantic state fields: " + ", ".join(sorted(unsupported_fields))
            )


def build_decision_context(**values: Any) -> DecisionContext:
    """Freeze the semantic projection and only the revision pins actually supplied."""
    return DecisionContext.freeze(**values)


def project_laya_state(context: DecisionContext) -> dict[str, Any]:
    return context.project_laya_state()


def content_revision(value: Any) -> str:
    encoded = _canonical_json(value).encode("utf-8")
    return "sha256:" + sha256(encoded).hexdigest()


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


__all__ = [
    "CandidateAdmissionEvidence",
    "DecisionContext",
    "SEMANTIC_STATE_FIELDS",
    "build_decision_context",
    "content_revision",
    "project_laya_state",
]
