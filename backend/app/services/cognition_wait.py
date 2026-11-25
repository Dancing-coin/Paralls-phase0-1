"""普通感知事实已提交后的临时等待；不产生 durable delivery 声明。"""
import asyncio
from functools import partial
from threading import Event
from time import monotonic, monotonic_ns

from app.character_agent.runtime.cognition_continuation import CognitionAdvance


_SLOT_RETRY_SECONDS = 0.02
_ATTENTION_REJECTIONS = {
    'attention_concurrent_task_limit', 'attention_energy_insufficient',
    'attention_policy_revision_stale', 'attention_reservation_expired',
    'attention_reservation_inactive', 'attention_resource_values_unknown',
}


def _complete(request, gateway, cancelled, emit, *, queued_at_ns, include_model_evidence):
    provider_started_ns = monotonic_ns()
    try:
        evidence_completion = getattr(gateway, 'complete_prepared_request_with_evidence', None)
        if include_model_evidence and evidence_completion is not None:
            return evidence_completion(request), None
        output = gateway.complete_prepared_request(request)
    except Exception as error:
        return None, error
    evidence = output.get('laya_evidence') if isinstance(output, dict) else None
    measurement = evidence.get('measurement') if isinstance(evidence, dict) else None
    if isinstance(measurement, dict):
        measurement['local_queue_wait_ms'] = round(max(0, provider_started_ns - queued_at_ns) / 1_000_000, 3)
    return output, None


async def finish_cognition_wait(*, runtime, advance, owner_call, slots, connection_current=None,
                                on_completed=None, on_decision_ready=None):
    turn_id = advance.next_job.turn_id if advance.next_job else None
    pending_jobs = []
    active_jobs = {}
    ready_jobs = {}
    queued_at_ns = {}
    cancelled = Event()

    def enqueue_jobs(current):
        jobs = tuple(job for job in (current.next_job, *current.concurrent_jobs) if job is not None)
        for job in jobs:
            if job.job_id not in queued_at_ns:
                pending_jobs.append(job)
                queued_at_ns[job.job_id] = monotonic_ns()

    try:
        enqueue_jobs(advance)
        while advance.status == 'pending':
            deadlines = [job.deadline_monotonic for job in pending_jobs]
            deadlines.extend(job.deadline_monotonic for job, _ in active_jobs.values())
            deadlines.extend(job.deadline_monotonic for job in ready_jobs.values())
            if not deadlines:
                raise ValueError('pending cognition has no scheduled jobs')
            deadline = min(deadlines)
            if monotonic() >= deadline:
                advance = await owner_call(lambda: runtime.cancel_cognition_turn(
                    turn_id, reason='deadline_expired'))
                break
            for job in tuple(pending_jobs):
                lane = "fast" if job.lane == "fast_decision" else "slow"
                slot = slots.acquire(lane=lane)
                if slot is None:
                    continue
                pending_jobs.remove(job)

                def prepare_gateway():
                    if connection_current is not None and not connection_current():
                        return None, 'connection_stale', None
                    rejection = runtime.cognition_dispatch_rejection(job)
                    if rejection:
                        return None, rejection, None
                    try:
                        runtime.reserve_perceived_l2_attention(job)
                        restored = runtime.prepare_perceived_laya_attention(job)
                    except ValueError as error:
                        if str(error) == 'cognition_laya_work_stale':
                            return None, 'stale_context', None
                        if str(error) not in _ATTENTION_REJECTIONS:
                            raise
                        return None, error, None
                    gateway = runtime._l2._gateway if job.task_kind == 'l2_reasoning' else runtime._l3._gateway
                    return gateway, None, restored

                try:
                    gateway, rejection, restored = await owner_call(prepare_gateway)
                except BaseException:
                    slot.close()
                    raise
                if isinstance(rejection, ValueError):
                    slot.close()
                    future = asyncio.get_running_loop().create_future()
                    future.set_result((None, rejection))
                    ready_jobs[future] = job
                    continue
                if rejection == 'unknown_or_invalid_job':
                    slot.close()
                    return CognitionAdvance('zero_write', reason=rejection)
                if rejection is not None or monotonic() >= job.deadline_monotonic:
                    slot.close()
                    reason = rejection or 'deadline_expired'
                    advance = await owner_call(lambda: runtime.cancel_cognition_turn(
                        turn_id, reason=reason))
                    break

                if restored is not None:
                    slot.close()
                    future = asyncio.get_running_loop().create_future()
                    future.set_result((restored, None))
                    ready_jobs[future] = job
                    continue

                worker = slot.submit(job.request_json, gateway, cancelled, None,
                    runner=partial(_complete, queued_at_ns=queued_at_ns[job.job_id],
                        include_model_evidence=job.lane == 'slow_analysis'))
                future = asyncio.wrap_future(worker)
                active_jobs[future] = (job, slot)

            if advance.status != 'pending':
                break
            fast_pending = (
                any(job.lane == 'fast_decision' for job in pending_jobs)
                or any(job.lane == 'fast_decision' for job, _ in active_jobs.values())
                or any(job.lane == 'fast_decision' for job in ready_jobs.values())
            )
            # Publish the fast result before handing a completed L2 result to its owner.
            ready = [future for future, job in ready_jobs.items()
                     if not fast_pending or job.lane == 'fast_decision']
            if not ready and not active_jobs:
                await asyncio.sleep(min(_SLOT_RETRY_SECONDS, max(0., deadline - monotonic())))
                continue

            timeout = max(0., deadline - monotonic())
            if pending_jobs:
                timeout = min(timeout, _SLOT_RETRY_SECONDS)
            if not ready:
                done, _ = await asyncio.wait(active_jobs, timeout=timeout,
                    return_when=asyncio.FIRST_COMPLETED)
                for future in done:
                    job, slot = active_jobs.pop(future)
                    slot.close()
                    ready_jobs[future] = job
                continue

            for future in ready:
                job = ready_jobs.pop(future)
                output, error = future.result()

                def commit():
                    if connection_current is not None and not connection_current():
                        return runtime.cancel_cognition_turn(turn_id, reason='connection_stale')
                    return runtime.commit_cognition_result(job, output=output, error=error)

                advance = await owner_call(commit)
                if (job.lane == 'fast_decision' and advance.result is not None
                        and on_decision_ready is not None):
                    decision_result = on_decision_ready(advance)
                    if asyncio.iscoroutine(decision_result):
                        await decision_result
                if advance.status == 'completed' and on_completed is not None:
                    on_completed(advance)
                enqueue_jobs(advance)
                if advance.status != 'pending':
                    break
        return advance
    finally:
        cancelled.set()
        try:
            if turn_id is not None:
                # 反复取消不能遗失已在 owner 排队的收口；不撤销感知前缀。
                cleanup = asyncio.create_task(owner_call(lambda: runtime.cancel_cognition_turn(turn_id, reason='transport_finished')))
                while not cleanup.done():
                    try:
                        await asyncio.shield(cleanup)
                    except asyncio.CancelledError:
                        continue
                cleanup.result()
        finally:
            for _, slot in active_jobs.values():
                slot.close()
