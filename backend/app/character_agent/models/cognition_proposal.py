from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CognitionProposal(BaseModel):
    """不可变的 L2 结果提案；接纳权仍归 Character cognition owner。"""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[1] = 1
    proposal_id: str
    actor_id: str
    source_refs: tuple[str, ...]
    producer: Literal["l2_reasoner", "deep_model"]
    task_class: Literal["l2_full", "deep_reasoning"]
    model_ref: str | None = None
    base_read_set: dict[str, str]
    read_set_digest: str
    created_at: float
    expires_at: float
    cancel_generation: int = Field(default=0, ge=0)
    interpretation: dict[str, Any]

    @field_validator("proposal_id", "actor_id", "read_set_digest")
    @classmethod
    def require_identity(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("cognition_proposal_identity_invalid")
        return value

    @field_validator("source_refs")
    @classmethod
    def require_sources(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or any(not item.strip() for item in value):
            raise ValueError("cognition_proposal_sources_invalid")
        if len(set(value)) != len(value):
            raise ValueError("cognition_proposal_sources_invalid")
        return value

    @model_validator(mode="after")
    def validate_contract(self) -> "CognitionProposal":
        if not self.base_read_set or any(not key or not value for key, value in self.base_read_set.items()):
            raise ValueError("cognition_proposal_read_set_invalid")
        expected = hashlib.sha256(json.dumps(
            self.base_read_set, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")).hexdigest()
        if expected != self.read_set_digest:
            raise ValueError("cognition_proposal_read_set_digest_mismatch")
        if (not math.isfinite(self.created_at) or not math.isfinite(self.expires_at)
                or self.created_at >= self.expires_at):
            raise ValueError("cognition_proposal_interval_invalid")
        if self.model_ref is not None and not self.model_ref.strip():
            raise ValueError("cognition_proposal_model_ref_invalid")
        return self


__all__ = ["CognitionProposal"]
