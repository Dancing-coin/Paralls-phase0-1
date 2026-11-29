from collections import OrderedDict

from pydantic import BaseModel, ConfigDict, Field


class StoryOpportunity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opportunity_id: str = Field(min_length=1)
    obligation_type: str = Field(min_length=1)
    actor_refs: list[str] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    weight: float = Field(ge=0.0)
    generated_at: int
    selected_count: int = Field(default=0, ge=0)


class StoryOpportunityGraph:
    def __init__(self, max_pool_size: int = 100) -> None:
        if max_pool_size < 1:
            raise ValueError("max_pool_size_invalid")
        self.max_pool_size = max_pool_size
        self._pool: OrderedDict[str, StoryOpportunity] = OrderedDict()

    def add_opportunity(self, opportunity: StoryOpportunity) -> None:
        if opportunity.opportunity_id in self._pool:
            return
        if len(self._pool) >= self.max_pool_size:
            self._evict_lowest()
        self._pool[opportunity.opportunity_id] = opportunity

    def remove_opportunity(self, opportunity_id: str) -> None:
        self._pool.pop(opportunity_id, None)

    def query_top_k(self, k: int = 5, obligation_type: str | None = None) -> list[StoryOpportunity]:
        if k <= 0:
            return []
        candidates = [
            item for item in self._pool.values()
            if obligation_type is None or item.obligation_type == obligation_type
        ]
        candidates.sort(key=lambda item: (-item.weight, item.selected_count, item.opportunity_id))
        return candidates[:k]

    def mark_selected(self, opportunity_id: str) -> None:
        opportunity = self._pool.get(opportunity_id)
        if opportunity is not None:
            opportunity.selected_count += 1
            self._pool.move_to_end(opportunity_id)

    def _evict_lowest(self) -> None:
        victim_id = min(self._pool, key=lambda key: self._pool[key].weight)
        self._pool.pop(victim_id)
