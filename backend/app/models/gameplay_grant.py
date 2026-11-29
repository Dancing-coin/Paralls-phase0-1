from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class GrantKind(str, Enum):
    ability = "ability"
    equipment = "equipment"
    access = "access"
    recipe = "recipe"
    command = "command"


class GrantStatus(str, Enum):
    active = "active"
    revoked = "revoked"
    expired = "expired"
    suspended = "suspended"


class GameplayGrantInstance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grant_id: str = Field(default_factory=lambda: uuid4().hex)
    holder_ref: str
    kind: GrantKind
    capability_ref: str
    version: str = "1.0.0"
    status: GrantStatus = GrantStatus.active
    granted_at: int
    granted_by: str
    expires_at: int | None = None
    revoked_at: int | None = None
    prerequisites: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
