from __future__ import annotations

from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.gameplay_grant import GrantKind


class GrantAuditLog(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    audit_id: str = Field(default_factory=lambda: uuid4().hex)
    operation: Literal["grant", "revoke", "upgrade", "downgrade", "grant_suspended", "activate"]
    grant_id: str
    related_grant_id: str | None = None
    actor_ref: str
    operator_ref: str
    timestamp: int
    reason: str
    kind: GrantKind
    capability_ref: str
    version: str
    previous_version: str | None = None

    @field_validator("operator_ref", "reason")
    @classmethod
    def require_nonempty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("audit_value_required")
        return value
