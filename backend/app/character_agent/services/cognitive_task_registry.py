from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


COGNITIVE_TASK_CONSUMERS = {
    "laya_choice": "character_decision_runtime",
    "l2_full": "character_cognition_coordinator",
    "score": "typed_score_consumer",
    "noul": "noul_hypothesis_consumer",
    "active_perception_analysis": "character_perception_analysis",
    "ordinary_reasoning": "character_cognition_coordinator",
    "deep_reasoning": "character_deep_reasoning_driver",
    "dialogue_generation": "character_dialogue_runtime",
}

_AUTHORED_BASE_COSTS = {
    "laya_choice": 1.0,
    "l2_full": 2.0,
    "score": 0.5,
    "noul": 1.0,
    "active_perception_analysis": 1.0,
    "ordinary_reasoning": 1.0,
    "deep_reasoning": 3.0,
    "dialogue_generation": 0.5,
}


class CognitiveTaskCostRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task_class: str
    consumer: str
    base_cost: float | None = Field(default=None, gt=0)
    capacity_demand: float | None = Field(default=None, gt=0)
    pausable: bool = False
    mergeable: bool = False
    effort_levels: tuple[str, ...] = ()
    work_levels: tuple[str, ...] = ()
    allowed_experience_discount_evidence: tuple[str, ...] = ()
    admission_rule_ref: str | None = None
    recovery_rule_ref: str | None = None
    settlement_rule_ref: str | None = None


class CognitiveTaskCostRegistry:
    def __init__(self, registrations: tuple[CognitiveTaskCostRegistration, ...]):
        by_class = {item.task_class: item for item in registrations}
        if (len(by_class) != len(registrations)
                or any(not item.task_class.strip() or not item.consumer.strip() for item in registrations)):
            raise ValueError("cognitive_task_registration_invalid")
        self._by_class = by_class

    @classmethod
    def character_defaults(cls) -> "CognitiveTaskCostRegistry":
        return cls(tuple(
            CognitiveTaskCostRegistration(
                task_class=task_class,
                consumer=consumer,
                base_cost=_AUTHORED_BASE_COSTS[task_class],
                pausable=task_class == "deep_reasoning",
            )
            for task_class, consumer in COGNITIVE_TASK_CONSUMERS.items()
        ))

    @property
    def registrations(self) -> tuple[CognitiveTaskCostRegistration, ...]:
        return tuple(self._by_class.values())

    @property
    def task_classes(self) -> tuple[str, ...]:
        return tuple(self._by_class)

    def get(self, task_class: str) -> CognitiveTaskCostRegistration | None:
        return self._by_class.get(task_class)


__all__ = ["COGNITIVE_TASK_CONSUMERS", "CognitiveTaskCostRegistration", "CognitiveTaskCostRegistry"]
