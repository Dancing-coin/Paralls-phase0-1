from __future__ import annotations

import math
from typing import Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SpeechRevisionPin(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    revision_ref: str = Field(min_length=1)
    revision: int = Field(ge=0)


class ShareInfoContentProposal(BaseModel):
    """Source-pinned share content awaiting L4 evidence and audience validation."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    proposal_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    target_actor_id: str = Field(min_length=1)
    producer: Literal["ordinary_model", "deep_model"]
    task_ref: str = Field(min_length=1)
    model_ref: str | None = None
    text: str = Field(min_length=1)
    claim_kind: Literal["perceived_fact", "committed_memory", "inference"]
    source_refs: tuple[str, ...]
    recipient_relevance_refs: tuple[str, ...]
    revision_pins: tuple[SpeechRevisionPin, ...]
    created_at_monotonic: float
    expires_at_monotonic: float

    @field_validator("proposal_id", "actor_id", "target_actor_id", "task_ref", "text")
    @classmethod
    def require_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("share_info_proposal_identity_invalid")
        return value

    @field_validator("source_refs", "recipient_relevance_refs")
    @classmethod
    def require_unique_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or any(not ref.strip() for ref in value) or len(set(value)) != len(value):
            raise ValueError("share_info_proposal_refs_invalid")
        return value

    @field_validator("revision_pins")
    @classmethod
    def require_unique_revision_refs(
        cls, value: tuple[SpeechRevisionPin, ...]
    ) -> tuple[SpeechRevisionPin, ...]:
        refs = tuple(pin.revision_ref for pin in value)
        if not refs or len(set(refs)) != len(refs):
            raise ValueError("share_info_proposal_revision_pins_invalid")
        return value

    @field_validator("model_ref")
    @classmethod
    def validate_model_ref(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("share_info_proposal_model_ref_invalid")
        return value

    @model_validator(mode="after")
    def validate_interval_and_pins(self) -> "ShareInfoContentProposal":
        if (not math.isfinite(self.created_at_monotonic)
                or not math.isfinite(self.expires_at_monotonic)
                or self.created_at_monotonic >= self.expires_at_monotonic):
            raise ValueError("share_info_proposal_interval_invalid")
        return self

    def validate_for(
        self,
        *,
        actor_id: str,
        target_actor_id: str,
        now_monotonic: float,
        available_source_refs: set[str] | frozenset[str],
        available_recipient_relevance_refs: set[str] | frozenset[str],
        current_revision_pins: Mapping[str, int],
    ) -> str | None:
        if self.actor_id != actor_id or self.target_actor_id != target_actor_id:
            return "share_info_target_mismatch"
        if not math.isfinite(now_monotonic) or now_monotonic < self.created_at_monotonic:
            return "share_info_proposal_not_current"
        if now_monotonic >= self.expires_at_monotonic:
            return "share_info_proposal_expired"
        if not set(self.source_refs).issubset(available_source_refs):
            return "source_evidence_unavailable"
        if not set(self.recipient_relevance_refs).issubset(available_recipient_relevance_refs):
            return "recipient_relevance_unavailable"
        proposal_pins = {
            pin.revision_ref: pin.revision for pin in self.revision_pins
        }
        if proposal_pins != dict(current_revision_pins):
            return "share_info_revision_stale"
        return None


__all__ = ["ShareInfoContentProposal", "SpeechRevisionPin"]
