from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Probability = Annotated[float, Field(ge=0, le=1)]
RevisionDigest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class TypedCognitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)

    actor_id: NonEmptyText
    source_refs: list[NonEmptyText] = Field(min_length=1)
    read_set: dict[NonEmptyText, int | RevisionDigest] = Field(min_length=1)
    created_at: float = Field(ge=0)
    expires_at: float = Field(gt=0)
    state: NonEmptyText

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
