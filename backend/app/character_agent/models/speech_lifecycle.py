from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SpeechPlaybackReceipt(BaseModel):
    """Engine evidence for one receiver's playback of a synthesized response."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    speech_ref: str = Field(min_length=1)
    speaker_actor_id: str = Field(min_length=1)
    receiver_actor_id: str = Field(min_length=1)
    stage: Literal["playback_started", "playback_completed", "playback_interrupted"]
    receipt_id: str = Field(min_length=1)
    producer_ts: int = Field(ge=0)

    @field_validator("speech_ref", "speaker_actor_id", "receiver_actor_id", "receipt_id")
    @classmethod
    def require_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("speech_playback_receipt_identity_invalid")
        return value


__all__ = ["SpeechPlaybackReceipt"]
