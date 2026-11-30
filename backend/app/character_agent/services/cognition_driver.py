"""Character 持久阶段的 loop 调度；只有冻结请求进入共用四槽 worker。"""
import asyncio
import logging
from threading import Event
from time import monotonic, time

from app.character_agent.gateway.model_gateway import CharacterPreparedCompletion
from app.character_agent.gateway.model_provider import COMPLETION_OUTPUT_LIMIT
from app.services.cognition_wait import finish_cognition_wait


_PROVIDER_RETRY_DELAYS = (1.0, 2.0, 4.0)
_logger = logging.getLogger(__name__)


def _run_provider(request, gateway, cancelled, emit):
    return gateway.complete_prepared_request(request)


def _run_l2_provider(request, gateway, cancelled, emit):
    return gateway.complete_prepared_request_with_evidence(request)


class CharacterCognitionDriver:
    def __init__(self, *, coordinator, owner_call, slots, begin_activation, on_completed,
                 clock=time, retry_clock=monotonic):
        self.coordinator = coordinator
        self.owner_call, self.slots = owner_call, slots
        self.begin_activation, self.on_completed, self.clock = begin_activation, on_completed, clock
        self.retry_clock = retry_clock
        self._active, self._handles = {}, {}
        self._lane_by_key = {}
        self._ordinary_input_tasks = {}
        self._provider_attempts, self._retry_after = {}, {}
        self._cursor = None
        self._closed = self._polling = False

    async def _owner(self, command):
        task = asyncio.create_task(self.owner_call(command))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            # owner 中已取得的 lease 保存在 _handles，取消不能遗失未交付请求的拥有者。
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    continue
            task.result()
            raise

    def _keys(self):
        entries = self.coordinator.admissions.list_pending(limit=32, cursor=self._cursor)
        for entry in entries:
            self._lane_by_key[entry.child_key] = (
                "deep" if entry.source_kind == "goal_proposal_trigger" else "slow"
            )
        self._cursor = (entries[-1].admitted_at, entries[-1].child_key) if len(entries) == 32 else None
        return tuple(dict.fromkeys((*self._handles, *(entry.child_key for entry in entries))))

    def _release(self, key, reason):
        self._provider_attempts.pop(key, None)
        self._retry_after.pop(key, None)
        self._lane_by_key.pop(key, None)
        handle = self._handles.get(key)
        if handle is not None:
            receipt = self.coordinator.runtime.finish_actor_activation(handle, reason=reason)
            if not receipt.lock_released:
                raise RuntimeError('cognition_activation_cleanup_pending')
            self._handles.pop(key)

    async def _run_ordinary_input(self, admission):
        runtime = self.coordinator.runtime
        handle = await self._owner(lambda: self.begin_activation(admission))
        if handle is None:
            return
        released = False

        def on_finished(_turn_id, reason):
            nonlocal released
            receipt = runtime.finish_actor_activation(handle, reason=reason)
            if not receipt.lock_released:
                raise RuntimeError('cognition_activation_cleanup_pending')
            released = True

        async def release(reason):
            nonlocal released
            receipt = await self._owner(lambda: runtime.finish_actor_activation(handle, reason=reason))
            if not receipt.lock_released:
                raise RuntimeError('cognition_activation_cleanup_pending')
            released = True

        try:
            advance = await self._owner(lambda: runtime.resume_admitted_cognition_input(
                admission,
                activation_lock_ref=handle.lock_ref,
                activation_token=handle.token,
                activation_is_current=runtime.activation_is_current,
                on_finished=on_finished,
            ))
            if advance.status == 'pending':
                await finish_cognition_wait(
                    runtime=runtime,
                    advance=advance,
                    owner_call=self.owner_call,
                    slots=self.slots,
                )
        except BaseException:
            if not released:
                await release('ordinary_input_driver_failed')
            raise
        finally:
            if not released:
                await release('ordinary_input_driver_finished')

    def _ordinary_input_done(self, key, task):
        self._ordinary_input_tasks.pop(key, None)
        try:
            task.result()
        except asyncio.CancelledError:
            return
        except Exception as error:
            _logger.error('admitted ordinary cognition failed',
                exc_info=(type(error), error, error.__traceback__))

    def preempt_actor(self, actor_id: str, *, reason: str = "player_priority_preempted") -> tuple[str, ...]:
        """Release scheduled cognition so a focused player turn can own the actor.

        This is an admission handoff, not a lock bypass: the scheduled entry is
        marked stale and its lease is released before the player activation is
        attempted. Provider work is cancelled and its slot is returned.
        """
        preempted = []
        for key, handle in tuple(self._handles.items()):
            if handle.actor_id != actor_id:
                continue
            active = self._active.pop(key, None)
            if active is not None:
                _, _, slot, cancelled = active
                cancelled.set()
                slot.close()
            self._stale(key, ValueError(reason))
            preempted.append(key)
        return tuple(preempted)

    def _stale(self, key, error):
        admissions = self.coordinator.admissions
        entry, progress = admissions.read(key), admissions.read_progress(key)
        if progress is None or progress.status not in {'completed', 'stale', 'cancelled', 'failed'}:
            # Slow goal proposals have a coordinator-owned terminal receipt.  Keep
            # stale/cancelled/failed recovery on that owner boundary so a later
            # poll or process reopen can observe the same durable terminal.
            if (entry is not None and entry.source_kind == 'goal_proposal_trigger'
                    and (progress is None or progress.stage == 'goal_proposal')):
                now = self.clock()
                if str(error) == 'cognition_admission_expired' and now >= entry.expires_at:
                    self.coordinator.terminate_goal_proposal(
                        key, activation=None, now=now,
                        status='stale', reason=str(error))
                else:
                    handle = self._handles.get(key)
                    if handle is None:
                        handle = self.begin_activation(entry)
                        if handle is None:
                            return
                        self._handles[key] = handle
                    self.coordinator.terminate_goal_proposal(
                        key, activation=handle, now=now,
                        status='stale', reason=str(error))
            else:
                now = self.clock()
                with admissions.store.transaction():
                    self.coordinator.release_l2_attention(progress, reason='stale', now=now)
                    admissions.advance_progress(key=key, expected_revision=progress.revision if progress else 0,
                        stage=progress.stage if progress else 'entry', status='stale',
                        frame=progress.frame if progress else dict(actor_id=entry.actor_id, stage='entry'),
                        plan=progress.plan if progress else None, reason=str(error), now=now)
        self._release(key, 'stale')

    def _prepare(self, key):
        c = self.coordinator
        entry = c.admissions.read(key)
        progress = c.admissions.read_progress(key)
        if progress is not None and progress.status in {'completed', 'stale', 'cancelled', 'failed'}:
            if progress.status == 'completed':
                self.on_completed(entry, progress)
            self._release(key, progress.status)
            return None
        if self.clock() >= entry.expires_at:
            self._stale(key, ValueError('cognition_admission_expired'))
            return None
        try:
            if key not in self._handles:
                handle = self.begin_activation(entry)
                if handle is None:
                    return None
                self._handles[key] = handle
            handle = self._handles[key]
            # 原状态机至多跨过一个 effect 和下一 request；无模型调用在 owner 内。
            for _ in range(8):
                progress = c.admissions.read_progress(key)
                if progress is None:
                    if entry.source_kind == 'goal_proposal_trigger':
                        c.prepare_goal_proposal(key, activation=handle, now=self.clock())
                    else:
                        c.begin_entry(key, activation=handle, now=self.clock())
                elif progress.status == 'commit_started':
                    getattr(c, 'resume_'+progress.stage)(key, activation=handle, now=self.clock())
                elif progress.status == 'result_ready':
                    if progress.stage == 'goal_proposal':
                        c.accept_goal_proposal(key, activation=handle, now=self.clock())
                    else:
                        getattr(c, 'freeze_'+progress.stage)(key, activation=handle, now=self.clock())
                elif progress.status == 'stage_ready':
                    if progress.stage in {'entry', 'l2'}:
                        getattr(c, 'prepare_'+('l2' if progress.stage == 'entry' else 'l3'))(key, activation=handle, now=self.clock())
                    elif c.runtime.get_control_mode(entry.actor_id) == 'player_priority_assisted':
                        c.prepare_suggestion(key, activation=handle, now=self.clock())
                    else:
                        c.freeze_execution(key, activation=handle, now=self.clock())
                elif progress.status == 'provider_pending':
                    if self.retry_clock() < self._retry_after.get(key, 0):
                        return None
                    if progress.stage == 'goal_proposal' and progress.frame.get('deep_workflow') is not None:
                        terminal = c.validate_deep_provider_pending(
                            key, activation=handle, now=self.clock(),
                        )
                        if terminal is not None:
                            self._release(key, terminal)
                            return None
                    if progress.stage == 'l2':
                        c.validate_l2_attention_pending(progress, now=self.clock())
                    c._entry(key, handle, self.clock())
                    c._validate_provider_pin(entry.actor_id, progress.frame)
                    gateway = (
                        c.runtime._l2._gateway
                        if progress.stage == 'l2'
                        else c.runtime._l3._gateway
                    )
                    if progress.stage == 'goal_proposal':
                        self._release(key, 'provider_pending')
                    return progress.stage, progress.request_json.encode('utf-8'), gateway
                else:
                    if progress.status == 'completed':
                        self.on_completed(entry, progress)
                    self._release(key, progress.status)
                    return None
            raise RuntimeError('cognition_stage_iteration_limit')
        except ValueError as error:
            current = c.admissions.read_progress(key)
            if current is not None and current.status == 'completed':
                # 完成投递失败不抹除义务；调用方须按原terminal key幂等重放。
                raise
            self._stale(key, error)
            return None

    def _accept(self, key, stage, future):
        c = self.coordinator
        if c.admissions.read_progress(key).status in {'completed', 'stale', 'cancelled', 'failed'}:
            return True
        entry = c.admissions.read(key)
        if stage == 'goal_proposal' and self.clock() >= entry.expires_at:
            self._stale(key, ValueError('cognition_admission_expired'))
            return True
        handle = self._handles.get(key)
        if handle is None:
            handle = self.begin_activation(entry)
            if handle is None:
                return False
            self._handles[key] = handle
        try:
            completion = future.result()
            model_ref = None
            if isinstance(completion, CharacterPreparedCompletion):
                output = completion.output
                model_ref = completion.actual_model_ref
            else:
                output = completion
        except Exception as provider_error:
            if stage == 'goal_proposal':
                reason = 'provider_error:' + type(provider_error).__name__
                if (type(provider_error) is ValueError and provider_error.args == (COMPLETION_OUTPUT_LIMIT,)
                        and entry.payload.get('deep_cognition_job') is not None):
                    reason = 'deep_cognition_output_budget_exhausted'
                try:
                    c.terminate_goal_proposal(key, activation=handle, now=self.clock(),
                        status='failed', reason=reason)
                except ValueError as acceptance_error:
                    self._stale(key, acceptance_error)
                else:
                    self._release(key, 'failed')
                return True
            if stage == 'suggestion':
                self._stale(key, provider_error)
                return True
            try:
                c.accept_provider_error(key, activation=handle, now=self.clock(), stage=stage, error=provider_error)
            except Exception as acceptance_error:
                progress = c.admissions.read_progress(key)
                if (acceptance_error is provider_error and progress is not None
                        and progress.stage == stage and progress.status == 'provider_pending'):
                    attempt = self._provider_attempts.get(key, 1)
                    if attempt > len(_PROVIDER_RETRY_DELAYS):
                        self._stale(key, ValueError(
                            'cognition_provider_retry_exhausted:' + type(provider_error).__name__))
                        return True
                    # 强制在线模式保留原冻结请求；短退避避免持续外部故障压垮 owner。
                    self._provider_attempts[key] = attempt + 1
                    self._retry_after[key] = self.retry_clock() + _PROVIDER_RETRY_DELAYS[attempt - 1]
                    return True
                if isinstance(acceptance_error, ValueError):
                    self._stale(key, acceptance_error)
                    return True
                raise
        else:
            try:
                if stage == 'goal_proposal':
                    c.accept_goal_proposal_result(key, activation=handle, now=self.clock(), output=output)
                elif stage == 'l2':
                    c.accept_l2(key, activation=handle, now=self.clock(), output=output, model_ref=model_ref)
                else:
                    getattr(c, 'accept_'+stage)(key, activation=handle, now=self.clock(), output=output)
                self._provider_attempts.pop(key, None)
                self._retry_after.pop(key, None)
            except ValueError as error:
                self._stale(key, error)
            self._release(key, 'result_ready' if stage == 'goal_proposal' else 'completed')
        return True

    async def poll(self):
        if self._closed:
            return
        if self._polling:
            raise RuntimeError('cognition_driver_poll_busy')
        self._polling = True
        try:
            runtime = self.coordinator.runtime
            await self._owner(lambda: runtime.expire_pending_suggestions(
                now_server_epoch_s=int(self.clock()),
            ))
            for key, (stage, future, slot, cancelled) in tuple(self._active.items()):
                if not future.done():
                    continue
                try:
                    accepted = await self._owner(lambda: self._accept(key, stage, future))
                except BaseException:
                    slot.close()
                    raise
                if accepted:
                    slot.close()
                    self._active.pop(key)
            for key in await self._owner(self._keys):
                if key in self._active or self._closed:
                    continue
                slot = self.slots.acquire(lane=self._lane_by_key.get(key, "fast"))
                if slot is None:
                    continue
                try:
                    prepared = await self._owner(lambda: self._prepare(key))
                    if prepared is None or self._closed:
                        slot.close()
                        if self._closed:
                            await self._owner(lambda: self._release(key, 'shutdown'))
                        continue
                    stage, request, gateway = prepared
                    cancelled = Event()
                    runner = _run_l2_provider if stage == 'l2' else _run_provider
                    future = slot.submit(request, gateway, cancelled, None, runner=runner)
                    self._active[key] = stage, future, slot, cancelled
                except BaseException:
                    slot.close()
                    raise
            admissions = await self._owner(runtime.pending_cognition_input_admissions)
            for admission in admissions:
                key = admission.actor_id, admission.source_ref
                if key in self._ordinary_input_tasks or self._closed:
                    continue
                task = asyncio.create_task(self._run_ordinary_input(admission))
                self._ordinary_input_tasks[key] = task
                task.add_done_callback(lambda done, task_key=key: self._ordinary_input_done(task_key, done))
        finally:
            self._polling = False

    async def close(self):
        self._closed = True
        ordinary_tasks = tuple(self._ordinary_input_tasks.values())
        for task in ordinary_tasks:
            task.cancel()
        if ordinary_tasks:
            await asyncio.gather(*ordinary_tasks, return_exceptions=True)
        self._ordinary_input_tasks.clear()
        try:
            await self._owner(lambda: [self._release(key, 'shutdown') for key in tuple(self._handles)])
        finally:
            for _, _, slot, cancelled in self._active.values():
                cancelled.set()
                slot.close()
            self._active.clear()
