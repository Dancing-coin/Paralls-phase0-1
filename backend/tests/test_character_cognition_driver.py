import asyncio
import hashlib
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, get_ident
from urllib.error import HTTPError
from types import SimpleNamespace

from app.services.dialogue_continuation import DialogueProviderSlots
from app.services.runtime_execution import RuntimeExecution
from test_character_cognition_coordinator import setup
from test_character_agent_activation_handoff import active_dialogue_decision
from test_cognition_completion_revision import perceived, runtime
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.models.character_agent_runtime import CharacterInterpretation
from app.gameplay.event_store import GameplayEventStore
from app.population_continuity.activation import ProfileActivationAuthority


def test_provider_slots_enforce_lane_limits_and_total_capacity():
    pool = DialogueProviderSlots()
    slots = []
    try:
        fast = [pool.acquire(lane="fast") for _ in range(2)]
        slots.extend(slot for slot in fast if slot is not None)
        assert all(fast)
        assert pool.acquire(lane="fast") is None

        deep = pool.acquire(lane="deep")
        shared = [pool.acquire() for _ in range(4)]
        slots.extend(slot for slot in (deep, *shared) if slot is not None)
        assert deep is not None
        assert all(shared)

        assert pool.acquire(lane="deep") is None
        assert pool.acquire() is None
        slow = pool.acquire(lane="slow")
        assert slow is not None
        slots.append(slow)
        assert pool.acquire(lane="slow") is None
        assert pool.acquire(lane="fast") is None
        assert pool.acquire(lane="deep") is None
        assert pool.acquire() is None
    finally:
        for slot in slots:
            slot.close()


def test_shared_calls_leave_dedicated_capacity_for_fast_slow_and_deep_lanes():
    pool = DialogueProviderSlots()
    slots = []
    try:
        shared = [pool.acquire() for _ in range(4)]
        slots.extend(slot for slot in shared if slot is not None)
        assert all(shared)
        assert pool.acquire() is None

        fast = [pool.acquire(lane="fast") for _ in range(2)]
        slow = pool.acquire(lane="slow")
        deep = pool.acquire(lane="deep")
        slots.extend(slot for slot in (*fast, slow, deep) if slot is not None)
        assert all(fast)
        assert slow is not None
        assert deep is not None

        assert pool.acquire(lane="fast") is None
        assert pool.acquire(lane="slow") is None
        assert pool.acquire(lane="deep") is None
        assert pool.acquire() is None
    finally:
        for slot in slots:
            slot.close()


def test_provider_lane_capacity_is_atomic_under_concurrent_acquisition():
    pool = DialogueProviderSlots()
    lanes = ("shared", "fast", "slow", "deep") * 8
    barrier = Barrier(len(lanes))

    def acquire(lane):
        barrier.wait()
        return lane, pool.acquire(lane=lane)

    with ThreadPoolExecutor(max_workers=len(lanes)) as executor:
        results = list(executor.map(acquire, lanes))

    slots = [(lane, slot) for lane, slot in results if slot is not None]
    try:
        assert len(slots) == 8
        assert {lane: sum(slot_lane == lane for slot_lane, _ in slots)
                for lane in ("shared", "fast", "slow", "deep")} == {
                    "shared": 4, "fast": 2, "slow": 1, "deep": 1,
                }
    finally:
        for _, slot in slots:
            slot.close()

    replacement = [pool.acquire(lane=lane) for lane in ("shared", "fast", "slow", "deep")]
    try:
        assert all(replacement)
    finally:
        for slot in replacement:
            if slot is not None:
                slot.close()


def test_character_driver_reschedules_durable_ordinary_input_after_actor_turn_finishes(tmp_path):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    execution, pool = RuntimeExecution(), DialogueProviderSlots()

    def init():
        rt = runtime(session_store=CharacterAgentSessionStore(
            database_path=tmp_path / "sessions.sqlite3",
        ))
        rt.set_activation_authority(ProfileActivationAuthority(
            registry=rt._profile_registry,
            store=GameplayEventStore(),
        ))
        rt._record_interpretation_event(
            "char_a",
            100,
            CharacterInterpretation(
                actor_id="char_a",
                interpreted_summary="A trusted person approaches.",
                interpretation_type="social_signal",
                salience_score=0.4,
                ambiguity_level="low",
                risk_level="low",
                opportunity_level="medium",
            ),
        )
        active = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        queued_event = perceived(ts=301)
        queued = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=queued_event,
            parallel_decision=True,
        )
        rt.cancel_cognition_turn(active.next_job.turn_id, reason="test_cancel")
        return rt, queued_event.source_candidate_event_id

    rt, source_ref = execution.submit(init).result(3)
    coordinator = SimpleNamespace(
        runtime=rt,
        admissions=SimpleNamespace(list_pending=lambda **_: ()),
    )

    async def owner_call(command):
        return await asyncio.wrap_future(execution.submit(command))

    async def check():
        begin_calls = []
        driver = CharacterCognitionDriver(
            coordinator=coordinator,
            owner_call=owner_call,
            slots=pool,
            begin_activation=lambda entry: (
                begin_calls.append(entry.source_ref),
                rt.begin_actor_activation(
                    entry.actor_id,
                    active_dialogue_decision(),
                    producer_ts=entry.producer_ts,
                )[0],
            )[1],
            on_completed=lambda *_: None,
        )
        try:
            pending = await owner_call(rt.pending_cognition_input_admissions)
            assert [item.source_ref for item in pending] == [source_ref]
            for _ in range(100):
                await driver.poll()
                terminal = await owner_call(lambda: rt._session_store.read_receipt(
                    "char_a", kind="cognition_turn_terminal", key=source_ref,
                ))
                if terminal is not None:
                    break
                await asyncio.sleep(0.01)
            assert begin_calls == [source_ref]
            assert terminal is not None
            assert terminal["status"] == "completed"
            expected_turn_id = "cognition-input:" + hashlib.sha256(
                f"char_a\0{source_ref}".encode(),
            ).hexdigest()
            assert terminal["turn_id"] == expected_turn_id
        finally:
            await driver.close()

    try:
        asyncio.run(check())
    finally:
        pool._executor.shutdown(wait=True)
        execution.submit(rt.close).result(3)
        execution.stop()


def test_character_driver_uses_shared_slots_and_owner_keeps_progressing(tmp_path):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    from app.character_agent.gateway.model_provider import CharacterModelCallEvidence
    execution = RuntimeExecution()
    pool = DialogueProviderSlots()
    gate, entered = Event(), Event()
    threads = []
    def init():
        rt, admissions, coordinator, child, handle = setup(tmp_path)
        rt.finish_actor_activation(handle, reason='setup')
        return rt, admissions, coordinator, child, get_ident()
    rt, admissions, coordinator, child, owner = execution.submit(init).result(3)
    original = rt._l2._gateway.complete_prepared_request
    def provider(request):
        threads.append(get_ident())
        entered.set()
        assert gate.wait(5)
        output = original(request)
        rt._l2._gateway._provider._evidence_local.value = CharacterModelCallEvidence(
            task_kind="l2_reasoning",
            provider_kind="qwen",
            model_name="requested-model",
            endpoint_host="provider.example",
            transport_attempted=True,
            transport_succeeded=True,
            fallback_used=False,
            actual_model_ref="served-model-v2",
        )
        return output
    rt._l2._gateway.complete_prepared_request = provider
    model_refs = []
    original_accept_l2 = coordinator.accept_l2
    def capture_model_ref(*args, **kwargs):
        model_refs.append(kwargs.get("model_ref"))
        return original_accept_l2(*args, **kwargs)
    coordinator.accept_l2 = capture_model_ref
    async def owner_call(fn):
        return await asyncio.wrap_future(execution.submit(fn))
    async def check():
        completed = []
        driver = CharacterCognitionDriver(coordinator=coordinator, owner_call=owner_call, slots=pool,
            begin_activation=lambda entry: rt.begin_actor_activation(entry.actor_id, active_dialogue_decision(), producer_ts=entry.producer_ts)[0],
            on_completed=lambda entry, progress: completed.append(progress), clock=lambda: 120.)
        held = [pool.acquire() for _ in range(4)]
        held.append(pool.acquire(lane="slow"))
        assert all(held)
        await driver.poll()
        assert await owner_call(lambda: admissions.read_progress(child.child_key)) is None
        held.pop().close()
        await driver.poll()
        assert await asyncio.to_thread(entered.wait, 2)
        assert await owner_call(lambda: get_ident()) == owner
        assert pool.acquire(lane="slow") is None
        assert threads == [threads[0]] and owner not in threads
        gate.set()
        for _ in range(100):
            await driver.poll()
            if completed:
                break
            await asyncio.sleep(.01)
        assert completed and completed[0].status == 'completed'
        assert model_refs == ["served-model-v2"]
        assert await owner_call(lambda: admissions.list_pending()) == ()
        assert await owner_call(rt.pending_actor_activations) == ()
        await driver.close()
        for slot in held:
            slot.close()
    try:
        asyncio.run(check())
    finally:
        gate.set()
        pool._executor.shutdown(wait=True)
        execution.submit(rt.close).result(3)
        execution.stop()


def test_character_driver_retries_exact_frozen_request_after_required_online_failure(tmp_path, monkeypatch):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    execution, pool = RuntimeExecution(), DialogueProviderSlots()
    attempts = []
    def init():
        rt, admissions, coordinator, child, handle = setup(tmp_path)
        rt.finish_actor_activation(handle, reason='setup')
        return rt, admissions, coordinator, child
    rt, admissions, coordinator, child = execution.submit(init).result(3)
    def provider(request):
        attempts.append(request)
        if len(attempts) == 1:
            raise HTTPError('https://provider.invalid', 503, 'temporary transport failure', {}, None)
        restored = rt._l2._gateway._restore_prepared_request(request)
        return rt._l2._gateway._provider._offline_complete(restored)
    monkeypatch.setattr(rt._l2._gateway, 'complete_prepared_request', provider)
    monkeypatch.setattr(rt._l3._gateway, 'complete_prepared_request', provider)
    monkeypatch.setenv('CHARACTER_MODEL_REQUIRE_ONLINE', '1')
    retry_now = [0.]
    async def owner_call(fn):
        return await asyncio.wrap_future(execution.submit(fn))
    async def check():
        completed = []
        driver = CharacterCognitionDriver(coordinator=coordinator, owner_call=owner_call, slots=pool,
            begin_activation=lambda entry: rt.begin_actor_activation(entry.actor_id, active_dialogue_decision(), producer_ts=entry.producer_ts)[0],
            on_completed=lambda entry, progress: completed.append(progress), clock=lambda: 120.,
            retry_clock=lambda: retry_now[0])
        try:
            for _ in range(200):
                await driver.poll()
                retry_now[0] += 1
                if completed:
                    break
                await asyncio.sleep(.01)
            assert completed and completed[0].status == 'completed'
            assert len(attempts) == 3 and attempts[0] == attempts[1]
            assert execution.snapshot()['state'] == 'running'
            assert await owner_call(lambda: admissions.list_pending()) == ()
            assert await owner_call(rt.pending_actor_activations) == ()
        finally:
            await driver.close()
    try:
        asyncio.run(check())
    finally:
        pool._executor.shutdown(wait=True)
        execution.submit(rt.close).result(3)
        execution.stop()


def test_character_driver_bounds_persistent_required_online_retries(tmp_path, monkeypatch):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    execution, pool = RuntimeExecution(), DialogueProviderSlots()
    attempts, retry_now = [], [0.]
    def init():
        rt, admissions, coordinator, child, handle = setup(tmp_path)
        rt.finish_actor_activation(handle, reason='setup')
        return rt, admissions, coordinator, child
    rt, admissions, coordinator, child = execution.submit(init).result(3)
    def provider(request):
        attempts.append(request)
        raise HTTPError('https://provider.invalid', 402, 'account unavailable', {}, None)
    monkeypatch.setattr(rt._l2._gateway, 'complete_prepared_request', provider)
    monkeypatch.setenv('CHARACTER_MODEL_REQUIRE_ONLINE', '1')
    async def owner_call(fn):
        return await asyncio.wrap_future(execution.submit(fn))
    async def check():
        driver = CharacterCognitionDriver(coordinator=coordinator, owner_call=owner_call, slots=pool,
            begin_activation=lambda entry: rt.begin_actor_activation(entry.actor_id, active_dialogue_decision(), producer_ts=entry.producer_ts)[0],
            on_completed=lambda *_: None, clock=lambda: 120., retry_clock=lambda: retry_now[0])
        try:
            for expected_attempts, delay in ((1, 1), (2, 2), (3, 4), (4, 0)):
                for _ in range(100):
                    await driver.poll()
                    if len(attempts) == expected_attempts and not driver._active:
                        break
                    await asyncio.sleep(.005)
                assert len(attempts) == expected_attempts
                if delay:
                    await driver.poll()
                    assert len(attempts) == expected_attempts
                    retry_now[0] += delay
            progress = await owner_call(lambda: admissions.read_progress(child.child_key))
            assert progress.status == 'stale'
            assert progress.reason == 'cognition_provider_retry_exhausted:HTTPError'
            assert attempts == [attempts[0]] * 4
            assert await owner_call(rt.pending_actor_activations) == ()
        finally:
            await driver.close()
    try:
        asyncio.run(check())
    finally:
        pool._executor.shutdown(wait=True)
        execution.submit(rt.close).result(3)
        execution.stop()

@pytest.mark.parametrize('ending', ['cancel_prepare', 'submit', 'shutdown', 'close_prepare', 'source', 'source_begin'])
def test_character_driver_keeps_undelivered_lease_and_cancellation_holds_real_slot(tmp_path, monkeypatch, ending):
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    execution, pool = RuntimeExecution(), DialogueProviderSlots()
    release, entered = Event(), Event()
    def init():
        rt, admissions, c, child, handle = setup(tmp_path)
        rt.finish_actor_activation(handle, reason='setup')
        return rt, admissions, c, child
    rt, admissions, c, child = execution.submit(init).result(3)
    async def owner_call(fn):
        return await asyncio.wrap_future(execution.submit(fn))
    async def check():
        driver = CharacterCognitionDriver(coordinator=c, owner_call=owner_call, slots=pool,
            begin_activation=lambda entry: rt.begin_actor_activation(entry.actor_id, active_dialogue_decision(), producer_ts=entry.producer_ts)[0],
            on_completed=lambda *_: None, clock=lambda: 120.)
        if ending == 'source_begin':
            driver.begin_activation = lambda _: (_ for _ in ()).throw(ValueError('source_revoked'))
        if ending in {'source', 'source_begin'}:
            admissions._validate_source = lambda _: (_ for _ in ()).throw(ValueError('source_revoked'))
            await driver.poll()
            progress = await owner_call(lambda: admissions.read_progress(child.child_key))
            assert progress.status == 'stale' and progress.reason == 'source_revoked'
            assert not driver._handles and await owner_call(rt.pending_actor_activations) == ()
            await driver.close()
            return
        if ending == 'close_prepare':
            prepared, deliver = asyncio.Event(), asyncio.Event()
            async def held_call(fn):
                result = await owner_call(fn)
                if isinstance(result, tuple) and len(result) == 3 and result[0] == 'l2':
                    prepared.set()
                    await deliver.wait()
                return result
            driver.owner_call = held_call
            task = asyncio.create_task(driver.poll())
            await asyncio.wait_for(prepared.wait(), 2)
            await driver.close()
            deliver.set()
            await task
            assert not driver._active and not driver._handles
            slots = [pool.acquire() for _ in range(4)]
            assert all(slots)
            for slot in slots:
                slot.close()
            return
        if ending == 'cancel_prepare':
            original = c.prepare_l2
            def delayed(*args, **kwargs):
                result = original(*args, **kwargs)
                entered.set()
                assert release.wait(5)
                return result
            monkeypatch.setattr(c, 'prepare_l2', delayed)
            task = asyncio.create_task(driver.poll())
            assert await asyncio.to_thread(entered.wait, 2)
            task.cancel()
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert driver._active == {} and len(driver._handles) == 1
            monkeypatch.setattr(c, 'prepare_l2', original)
        elif ending == 'submit':
            original = pool._executor.submit
            monkeypatch.setattr(pool._executor, 'submit', lambda *_: (_ for _ in ()).throw(RuntimeError('submit failed')))
            with pytest.raises(RuntimeError, match='submit failed'):
                await driver.poll()
            assert len(driver._handles) == 1 and not driver._active
            monkeypatch.setattr(pool._executor, 'submit', original)
        original_provider = rt._l2._gateway.complete_prepared_request
        def blocked(request):
            entered.set()
            assert release.wait(5)
            return original_provider(request)
        entered.clear(); release.clear()
        monkeypatch.setattr(rt._l2._gateway, 'complete_prepared_request', blocked)
        await driver.poll()
        assert await asyncio.to_thread(entered.wait, 2)
        held = [pool.acquire() for _ in range(3)]
        assert all(held)
        await driver.close()
        assert pool.acquire(lane="slow") is None
        assert await owner_call(rt.pending_actor_activations) == ()
        pending = await owner_call(lambda: admissions.read_progress(child.child_key))
        assert pending.status == 'provider_pending'
        release.set()
        for slot in held:
            slot.close()
    try:
        asyncio.run(check())
    finally:
        release.set()
        pool._executor.shutdown(wait=True)
        execution.submit(rt.close).result(3)
        execution.stop()
