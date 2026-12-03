import json

import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.models.character_agent_runtime import CharacterInterpretation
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
    key = child.child_key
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
        assert coordinator.record_typed_proposal(key, activation=handle, now=116.0,
            proposal=proposal) == receipt
        with pytest.raises(ValueError, match='cognition_stage_conflict'):
            coordinator.record_typed_proposal(key, activation=handle, now=116.0,
                proposal={**proposal, 'probability_true': 0.9})
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()


def test_noul_owner_writeback_is_recalled_without_claiming_calibrated_confidence(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    key = child.child_key
    actor = child.actor_id
    progress = admissions.read_progress(key)
    request = {
        'actor_id': actor,
        'source_refs': [child.source_event['event_id']],
        'read_set': dict(progress.frame['actor_pin']),
        'created_at': 113.0,
        'expires_at': 125.0,
        'state': 'A person is holding a knife.',
        'proposition': 'The person is unarmed.',
        'polarity': 'negative',
    }
    proposal = {
        'task_kind': 'noul',
        'request': request,
        'provider_revision': LayaSystemOneProvider.PROVIDER_REVISION,
        'usage': {'input_tokens': 48, 'output_tokens': 0},
        'latency_ms': 20.0,
        'probability_true': 0.12,
    }
    monkeypatch.setenv('CHARACTER_LAYA_ENDPOINT', 'http://laya.invalid')
    try:
        coordinator.prepare_typed_proposal(
            key, activation=handle, now=113.0, task_kind='noul', request=request,
        )
        coordinator.record_typed_proposal(
            key, activation=handle, now=114.0, proposal=proposal,
        )
        coordinator.freeze_l2(key, activation=handle, now=114.0)
        committed = coordinator.resume_l2(key, activation=handle, now=114.5)
        noun_events = [event for event in committed.plan['events']
            if event['event_type'] == 'knowledge_belief_event'
            and event['payload'].get('typed_proposal_receipt_ref') == f'{key}/typed/noul/noul/effects']
        assert len(noun_events) == 1
        records = rt.get_memory_record_bundle(actor).knowledge_memories
        estimate = next(record for record in records if record.proposition == request['proposition'])

        assert estimate.state == 'suspected'
        assert estimate.confidence is None
        assert estimate.probability_true == 0.12
        assert estimate.polarity == 'negative'
        assert estimate.calibration_status == 'uncalibrated'
        assert estimate.source_refs == tuple(request['source_refs'])

        prepared = rt._l3.prepare_intent_plan(
            interpretation=CharacterInterpretation.model_validate(committed.frame['interpretation']),
            control_mode='agent_full_auto',
            memory_bundle=rt.get_memory_record_bundle(actor),
        )
        context = json.loads(prepared.request_json)['context']
        serialized_records = context['memory']['knowledge_memories']
        assert any(
            item.get('probability_true') == 0.12
            and item.get('calibration_status') == 'uncalibrated'
            and item.get('confidence') is None
            for item in serialized_records
        )
        database_path = rt._session_store._database_path
    finally:
        rt.close()

    rt, _, _, _, _ = setup(tmp_path)
    try:
        reopened = next(
            record for record in rt.get_memory_record_bundle(actor).knowledge_memories
            if record.proposition == request['proposition']
        )
        assert reopened.probability_true == 0.12
        assert reopened.polarity == 'negative'
        assert reopened.calibration_status == 'uncalibrated'
        assert reopened.confidence is None
        assert rt._session_store._database_path == database_path
        assert len([record for record in rt.get_memory_record_bundle(actor).knowledge_memories
            if record.source_refs == tuple(request['source_refs']) and record.calibration_status == 'uncalibrated']) == 1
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


@pytest.mark.parametrize('expire_before_commit', [False, True])
def test_s4_replaces_only_calibrated_l2_dimension(tmp_path, expire_before_commit):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    key = child.child_key
    actor = child.actor_id
    try:
        initial = rt.get_dynamic_state_record(actor).storage_dump()
        initial['affect_state']['fear'] = 0.25
        rt._session_append_event(actor_id=actor, producer_ts=299, event_type='dynamic_state_event', payload=initial)
        coordinator.begin_entry(key, activation=handle, now=110.0)
        coordinator.resume_entry(key, activation=handle, now=111.0)
        pending = coordinator.prepare_l2(key, activation=handle, now=112.0)
        request = {
            'actor_id': actor, 'source_refs': [child.source_event['event_id']],
            'read_set': dict(pending.frame['actor_pin']), 'created_at': 113.0, 'expires_at': 115.0,
            'state': 'Ordinary observations.', 'target_field': 'fear', 'prior_value': 0.25,
        }
        coordinator.prepare_typed_proposal(key, activation=handle, now=113.0, task_kind='score', request=request)
        proposal = {
            'task_kind': 'score', 'request': request, 'provider_revision': LayaSystemOneProvider.PROVIDER_REVISION,
            'usage': {'input_tokens': 48, 'output_tokens': 0}, 'latency_ms': 20.0,
            'score': 2.0, 'probabilities': {str(i): float(i == 2) for i in range(5)},
            'legend': {str(i): label for i, label in enumerate(
                ('no fear', 'mild fear', 'noticeable fear', 'strong fear', 'overwhelming fear'))},
        }
        coordinator.record_typed_proposal(key, activation=handle, now=113.0, proposal=proposal)
        coordinator.accept_l2(key, activation=handle, now=113.0, output={
            'interpreted_summary': 'The actor evaluates the input.', 'interpretation_type': 'dialogue',
            'dynamic_state_delta': {'fear': 0.7, 'stress_load': 0.6},
        })
        coordinator.freeze_l2(key, activation=handle, now=114.0, score_calibrations=[{
            'target_field': 'fear', 'provider_revision': LayaSystemOneProvider.PROVIDER_REVISION,
            'revision': 'fixture:fear:linear', 'anchors': [0.0, 0.25, 0.5, 0.75, 1.0],
        }])
        before = admissions.store.event_count(actor)
        if expire_before_commit:
            with pytest.raises(ValueError, match='cognition_typed_proposal_expired'):
                coordinator.resume_l2(key, activation=handle, now=115.0)
            assert admissions.store.event_count(actor) == before
            assert rt.get_committed_affect(actor)['fear'] == 0.25
        else:
            committed = coordinator.resume_l2(key, activation=handle, now=114.5)
            assert rt.get_committed_affect(actor) == {'fear': 0.5, 'stress_load': 0.6}
            assert committed.frame['typed_score_replacements']['fear']['calibration_revision'] == 'fixture:fear:linear'
            assert sum(event['event_type'] == 'dynamic_state_event' for event in committed.plan['events']) == 1
    finally:
        rt.close()
    if not expire_before_commit:
        rt, _, coordinator, _, handle = setup(tmp_path)
        try:
            assert rt.get_committed_affect(actor) == {'fear': 0.5, 'stress_load': 0.6}
            assert coordinator.resume_l2(key, activation=handle, now=116.0) == committed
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
