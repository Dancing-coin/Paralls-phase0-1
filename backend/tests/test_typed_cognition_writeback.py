import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from test_cognition_proposal_ordering import _ready_l2
from test_character_cognition_coordinator import setup


def _noul_proposal(child, progress):
    return {
        'task_kind': 'noul',
        'request': {
            'actor_id': child.actor_id,
            'source_refs': [child.source_event['event_id']],
            'read_set': dict(progress.frame['actor_pin']),
            'created_at': 113.0,
            'expires_at': 125.0,
            'state': 'A person is holding a knife.',
            'proposition': 'The person is unarmed.',
            'polarity': 'negative',
        },
        'provider_revision': LayaSystemOneProvider.PROVIDER_REVISION,
        'usage': {'input_tokens': 48, 'output_tokens': 0},
        'latency_ms': 20.0,
        'probability_true': 0.12,
    }


def test_noul_proposal_receipt_replays_after_sqlite_reopen(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    proposal = _noul_proposal(child, admissions.read_progress(child.child_key))
    monkeypatch.setenv('CHARACTER_LAYA_ENDPOINT', 'http://localhost:9999')
    monkeypatch.setattr(LayaSystemOneProvider, '_post', lambda *_: {
        'answers': {'noul': {'type': 'noul', 'noul': 0.12}},
        'usage': {'input_tokens': 48, 'output_tokens': 0, 'state_tokens': 20,
                  'state_tokens_dropped': 0, 'truncated': False, 'truncated_questions': []},
    })
    try:
        before = admissions.store.event_count(child.actor_id)
        request_json = coordinator.prepare_typed_proposal(child.child_key, activation=handle, now=113.0,
            task_kind='noul', request=proposal['request'])
        proposal = rt._l2._gateway.complete_prepared_request(request_json.encode('utf-8'))
        receipt = coordinator.record_typed_proposal(child.child_key, activation=handle, now=114.0,
            proposal=proposal)
        assert receipt['plan']['after']['typed_proposal'] == proposal
        assert admissions.store.event_count(child.actor_id) == before
    finally:
        rt.close()

    rt, admissions, coordinator, _, handle = setup(tmp_path)
    try:
        writes = admissions.store._connection.total_changes
        assert coordinator.record_typed_proposal(child.child_key, activation=handle, now=116.0,
            proposal=proposal) == receipt
        with pytest.raises(ValueError, match='cognition_stage_conflict'):
            coordinator.record_typed_proposal(child.child_key, activation=handle, now=116.0,
                proposal={**proposal, 'probability_true': 0.9})
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()


def test_score_without_committed_prior_is_rejected_before_admission(tmp_path):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    request = _noul_proposal(child, admissions.read_progress(child.child_key))['request']
    request.pop('proposition')
    request.pop('polarity')
    request.update(target_field='fear', prior_value=0.0)
    try:
        writes = admissions.store._connection.total_changes
        with pytest.raises(ValueError, match='cognition_typed_proposal_prior_mismatch'):
            coordinator.prepare_typed_proposal(child.child_key, activation=handle, now=113.0,
                task_kind='score', request=request)
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()


@pytest.mark.parametrize('case,error', [
    ('actor', 'cognition_typed_proposal_source_mismatch'),
    ('source', 'cognition_typed_proposal_source_mismatch'),
    ('expired', 'cognition_typed_proposal_expired'),
    ('different_question', 'cognition_typed_proposal_request_mismatch'),
    ('cancelled', 'cognition_typed_proposal_not_pending'),
    ('stale', 'cognition_provider_stale_pin'),
])
def test_typed_proposal_rejection_has_zero_writes(tmp_path, case, error):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    key = child.child_key
    proposal = _noul_proposal(child, admissions.read_progress(key))
    now = 114.0
    try:
        coordinator.prepare_typed_proposal(key, activation=handle, now=113.0,
            task_kind='noul', request=proposal['request'])
        if case == 'actor':
            proposal['request']['actor_id'] = 'char_b'
        if case == 'source':
            proposal['request']['source_refs'] = ['private:char_b']
        if case == 'expired':
            now = proposal['request']['expires_at']
        if case == 'different_question':
            proposal['request']['proposition'] = 'The person is elsewhere.'
        if case == 'cancelled':
            coordinator.cancel(key, activation=handle, now=114.0, reason='superseded_input')
        if case == 'stale':
            rt._append_session_event(child.actor_id, 'typed_test_revision_advanced', 301, {})
        writes = admissions.store._connection.total_changes
        with pytest.raises(ValueError, match=error):
            coordinator.record_typed_proposal(key, activation=handle, now=now, proposal=proposal)
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()
