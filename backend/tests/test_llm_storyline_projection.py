from unittest.mock import Mock

from app.services.llm_storyline_projection import LLMStorylineProjection
from app.services.rule_based_storyline_projection import RuleBasedStorylineProjection
from test_rule_based_storyline_projection import _inputs, _obligation
import pytest


def test_close_candidates_are_reranked():
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    ranker.rerank.side_effect = lambda **kw: kw['base'].model_copy(update={
        'candidate_hints': list(reversed(kw['base'].candidate_hints)),
    })
    projection = LLMStorylineProjection(RuleBasedStorylineProjection(), ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    assert [hint['obligation_id'] for hint in result.candidate_hints] == ['b', 'a']


@pytest.mark.parametrize('obligations', [[], [_obligation('a', 'open_opportunity')],
    [_obligation('a', 'open_opportunity'), _obligation('b', 'other')]])
def test_insufficient_or_distant_candidates_skip_ranker(obligations):
    state, fairness, storyline, ledger = _inputs(obligations)
    ranker = Mock()
    result = LLMStorylineProjection(RuleBasedStorylineProjection(), ranker).project(
        state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    ranker.rerank.assert_not_called()
    assert result.producer_system == 'siming.projection.rule_based'
