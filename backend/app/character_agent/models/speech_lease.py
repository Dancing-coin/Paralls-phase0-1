from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class SpeechLease:
    """Expression permission bounded by the existing admitted turn deadline."""

    request_id: str
    actor_id: str
    target_actor_id: str | None
    expires_at_monotonic: float
    activation_token: str | None = None
    audience_scope: Literal["target", "public"] = "target"

    def __post_init__(self) -> None:
        if not self.request_id or not self.actor_id:
            raise ValueError("speech lease requires request and actor")
        if self.audience_scope not in ("target", "public"):
            raise ValueError("speech lease audience scope is invalid")
        if self.audience_scope == "target" and not self.target_actor_id:
            raise ValueError("target speech lease requires a target")
        if self.audience_scope == "public" and self.target_actor_id is not None:
            raise ValueError("public speech lease cannot bind a target")
        if not math.isfinite(self.expires_at_monotonic):
            raise ValueError("speech lease expiry must be finite")

    def permits(
        self,
        *,
        now_monotonic: float,
        actor_id: str,
        target_actor_id: str | None = None,
        request_id: str | None = None,
        audience_scope: Literal["target", "public"] | None = None,
    ) -> bool:
        return (
            math.isfinite(now_monotonic)
            and actor_id == self.actor_id
            and (target_actor_id is None or target_actor_id == self.target_actor_id)
            and (request_id is None or request_id == self.request_id)
            and (audience_scope is None or audience_scope == self.audience_scope)
            and now_monotonic < self.expires_at_monotonic
        )
