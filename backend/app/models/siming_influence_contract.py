from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InfluenceKind(str, Enum):
    environment = "environment"
    visual = "visual"
    presentation = "presentation"
    impulse = "impulse"
    opportunity = "opportunity"
    fact_reveal = "fact_reveal"


class InfluenceRequest(BaseModel):
    """司命发出的统一影响请求。"""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    contract_version: int = 1
    kind: InfluenceKind
    room_id: str
    source_system: str
    initiator_id: str
    causation_id: str
    correlation_id: str
    target_refs: list[str]
    audience: str = "siming_internal"
    issued_at: int
    expires_at: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    authority_claim: str | None = None
    allowed_zones: list[str] | None = None
    max_target_count: int | None = Field(default=None, ge=0, strict=True)


class InfluenceVerdict(str, Enum):
    accepted = "accepted"
    rejected = "rejected"
    degraded = "degraded"


class InfluenceReceipt(BaseModel):
    """影响请求的校验回执。"""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    verdict: InfluenceVerdict
    accepted_target_refs: list[str] = Field(default_factory=list)
    rejected_target_refs: list[str] = Field(default_factory=list)
    reason: str | None = None
    executed_at: int | None = None


__all__ = ["InfluenceKind", "InfluenceRequest", "InfluenceVerdict", "InfluenceReceipt"]
