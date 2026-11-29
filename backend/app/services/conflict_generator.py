import random


class ConflictGenerator:
    _CONFLICT_TYPES = ("hostile_unit_spawn", "resource_shortage", "political_pressure")

    def __init__(self, random_seed: int | None = None) -> None:
        self._random = random.Random(random_seed)

    def generate_conflict(self, actor_ref: str, environment_summary: dict, world_ts: int) -> dict | None:
        if not actor_ref:
            raise ValueError("actor_ref_required")
        if environment_summary.get("active_conflicts") or environment_summary.get("conflict_count", 0) > 0 or environment_summary.get("hostile_unit_count", 0) > 0:
            return None
        conflict_type = self._random.choice(self._CONFLICT_TYPES)
        return {
            "event_type": "narrative.conflict_generated",
            "conflict_type": conflict_type,
            "actor_ref": actor_ref,
            "world_ts": world_ts,
            "source": "siming.conflict_generator",
        }
