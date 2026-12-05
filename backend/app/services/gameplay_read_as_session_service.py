"""Bind principal-facing gameplay reads to backend-issued session grants."""

from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field

from app.gameplay.read_as import GameplayReadAs, GameplayReadAsError, ScopedProjection
from app.services.websocket_session_auth_service import WebSocketConnectionContext, WebSocketSessionBinding


class GameplayReadAsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actor_ref: str = Field(pattern=r"^character:.+", max_length=160)
    scope: dict[str, str]
    as_of_tick: int = Field(ge=0, strict=True)
    fact_types: tuple[str, ...] = Field(min_length=1)


class GameplayReadAsSessionService:
    def __init__(
        self, *, reader: GameplayReadAs,
        binding_resolver: Callable[[str], WebSocketSessionBinding | None],
        world_tick_provider: Callable[[], int | None],
    ) -> None:
        self._reader = reader
        self._binding_resolver = binding_resolver
        self._world_tick_provider = world_tick_provider

    def read(self, *, context: WebSocketConnectionContext, request: GameplayReadAsRequest) -> ScopedProjection:
        binding = context.binding
        if binding is None:
            raise GameplayReadAsError("websocket_session_required")
        current = self._binding_resolver(binding.session_ref)
        if (current is None or current.binding_state != "bound_active" or binding.binding_state != "bound_active"
                or current.session_ref != binding.session_ref or current.principal_ref != binding.principal_ref
                or current.connection_epoch != binding.connection_epoch
                or context.observed_at >= min(current.lease_expires_at, binding.lease_expires_at)):
            raise GameplayReadAsError("websocket_session_renewal_required")
        if request.actor_ref not in binding.allowed_actor_refs or request.actor_ref not in current.allowed_actor_refs:
            raise GameplayReadAsError("read_as_actor_unauthorized")
        authoritative_tick = self._world_tick_provider()
        if authoritative_tick is None:
            raise GameplayReadAsError("read_as_clock_unavailable")
        if request.as_of_tick > authoritative_tick:
            raise GameplayReadAsError("read_as_future_tick")
        return self._reader.read_as(
            principal=request.actor_ref, scope=request.scope,
            as_of_tick=request.as_of_tick, fact_types=request.fact_types,
            authoritative_tick=authoritative_tick,
        )
