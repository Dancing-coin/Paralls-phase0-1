from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.population_continuity.activation import ProfileActivationAuthority
    from app.services.gameplay_grant_pipeline import GameplayGrantPipeline


class ActivationGrantBridge:
    def __init__(self, *, world_ref: str) -> None:
        self.world_ref = world_ref
        self._authority: ProfileActivationAuthority | None = None
        self._pipeline: GameplayGrantPipeline | None = None

    def bind(self, *, authority: ProfileActivationAuthority, pipeline: GameplayGrantPipeline) -> None:
        self._authority = authority
        self._pipeline = pipeline
        pipeline.recheck_activation_prerequisite()

    def is_activated(self, profile_ref: str) -> bool:
        return self._authority is not None and self._authority.is_activated(profile_ref, world_ref=self.world_ref)

    def activation_committed(self, *, world_ref: str, profile_ref: str) -> None:
        if world_ref == self.world_ref and self._pipeline is not None:
            self._pipeline.recheck_activation_prerequisite(profile_ref)
