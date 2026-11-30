"""对话 owner 续执行；跨线程只交付冻结请求和独立 provider。"""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
import json
import math
import os
from threading import BoundedSemaphore, Lock
from time import monotonic, time
from uuid import uuid4

from app.models.ai_output import DialogueResponse
from app.models.dialogue_audio import DialogueAudio
from app.models.player_input import DialogueSubmit
from app.character_agent.runtime.cognition_continuation import PreparedCognitionJob
from app.character_agent.models.speech_lease import SpeechLease
from app.character_agent.expression.utterance_safety import UtteranceRejected, ensure_safe_utterance


_MAX_COGNITION_PROVIDER_ATTEMPTS = 4


def _json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


@dataclass(frozen=True)
class PreparedDialogueJob:
    ticket_id: str
    token: str
    stage: str
    actor_id: str
    request_json: bytes
    speech_lease: SpeechLease | None = None


@dataclass(frozen=True)
class DialogueAdvance:
    status: str
    job: PreparedDialogueJob | None = None
    concurrent_jobs: tuple[tuple[PreparedDialogueJob, object], ...] = ()
    provider: object = None
    messages_json: bytes = b'[]'
    reason: str = ''
    fallback_used: bool = False
    replayed: bool = False


@dataclass
class _PendingDialogue:
    event: DialogueSubmit
    handle: object
    connection_ref: str
    binding_pin: tuple
    speech_deadline_monotonic: float
    job: PreparedDialogueJob | None = None
    cognition_jobs: dict[str, tuple[PreparedCognitionJob, PreparedDialogueJob]] = field(default_factory=dict)
    cognition_retry_attempts: dict[str, int] = field(default_factory=dict)
    pin: tuple = ()
    response: DialogueResponse | None = None
    context_actor_ids: tuple[str, ...] = ()
    fallback_used: bool = False
    execution_commands_offered: bool = False
    execution_dispatch_keys: tuple[tuple[str, str], ...] = ()
    cognition_context_json: bytes = b''
    execution_commands_json: bytes = b'[]'


class DialogueCoordinator:
    def __init__(self, *, runtime, character_service, auth, begin_activation,
                 prepare_cognition, speech_content, finish_response, prepare_execution):
        self.runtime = runtime
        self.character_service = character_service
        self.auth = auth
        self._begin_activation = begin_activation
        self._prepare_cognition = prepare_cognition
        self._speech_content = speech_content
        self._finish_response = finish_response
        self._prepare_execution = prepare_execution
        self._connections = {}
        self._pending = {}
        self._receipts = OrderedDict()
        self._accepting = True

    def connect(self, connection_ref: str) -> None:
        self._connections[connection_ref] = ()

    def bind(self, connection_ref: str, binding) -> None:
        self.cancel_connection(connection_ref, reason='session_changed')
        self._connections[connection_ref] = self._binding_pin(binding)

    @staticmethod
    def _binding_pin(binding) -> tuple:
        return () if binding is None else (binding.session_ref, binding.connection_epoch, binding.lease_expires_at)

    def _connection_current(self, connection_ref, pin) -> bool:
        if connection_ref not in self._connections or self._connections[connection_ref] != pin:
            return False
        if not pin:
            return True
        binding = self.auth.resolve_binding(pin[0])
        return (binding is not None and binding.binding_state == 'bound_active'
                and self._binding_pin(binding) == pin and int(time()) <= binding.lease_expires_at)

    def begin(self, event_json: bytes, *, connection_ref: str, deadline_monotonic: float) -> DialogueAdvance:
        if not math.isfinite(deadline_monotonic):
            raise ValueError('dialogue deadline must be finite')
        event = DialogueSubmit.model_validate_json(event_json)
        pin = self._connections.get(connection_ref, ())
        if not self._accepting or not self._connection_current(connection_ref, pin):
            return DialogueAdvance('requeued', reason='connection_invalid')
        if len(self._pending) >= 4:
            return DialogueAdvance('requeued', reason='provider_capacity')
        if any(turn.connection_ref == connection_ref and turn.event.request_id == event.request_id
               for turn in self._pending.values()):
            return DialogueAdvance('requeued', reason='dialogue_stream_duplicate')
        handle, receipt = self._begin_activation(event, deadline_monotonic)
        if handle is None:
            return DialogueAdvance('requeued', reason=receipt.stop_reason if receipt else 'activation_not_owned')
        ticket_id = uuid4().hex
        turn = _PendingDialogue(event, handle, connection_ref, pin, deadline_monotonic,
                                context_actor_ids=(handle.actor_id,))
        self._pending[ticket_id] = turn
        try:
            def cognition_finished(_turn_id, reason):
                if reason != 'completed':
                    self.cancel(ticket_id, reason=reason)
            cognition = self._prepare_cognition(event, handle, cognition_finished)
            return self._after_cognition(ticket_id, turn, cognition)
        except BaseException:
            self.cancel(ticket_id, reason='failed')
            raise

    def _stage(self, ticket_id, turn, stage, request_json, provider, *, cognition_job=None):
        if stage == 'cognition':
            context = json.loads(request_json).get('context', {})
            if 'capability_envelope' in context or 'cognition_policy' in context:
                contract = _json({key: context[key] for key in
                    ('capability_envelope', 'cognition_policy', 'turn_id', 'effective_profile') if key in context})
                if turn.cognition_context_json and turn.cognition_context_json != contract:
                    raise ValueError('dialogue_cognition_contract_changed')
                turn.cognition_context_json = contract
        speaker = turn.handle.actor_id
        lease = None
        if stage != 'cognition':
            speaker = (turn.response.actor_id if turn.response is not None else
                       turn.event.actor_id if turn.event.player_id == 'character_agent' else turn.event.target_actor_id)
            target = (turn.response.target_actor_id if turn.response is not None else
                      turn.event.target_actor_id if turn.event.player_id == 'character_agent' else turn.event.actor_id)
            lease = self.runtime.speech_lease_for_activation(
                turn.handle,
                request_id=turn.event.request_id,
                target_actor_id=target,
                actor_id=speaker,
            )
        if cognition_job is not None:
            for pending, attempt in turn.cognition_jobs.values():
                if pending == cognition_job:
                    return DialogueAdvance('pending', job=attempt, provider=provider)
        job = PreparedDialogueJob(ticket_id, uuid4().hex, stage, speaker, request_json, lease)
        turn.job = job
        turn.pin = self._capture_pin(turn)
        if cognition_job is not None:
            turn.cognition_jobs[job.token] = (cognition_job, job)
        return DialogueAdvance('pending', job=job, provider=provider, fallback_used=turn.fallback_used)

    def _capture_pin(self, turn):
        return tuple((actor, self.runtime._capture_cognition_pin(actor)) for actor in turn.context_actor_ids)

    def _after_cognition(self, ticket_id, turn, advance):
        if advance.result is not None and not turn.execution_commands_offered:
            turn.execution_commands_json = _json([command.model_dump(mode='json')
                for command in advance.result or []])
            turn.pin = self._capture_pin(turn)
        if advance.status == 'pending':
            cognition_jobs = tuple(job for job in (advance.next_job, *advance.concurrent_jobs) if job is not None)
            if not cognition_jobs:
                raise ValueError('dialogue_cognition_pending_job_missing')
            staged = []
            for cognition_job in cognition_jobs:
                gateway = (self.runtime._l2._gateway if cognition_job.task_kind == 'l2_reasoning'
                           else self.runtime._l3._gateway)
                staged.append(self._stage(ticket_id, turn, 'cognition', cognition_job.request_json,
                    gateway, cognition_job=cognition_job))
            primary = staged[0]
            concurrent = tuple((item.job, item.provider) for item in staged[1:])
            return replace(primary, concurrent_jobs=concurrent)
        if advance.status != 'completed':
            self.cancel(ticket_id, reason=advance.reason or advance.status)
            return DialogueAdvance('requeued', reason=advance.reason)
        if advance.result is not None and not turn.execution_commands_offered:
            turn.execution_commands_json = _json([command.model_dump(mode='json')
                for command in advance.result or []])
        content = self._speech_content(advance.result or [])
        if content:
            # cognition 直接发言始终属于被激活的接收者；agent fallback 才沿用发起者。
            turn.response = self.character_service.build_dialogue_response(
                turn.event, {'content': content, 'tone': 'neutral'}).model_copy(update={
                    'actor_id': turn.event.target_actor_id, 'target_actor_id': turn.event.actor_id})
            return self._tts(ticket_id, turn)
        inherited = json.loads(turn.cognition_context_json) if turn.cognition_context_json else None
        speaker = turn.event.actor_id if turn.event.player_id == 'character_agent' else turn.event.target_actor_id
        if inherited is not None and inherited['capability_envelope']['actor_id'] != speaker:
            inherited = None
        if inherited is None:
            inherited = self.runtime.freeze_dialogue_cognition_context(turn.event)
        request = self.character_service.prepare_dialogue(turn.event,
            **({'cognition_context': inherited} if inherited is not None else {}))
        turn.context_actor_ids = tuple(dict.fromkeys((turn.handle.actor_id, speaker)))
        return self._stage(ticket_id, turn, 'dialogue_generation', request, self.character_service.dialogue._gateway)

    def execution_is_current(self, ticket_id: str) -> bool:
        turn = self._pending.get(ticket_id)
        if turn is None:
            return False
        binding = self.auth.resolve_binding(turn.binding_pin[0]) if turn.binding_pin else None
        current = (self._connection_current(turn.connection_ref, turn.binding_pin)
                   and self.runtime.activation_is_current(turn.handle.lock_ref, turn.handle.token)
                   and self._capture_pin(turn) == turn.pin
                   and (not turn.binding_pin or (binding is not None
                        and 'character:' + turn.handle.actor_id in binding.allowed_actor_refs)))
        if not current:
            self.cancel(ticket_id, reason='execution_context_invalid')
        return current

    def drain_execution_messages(self, ticket_id: str) -> list[dict]:
        # Called on the runtime owner, immediately before transport.
        turn = self._pending.get(ticket_id)
        if turn is None or turn.execution_commands_json == b'[]':
            return []
        if not self.execution_is_current(ticket_id):
            return []
        commands = json.loads(turn.execution_commands_json)
        turn.execution_commands_json = b'[]'
        messages = self._prepare_execution(commands, turn.handle.actor_id)
        turn.execution_dispatch_keys = tuple(dict.fromkeys(
            (str(payload.get('actor_id', '') or payload.get('actor_ref', '')).removeprefix('character:'),
             str(payload.get('idempotency_key', '') or ''))
            for message in messages
            if message.get('message_type') == 'character_agent_execution'
            and isinstance((payload := message.get('payload')), dict)
            and payload.get('turn_id')
            and payload.get('idempotency_key')
        ))
        turn.execution_commands_offered = True
        # Offering the original dispatch lease writes the actor session.
        turn.pin = self._capture_pin(turn)
        return messages

    def _tts(self, ticket_id, turn):
        response = turn.response
        return self._stage(ticket_id, turn, 'tts', _json({'actor_id': response.actor_id, 'content': response.content}),
                           self.character_service.tts)

    def advance(self, job: PreparedDialogueJob, completion_json: bytes) -> DialogueAdvance:
        completion = json.loads(completion_json)
        fingerprint = _json(completion)
        cached = self._receipts.get(job.token)
        if cached is not None:
            old_job, old_payload, receipt = cached
            if old_job == job and old_payload == fingerprint:
                return replace(receipt, replayed=True)
            return DialogueAdvance('zero_write', reason='completion_conflict')
        turn = self._pending.get(job.ticket_id)
        cognition_entry = (turn.cognition_jobs.get(job.token)
            if turn is not None and job.stage == 'cognition' else None)
        if turn is None or (job.stage == 'cognition' and
                (cognition_entry is None or cognition_entry[1] != job)) or (
                job.stage != 'cognition' and turn.job != job):
            return DialogueAdvance('zero_write', reason='dialogue_token_invalid')
        reason = ''
        if job.speech_lease is not None and not job.speech_lease.permits(now_monotonic=monotonic(), actor_id=job.actor_id):
            reason = 'speech_lease_expired'
        elif not self._connection_current(turn.connection_ref, turn.binding_pin):
            reason = 'connection_invalid'
        elif not self.runtime.activation_is_current(turn.handle.lock_ref, turn.handle.token):
            reason = 'activation_invalid'
        elif job.stage != 'cognition' and self._capture_pin(turn) != turn.pin:
            reason = 'context_stale'
        if reason:
            self.cancel(job.ticket_id, reason=reason)
            return DialogueAdvance('zero_write', reason=reason)
        try:
            if job.stage == 'cognition':
                cognition_job, _ = turn.cognition_jobs.pop(job.token)
                if completion.get('cancelled'):
                    self.cancel(job.ticket_id, reason='cancelled', cognition_turn_id=cognition_job.turn_id)
                    return DialogueAdvance('cancelled', reason='cancelled')
                if 'error' in completion and os.getenv('CHARACTER_MODEL_REQUIRE_ONLINE', '').strip() == '1':
                    attempts = turn.cognition_retry_attempts.get(cognition_job.job_id, 0) + 1
                    turn.cognition_retry_attempts[cognition_job.job_id] = attempts
                    if attempts >= _MAX_COGNITION_PROVIDER_ATTEMPTS:
                        self.cancel(job.ticket_id, reason='cognition_provider_retry_exhausted',
                                    cognition_turn_id=cognition_job.turn_id)
                        result = DialogueAdvance('failed', reason='cognition_provider_retry_exhausted')
                    else:
                        gateway = (self.runtime._l2._gateway if cognition_job.task_kind == 'l2_reasoning'
                                   else self.runtime._l3._gateway)
                        result = self._stage(job.ticket_id, turn, 'cognition', job.request_json,
                            gateway, cognition_job=cognition_job)
                else:
                    turn.cognition_retry_attempts.pop(cognition_job.job_id, None)
                    kwargs = ({'error': RuntimeError(str(completion['error']))} if 'error' in completion
                              else {'output': completion['output']})
                    advance = self.runtime.commit_cognition_result(cognition_job, **kwargs)
                    result = self._after_cognition(job.ticket_id, turn, advance)
            elif completion.get('no_speech'):
                reason = 'no_speech:' + completion['reason']
                self.cancel(job.ticket_id, reason=reason)
                result = DialogueAdvance('failed', reason=reason)
            elif job.stage == 'tts' and 'error' in completion:
                lease = job.speech_lease
                if lease is None or turn.response is None:
                    raise ValueError('speech_synthesis_failure_identity_missing')
                self.runtime.record_speech_synthesis_failure({
                    'actor_id': lease.actor_id,
                    'request_id': lease.request_id,
                    'failure_code': 'synthesis_failed',
                    'producer_ts': turn.response.producer_ts,
                })
                self.cancel(job.ticket_id, reason='failed')
                result = DialogueAdvance('failed', reason='speech_synthesis_failed')
            elif 'error' in completion or completion.get('cancelled'):
                self.cancel(job.ticket_id, reason='failed' if 'error' in completion else 'cancelled')
                result = DialogueAdvance('failed' if 'error' in completion else 'cancelled', reason=str(completion.get('error', '')))
            elif job.stage == 'dialogue_generation':
                turn.response = self.character_service.build_dialogue_response(turn.event, completion['output'])
                turn.fallback_used = bool(completion.get('fallback_used', False))
                result = self._tts(job.ticket_id, turn)
            else:
                audio = DialogueAudio.model_validate(completion['output'])
                response = turn.response.model_copy(update={'audio': audio})
                messages = self._finish_response(response)
                self.cancel(job.ticket_id, reason='completed')
                result = DialogueAdvance('completed', messages_json=_json(messages), fallback_used=turn.fallback_used)
        except BaseException:
            self.cancel(job.ticket_id, reason='failed')
            raise
        self._receipts[job.token] = (job, fingerprint, result)
        while len(self._receipts) > 32:
            self._receipts.popitem(last=False)
        return result

    def cancel(self, ticket_id: str, *, reason: str, cognition_turn_id: str | None = None) -> DialogueAdvance:
        # 先从 admission 中移除；子 continuation 的结束不拥有外层 activation。
        turn = self._pending.pop(ticket_id, None)
        if turn is None:
            return DialogueAdvance('zero_write', reason='dialogue_token_invalid')
        try:
            if reason != 'completed' and turn.execution_dispatch_keys:
                self.runtime.revoke_execution_dispatches(
                    turn.execution_dispatch_keys, reason=reason,
                    producer_ts=turn.event.producer_ts,
                )
            if cognition_turn_id is None and turn.cognition_jobs:
                cognition_turn_id = next(iter(turn.cognition_jobs.values()))[0].turn_id
            if cognition_turn_id is not None:
                self.runtime.cancel_cognition_turn(cognition_turn_id, reason=reason)
        finally:
            receipt = self.runtime.finish_actor_activation(turn.handle, reason=reason)
            if not receipt.lock_released:
                raise RuntimeError(receipt.stop_reason or 'activation_release_failed')
        return DialogueAdvance('cancelled', reason=reason)

    def cancel_connection(self, connection_ref: str, *, reason: str) -> None:
        first_error = None
        for ticket_id, turn in tuple(self._pending.items()):
            if turn.connection_ref == connection_ref:
                try:
                    self.cancel(ticket_id, reason=reason)
                except Exception as error:
                    first_error = first_error or error
        if first_error is not None:
            raise first_error

    def disconnect(self, connection_ref: str) -> None:
        self._connections.pop(connection_ref, None)
        self.cancel_connection(connection_ref, reason='disconnected')

    def close(self, *, reason='shutdown') -> None:
        self._accepting = False
        first_error = None
        for connection_ref in tuple(self._connections):
            try:
                self.cancel_connection(connection_ref, reason=reason)
            except Exception as error:
                first_error = first_error or error
        self._connections.clear()
        self._receipts.clear()
        for cleanup in (self.runtime.reset_cognition_jobs, self.runtime.reset_actor_activations):
            try:
                cleanup()
            except Exception as error:
                first_error = first_error or error
        if first_error is not None:
            raise first_error


def run_dialogue_provider(job: PreparedDialogueJob, provider, cancelled, emit) -> bytes:
    """不接收 runtime、会话、generator 或 owner closure；异常只作为 JSON 文本返回。"""
    try:
        def no_longer_permitted():
            return cancelled.is_set() or (job.speech_lease is not None and not
                job.speech_lease.permits(now_monotonic=monotonic(), actor_id=job.actor_id))

        if no_longer_permitted():
            return _json({'cancelled': True})
        if job.stage == 'cognition':
            return _json({'output': provider.complete_prepared_request(job.request_json)})
        if job.stage == 'tts':
            request = json.loads(job.request_json)
            ensure_safe_utterance(request['content'], actor_id=request['actor_id'])
            audio = provider.synthesize(request['actor_id'], request['content'])
            if no_longer_permitted():
                return _json({'cancelled': True})
            return _json({'output': audio.model_dump(mode='json')})
        for item in provider.stream_prepared_request(job.request_json, cancelled=no_longer_permitted):
            if job.speech_lease is not None and not job.speech_lease.permits(now_monotonic=monotonic(), actor_id=job.actor_id):
                return _json({'cancelled': True})
            if cancelled.is_set():
                # An uncooperative provider still owns its slot until it exits.
                # Drop its chunks without pretending the remote work stopped.
                if item['event'] in {'completed', 'cancelled'}:
                    return _json({'cancelled': True})
                continue
            if item['event'] == 'delta':
                emit(str(item['delta']))
            elif item['event'] == 'completed':
                return _json({'output': item['output'], 'fallback_used': bool(item.get('fallback_used', False))})
            elif item['event'] == 'cancelled':
                return _json({'cancelled': True})
            else:
                raise ValueError('unsupported dialogue provider event')
        raise ValueError('dialogue provider ended without completion')
    except UtteranceRejected as error:
        return _json({'no_speech': True, 'reason': error.reason_code})
    except Exception as error:
        return _json({'error': f'{type(error).__name__}: {error}'})


class DialogueProviderSlots:
    """Eight bounded provider slots with capacity reserved for cognition lanes."""
    def __init__(self):
        self._slots = BoundedSemaphore(8)
        self._lane_slots = {
            "shared": BoundedSemaphore(4),
            "fast": BoundedSemaphore(2),
            "slow": BoundedSemaphore(1),
            "deep": BoundedSemaphore(1),
        }
        self._executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix='dialogue-provider')
        self._speech_lock = Lock()
        self._active_speech: set[tuple[str, str]] = set()

    def acquire_speech(self, job: PreparedDialogueJob):
        key = (job.actor_id, job.ticket_id)
        with self._speech_lock:
            if key in self._active_speech:
                raise UtteranceRejected("speech_synthesis_pending")
            slot = self.acquire()
            if slot is not None:
                slot.speech_key = key
                self._active_speech.add(key)
            return slot

    def acquire(self, *, lane="shared"):
        lane_slots = self._lane_slots.get(lane)
        if lane_slots is None:
            raise ValueError("dialogue_provider_lane_invalid")
        if not lane_slots.acquire(blocking=False):
            return None
        if not self._slots.acquire(blocking=False):
            lane_slots.release()
            return None
        return _ProviderSlot(self, lane_slots)


class _ProviderSlot:
    def __init__(self, pool, lane_slots):
        self.pool, self.lane_slots = pool, lane_slots
        self._lock = Lock()
        self._future = None
        self._closed = False
        self.speech_key: tuple[str, str] | None = None

    def submit(self, job, provider, cancelled, emit, *, runner=None):
        with self._lock:
            if self._closed or (self._future is not None and not self._future.done()):
                raise RuntimeError('dialogue provider slot is unavailable')
            self._future = self.pool._executor.submit(run_dialogue_provider if runner is None else runner,
                job, provider, cancelled, emit)
            return self._future

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            future = self._future

        def release_slots():
            if self.speech_key is not None:
                with self.pool._speech_lock:
                    self.pool._active_speech.remove(self.speech_key)
            self.pool._slots.release()
            self.lane_slots.release()

        if future is None:
            release_slots()
        else:
            future.add_done_callback(lambda _: release_slots())
