import asyncio
import json
from threading import Event, get_ident
from time import monotonic_ns

import pytest

from app.services.dialogue_continuation import DialogueProviderSlots
from app.services.cognition_wait import finish_cognition_wait
from app.models.character_agent_runtime import CharacterInterpretation
from test_cognition_completion_revision import runtime, perceived, finish


def test_wait_persists_reported_model_for_perceived_l2(tmp_path):
    from app.character_agent.gateway.model_gateway import CharacterPreparedCompletion
    from app.character_agent.storage.session_store import CharacterAgentSessionStore

    async def run():
        path = tmp_path / "sessions.sqlite3"
        rt = runtime(session_store=CharacterAgentSessionStore(database_path=path))
        slots = DialogueProviderSlots()
        gateway = rt._l2._gateway
        gateway.complete_prepared_request_with_evidence = lambda request: CharacterPreparedCompletion(
            output=gateway.complete_prepared_request(request), actual_model_ref="ordinary-reported",
        )

        async def owner_call(command):
            return command()

        try:
            advance = rt.prepare_cognition_job(
                source_kind="ingest_character_perceived_event",
                payload=perceived(),
                parallel_decision=True,
            )
            [slow] = advance.concurrent_jobs
            terminal = await finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
            )
            assert terminal.status == "completed"
        finally:
            slots._executor.shutdown(wait=True)
            rt.close()
        restored = runtime(session_store=CharacterAgentSessionStore(database_path=path))
        try:
            receipt = restored._session_store.read_receipt(
                "char_a", kind="cognition_stage", key=f"{slow.job_id}/effects",
            )
            assert receipt["plan"]["after"]["cognition_proposal"]["model_ref"] == "ordinary-reported"
        finally:
            restored.close()

    asyncio.run(run())


def test_wait_uses_shared_worker_and_preserves_original_result():
    async def run():
        rt, sync = runtime(), runtime()
        expected, _ = finish(sync, sync.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived()))
        owner = get_ident()
        threads = []
        gateway = rt._l2._gateway
        original = gateway.complete_prepared_request
        def complete(request):
            threads.append(get_ident())
            return original(request)
        gateway.complete_prepared_request = complete
        async def owner_call(command):
            return command()
        slots = DialogueProviderSlots()
        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            result = await finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call, slots=slots)
            assert result.status == 'completed'
            assert result.result == expected
            assert threads and all(thread != owner for thread in threads)
            assert rt.pending_cognition_jobs() == ()
        finally:
            slots._executor.shutdown(wait=True)
    asyncio.run(run())


def test_fast_decision_is_reported_while_slow_l2_provider_is_still_pending():
    async def run():
        rt = runtime()
        slow_started = Event()
        release_slow = Event()
        fast_decision_ready = asyncio.Event()
        fast_results = []
        gateway = rt._l2._gateway
        original = gateway.complete_prepared_request

        def complete(request_json):
            task_kind = json.loads(request_json)['task_kind']
            if task_kind == 'l2_reasoning':
                slow_started.set()
                assert release_slow.wait(5)
            return original(request_json)

        gateway.complete_prepared_request = complete
        rt._record_interpretation_event(
            'char_a', 100,
            CharacterInterpretation(
                actor_id='char_a', interpreted_summary='A trusted person approaches.',
                interpretation_type='social_signal', salience_score=0.4,
                ambiguity_level='low', risk_level='low', opportunity_level='medium',
            ),
        )

        def on_completed(advance):
            if advance.result is not None:
                fast_results.append(advance.result)
                fast_decision_ready.set()

        async def owner_call(command):
            return command()

        slots = DialogueProviderSlots()
        try:
            advance = rt.prepare_cognition_job(
                source_kind='ingest_character_perceived_event', payload=perceived(ts=300),
                parallel_decision=True,
            )
            waiting = asyncio.create_task(finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
                on_decision_ready=on_completed,
            ))

            assert await asyncio.to_thread(slow_started.wait, 2)
            await asyncio.wait_for(fast_decision_ready.wait(), timeout=2)
            assert fast_results and fast_results[0]
            assert not release_slow.is_set()

            release_slow.set()
            result = await waiting
            assert result.status == 'completed'
            assert len(fast_results) == 1
        finally:
            release_slow.set()
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_fast_slow_wait_dispatches_each_job_once_with_one_slot_available():
    async def run():
        rt = runtime()
        slots = DialogueProviderSlots()
        occupied = [slots.acquire() for _ in range(3)]
        rt._record_interpretation_event(
            'char_a', 100,
            CharacterInterpretation(
                actor_id='char_a', interpreted_summary='A trusted person approaches.',
                interpretation_type='social_signal', salience_score=0.4,
                ambiguity_level='low', risk_level='low', opportunity_level='medium',
            ),
        )

        async def owner_call(command):
            return command()

        try:
            advance = rt.prepare_cognition_job(
                source_kind='ingest_character_perceived_event', payload=perceived(),
                parallel_decision=True,
            )
            result = await finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
                on_decision_ready=lambda _: occupied.pop().close(),
            )
            assert result.status == 'completed'
            assert [json.loads(request)['task_kind'] for request in rt._l2._gateway.requests] == [
                'l3_planning', 'l2_reasoning',
            ]
        finally:
            for slot in occupied:
                slot.close()
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_publish_fast_decision_before_committing_already_finished_slow_result(monkeypatch):
    async def run():
        rt = runtime()
        slots = DialogueProviderSlots()
        release_fast = Event()
        gateway = rt._l2._gateway
        complete = gateway.complete_prepared_request
        original_wait = asyncio.wait

        async def wait_for_worker(futures, **kwargs):
            done, pending = await original_wait(futures, **kwargs)
            if done:
                release_fast.set()
            return done, pending

        def complete_in_order(request):
            if json.loads(request)['task_kind'] == 'l3_planning':
                assert release_fast.wait(4)
            return complete(request)

        async def owner_call(command):
            return command()

        def interpretation_committed():
            return any(event['event_type'] == 'character_interpretation_event'
                       for event in rt.get_session_timeline('char_a'))

        def publish(advance):
            assert advance.result
            assert not interpretation_committed()

        monkeypatch.setattr(asyncio, 'wait', wait_for_worker)
        monkeypatch.setattr(gateway, 'complete_prepared_request', complete_in_order)
        try:
            advance = rt.prepare_cognition_job(
                source_kind='ingest_character_perceived_event', payload=perceived(), parallel_decision=True,
            )
            completed = await finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots, on_decision_ready=publish,
            )
            assert completed.status == 'completed'
            assert interpretation_committed()
        finally:
            release_fast.set()
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_fast_slot_saturation_does_not_block_slow_lane_or_delay_fast_retry():
    async def run():
        rt = runtime()
        slots = DialogueProviderSlots()
        held = [slots.acquire(lane="fast") for _ in range(2)]
        slow_started, release_slow = Event(), Event()
        fast_ready = asyncio.Event()
        gateway = rt._l2._gateway
        complete = gateway.complete_prepared_request

        def blocked_slow(request):
            if json.loads(request)["task_kind"] == "l2_reasoning":
                slow_started.set()
                assert release_slow.wait(8)
            return complete(request)

        gateway.complete_prepared_request = blocked_slow

        async def owner_call(command):
            return command()

        waiting = None
        try:
            advance = rt.prepare_cognition_job(
                source_kind="ingest_character_perceived_event",
                payload=perceived(),
                parallel_decision=True,
            )
            waiting = asyncio.create_task(finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
                on_decision_ready=lambda _: fast_ready.set(),
            ))
            assert await asyncio.to_thread(slow_started.wait, 2)
            assert not fast_ready.is_set()
            held.pop().close()
            await asyncio.wait_for(fast_ready.wait(), timeout=2)
            assert not release_slow.is_set()
            release_slow.set()
            assert (await waiting).status == "completed"
        finally:
            release_slow.set()
            if waiting is not None and not waiting.done():
                waiting.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await waiting
            for slot in held:
                slot.close()
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_local_provider_slot_wait_is_measured_separately():
    async def run():
        rt = runtime()
        gateway = rt._l3._gateway
        original = gateway.complete_prepared_request

        def complete(request_json):
            output = original(request_json)
            request = json.loads(request_json)
            if request["task_kind"] == "l3_planning":
                output["laya_evidence"] = {
                    "measurement": {
                        "input_received_monotonic_ns": request["context"]["input_received_monotonic_ns"],
                        "decision_ready_monotonic_ns": monotonic_ns(),
                        "queue_wait_ms": 7.5,
                    },
                }
            return output

        gateway.complete_prepared_request = complete

        class DelayedSecondSlot:
            def __init__(self):
                self.pool = DialogueProviderSlots()
                self.calls = 0
                self.waiting = Event()
                self.release = Event()

            def acquire(self, *, lane="shared"):
                self.calls += 1
                if self.calls >= 2 and not self.release.is_set():
                    self.waiting.set()
                    return None
                return self.pool.acquire(lane=lane)

        slots = DelayedSecondSlot()

        async def owner_call(command):
            return command()

        try:
            advance = rt.prepare_cognition_job(
                source_kind="ingest_character_perceived_event",
                payload=perceived(),
            )
            waiting = asyncio.create_task(finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
            ))
            assert await asyncio.to_thread(slots.waiting.wait, 2)
            await asyncio.sleep(0.05)
            slots.release.set()
            result = await waiting

            execution = next(
                event["payload"]["stage_event"]["payload"]
                for event in rt.get_session_timeline("char_a")
                if event["event_type"] == "character_turn_stage_recorded"
                and event["payload"].get("stage") == "execution"
            )
            measurement = execution["laya_evidence"]["measurement"]
            assert result.status == "completed"
            assert measurement["local_queue_wait_ms"] >= 30
            assert measurement["queue_wait_ms"] == 7.5
        finally:
            slots.release.set()
            slots.pool._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_cancel_keeps_perception_and_rejects_late_completion_without_freeing_busy_slot():
    async def run():
        rt = runtime()
        started, release = Event(), Event()
        gateway = rt._l2._gateway
        original = gateway.complete_prepared_request
        def complete(request):
            started.set()
            assert release.wait(5)
            return original(request)
        gateway.complete_prepared_request = complete
        async def owner_call(command):
            return command()
        slots = DialogueProviderSlots()
        held = []
        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            job = advance.next_job
            before = list(rt._session_store.list_events('char_a'))
            task = asyncio.create_task(finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call, slots=slots))
            for _ in range(200):
                if started.is_set():
                    break
                await asyncio.sleep(.005)
            assert started.is_set()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert rt.pending_cognition_jobs() == ()
            assert list(rt._session_store.list_events('char_a')) == before
            for _ in range(3):
                held.append(slots.acquire())
            assert all(held) and slots.acquire(lane="slow") is None
            release.set()
            output = original(job.request_json)
            assert rt.commit_cognition_result(job, output=output).status == 'zero_write'
            assert list(rt._session_store.list_events('char_a')) == before
        finally:
            release.set()
            for slot in held:
                if slot:
                    slot.close()
            slots._executor.shutdown(wait=True)
    asyncio.run(run())


def test_cancel_while_waiting_for_shared_capacity_cleans_only_its_turn():
    async def run():
        rt = runtime()
        async def owner_call(command):
            return command()
        slots = DialogueProviderSlots()
        held = [slots.acquire() for _ in range(4)]
        held.extend(slots.acquire(lane=lane) for lane in ("fast", "fast", "slow", "deep"))
        assert all(held)
        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            other = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived('char_b'))
            before = rt._session_store.list_all_events()
            task = asyncio.create_task(finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call, slots=slots))
            await asyncio.sleep(.02)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert rt.pending_cognition_jobs() == (other.next_job,)
            assert rt._session_store.list_all_events() == before
            assert rt._l2._gateway.requests == []
            rt.cancel_cognition_turn(other.next_job.turn_id)
        finally:
            for slot in held:
                slot.close()
            slots._executor.shutdown(wait=True)
    asyncio.run(run())


def test_failed_owner_call_returns_worker_slot_before_submission():
    async def run():
        rt = runtime()
        slots = DialogueProviderSlots()
        held = []
        calls = 0

        async def owner_call(command):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError('owner unavailable')
            return command()

        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            with pytest.raises(RuntimeError, match='owner unavailable'):
                await finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call, slots=slots)
            assert not rt.pending_cognition_jobs()
            held = [slots.acquire() for _ in range(4)]
            assert all(held)
        finally:
            for slot in held:
                if slot is not None:
                    slot.close()
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


@pytest.mark.parametrize(('invalidate', 'expected'), [
    ('cancel', ('zero_write', 'unknown_or_invalid_job')),
    ('expire', ('requeued', 'deadline_expired')),
    ('stale', ('requeued', 'stale_context')),
])
def test_turn_invalidated_before_dispatch_does_not_call_provider(invalidate, expected, monkeypatch):
    async def run():
        rt = runtime()
        slots = DialogueProviderSlots()
        advance = rt.prepare_cognition_job(
            source_kind='ingest_character_perceived_event', payload=perceived(),
        )
        job = advance.next_job
        invalidated = False

        async def owner_call(command):
            nonlocal invalidated
            if not invalidated:
                invalidated = True
                if invalidate == 'cancel':
                    rt.cancel_cognition_turn(job.turn_id)
                elif invalidate == 'expire':
                    monkeypatch.setattr('app.services.cognition_wait.monotonic', lambda: job.deadline_monotonic)
                else:
                    rt.set_background_mode(job.actor_id, 'off')
            return command()

        try:
            before = rt._session_store.list_events(job.actor_id)
            result = await finish_cognition_wait(
                runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
            )
            assert rt._l2._gateway.requests == []
            assert (result.status, result.reason) == expected
            assert rt._session_store.list_events(job.actor_id) == before
        finally:
            slots._executor.shutdown(wait=True)
            rt.close()

    asyncio.run(run())


def test_provider_timeout_error_uses_original_fallback_not_wait_deadline():
    async def run():
        rt, sync = runtime(), runtime()
        def fail(request):
            raise TimeoutError('provider timeout')
        rt._l2._gateway.complete_prepared_request = fail
        sync._l2._gateway.complete_prepared_request = fail
        expected = sync.ingest_character_perceived_event(perceived())
        async def owner_call(command):
            return command()
        slots = DialogueProviderSlots()
        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            result = await finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call, slots=slots)
            assert result.status == 'completed'
            assert result.result == expected
        finally:
            slots._executor.shutdown(wait=True)
    asyncio.run(run())


@pytest.mark.parametrize('revoke_during_wait', [False, True])
def test_connection_fence_rejects_prepare_or_late_provider_result(revoke_during_wait):
    async def run():
        rt = runtime()
        started, release = Event(), Event()
        current = [revoke_during_wait]
        gateway = rt._l2._gateway
        original = gateway.complete_prepared_request
        def complete(request):
            started.set()
            assert release.wait(5)
            return original(request)
        gateway.complete_prepared_request = complete
        async def owner_call(command): return command()
        slots = DialogueProviderSlots()
        try:
            advance = rt.prepare_cognition_job(source_kind='ingest_character_perceived_event', payload=perceived())
            before = rt._session_store.list_events('char_a')
            task = asyncio.create_task(finish_cognition_wait(runtime=rt, advance=advance,
                owner_call=owner_call, slots=slots, connection_current=lambda: current[0]))
            if revoke_during_wait:
                for _ in range(100):
                    if started.is_set(): break
                    await asyncio.sleep(.02)
                assert started.is_set()
                current[0] = False
            release.set()
            result = await task
            assert result.status == 'requeued'
            assert result.reason == 'connection_stale'
            assert rt._session_store.list_events('char_a') == before
            assert not rt.pending_cognition_jobs()
            assert started.is_set() == revoke_during_wait
        finally:
            release.set()
            slots._executor.shutdown(wait=True)
    asyncio.run(run())
