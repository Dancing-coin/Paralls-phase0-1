from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SimingSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: str
    actor_ref: str
    revision: int
    world_ts: int
    fact_projections: dict[str, Any] = Field(default_factory=dict)
    snapshot_metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: int


__all__ = ["SimingSnapshot"]
