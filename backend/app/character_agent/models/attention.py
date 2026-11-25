from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CognitiveResourceProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str
    revision: str
    fluid_reasoning: float | None = None
    attention_capacity: float | None = None
    max_concurrent_tasks: int | None = None
    base_recovery_rate: float | None = None
    recovery_policy_ref: str | None = None
    task_cost_tendencies: dict[str, float | None] | None = None
    experience_evidence_refs: tuple[str, ...] | None = None

    @model_validator(mode="after")
    def validate_resource_values(self) -> "CognitiveResourceProfile":
        if not self.actor_id.strip() or not self.revision.strip():
            raise ValueError("cognitive_resource_profile_invalid")
        for value in (self.fluid_reasoning, self.attention_capacity, self.base_recovery_rate):
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError("cognitive_resource_profile_invalid")
        if self.attention_capacity == 0 or self.base_recovery_rate == 0:
            raise ValueError("cognitive_resource_profile_invalid")
        if self.max_concurrent_tasks is not None and self.max_concurrent_tasks < 1:
            raise ValueError("cognitive_resource_profile_invalid")
        if self.base_recovery_rate is not None and not self.recovery_policy_ref:
            raise ValueError("cognitive_resource_profile_invalid")
        if self.recovery_policy_ref is not None and not self.recovery_policy_ref.strip():
            raise ValueError("cognitive_resource_profile_invalid")
        if self.task_cost_tendencies is not None and any(
            not task_class.strip()
            or value is not None and (not math.isfinite(value) or value <= 0)
            for task_class, value in self.task_cost_tendencies.items()
        ):
            raise ValueError("cognitive_resource_profile_invalid")
        return self


class AttentionReservation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str
    job_id: str
    receipt_id: str
    source_ref: str
    task_class: str
    profile_revision: str
    policy_revision: str
    revision: int = Field(default=1, ge=1)
    status: Literal["admitted", "admitted_test_only", "partial", "completed", "cancelled", "expired", "failed", "stale"]
    test_only: bool
    cost_status: Literal["unknown", "authored_policy"] = "unknown"
    capacity_status: Literal["unknown", "authored_policy"] = "unknown"
    energy_status: Literal["unknown", "authored_policy"] = "unknown"
    reserved_cost: float | None = None
    spent_cost: float | None = None
    released_cost: float | None = None
    priority: str
    effort: str
    expires_at: int | float
    cancel_generation: int = Field(default=0, ge=0)
    work_receipt_ref: str | None = None


class AttentionResourcePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_revision: str
    capacity: float = Field(gt=0)
    max_concurrent_tasks: int = Field(ge=1)
    recovery_units_per_minute: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_identity(self) -> "AttentionResourcePolicy":
        if not self.policy_revision.strip():
            raise ValueError("attention_resource_policy_invalid")
        if not math.isfinite(self.capacity) or not math.isfinite(self.recovery_units_per_minute):
            raise ValueError("attention_resource_policy_invalid")
        return self


class RecoveryRateModifier(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str
    source_ref: str
    effect_ref: str
    revision: str
    multiplier: float
    effective_from: int | float
    effective_until: int | float | None = None

    @field_validator("multiplier")
    @classmethod
    def validate_multiplier(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError("recovery_rate_modifier_invalid")
        return value

    @model_validator(mode="after")
    def validate_interval(self) -> "RecoveryRateModifier":
        if any(not value.strip() for value in (
            self.actor_id, self.source_ref, self.effect_ref, self.revision
        )):
            raise ValueError("recovery_rate_modifier_identity_invalid")
        if (not math.isfinite(self.effective_from)
                or (self.effective_until is not None
                    and (not math.isfinite(self.effective_until)
                         or self.effective_until <= self.effective_from))):
            raise ValueError("recovery_rate_modifier_invalid")
        return self


class AttentionLedgerSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: str
    revision: int = Field(ge=0)
    recovery_revision: int = Field(default=0, ge=0)
    energy: float | None = None
    capacity: float | None = None
    ambient_load: float | None = None
    energy_status: Literal["unknown", "available", "overloaded"] = "unknown"
    capacity_status: Literal["unknown", "available", "overloaded"] = "unknown"
    ambient_load_status: Literal["unknown", "clear", "overloaded"] = "unknown"
    task_slots: int | None = None
    effective_recovery_multiplier: float | None = None
    active_reservation_count: int = Field(default=0, ge=0)
    ambient_load_refs: tuple[str, ...] = ()
    overload: Literal["unknown", "energy", "capacity", "ambient"] = "unknown"


__all__ = [
    "AttentionLedgerSnapshot",
    "AttentionReservation",
    "AttentionResourcePolicy",
    "CognitiveResourceProfile",
    "RecoveryRateModifier",
]
