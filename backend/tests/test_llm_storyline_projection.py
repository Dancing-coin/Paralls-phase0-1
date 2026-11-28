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


def test_producer_system_changed_on_llm_success():
    """LLM 成功时 producer_system 改为 llm_ranked。"""
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    ranker.rerank.side_effect = lambda **kw: kw['base'].model_copy(update={
        'producer_system': 'siming.projection.llm_ranked',
    })
    projection = LLMStorylineProjection(RuleBasedStorylineProjection(), ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    assert result.producer_system == 'siming.projection.llm_ranked'


def test_summary_has_llm_used_flag():
    """LLM 成功时 summary['llm_used'] = True。"""
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    ranker.rerank.side_effect = lambda **kw: kw['base'].model_copy(update={
        'summary': {**kw['base'].summary, 'llm_used': True},
    })
    projection = LLMStorylineProjection(RuleBasedStorylineProjection(), ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    assert result.summary.get('llm_used') is True


def test_weight_diff_at_threshold_boundary():
    """权重差恰好等于 0.1 时不调用 LLM（边界是 >=，不是 >）。"""
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    # 创建两个权重差为 0.1 的候选
    ranker = Mock()
    rule_layer = Mock()
    base_result = Mock()
    # 使用 0.2 - 0.1 = 0.1（精确）
    base_result.candidate_hints = [
        {'obligation_id': 'a', 'weight': 0.2, 'preconditions_met': True},
        {'obligation_id': 'b', 'weight': 0.1, 'preconditions_met': True},
    ]
    base_result.producer_system = 'siming.projection.rule_based'
    base_result.summary = {}
    rule_layer.project.return_value = base_result

    projection = LLMStorylineProjection(rule_layer, ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 0.2 - 0.1 = 0.1，而条件是 >= 0.1，所以不调用
    ranker.rerank.assert_not_called()
    assert result.producer_system == 'siming.projection.rule_based'


def test_all_hints_blocked_by_preconditions():
    """所有候选都因前置条件失败被标记，eligible < min_eligible，不调用 LLM。"""
    # 这个测试需要能生成 preconditions_met=False 的候选
    # 如果 _obligation 不支持这个参数，这个测试需要修改或跳过
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    # 模拟规则层返回全部前置条件失败的候选
    rule_layer = Mock()
    base_result = RuleBasedStorylineProjection().project(
        state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 把候选标记为全部失败
    blocked_result = base_result.model_copy(update={
        'candidate_hints': [
            {**h, 'preconditions_met': False, 'weight': 0.0}
            for h in base_result.candidate_hints
        ]
    })
    rule_layer.project.return_value = blocked_result

    projection = LLMStorylineProjection(rule_layer, ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    ranker.rerank.assert_not_called()


def test_weight_diff_exactly_at_threshold():
    """权重差恰好 = 0.1（边界值），应该不调用 LLM。"""
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    rule_layer = Mock()
    # 实际调用规则层并手动修改权重
    base_result = RuleBasedStorylineProjection().project(
        state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 修改候选权重使得差为 0.1（使用能精确表示的值：0.2 - 0.1 = 0.1）
    modified_result = base_result.model_copy(update={
        'candidate_hints': [
            {**base_result.candidate_hints[0], 'weight': 0.2},
            {**base_result.candidate_hints[1], 'weight': 0.1} if len(base_result.candidate_hints) > 1
            else {'obligation_id': 'dummy', 'weight': 0.1, 'preconditions_met': True},
        ]
    })
    rule_layer.project.return_value = modified_result

    projection = LLMStorylineProjection(rule_layer, ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 0.2 - 0.1 = 0.1，条件是 >= 0.1，所以不调用 LLM
    ranker.rerank.assert_not_called()
    assert result.producer_system == 'siming.projection.rule_based'


def test_weight_diff_just_below_threshold():
    """权重差 = 0.09（刚好小于 0.1），应该调用 LLM。"""
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    ranker = Mock()
    rule_layer = Mock()
    # 实际调用规则层并手动修改权重
    base_result = RuleBasedStorylineProjection().project(
        state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 修改候选权重使得差为 0.09（0.19 - 0.1 = 0.09）
    modified_result = base_result.model_copy(update={
        'candidate_hints': [
            {**base_result.candidate_hints[0], 'weight': 0.19},
            {**base_result.candidate_hints[1], 'weight': 0.1} if len(base_result.candidate_hints) > 1
            else {'obligation_id': 'dummy', 'weight': 0.1, 'preconditions_met': True},
        ]
    })
    rule_layer.project.return_value = modified_result

    # Mock ranker 返回修改后的结果
    ranker.rerank.side_effect = lambda **kw: kw['base'].model_copy(update={
        'producer_system': 'siming.projection.llm_ranked',
    })

    projection = LLMStorylineProjection(rule_layer, ranker)
    result = projection.project(state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    # 0.19 - 0.1 = 0.09 < 0.1，条件 0.09 >= 0.1 为 False，所以调用 LLM
    ranker.rerank.assert_called_once()
    assert result.producer_system == 'siming.projection.llm_ranked'
