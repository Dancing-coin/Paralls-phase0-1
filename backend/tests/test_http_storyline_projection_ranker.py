import json
from unittest.mock import patch

import httpx
import pytest

from app.services.http_storyline_projection_ranker import DisabledStorylineProjectionRanker, HttpStorylineProjectionRanker
from app.services.rule_based_storyline_projection import RuleBasedStorylineProjection
from app.services.siming_llm_provider import HttpSimingLlmCandidateProvider
from test_rule_based_storyline_projection import _inputs, _obligation


def setup_ranker():
    state, fairness, storyline, ledger = _inputs([
        _obligation('a', 'open_opportunity'), _obligation('b', 'open_opportunity'),
    ])
    base = RuleBasedStorylineProjection().project(
        state_tree=state, fairness=fairness, storyline=storyline, ledger=ledger)
    provider = HttpSimingLlmCandidateProvider(api_key='test', endpoint='https://example.test/v1/responses',
        model='model', timeout_seconds=1)
    return HttpStorylineProjectionRanker(provider), base, storyline, ledger, fairness


def test_disabled_ranker_returns_base():
    _, base, storyline, ledger, fairness = setup_ranker()
    assert DisabledStorylineProjectionRanker().rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness) is base


@pytest.mark.parametrize('ranked', [['b', 'a'], ['a', 'a'], ['a'], ['x', 'a']])
def test_http_ranking_preserves_candidate_set(ranked):
    ranker, base, storyline, ledger, fairness = setup_ranker()
    response = httpx.Response(200, json={'output_text': json.dumps({'ranked_obligation_ids': ranked})})
    response.request = httpx.Request('POST', 'https://example.test/v1/responses')
    with patch('httpx.post', return_value=response) as post:
        result = ranker.rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness)
    payload = post.call_args.kwargs['json']
    assert 'instructions' in payload and 'input' in payload and 'messages' not in payload
    prompt = payload['instructions']
    assert '当前情节阶段：rising' in prompt
    assert '类型=open_opportunity' in prompt
    assert '权重=0.850' in prompt
    assert 'overall_fairness=1.0' in prompt
    assert 'resolution 阶段优先' in prompt
    if ranked == ['b', 'a']:
        assert [hint['obligation_id'] for hint in result.candidate_hints] == ['b', 'a']
        assert result.producer_system == 'siming.projection.llm_ranked'
        assert result.summary['llm_used'] is True
    else:
        assert result is base


@pytest.mark.parametrize('response', [httpx.TimeoutException('timeout'), ValueError('invalid json')])
def test_http_failure_returns_base(response):
    ranker, base, storyline, ledger, fairness = setup_ranker()
    with patch('httpx.post', side_effect=response):
        assert ranker.rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness) is base


def test_chat_root_endpoint_and_response():
    _, base, storyline, ledger, fairness = setup_ranker()
    provider = HttpSimingLlmCandidateProvider(api_key='test', endpoint='https://example.test',
        model='chat', timeout_seconds=1, provider_name='deepseek_chat')
    ranker = HttpStorylineProjectionRanker(provider)
    response = httpx.Response(200, json={'choices': [{'message': {'content':
        json.dumps({'ranked_obligation_ids': ['b', 'a']})}}]},
        request=httpx.Request('POST', 'https://example.test/v1/chat/completions'))
    with patch('httpx.post', return_value=response) as post:
        result = ranker.rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness)
    assert post.call_args.args[0] == 'https://example.test/v1/chat/completions'
    assert [hint['obligation_id'] for hint in result.candidate_hints] == ['b', 'a']


def test_openai_responses_format():
    """验证 openai_responses provider 的响应格式 {output_text: "...json..."}。"""
    _, base, storyline, ledger, fairness = setup_ranker()
    # 默认 provider_name='openai_responses'
    provider = HttpSimingLlmCandidateProvider(api_key='test', endpoint='https://example.test/v1/responses',
        model='model', timeout_seconds=1, provider_name='openai_responses')
    ranker = HttpStorylineProjectionRanker(provider)
    # openai_responses 格式：{output_text: "...json..."}
    response = httpx.Response(200, json={'output_text': json.dumps({'ranked_obligation_ids': ['b', 'a']})},
        request=httpx.Request('POST', 'https://example.test/v1/responses'))
    with patch('httpx.post', return_value=response):
        result = ranker.rerank(base=base, storyline=storyline, ledger=ledger, fairness=fairness)
    assert [hint['obligation_id'] for hint in result.candidate_hints] == ['b', 'a']
    assert result.producer_system == 'siming.projection.llm_ranked'
    assert result.summary['llm_used'] is True
