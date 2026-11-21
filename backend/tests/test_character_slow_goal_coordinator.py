from types import SimpleNamespace
import hashlib
import json

import pytest

from app.character_agent.gateway.goal_proposal import GoalProposalContext
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.services.cognition_coordinator import CharacterCognitionCoordinator
from app.config import settings
from test_character_slow_goal_contract import proposal_context


class FakeAdmissions:
    def __init__(self, entry):
        self.entry = entry
        self.store = SimpleNamespace(read_event=self._read_event)
        self.progress = None
        self.calls = []

    def _read_event(self, actor_id, *, event_id):
        context = self.entry.payload['context']
        if actor_id != self.entry.actor_id or event_id != context['trigger_source_ref']:
            return None
        return {
            'actor_id': actor_id,
            'event_id': event_id,
            'payload': {'goal_proposal_trigger': {
                'eligible': True,
                'trigger_kind': context['trigger_kind'],
                'frame_digest': context['frame']['frame_digest'],
                'goal_revision': context['goal_revision'],
            }},
        }

    def _owner(self):
        return None

    def read(self, key):
        return self.entry if key == self.entry.child_key else None

    def read_progress(self, key, **kwargs):
        return self.progress

    def _validate_source(self, entry):
        return None

    @staticmethod
    def _validate_contract_source_pins(frame, source_pins):
        return None

    def advance_progress(self, **kwargs):
        self.calls.append(kwargs)
        self.progress = SimpleNamespace(
            stage=kwargs['stage'], status=kwargs['status'],
            request_json=kwargs.get('request_json'), frame=kwargs['frame'],
            revision=len(self.calls), completion=kwargs.get('completion'), plan=kwargs.get('plan'),
        )
        return self.progress


def _coordinator():
    context = GoalProposalContext.model_validate(proposal_context())
    entry = SimpleNamespace(
        child_key='child:proposal', input_digest='input:proposal', actor_id='char_a', source_kind='goal_proposal_trigger',
        payload={'context': context.model_dump(mode='json'), 'evidence_refs': ['outcome:1']},
        source_pins={}, producer_ts=10, expires_at=30,
    )
    admissions = FakeAdmissions(entry)
    gateway = CharacterModelGateway()
    runtime = SimpleNamespace(
        _session_store=admissions.store,
        _l3=SimpleNamespace(_gateway=gateway),
        activation_is_current=lambda lock, token: (lock, token) == ('lock', 'token'),
        _capture_cognition_pin=lambda actor_id, **kwargs: (('goal_revision', '2'),),
    )
    return CharacterCognitionCoordinator(runtime=runtime, admissions=admissions), admissions


def _deep_job(context):
    from app.character_agent.models.deep_cognition import DeepCognitionBudget, DeepCognitionJob, DeepModelConfiguration

    read_set = {"goal_revision": "2"}
    return DeepCognitionJob(
        job_id="deep-job:proposal",
        actor_id="char_a",
        source_refs=tuple(context.evidence_refs),
        target_question="Reassess the current goal after repeated failure.",
        frozen_context_json=json.dumps({
            "actor_id": "char_a",
            "evidence_refs": context.evidence_refs,
            "goal_state_history": [],
        }),
        base_read_set=read_set,
        read_set_digest=hashlib.sha256(
            json.dumps(read_set, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        ).hexdigest(),
        allowed_tools=("read_frozen_evidence", "read_frozen_goal_history"),
        budget=DeepCognitionBudget(max_model_calls=3, max_tool_calls=2, max_output_tokens=1200),
        ordinary_model=DeepModelConfiguration(
            role="ordinary", provider_kind="openai_compatible", model_ref="shared-model", reasoning_effort="low",
        ),
        deep_model=DeepModelConfiguration(
            role="deep", provider_kind="openai_compatible", model_ref="shared-model", reasoning_effort="high",
        ),
        created_at=10.0,
        expires_at=30.0,
    )


def test_prepare_goal_proposal_freezes_json_request_and_progress(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'deepseek')
    coordinator, admissions = _coordinator()
    result = coordinator.prepare_goal_proposal(
        'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
    )
    assert result.status == 'provider_pending'
    assert isinstance(result.request_json, str)
    assert admissions.calls[0]['request_json'] == result.request_json
    assert admissions.calls[0]['frame']['stage'] == 'goal_proposal'


def test_prepare_deep_goal_job_freezes_ordinary_role_before_deep_role(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'openai_compatible')
    coordinator, admissions = _coordinator()
    context = GoalProposalContext.model_validate(admissions.entry.payload['context'])
    job = _deep_job(context)
    admissions.entry.payload['deep_cognition_job'] = job.model_dump(mode='json')

    result = coordinator.prepare_goal_proposal(
        'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
    )
    request = json.loads(result.request_json)

    assert request['output_contract'] == 'deep_cognition:v1'
    assert request['context']['model_role'] == 'ordinary'
    assert result.frame['deep_workflow']['job']['job_id'] == job.job_id


def test_partial_ordinary_round_is_persisted_before_deep_continuation(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'openai_compatible')
    coordinator, admissions = _coordinator()
    context = GoalProposalContext.model_validate(admissions.entry.payload['context'])
    job = _deep_job(context)
    admissions.entry.payload['deep_cognition_job'] = job.model_dump(mode='json')
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    pending = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=11)
    output = {
        'turn': {
            'job_id': job.job_id, 'actor_id': job.actor_id, 'model_role': 'ordinary',
            'round_id': json.loads(pending.request_json)['context']['round_id'],
            'status': 'partial', 'analysis_summary': 'Compare the route failure against recent evidence.',
            'tool_calls': [],
        },
        'model_evidence': {
            'role': 'ordinary', 'requested_provider_kind': 'openai_compatible',
            'requested_model_ref': 'shared-model', 'requested_reasoning_effort': 'low',
            'call_provider_kind': 'openai_compatible', 'submitted_model_ref': 'shared-model',
            'transport_succeeded': True, 'usage_output_tokens': 42,
        },
    }

    result = coordinator.accept_goal_proposal_result(
        'child:proposal', activation=activation, now=12, output=output,
    )

    assert result.status == 'provider_pending'
    assert result.revision == pending.revision + 1
    assert json.loads(result.request_json)['context']['model_role'] == 'deep'
    assert result.frame['deep_workflow']['model_calls'] == 1
    assert result.frame['deep_workflow']['round_history'][0]['analysis_summary'].startswith('Compare')


def test_expired_deep_job_rejects_a_late_provider_result_without_advancing_progress(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'openai_compatible')
    coordinator, admissions = _coordinator()
    context = GoalProposalContext.model_validate(admissions.entry.payload['context'])
    job = _deep_job(context).model_copy(update={'expires_at': 15.0})
    admissions.entry.payload['deep_cognition_job'] = job.model_dump(mode='json')
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    pending = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=11)
    output = {
        'turn': {
            'job_id': job.job_id, 'actor_id': job.actor_id, 'model_role': 'ordinary',
            'round_id': json.loads(pending.request_json)['context']['round_id'],
            'status': 'partial', 'analysis_summary': 'The route may be blocked.',
        },
        'model_evidence': {
            'role': 'ordinary', 'requested_provider_kind': 'openai_compatible',
            'requested_model_ref': 'shared-model', 'requested_reasoning_effort': 'low',
            'call_provider_kind': 'openai_compatible', 'submitted_model_ref': 'shared-model',
            'transport_succeeded': True, 'usage_output_tokens': 42,
        },
    }
    terminal = {}

    def commit_terminal(**kwargs):
        terminal.update(kwargs)
        admissions.progress = SimpleNamespace(
            status=kwargs['progress']['status'], revision=kwargs['progress']['revision'],
            stage='goal_proposal', frame=kwargs['progress']['frame'],
            completion=kwargs['progress']['completion'], request_json=kwargs['progress']['request_json'],
        )
        return {'terminal': {'outcome': kwargs['progress']['status']}, 'progress': kwargs['progress']}

    coordinator.admissions.store.event_count = lambda _actor_id: 0
    coordinator.admissions.store.commit_cognition_goal_proposal = commit_terminal
    result = coordinator.accept_goal_proposal_result(
        'child:proposal', activation=activation, now=16, output=output,
    )

    assert result['progress']['status'] == 'failed'
    assert terminal['events'] == []
    assert admissions.progress.status == 'failed'
    assert len(admissions.calls) == 1


def test_prepare_goal_proposal_exact_retry_reuses_original_request(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'deepseek')
    coordinator, admissions = _coordinator()
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    first = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=11)
    second = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=12)
    assert second.request_json == first.request_json
    assert len(admissions.calls) == 1


def test_prepare_goal_proposal_retry_returns_frozen_request_without_rerouting(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'deepseek')
    coordinator, admissions = _coordinator()
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    first = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=11)
    original_gateway = coordinator.runtime._l3._gateway

    class ReroutedGateway:
        def prepare_run_request(self, **kwargs):
            raise AssertionError('a retry must use the frozen request')

    coordinator.runtime._l3._gateway = ReroutedGateway()
    second = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=12)
    assert second.request_json == first.request_json
    assert len(admissions.calls) == 1
    coordinator.runtime._l3._gateway = original_gateway


def test_prepare_goal_proposal_rejects_non_goal_source_without_write():
    coordinator, admissions = _coordinator()
    admissions.entry.source_kind = 'run_background_cognition_tick'
    with pytest.raises(ValueError, match='goal_proposal_source_required'):
        coordinator.prepare_goal_proposal(
            'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
        )
    assert admissions.calls == []


def test_prepare_goal_proposal_rejects_context_not_bound_to_committed_trigger():
    coordinator, admissions = _coordinator()
    admissions.store = SimpleNamespace(read_event=lambda actor_id, *, event_id: {
        'actor_id': actor_id, 'event_id': event_id,
        'payload': {'goal_proposal_trigger': {
            'eligible': True, 'trigger_kind': 'phase_change',
            'frame_digest': 'different-frame', 'goal_revision': 2,
        }},
    })
    with pytest.raises(ValueError, match='cognition_goal_proposal_source_mismatch'):
        coordinator.prepare_goal_proposal(
            'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
        )
    assert admissions.calls == []


def test_prepare_goal_proposal_requires_readable_committed_source():
    coordinator, admissions = _coordinator()
    admissions.store = object()
    with pytest.raises(ValueError, match='cognition_goal_proposal_source_unreadable'):
        coordinator.prepare_goal_proposal(
            'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
        )
    assert admissions.calls == []


def test_prepare_goal_proposal_rejects_ineligible_committed_source(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'deepseek')
    coordinator, admissions = _coordinator()
    trigger_kind = admissions.entry.payload['context']['trigger_kind']
    admissions.store = SimpleNamespace(read_event=lambda actor_id, *, event_id: {
        'actor_id': actor_id, 'event_id': event_id,
        'payload': {'goal_proposal_trigger': {
            'eligible': False, 'trigger_kind': trigger_kind,
            'frame_digest': proposal_context()['frame']['frame_digest'], 'goal_revision': 2,
        }},
    })
    with pytest.raises(ValueError, match='cognition_goal_proposal_source_mismatch'):
        coordinator.prepare_goal_proposal(
            'child:proposal', activation=SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token'), now=11,
        )
    assert admissions.calls == []


def test_accept_goal_proposal_requires_result_ready_and_owner_pin():
    coordinator, admissions = _coordinator()
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    with pytest.raises(ValueError, match='cognition_goal_proposal_result_not_ready'):
        coordinator.accept_goal_proposal('child:proposal', activation=activation, now=12)


def test_accept_goal_proposal_is_an_owner_operation():
    coordinator, admissions = _coordinator()
    assert callable(getattr(coordinator, 'accept_goal_proposal', None))


def test_accept_goal_proposal_result_validates_and_persists_provider_output(monkeypatch):
    monkeypatch.setattr(settings, 'character_model_provider_kind', 'deepseek')
    coordinator, admissions = _coordinator()
    activation = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')
    pending = coordinator.prepare_goal_proposal('child:proposal', activation=activation, now=11)
    context = GoalProposalContext.model_validate(proposal_context())
    output = {
        'active_goal_frame': {
            'primary_goal': 'open', 'goal_portfolio': [], 'dominant_goal_id': '',
            'preserved_goal_ids': [], 'suppressed_goal_ids': [],
        },
        'evidence_refs': ['outcome:1'],
    }
    result = coordinator.accept_goal_proposal_result(
        'child:proposal', activation=activation, now=12, output=output,
    )
    assert result.status == 'result_ready'
    assert result.completion['output']['active_goal_frame']['primary_goal'] == 'open'
    assert result.completion['output']['evidence_refs'] == ['outcome:1']
    assert admissions.calls[-1]['status'] == 'result_ready'
