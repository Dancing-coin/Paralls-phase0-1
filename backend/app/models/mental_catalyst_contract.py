from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CatalystKind(str, Enum):
    impulse = "impulse"
    opportunity = "opportunity"
    fact_reveal = "fact_reveal"


class CatalystIntensity(str, Enum):
    negligible = "negligible"
    minor = "minor"
    moderate = "moderate"
    strong = "strong"
    overwhelming = "overwhelming"


class CatalystReceipt(str, Enum):
    accepted = "accepted"
    resisted = "resisted"
    immune = "immune"


class MentalCatalystRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str = Field(min_length=1)
    kind: CatalystKind
    target_ref: str = Field(min_length=1)
    intensity: float = Field(ge=0.0, le=1.0, allow_inf_nan=False, strict=True)
    intensity_label: CatalystIntensity | None = None
    issued_at: int
    expires_at: int | None = None
    source_ref: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)


class MentalCatalystResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str
    receipt: CatalystReceipt
    original_intensity: float = Field(ge=0.0, le=1.0)
    resistance: float = Field(ge=0.0, le=1.0)
    effective_intensity: float = Field(ge=0.0, le=1.0)
    accepted_at: int | None = None
    reason: str | None = None


def intensity_from_label(label: CatalystIntensity) -> float:
    return {
        CatalystIntensity.negligible: 0.1,
        CatalystIntensity.minor: 0.3,
        CatalystIntensity.moderate: 0.5,
        CatalystIntensity.strong: 0.7,
        CatalystIntensity.overwhelming: 0.9,
    }[label]


def label_from_intensity(intensity: float) -> CatalystIntensity:
    """将合同范围内的数值强度映射到对应语义标签。"""
    if isinstance(intensity, bool) or not isinstance(intensity, (int, float)) or not 0.0 <= intensity <= 1.0:
        raise ValueError("intensity_out_of_range")
    if intensity < 0.2:
        return CatalystIntensity.negligible
    if intensity < 0.4:
        return CatalystIntensity.minor
    if intensity < 0.6:
        return CatalystIntensity.moderate
    if intensity < 0.8:
        return CatalystIntensity.strong
    return CatalystIntensity.overwhelming
