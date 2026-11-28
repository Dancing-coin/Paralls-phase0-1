import logging
from urllib.parse import urlsplit

from app.services.siming_llm_provider import HttpSimingLlmCandidateProvider

logger = logging.getLogger(__name__)


class HttpStorylineProjectionRanker:
    def __init__(self, provider: HttpSimingLlmCandidateProvider) -> None:
        endpoint = provider._endpoint
        if (provider._provider_name in {'deepseek_chat', 'seed_doubao', 'qwen'}
                and urlsplit(endpoint).path in {'', '/'}):
            endpoint = endpoint.rstrip('/') + '/v1/chat/completions'
            provider = HttpSimingLlmCandidateProvider(
                api_key=provider._api_key, endpoint=endpoint, model=provider.model,
                timeout_seconds=provider.timeout_seconds, route_id=provider.route_id,
                provider_name=provider._provider_name,
            )
        self._provider = provider

    def rerank(self, *, base, storyline, ledger, fairness=None):
        try:
            eligible = [hint for hint in base.candidate_hints if hint.get('preconditions_met', True)]
            if len(eligible) < 2:
                return base
            ids = [hint['obligation_id'] for hint in eligible]
            if len(ids) != len(set(ids)):
                return base
            obligation_types = {item.obligation_id: item.obligation_type for item in ledger.obligations}
            hint_lines = []
            for i, h in enumerate(eligible, 1):
                hint_lines.append(
                    f"{i}. ID={h['obligation_id']}, 类型={h.get('obligation_type', obligation_types.get(h['obligation_id'], 'unknown'))}, "
                    f"权重={h['weight']:.3f}, 原因={h.get('reason', '')}, "
                    f"建议频段={h.get('suggested_band', 'none')}"
                )
            fairness_desc = (
                f"overall_fairness={fairness.overall_fairness_score if fairness else 'N/A'}, "
                f"imbalance={fairness.global_imbalance_score if fairness else 'N/A'}"
            )
            instruction = f"""你是叙事系统的精排引擎。当前情节阶段：{storyline.active_phase}

候选义务（已按规则权重排序）：
{chr(10).join(hint_lines)}

公平性状态：{fairness_desc}

**任务**：根据叙事一致性、情节推进合理性，重新排序这些候选。
- 考虑当前情节阶段（{storyline.active_phase}）与各义务类型的匹配度
- 权重是规则层的初步判断，可以调整但需要合理依据
- rising 阶段优先 open_opportunity / rising_conflict / unresolved_reveal
- resolution 阶段优先 resolution_required / unresolved_reveal
- 每个候选 ID 必须恰好出现一次
- 输出 JSON：{{"ranked_obligation_ids": ["id1", "id2", ...]}}

只返回 JSON，不要其他文字。"""
            if self._provider._provider_name in {'deepseek_chat', 'seed_doubao', 'qwen'}:
                payload = {'model': self._provider.model, 'messages': [
                    {'role': 'system', 'content': instruction},
                    {'role': 'user', 'content': '请按要求排序。'},
                ], 'response_format': {'type': 'json_object'}}
            else:
                payload = {'model': self._provider.model, 'instructions': instruction,
                           'input': '请按要求排序。'}
            response, _, _, _ = self._provider._post_json(payload)
            ranked = self._provider._candidate_data_from_response(response)['ranked_obligation_ids']
            if not isinstance(ranked, list) or len(ranked) != len(ids) or set(ranked) != set(ids):
                return base
            by_id = {hint['obligation_id']: hint for hint in eligible}
            blocked = [hint for hint in base.candidate_hints if not hint.get('preconditions_met', True)]
            return base.model_copy(update={'producer_system': 'siming.projection.llm_ranked',
                'candidate_hints': [by_id[oid] for oid in ranked] + blocked,
                'summary': {**base.summary, 'llm_used': True, 'llm_model': self._provider.model}})
        except Exception:
            logger.warning('storyline projection reranking failed', exc_info=True)
            return base


class DisabledStorylineProjectionRanker:
    def rerank(self, *, base, storyline, ledger, fairness=None):
        return base
