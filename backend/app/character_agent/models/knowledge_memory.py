from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.character_agent.models.memory_consistency import MemoryFactClaim


class CharacterKnowledgeMemoryRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    memory_id: str
    actor_id: str
    proposition_key: str
    proposition: str
    state: str
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    probability_true: float | None = Field(default=None, ge=0.0, le=1.0)
    polarity: Literal["affirmative", "negative"] | None = None
    calibration_status: Literal["uncalibrated"] | None = None
    source_refs: tuple[str, ...] = ()
    source_event_id: str
    producer_ts: int
    claim: MemoryFactClaim | None = None
