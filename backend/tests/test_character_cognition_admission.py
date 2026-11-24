"""Character 子入站使用原 session archive，不能以进程内队列冒充持久交付。"""
import json

import pytest

from app.character_agent.storage.session_store import CharacterAgentSessionStore
from test_siming_continuation import make_visual_fact_event


def service(path, *, validate=lambda _: None):
    from app.character_agent.services.cognition_admission import CharacterCognitionAdmissionService
    store = CharacterAgentSessionStore(database_path=path)
    store.initialize_recovery()
    return store, CharacterCognitionAdmissionService(store=store, assert_owner=lambda: None,
        validate_source=validate, activation_is_current=lambda lock, token: (lock, token) == ('lock', 'token'))


def request(index=0):
    return dict(source_event=make_visual_fact_event(), actor_id='char_a', delivery_id=f'delivery:{index}',
        source_kind='run_background_cognition_tick', payload={}, source_pins={'revision': 1},
        now=100., expires_at=200., producer_ts=42, parent_effect_key='parent:effect')


def test_child_admission_reopens_exactly_and_replay_does_not_extend_expiry(tmp_path):
    path = tmp_path / 'sessions.sqlite3'
    store, admissions = service(path)
    first = admissions.admit(**request())
    assert first.source_event['event_id'] == request()['source_event'].event_id
    assert first.payload == {} and first.state == 'admitted'
    assert store.event_count('char_a') == 0
    store.close()
    store, admissions = service(path)
    try:
        assert admissions.read(first.child_key) == first
        assert admissions.admit(**{**request(), 'now': 201.}) == first
        assert admissions.list_pending(limit=1) == (first,)
        with pytest.raises(ValueError, match='cognition_admission_conflict'):
            admissions.admit(**{**request(), 'expires_at': 300.})
        with pytest.raises(ValueError, match='cognition_admission_conflict'):
            admissions.admit(**{**request(), 'source_pins': {'revision': 2}})
        assert store.event_count('char_a') == 0
    finally:
        store.close()


def test_child_admission_and_pending_pointer_rollback_together(tmp_path):
    store, admissions = service(tmp_path / 'sessions.sqlite3')
    try:
        store._connection.execute("CREATE TRIGGER reject_cognition BEFORE INSERT ON character_session_cognition_heads BEGIN SELECT RAISE(ABORT, 'pending_index_failure'); END")
        with pytest.raises(Exception, match='pending_index_failure'):
            admissions.admit(**request())
        assert store._connection.execute("SELECT count(*) FROM character_session_receipts WHERE kind='cognition_admission'").fetchone()[0] == 0
        assert admissions.list_pending(limit=32) == ()
        store._connection.execute('DROP TRIGGER reject_cognition')
        assert admissions.admit(**request()).state == 'admitted'
    finally:
        store.close()


def test_child_pending_keyset_is_bounded_and_does_not_lose_over_1000(tmp_path):
    path = tmp_path / 'sessions.sqlite3'
    store, admissions = service(path)
    expected = {admissions.admit(**request(index)).child_key for index in range(1007)}
    store.close()
    store, admissions = service(path)
    try:
        seen, cursor = set(), None
        while page := admissions.list_pending(limit=32, cursor=cursor):
            assert len(page) <= 32
            assert not seen.intersection(row.child_key for row in page)
            seen.update(row.child_key for row in page)
            cursor = page[-1].admitted_at, page[-1].child_key
        assert seen == expected
        assert store.event_count('char_a') == 0
    finally:
        store.close()

@pytest.mark.parametrize('path', [None, ':memory:', ''])
def test_child_admission_rejects_non_durable_archive(path):
    from app.character_agent.services.cognition_admission import CharacterCognitionAdmissionService
    store = CharacterAgentSessionStore(database_path=path)
    store.initialize_recovery()
    try:
        with pytest.raises(ValueError, match='cognition_admission_requires_durable_session'):
            CharacterCognitionAdmissionService(store=store, assert_owner=lambda: None,
                validate_source=lambda _: None, activation_is_current=lambda *_: True)
    finally:
        store.close()


@pytest.mark.parametrize('failure', ['source', 'activation', 'payload', 'expired', 'siming_actor'])
def test_child_admission_rejected_boundary_is_zero_write(tmp_path, failure):
    from types import SimpleNamespace
    def validate(entry):
        if failure == 'source':
            raise ValueError('source_revoked')
    store, admissions = service(tmp_path / 'rejected.sqlite3', validate=validate)
    values = request()
    if failure == 'activation':
        values['activation'] = SimpleNamespace(actor_id='char_a', lock_ref='lock', token='old')
    elif failure == 'payload':
        values['payload'] = {'project_secret': 'must stay provenance only'}
    elif failure == 'expired':
        values['now'] = 200.
    elif failure == 'siming_actor':
        # 不依赖来源校验器补救 delivery 的结构/actor 绑定错误。
        values['source_kind'] = 'ingest_siming_output'
        values['payload'] = {'actor_id': 'char_b'}
    try:
        with pytest.raises(ValueError):
            admissions.admit(**values)
        assert admissions.list_pending() == ()
        assert store._connection.execute("SELECT count(*) FROM character_session_receipts WHERE kind='cognition_admission'").fetchone()[0] == 0
        assert store.event_count('char_a') == 0
    finally:
        store.close()


def test_actual_siming_delivery_is_frozen_without_perception_or_shared_payload(tmp_path):
    from types import SimpleNamespace
    from test_siming_character_dispatch_adapter import make_siming_event
    from app.services.siming_character_dispatch_adapter import SimingCharacterDispatchAdapter
    event = make_siming_event(target_ids=['char_a'])
    delivery = SimingCharacterDispatchAdapter(runtime=SimpleNamespace(supports_actor=lambda _: True)).prepare_deliveries(event).delivery_inputs[0]
    store, admissions = service(tmp_path / 'siming.sqlite3')
    values = {**request(), 'source_event': event, 'source_kind': 'ingest_siming_output',
        'delivery_id': delivery.delivery_id, 'producer_ts': delivery.producer_ts, 'payload': delivery.model_dump(mode='json'),
        'activation': SimpleNamespace(actor_id='char_a', lock_ref='lock', token='token')}
    try:
        first = admissions.admit(**values)
        values['payload']['presentation_hint'] = 'mutated'
        event.payload['presentation_hint'] = 'mutated source'
        first.payload['presentation_hint'] = 'mutated return'
        restored = admissions.read(first.child_key)
        assert restored.payload['presentation_hint'] == delivery.presentation_hint
        assert restored.source_event['payload']['presentation_hint'] == delivery.presentation_hint
        assert store.event_count('char_a') == 0
    finally:
        store.close()


def test_cognition_receipt_content_corruption_is_rejected(tmp_path):
    import json
    store, admissions = service(tmp_path / 'corrupt.sqlite3')
    first = admissions.admit(**request())
    corrupt = first.model_dump(mode='json')
    corrupt['source_pins']['revision'] = 999
    store._connection.execute("UPDATE character_session_receipts SET receipt_json=? WHERE kind='cognition_admission'", (json.dumps(corrupt),))
    store._connection.commit()
    try:
        with pytest.raises(ValueError, match='cognition_admission_digest_mismatch'):
            admissions.read(first.child_key)
        with pytest.raises(ValueError, match='cognition_admission_digest_mismatch'):
            admissions.list_pending()
    finally:
        store.close()


def test_child_admission_survives_process_exit_before_parent_receipt(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path
    path = tmp_path / 'hard-exit.sqlite3'
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join([str(Path('backend').resolve()), str(Path('backend/tests').resolve())])}
    code = "import os,sys; from test_character_cognition_admission import service,request; store,admissions=service(sys.argv[1]); admissions.admit(**request()); os._exit(0)"
    subprocess.run([sys.executable, '-c', code, str(path)], env=env, check=True, timeout=20)
    store, admissions = service(path)
    try:
        pending = admissions.list_pending()
        assert len(pending) == 1
        assert admissions.admit(**{**request(), 'now': 101.}) == pending[0]
        assert store.event_count('char_a') == 0
    finally:
        store.close()


def test_public_child_key_and_business_tick_do_not_depend_on_wall_clock(tmp_path):
    from app.character_agent.services.cognition_admission import CharacterCognitionAdmissionService
    store, admissions = service(tmp_path / 'tick.sqlite3')
    try:
        first = admissions.admit(**request())
        assert first.child_key == CharacterCognitionAdmissionService.key_for(
            source_event_id=request()['source_event'].event_id, actor_id='char_a', delivery_id='delivery:0')
        assert first.producer_ts == 42 and first.admitted_at == 100.
        with pytest.raises(ValueError, match='cognition_admission_conflict'):
            admissions.admit(**{**request(), 'producer_ts': 43})
        assert admissions.read(first.child_key).producer_ts == 42
    finally:
        store.close()


def test_original_admission_without_business_tick_stays_readable_without_inventing_time(tmp_path):
    import hashlib
    import json
    store, admissions = service(tmp_path / 'legacy-tick.sqlite3')
    first = admissions.admit(**request())
    raw = first.model_dump(mode='json')
    raw.pop('producer_ts')
    inputs = {key: value for key, value in raw.items() if key not in {
        'schema_version', 'child_key', 'admitted_at', 'state', 'input_digest'}}
    raw['input_digest'] = hashlib.sha256(json.dumps(inputs, ensure_ascii=False, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    store._connection.execute("UPDATE character_session_receipts SET receipt_json=? WHERE kind='cognition_admission'", (json.dumps(raw),))
    store._connection.commit()
    try:
        original = admissions.read(first.child_key)
        assert original.producer_ts is None and original.admitted_at == 100.
        with pytest.raises(ValueError, match='cognition_admission_conflict'):
            admissions.admit(**request())
    finally:
        store.close()


def test_goal_proposal_can_enter_durable_provider_pending_and_reopen_exactly(tmp_path):
    path = tmp_path / 'goal-proposal.sqlite3'
    store, admissions = service(path)
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {
        'source_ref': 'outcome:1', 'goal_proposal_trigger': {
            'eligible': True, 'trigger_kind': 'phase_change', 'frame_digest': 'frame:1',
            'goal_revision': 2,
        },
    })
    entry = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
            'evidence_refs': [trigger['event_id']], 'source_contract': {
                'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
            }}})
    frame = {'actor_id': 'char_a', 'child_key': entry.child_key, 'stage': 'goal_proposal'}
    request_json = '{"contract":"goal_proposal:v1"}'
    pending = admissions.advance_progress(key=entry.child_key, expected_revision=0,
        stage='goal_proposal', status='provider_pending', frame=frame,
        request_json=request_json, now=101.)
    assert pending.status == 'provider_pending'
    store.close()

    store, admissions = service(path)
    try:
        restored = admissions.read_progress(entry.child_key)
        assert restored == pending
        assert admissions.advance_progress(key=entry.child_key, expected_revision=0,
            stage='goal_proposal', status='provider_pending', frame=frame,
            request_json=request_json, now=102.) == pending
    finally:
        store.close()


def test_deep_goal_progress_can_advance_one_frozen_round_and_replay_after_reopen(tmp_path):
    path = tmp_path / 'deep-goal.sqlite3'
    store, admissions = service(path)
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {
        'source_ref': 'outcome:1', 'goal_proposal_trigger': {
            'eligible': True, 'trigger_kind': 'phase_change', 'frame_digest': 'frame:1',
            'goal_revision': 2,
        },
    })
    entry = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
            'evidence_refs': [trigger['event_id']], 'source_contract': {
                'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
            }}})
    initial_frame = {
        'actor_id': 'char_a', 'child_key': entry.child_key, 'stage': 'goal_proposal',
        'deep_workflow': {'job': {'job_id': 'deep:1'}, 'model_calls': 0, 'round_history': []},
    }
    first_request = '{"output_contract":"deep_cognition:v1","context":{"job":{"job_id":"deep:1"},"model_role":"ordinary","round_id":"deep:1:round:0"}}'
    first = admissions.advance_progress(key=entry.child_key, expected_revision=0,
        stage='goal_proposal', status='provider_pending', frame=initial_frame,
        request_json=first_request, now=101.)
    next_frame = {
        **initial_frame,
        'deep_workflow': {
            'job': {'job_id': 'deep:1'}, 'model_calls': 1,
            'round_history': [{'model_role': 'ordinary', 'analysis_summary': 'partial'}],
        },
    }
    second_request = '{"output_contract":"deep_cognition:v1","context":{"job":{"job_id":"deep:1"},"model_role":"deep","round_id":"deep:1:round:1"}}'
    second = admissions.advance_progress(key=entry.child_key, expected_revision=first.revision,
        stage='goal_proposal', status='provider_pending', frame=next_frame,
        request_json=second_request, now=102.)
    store.close()

    store, admissions = service(path)
    try:
        assert admissions.read_progress(entry.child_key) == second
        assert admissions.advance_progress(key=entry.child_key, expected_revision=first.revision,
            stage='goal_proposal', status='provider_pending', frame=next_frame,
            request_json=second_request, now=103.) == second
        with pytest.raises(ValueError, match='cognition_progress_conflict'):
            admissions.advance_progress(key=entry.child_key, expected_revision=first.revision,
                stage='goal_proposal', status='provider_pending', frame=next_frame,
                request_json=first_request, now=103.)
    finally:
        store.close()


def test_deep_goal_progress_can_finish_a_frozen_model_round(tmp_path):
    store, admissions = service(tmp_path / 'deep-goal-final-round.sqlite3')
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {
        'source_ref': 'outcome:1', 'goal_proposal_trigger': {
            'eligible': True, 'trigger_kind': 'phase_change', 'frame_digest': 'frame:1',
            'goal_revision': 2,
        },
    })
    entry = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
            'evidence_refs': [trigger['event_id']], 'source_contract': {
                'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
            }}})
    first_evidence = {
        'role': 'ordinary', 'requested_provider_kind': 'openai_compatible',
        'requested_model_ref': 'shared-model', 'requested_reasoning_effort': 'low',
        'call_provider_kind': 'openai_compatible', 'submitted_model_ref': 'shared-model',
        'transport_succeeded': True, 'usage_output_tokens': 42,
    }
    final_evidence = {
        **first_evidence, 'role': 'deep', 'requested_reasoning_effort': 'high',
    }
    initial_frame = {
        'actor_id': 'char_a', 'child_key': entry.child_key, 'stage': 'goal_proposal',
        'deep_workflow': {'job': {'job_id': 'deep:1'}, 'model_calls': 0, 'round_history': []},
    }
    first_request = json.dumps({'output_contract': 'deep_cognition:v1', 'context': {
        'job': {'job_id': 'deep:1'}, 'model_role': 'ordinary', 'round_id': 'deep:1:round:0',
    }})
    first = admissions.advance_progress(key=entry.child_key, expected_revision=0,
        stage='goal_proposal', status='provider_pending', frame=initial_frame,
        request_json=first_request, now=101.)
    ordinary_round = {
        'round_id': 'deep:1:round:0', 'model_role': 'ordinary',
        'analysis_summary': 'Compare the evidence.', 'tool_call_ids': [],
        'tool_results': [], 'model_evidence': first_evidence,
    }
    next_frame = {
        **initial_frame,
        'deep_workflow': {'job': {'job_id': 'deep:1'}, 'model_calls': 1,
            'round_history': [ordinary_round]},
    }
    second_request = json.dumps({'output_contract': 'deep_cognition:v1', 'context': {
        'job': {'job_id': 'deep:1'}, 'model_role': 'deep', 'round_id': 'deep:1:round:1',
    }})
    pending = admissions.advance_progress(key=entry.child_key, expected_revision=first.revision,
        stage='goal_proposal', status='provider_pending', frame=next_frame,
        request_json=second_request, now=102.)
    final_round = {
        'round_id': 'deep:1:round:1', 'model_role': 'deep',
        'analysis_summary': 'Reassess the goal.', 'tool_call_ids': [],
        'tool_results': [], 'model_evidence': final_evidence,
    }
    final_frame = {
        **initial_frame,
        'deep_workflow': {'job': {'job_id': 'deep:1'}, 'model_calls': 2,
            'round_history': [ordinary_round, final_round]},
    }
    completion = {'deep_proposal': {'proposal_id': 'proposal:1'}, 'model_evidence': final_evidence}

    rewritten_round = {
        **ordinary_round, 'model_evidence': {**first_evidence, 'usage_output_tokens': 0},
    }
    rewritten_frame = {
        **final_frame, 'deep_workflow': {
            **final_frame['deep_workflow'], 'round_history': [rewritten_round, final_round],
        },
    }
    writes = store._connection.total_changes
    with pytest.raises(ValueError, match='cognition_progress_transition_invalid'):
        admissions.advance_progress(key=entry.child_key, expected_revision=pending.revision,
            stage='goal_proposal', status='result_ready', frame=rewritten_frame,
            completion=completion, request_json=second_request, now=103.)
    assert admissions.read_progress(entry.child_key) == pending
    assert store._connection.total_changes == writes

    result = admissions.advance_progress(key=entry.child_key, expected_revision=pending.revision,
        stage='goal_proposal', status='result_ready', frame=final_frame,
        completion=completion, request_json=second_request, now=103.)

    assert result.status == 'result_ready'
    assert result.frame['deep_workflow']['model_calls'] == 2
    assert result.completion == completion
    store.close()


def test_goal_trigger_rejects_uncommitted_caller_supplied_source_without_writes(tmp_path):
    store, admissions = service(tmp_path / 'uncommitted-trigger.sqlite3')
    payload = {'trigger_kind': 'phase_change', 'trigger_source_ref': 'caller:invented',
        'evidence_refs': ['caller:invented']}
    try:
        with pytest.raises(ValueError, match='goal_proposal_trigger_source_uncommitted'):
            admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger', 'payload': payload})
        assert admissions.list_pending() == ()
        assert store.event_count('char_a') == 0
        assert store.list_receipts('char_a', 'cognition_admission') == {}
    finally:
        store.close()


def test_goal_trigger_rejects_committed_event_without_eligible_outcome_metadata(tmp_path):
    store, admissions = service(tmp_path / 'ineligible-trigger.sqlite3')
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {'source_ref': 'outcome:1'})
    payload = {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
        'evidence_refs': [trigger['event_id']], 'source_contract': {
            'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
        }}
    try:
        with pytest.raises(ValueError, match='goal_proposal_trigger_ineligible'):
            admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger', 'payload': payload})
        assert admissions.list_pending() == ()
        assert store.list_receipts('char_a', 'cognition_admission') == {}
    finally:
        store.close()


def test_goal_trigger_rejects_kind_or_frame_revision_mismatch(tmp_path):
    store, admissions = service(tmp_path / 'mismatched-trigger.sqlite3')
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {
        'goal_proposal_trigger': {
            'eligible': True, 'trigger_kind': 'phase_change', 'frame_digest': 'frame:1',
            'goal_revision': 2,
        },
    })
    try:
        for changed in ({'trigger_kind': 'repeated_failure'}, {'frame_digest': 'frame:2'}, {'goal_revision': 3}):
            source = dict(trigger['payload']['goal_proposal_trigger'], **changed)
            payload = {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
                'evidence_refs': [trigger['event_id']], 'source_contract': source}
            with pytest.raises(ValueError, match='goal_proposal_trigger_source_mismatch'):
                admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger', 'payload': payload})
        assert admissions.list_pending() == ()
    finally:
        store.close()


def test_only_one_pending_goal_proposal_child_per_actor(tmp_path):
    store, admissions = service(tmp_path / 'one-goal-proposal.sqlite3')
    trigger_one = store.append_event('char_a', 'goal_trigger_source', 42, {'source_ref': 'outcome:1',
        'goal_proposal_trigger': {'eligible': True, 'trigger_kind': 'phase_change',
            'frame_digest': 'frame:1', 'goal_revision': 2}})
    def trigger_payload(event, kind, digest, revision):
        return {'trigger_kind': kind, 'trigger_source_ref': event['event_id'],
            'evidence_refs': [event['event_id']], 'source_contract': {
                'trigger_kind': kind, 'frame_digest': digest, 'goal_revision': revision,
            }}
    first = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': trigger_payload(trigger_one, 'phase_change', 'frame:1', 2)})
    trigger_two = store.append_event('char_a', 'goal_trigger_source', 43, {'source_ref': 'outcome:2',
        'goal_proposal_trigger': {'eligible': True, 'trigger_kind': 'repeated_failure',
            'frame_digest': 'frame:2', 'goal_revision': 2}})
    try:
        with pytest.raises(ValueError, match='cognition_goal_proposal_actor_pending'):
            admissions.admit(**{**request(1), 'source_kind': 'goal_proposal_trigger',
                'payload': trigger_payload(trigger_two, 'repeated_failure', 'frame:2', 2)})
        assert admissions.read(first.child_key) == first
        assert len(admissions.list_pending()) == 1
        assert store.list_receipts('char_a', 'cognition_admission').keys() == {first.child_key}
    finally:
        store.close()


def test_goal_proposal_pending_does_not_block_non_goal_cognition_admission(tmp_path):
    store, admissions = service(tmp_path / 'goal-and-fast.sqlite3')
    trigger = store.append_event('char_a', 'goal_trigger_source', 42, {'source_ref': 'outcome:1',
        'goal_proposal_trigger': {'eligible': True, 'trigger_kind': 'phase_change',
            'frame_digest': 'frame:1', 'goal_revision': 2}})
    slow = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger['event_id'],
            'evidence_refs': [trigger['event_id']], 'source_contract': {
                'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
            }}})
    try:
        fast = admissions.admit(**request(1))
        assert slow.child_key != fast.child_key
        assert len(admissions.list_pending()) == 2
    finally:
        store.close()


def test_terminal_goal_proposal_releases_actor_pending_slot(tmp_path):
    store, admissions = service(tmp_path / 'terminal-goal-proposal.sqlite3')
    trigger_one = store.append_event('char_a', 'goal_trigger_source', 42, {'source_ref': 'outcome:1',
        'goal_proposal_trigger': {'eligible': True, 'trigger_kind': 'phase_change',
            'frame_digest': 'frame:1', 'goal_revision': 2}})
    first = admissions.admit(**{**request(), 'source_kind': 'goal_proposal_trigger',
        'payload': {'trigger_kind': 'phase_change', 'trigger_source_ref': trigger_one['event_id'],
            'evidence_refs': [trigger_one['event_id']], 'source_contract': {
                'trigger_kind': 'phase_change', 'frame_digest': 'frame:1', 'goal_revision': 2,
            }}})
    frame = {'actor_id': 'char_a', 'child_key': first.child_key, 'stage': 'goal_proposal'}
    pending = admissions.advance_progress(key=first.child_key, expected_revision=0,
        stage='goal_proposal', status='provider_pending', frame=frame,
        request_json='{"contract":"goal_proposal:v1"}', now=101.)
    admissions.advance_progress(key=first.child_key, expected_revision=pending.revision,
        stage='goal_proposal', status='stale', frame=frame, now=102., reason='source_changed')
    trigger_two = store.append_event('char_a', 'goal_trigger_source', 43, {'source_ref': 'outcome:2',
        'goal_proposal_trigger': {'eligible': True, 'trigger_kind': 'repeated_failure',
            'frame_digest': 'frame:2', 'goal_revision': 2}})
    try:
        second = admissions.admit(**{**request(1), 'source_kind': 'goal_proposal_trigger',
            'payload': {'trigger_kind': 'repeated_failure', 'trigger_source_ref': trigger_two['event_id'],
                'evidence_refs': [trigger_two['event_id']], 'source_contract': {
                    'trigger_kind': 'repeated_failure', 'frame_digest': 'frame:2', 'goal_revision': 2,
                }}})
        assert second.child_key != first.child_key
        assert len(admissions.list_pending()) == 1
    finally:
        store.close()

@pytest.mark.parametrize('tick', [None, True, '42'])
def test_new_admission_requires_actual_integer_business_tick(tmp_path, tick):
    store, admissions = service(tmp_path / 'missing-tick.sqlite3')
    try:
        with pytest.raises(ValueError):
            admissions.admit(**{**request(), 'producer_ts': tick})
        assert admissions.list_pending() == ()
    finally:
        store.close()
