from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints, field_serializer, field_validator, model_validator


NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Probability = Annotated[float, Field(ge=0, le=1)]
RevisionDigest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class TypedCognitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)

    actor_id: NonEmptyText
    source_refs: tuple[NonEmptyText, ...] = Field(min_length=1)
    read_set: Mapping[NonEmptyText, int | RevisionDigest] = Field(min_length=1)
    created_at: float = Field(ge=0)
    expires_at: float = Field(gt=0)
    state: NonEmptyText

    @field_validator("source_refs", mode="before")
    @classmethod
    def parse_source_refs(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("source_refs")
    @classmethod
    def validate_source_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("typed cognition request has duplicate evidence")
        return value

    @field_validator("read_set")
    @classmethod
    def freeze_read_set(cls, value: Mapping[str, int | str]) -> Mapping[str, int | str]:
        return MappingProxyType(dict(value))

    @field_serializer("read_set")
    def serialize_read_set(self, value: Mapping[str, int | str]) -> dict[str, int | str]:
        return dict(value)

    @model_validator(mode="after")
    def validate_expiry(self) -> TypedCognitionRequest:
        if self.expires_at <= self.created_at:
            raise ValueError("typed cognition expiry must follow creation")
        return self


class NoulRequest(TypedCognitionRequest):
    proposition: NonEmptyText
    polarity: Literal["affirmative", "negative"]


class ScoreRequest(TypedCognitionRequest):
    target_field: Literal["fear", "stress_load"]
    prior_value: float = Field(ge=0, le=1)


TYPED_LAYA_REQUESTS = {"noul": NoulRequest, "score": ScoreRequest}


class TypedCognitionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)

    provider_revision: NonEmptyText
    usage: dict[str, JsonValue]
    latency_ms: float = Field(ge=0)


class NoulProposal(TypedCognitionProposal):
    task_kind: Literal["noul"]
    request: NoulRequest
    probability_true: Probability


class ScoreProposal(TypedCognitionProposal):
    task_kind: Literal["score"]
    request: ScoreRequest
    score: float = Field(ge=0, le=4)
    probabilities: dict[str, Probability]
    legend: dict[str, str]


TYPED_LAYA_PROPOSALS = {"noul": NoulProposal, "score": ScoreProposal}


class ScoreCalibration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)

    target_field: Literal["fear", "stress_load"]
    provider_revision: NonEmptyText
    revision: NonEmptyText
    anchors: tuple[Probability, Probability, Probability, Probability, Probability]

    @field_validator("anchors", mode="before")
    @classmethod
    def parse_anchors(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("anchors")
    @classmethod
    def order_anchors(cls, value: tuple[float, ...]) -> tuple[float, ...]:
        if tuple(sorted(value)) != value:
            raise ValueError("score calibration anchors must be nondecreasing")
        return value

    def project(self, score: float) -> float:
        lower = min(int(score), 3)
        return self.anchors[lower] + (score - lower) * (self.anchors[lower + 1] - self.anchors[lower])
