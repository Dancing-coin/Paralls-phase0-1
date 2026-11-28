from app.contracts.storyline_projection_ranker import StorylineProjectionRankerPort
from app.services.rule_based_storyline_projection import RuleBasedStorylineProjection


class LLMStorylineProjection:
    def __init__(self, rule_layer: RuleBasedStorylineProjection, ranker: StorylineProjectionRankerPort,
                 *, min_eligible_for_llm: int = 2, rerank_threshold: float = 0.1) -> None:
        if min_eligible_for_llm < 2 or rerank_threshold < 0:
            raise ValueError('storyline_rerank_settings_invalid')
        self._rules = rule_layer
        self._ranker = ranker
        self._min_eligible = min_eligible_for_llm
        self._threshold = rerank_threshold

    def project(self, *, state_tree, fairness, storyline, ledger):
        base = self._rules.project(state_tree=state_tree, fairness=fairness, storyline=storyline, ledger=ledger)
        weights = sorted((hint['weight'] for hint in base.candidate_hints
                          if hint.get('preconditions_met', True)), reverse=True)
        if len(weights) < self._min_eligible or weights[0] - weights[1] >= self._threshold:
            return base
        return self._ranker.rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness)
