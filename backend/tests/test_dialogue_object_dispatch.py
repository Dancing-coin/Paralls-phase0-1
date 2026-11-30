"""Dialogue cognition must retain existing ESM execution output."""
import json
from threading import Event, get_ident
from time import time

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.character_agent.runtime.cognition_continuation import CognitionAdvance
from app.models.character_agent_runtime import CharacterGoalCommand, CharacterInterpretation
from test_dialogue_completion_lifecycle import begin, complete, coordinator, event, response_count
from test_character_object_execution import vertical


def command(contract):
    return CharacterGoalCommand(actor_id='char_a', command_type='interact',
        ttl_ms=1500, causation_id=contract.causation_id, correlation_id=contract.correlation_id,
        producer_ts=contract.producer_ts,
        execution_payload={'execution_contract': contract.model_dump(mode='json')})


def test_dialogue_cognition_offers_original_contract_before_next_provider(tmp_path, monkeypatch):
    owner = coordinator()
    with vertical(tmp_path) as (execution, runtime, esm, source, world, sessions, clock, contract):
        monkeypatch.setattr(owner.runtime, 'revoke_execution_dispatches', runtime.revoke_execution_dispatches)
        monkeypatch.setattr(main, 'character_object_execution', execution)
        monkeypatch.setattr(owner, '_prepare_cognition',
            lambda *_: CognitionAdvance('completed', result=[command(contract)]))
        advance = begin(owner)
        messages = owner.drain_execution_messages(advance.job.ticket_id)
        assert len(messages) == 1 and messages[0]['message_type'] == 'character_agent_execution'
        assert messages[0]['payload']['idempotency_key'] == contract.idempotency_key
        assert messages[0]['payload']['target_refs'] == contract.target_refs
        assert owner.drain_execution_messages(advance.job.ticket_id) == []
        # Egress is not settlement. Only the existing execution owner commits.
        before = world.get_last_global_sequence()
        _, _, result, receipt = execution.execute(contract)
        assert receipt.committed and result.settlement_status == 'committed'
        assert world.get_last_global_sequence() > before
        after = world.get_last_global_sequence()
        assert execution.execute(contract)[3].transaction_id == receipt.transaction_id
        assert world.get_last_global_sequence() == after
        owner.cancel(advance.job.ticket_id, reason='cancelled')


def test_speech_and_tts_remain_pending_after_action_is_offered(tmp_path, monkeypatch):
    owner = coordinator()
    with vertical(tmp_path) as (execution, runtime, esm, source, world, sessions, clock, contract):
        monkeypatch.setattr(owner.runtime, 'revoke_execution_dispatches', runtime.revoke_execution_dispatches)
        monkeypatch.setattr(main, 'character_object_execution', execution)
        speech = CharacterGoalCommand(actor_id='char_a', command_type='speak', ttl_ms=1500,
            causation_id='speech-and-action', correlation_id='speech-and-action',
            producer_ts=contract.producer_ts, dialogue_text='A concrete warning.')
        monkeypatch.setattr(owner, '_prepare_execution',
            lambda commands, actor_id: main._as_character_agent_execution_envelopes(
                [command(contract)] if commands else [],
            ))
        monkeypatch.setattr(owner, '_prepare_cognition',
            lambda *_: CognitionAdvance('completed', result=[speech]))

        advance = begin(owner)
        assert advance.job.stage == 'tts'
        messages = owner.drain_execution_messages(advance.job.ticket_id)

        assert len(messages) == 1
        assert messages[0]['payload']['idempotency_key'] == contract.idempotency_key
        assert main.activation_lock_is_active('char_a')
        assert response_count() == 0
        assert world.get_transaction(contract.idempotency_key) is None

        _, _, result, receipt = execution.execute(contract)
        assert receipt.committed and result.settlement_status == 'committed'
        assert response_count() == 0
        assert main.activation_lock_is_active('char_a')

        while advance.status == 'pending':
            advance, _ = complete(owner, advance)
        assert advance.status == 'completed'
        assert response_count() == 1
        assert not main.activation_lock_is_active('char_a')


def test_tts_failure_does_not_create_successful_synthesis_or_playback_receipt(monkeypatch):
    owner = coordinator()
    speech = CharacterGoalCommand(actor_id='char_a', command_type='speak', ttl_ms=1500,
        causation_id='tts-failure', correlation_id='tts-failure', producer_ts=90210,
        dialogue_text='This synthesis should fail.')
    monkeypatch.setattr(owner, '_prepare_cognition',
        lambda *_: CognitionAdvance('completed', result=[speech]))
    monkeypatch.setattr(main.character_service.tts, 'synthesize',
        lambda *_: (_ for _ in ()).throw(RuntimeError('tts failed')))

    advance = begin(owner)
    assert advance.job.stage == 'tts'
    failed, completion = complete(owner, advance)

    timeline = owner.runtime.get_session_timeline('char_a')
    assert failed.status == 'failed'
    assert completion == json.dumps({'error': 'RuntimeError: tts failed'}).encode()
    assert response_count() == 0
    assert not any(row['event_type'] == 'character_agent_speech_playback_receipt' for row in timeline)
    assert owner.runtime.pending_actor_activations() == ()


@pytest.mark.parametrize('ending', ['cancel', 'disconnect', 'context_change', 'actor_unauthorized', 'bare_actor_id'])
def test_ended_or_stale_dialogue_does_not_drain_execution(tmp_path, monkeypatch, ending):
    owner = coordinator()
    with vertical(tmp_path) as (execution, runtime, esm, source, world, sessions, clock, contract):
        monkeypatch.setattr(main, 'character_object_execution', execution)
        monkeypatch.setattr(owner, '_prepare_cognition',
            lambda *_: CognitionAdvance('completed', result=[command(contract)]))
        if ending in {'actor_unauthorized', 'bare_actor_id'}:
            from app.services.websocket_session_auth_service import WebSocketSessionEnrollment
            now = int(time())
            credential = owner.auth.create_trusted_local_launch_credential(principal_ref='p1',
                allowed_actor_refs=('character:char_c',) if ending == 'actor_unauthorized' else ('char_a',),
                issued_at=now, expires_at=now + 60)
            binding = owner.auth.bind_session(WebSocketSessionEnrollment(credential_kind='trusted_local_launch',
                credential=credential, protocol_version=1), remote_host='127.0.0.1', now=now).binding
            owner.bind('connection:test', binding)
        advance = begin(owner)
        ticket = advance.job.ticket_id
        if ending == 'cancel':
            owner.cancel(ticket, reason='cancelled')
        elif ending == 'disconnect':
            owner.disconnect('connection:test')
        elif ending == 'context_change':
            owner.runtime.set_background_mode('char_a', 'active')
        assert owner.drain_execution_messages(ticket) == []
        assert not owner.runtime.pending_actor_activations()


def test_speech_cognition_is_not_echoed_as_second_execution(monkeypatch):
    owner = coordinator()
    speech = CharacterGoalCommand(actor_id='char_a', command_type='speak', ttl_ms=1500,
        causation_id='speech', correlation_id='speech', producer_ts=90210,
        dialogue_text='direct speech')
    monkeypatch.setattr(owner, '_prepare_cognition',
        lambda *_: CognitionAdvance('completed', result=[speech]))
    advance = begin(owner)
    assert owner.drain_execution_messages(advance.job.ticket_id) == []
    while advance.status == 'pending':
        advance, _ = complete(owner, advance)
    assert json.loads(advance.messages_json)[0]['payload']['content'] == 'direct speech'


def test_finishing_slow_cognition_does_not_offer_fast_execution_twice(tmp_path, monkeypatch):
    from dataclasses import replace

    owner = coordinator()
    owner.runtime._record_interpretation_event('char_a', 90209, CharacterInterpretation(
        actor_id='char_a', interpreted_summary='Someone approaches.',
        interpretation_type='social_signal', salience_score=.4,
        ambiguity_level='low', risk_level='low', opportunity_level='medium'))
    with vertical(tmp_path) as (execution, runtime, _, _, _, _, _, contract):
        monkeypatch.setattr(owner.runtime, 'revoke_execution_dispatches', runtime.revoke_execution_dispatches)
        monkeypatch.setattr(main, 'character_object_execution', execution)
        commit = owner.runtime.commit_cognition_result

        def commit_with_object_action(job, **kwargs):
            progress = commit(job, **kwargs)
            return replace(progress, result=[command(contract)]) if progress.result else progress

        monkeypatch.setattr(owner.runtime, 'commit_cognition_result', commit_with_object_action)
        first = begin(owner)
        try:
            slow, _ = complete(owner, first)
            assert slow.status == 'pending'
            assert len(owner.drain_execution_messages(first.job.ticket_id)) == 1
            response, _ = complete(owner, slow)
            assert response.status == 'pending'
            assert owner.drain_execution_messages(first.job.ticket_id) == []
        finally:
            owner.cancel(first.job.ticket_id, reason='test_complete')


def test_cancelled_dialogue_revokes_an_offered_but_uncommitted_execution(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from time import monotonic

    from app.services.dialogue_continuation import DialogueCoordinator

    with vertical(tmp_path) as (execution, runtime, esm, source, world, sessions, clock, contract):
        handle = SimpleNamespace(actor_id='char_a', lock_ref='lock:char_a', token='activation:char_a')
        monkeypatch.setattr(runtime, 'activation_is_current', lambda *_: True)
        monkeypatch.setattr(runtime, 'finish_actor_activation', lambda *_args, **_kwargs:
            SimpleNamespace(lock_released=True, stop_reason=''))

        def prepare_execution(commands, _actor_id):
            if not commands:
                return []
            execution.offer(contract)
            return [{'message_type': 'character_agent_execution',
                     'payload': contract.model_dump(mode='json')}]

        owner = DialogueCoordinator(
            runtime=runtime,
            character_service=SimpleNamespace(
                prepare_dialogue=lambda *_args, **_kwargs: b'{}',
                dialogue=SimpleNamespace(_gateway=object()),
            ),
            auth=SimpleNamespace(resolve_binding=lambda _session_ref: None),
            begin_activation=lambda _event, _deadline: (handle, None),
            prepare_cognition=lambda *_args: CognitionAdvance('completed', result=[command(contract)]),
            speech_content=lambda _commands: '',
            finish_response=lambda _response: None,
            prepare_execution=prepare_execution,
        )
        monkeypatch.setattr(owner, '_capture_pin', lambda _turn: ())
        owner.connect('connection:test')
        request = event().model_copy(update={'room_id': 'r', 'scene_id': 's', 'zone_id': 'z'})
        advance = owner.begin(
            request.model_dump_json().encode(),
            connection_ref='connection:test',
            deadline_monotonic=monotonic() + 60,
        )
        assert advance.status == 'pending'
        ticket = advance.job.ticket_id
        assert owner.drain_execution_messages(ticket)[0]['message_type'] == 'character_agent_execution'
        before = world.get_last_global_sequence()
        owner.cancel(ticket, reason='cancelled')

        with pytest.raises(ValueError, match='execution_dispatch_revoked'):
            execution.execute(contract)
        assert world.get_last_global_sequence() == before
        assert world.get_transaction(contract.idempotency_key) is None


def test_revoked_execution_dispatch_stays_revoked_after_runtime_restart(tmp_path):
    from app.character_agent.storage.session_store import CharacterAgentSessionStore
    from app.services.character_agent_runtime import CharacterAgentRuntime

    with vertical(tmp_path) as (execution, runtime, _, _, _, _, clock, contract):
        execution.offer(contract)
        runtime.revoke_execution_dispatches(
            ((contract.actor_id, contract.idempotency_key),),
            reason='cancelled',
            producer_ts=contract.producer_ts,
        )

        recovered = CharacterAgentRuntime(session_store=CharacterAgentSessionStore(
            database_path=tmp_path / 'sessions.sqlite3'))
        try:
            with pytest.raises(ValueError, match='execution_dispatch_revoked'):
                recovered.verify_execution_dispatch(
                    contract, process_epoch=execution._epoch, now_ms=clock[0])
        finally:
            recovered.close()


def test_websocket_dispatch_before_blocked_dialogue_then_original_owner_receipt(tmp_path, monkeypatch):
    from app.character_agent.execution.object_execution import CharacterObjectExecution

    main.reset_runtime_state()
    with TestClient(main.component_app, client=('127.0.0.1', 47112)) as client:
        with vertical(tmp_path) as (sample_execution, sample_runtime, esm, source, world, sessions, clock, contract):
            runtime = main.character_agent_runtime
            main.runtime_execution.submit(lambda: runtime._l1._snapshots.update(
                char_a=sample_runtime._l1._snapshots['char_a'])).result(2)
            execution = CharacterObjectExecution(runtime=runtime, owner=esm, source=source,
                scopes=sample_execution._scopes.values(), clock_ms=lambda: clock[0])
            main.runtime_execution.submit(lambda: runtime._session_store.append_event('char_a',
                'character_agent_execution_request', 10, contract.model_dump(mode='json'))).result(2)
            monkeypatch.setattr(main, 'character_object_execution', execution)
            owner = main.runtime_execution.submit(main._get_dialogue_coordinator).result(2)
            monkeypatch.setattr(owner, '_prepare_cognition',
                lambda *_: CognitionAdvance('completed', result=[command(contract)]))
            started, release = Event(), Event()
            gateway = main.character_service.dialogue._gateway
            original_stream = gateway.stream_prepared_request
            def stream(request_json, *, cancelled):
                started.set()
                assert release.wait(5)
                yield from original_stream(request_json, cancelled=cancelled)
            monkeypatch.setattr(gateway, 'stream_prepared_request', stream)
            owner_thread = main.runtime_execution.submit(get_ident).result(2)
            mutations = []
            original_execute = execution.execute
            def execute(received):
                mutations.append(get_ident())
                return original_execute(received)
            monkeypatch.setattr(execution, 'execute', execute)
            with client.websocket_connect('/ws') as websocket:
                try:
                    now = int(time())
                    credential = main.runtime_execution.submit(lambda:
                        owner.auth.create_trusted_local_launch_credential(principal_ref='p1',
                            allowed_actor_refs=('character:char_a', 'character:char_c'), issued_at=now, expires_at=now + 60)).result(2)
                    websocket.send_json({'message_type': 'websocket_session_bind', 'payload': {
                        'credential_kind': 'trusted_local_launch', 'credential': credential, 'protocol_version': 1}})
                    assert websocket.receive_json()['payload']['accepted']
                    assert websocket.receive_json()['payload']['session_ref']
                    request = event().model_copy(update={'room_id': 'r', 'scene_id': 's', 'zone_id': 'z'})
                    websocket.send_json({'message_type': 'player_input', 'payload': request.model_dump()})
                    acknowledgement = websocket.receive_json()
                    assert acknowledgement['payload']['accepted'], acknowledgement
                    assert websocket.receive_json()['message_type'] == 'dialogue_stream_start'
                    outbound = websocket.receive_json()
                    assert outbound['message_type'] == 'character_agent_execution', outbound
                    assert outbound['payload'] == contract.model_dump(mode='json')
                    assert started.wait(2)
                    before = world.get_last_global_sequence()
                    websocket.send_json(outbound)
                    receipt = websocket.receive_json()
                    assert receipt['message_type'] == 'ack' and receipt['payload']['accepted'], receipt
                    transaction_id = receipt['payload']['owner_receipt']['transaction_id']
                    assert world.get_transaction(transaction_id) is not None
                    assert world.get_last_global_sequence() > before
                    assert mutations == [owner_thread]
                    websocket.send_json({'message_type': 'dialogue_stream_cancel', 'payload': {
                        'request_id': request.request_id}})
                    trailing_messages = []
                    while True:
                        message = websocket.receive_json()
                        if (message['message_type'] == 'ack'
                                and message['payload'].get('route') == 'dialogue_stream_cancel'):
                            cancel_ack = message
                            break
                        trailing_messages.append(message)
                    assert cancel_ack['payload']['accepted'] is True
                    assert any(message['message_type'] == 'action_request'
                               for message in trailing_messages)
                    stream_end = websocket.receive_json()
                    assert stream_end['message_type'] == 'dialogue_stream_end'
                    assert stream_end['payload']['status'] == 'cancelled'
                    assert world.get_transaction(transaction_id) is not None
                    sequence_after_commit = world.get_last_global_sequence()
                    assert execution.execute(contract)[3].transaction_id == transaction_id
                    assert world.get_last_global_sequence() == sequence_after_commit
                finally:
                    release.set()
