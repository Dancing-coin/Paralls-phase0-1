from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.character_agent.models.external_percept_snapshot import ExternalPerceptSnapshot


TactileIntensityBand = Literal["light", "unknown"]


class TactilePerceptForPlayerProjection(ExternalPerceptSnapshot):
    intensity_band: TactileIntensityBand
    knowability: Literal["known", "unknown"]
    clock_domain: str = Field(min_length=1)
    expires_at: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_projection_source(self) -> "TactilePerceptForPlayerProjection":
        if self.visibility != "actor_private":
            raise ValueError("tactile_player_projection_source_not_private")
        if self.expires_at <= self.producer_ts:
            raise ValueError("tactile_player_projection_expiry_invalid")
        return self


class PlayerTactileProjection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    intensity_band: TactileIntensityBand
    knowability: Literal["known", "unknown"]


def project_tactile_percept_for_player(
    percept: TactilePerceptForPlayerProjection | None,
    *,
    viewer_actor_id: str,
    now: int,
    clock_domain: str,
) -> PlayerTactileProjection | None:
    if percept is None:
        return None
    if (
        percept.actor_id != viewer_actor_id
        or percept.visibility != "actor_private"
        or percept.freshness not in {"current", "recent"}
        or now < percept.producer_ts
        or percept.expires_at <= now
        or percept.clock_domain != clock_domain
    ):
        return None
    if percept.uncertainty != "known":
        return PlayerTactileProjection(intensity_band="unknown", knowability="unknown")
    return PlayerTactileProjection(
        intensity_band=percept.intensity_band,
        knowability=percept.knowability,
    )
