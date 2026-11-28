import json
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
            context = {'active_phase': storyline.active_phase, 'candidates': eligible,
                       'fairness': fairness.model_dump(mode='json') if fairness else None}
            instruction = ('Rank the supplied candidates for narrative consistency. Return JSON with '
                           'ranked_obligation_ids containing every candidate ID exactly once.')
            if self._provider._provider_name in {'deepseek_chat', 'seed_doubao', 'qwen'}:
                payload = {'model': self._provider.model, 'messages': [
                    {'role': 'system', 'content': instruction},
                    {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)},
                ], 'response_format': {'type': 'json_object'}}
            else:
                payload = {'model': self._provider.model, 'instructions': instruction,
                           'input': json.dumps(context, ensure_ascii=False)}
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
