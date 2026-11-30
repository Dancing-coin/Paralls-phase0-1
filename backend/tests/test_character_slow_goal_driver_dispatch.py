import asyncio
from types import SimpleNamespace

import pytest


def test_driver_skips_a_saturated_deep_lane_and_dispatches_available_slow_lane():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    entries = (
        SimpleNamespace(child_key="child:deep", actor_id="char_a", source_kind="goal_proposal_trigger",
                        admitted_at=1.0, expires_at=30.0),
        SimpleNamespace(child_key="child:slow", actor_id="char_b", source_kind="scheduled_cognition",
                        admitted_at=2.0, expires_at=30.0),
    )
    acquired_lanes = []
    prepared = []
    closed = []

    class Admissions:
        def list_pending(self, **_kwargs):
            return entries

    class Runtime:
        def expire_pending_suggestions(self, **_kwargs):
            return ()

        def pending_cognition_input_admissions(self):
            return ()

    class Coordinator:
        admissions = Admissions()
        runtime = Runtime()

    class Slots:
        def acquire(self, *, lane):
            acquired_lanes.append(lane)
            if lane == "deep":
                return None
            return SimpleNamespace(close=lambda: closed.append(lane))

    async def owner_call(command):
        return command()

    driver = CharacterCognitionDriver(
        coordinator=Coordinator(), owner_call=owner_call, slots=Slots(),
        begin_activation=lambda _entry: None, on_completed=lambda *_args: None, clock=lambda: 10.0,
    )
    driver._prepare = lambda key: prepared.append(key)

    asyncio.run(driver.poll())

    assert acquired_lanes == ["deep", "slow"]
    assert prepared == ["child:slow"]
    assert closed == ["slow"]


def test_driver_dispatches_goal_proposal_admission_to_goal_preparation():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    entry = SimpleNamespace(
        child_key="child:goal", actor_id="char_a", source_kind="goal_proposal_trigger",
        expires_at=30.0,
    )
    progress = None
    prepared_progress = SimpleNamespace(stage="goal_proposal", status="provider_pending", request_json="{}", frame={})

    class Admissions:
        def read(self, key):
            assert key == entry.child_key
            return entry

        def read_progress(self, key):
            return progress if progress is not None else prepared_progress if coordinator.prepared else None

        def list_pending(self, **_kwargs):
            return (entry,)

    class Runtime:
        _l3 = SimpleNamespace(_gateway=object())

        def activation_is_current(self, *_args):
            return True

        def finish_actor_activation(self, *_args, **_kwargs):
            finishes.append(_kwargs.get("reason"))
            return SimpleNamespace(lock_released=True)

    finishes = []
    class Coordinator:
        def __init__(self):
            self.admissions = Admissions()
            self.runtime = Runtime()
            self.prepared = 0

        def _entry(self, key, activation, now):
            return entry

        def prepare_goal_proposal(self, key, *, activation, now):
            self.prepared += 1
            return prepared_progress

        def _validate_provider_pin(self, actor_id, frame):
            return None

    coordinator = Coordinator()
    driver = CharacterCognitionDriver(
        coordinator=coordinator,
        owner_call=lambda fn: fn(),
        slots=SimpleNamespace(),
        begin_activation=lambda _entry: object(),
        on_completed=lambda *_args: None,
        clock=lambda: 10.0,
    )
    result = driver._prepare(entry.child_key)

    assert result[0] == "goal_proposal"
    assert result[1] == b"{}"
    assert coordinator.prepared == 1
    assert driver._handles == {}
    assert finishes == ["provider_pending"]


def test_driver_does_not_dispatch_cancelled_deep_provider_request():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    entry = SimpleNamespace(
        child_key="child:deep", actor_id="char_a", source_kind="goal_proposal_trigger",
        expires_at=30.0,
    )
    progress = SimpleNamespace(
        stage="goal_proposal", status="provider_pending", request_json="{}",
        frame={"deep_workflow": {"job": {"job_id": "deep:1"}}},
    )
    calls = []
    finishes = []

    class Admissions:
        def read(self, key):
            assert key == entry.child_key
            return entry

        def read_progress(self, key):
            assert key == entry.child_key
            return progress

    class Runtime:
        _l3 = SimpleNamespace(_gateway=object())

        def finish_actor_activation(self, _handle, *, reason):
            finishes.append(reason)
            return SimpleNamespace(lock_released=True)

    class Coordinator:
        admissions = Admissions()
        runtime = Runtime()

        def validate_deep_provider_pending(self, key, *, activation, now):
            calls.append((key, now))
            return "cancelled"

        def _entry(self, key, activation, now):
            return entry

        def _validate_provider_pin(self, actor_id, frame):
            return None

    driver = CharacterCognitionDriver(
        coordinator=Coordinator(), owner_call=lambda fn: fn(), slots=SimpleNamespace(),
        begin_activation=lambda _entry: object(), on_completed=lambda *_args: None,
        clock=lambda: 12.0,
    )

    assert driver._prepare(entry.child_key) is None
    assert calls == [(entry.child_key, 12.0)]
    assert driver._handles == {}
    assert finishes == ["cancelled"]


def test_driver_accepts_goal_proposal_result_before_owner_commit():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    progress = SimpleNamespace(status="provider_pending", stage="goal_proposal", frame={})
    calls = []
    entry = SimpleNamespace(child_key="child:goal", actor_id="char_a", source_kind="goal_proposal_trigger", expires_at=30.0)

    class Admissions:
        def read(self, _key):
            return entry

        def read_progress(self, _key):
            return progress

    class Coordinator:
        admissions = Admissions()
        runtime = SimpleNamespace(finish_actor_activation=lambda *_args, **_kwargs: SimpleNamespace(lock_released=True))

        def accept_goal_proposal_result(self, key, *, activation, now, output):
            calls.append((key, output))

    driver = CharacterCognitionDriver(
        coordinator=Coordinator(), owner_call=lambda fn: fn(), slots=SimpleNamespace(),
        begin_activation=lambda _entry: object(), on_completed=lambda *_args: None, clock=lambda: 1.0,
    )
    driver._handles["child:goal"] = object()
    future = SimpleNamespace(result=lambda: {"active_goal_frame": {"primary_goal": "open"}, "evidence_refs": []})
    accepted = driver._accept("child:goal", "goal_proposal", future)

    assert accepted is True
    assert calls == [("child:goal", {"active_goal_frame": {"primary_goal": "open"}, "evidence_refs": []})]


def test_driver_keeps_goal_result_pending_until_actor_activation_is_available():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    entry = SimpleNamespace(child_key="child:goal", actor_id="char_a", source_kind="goal_proposal_trigger", expires_at=30.0)
    progress = SimpleNamespace(status="provider_pending", stage="goal_proposal", frame={})
    activations = iter((None, object()))
    accepted = []

    class Admissions:
        def read(self, _key):
            return entry

        def read_progress(self, _key):
            return progress

    class Coordinator:
        admissions = Admissions()
        runtime = SimpleNamespace(finish_actor_activation=lambda *_args, **_kwargs: SimpleNamespace(lock_released=True))

        def accept_goal_proposal_result(self, key, *, activation, now, output):
            accepted.append((key, output))

        def terminate_goal_proposal(self, *args, **kwargs):
            raise AssertionError("provider output is successful")

    driver = CharacterCognitionDriver(
        coordinator=Coordinator(), owner_call=lambda fn: fn(), slots=SimpleNamespace(),
        begin_activation=lambda _entry: next(activations), on_completed=lambda *_args: None, clock=lambda: 1.0,
    )
    future = SimpleNamespace(result=lambda: {"active_goal_frame": {"primary_goal": "open"}, "evidence_refs": []})
    driver._active["child:goal"] = ("goal_proposal", future, SimpleNamespace(close=lambda: None), None)

    assert driver._accept("child:goal", "goal_proposal", future) is False
    assert accepted == []
    assert driver._accept("child:goal", "goal_proposal", future) is True
    assert accepted == [("child:goal", {"active_goal_frame": {"primary_goal": "open"}, "evidence_refs": []})]


def test_driver_terminates_failed_goal_proposal_without_fast_loop_fallback():
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    entry = SimpleNamespace(child_key="child:goal", actor_id="char_a", source_kind="goal_proposal_trigger", expires_at=30.0)
    progress = SimpleNamespace(status="provider_pending", stage="goal_proposal", frame={})
    terminal = []

    class Admissions:
        def read(self, _key):
            return entry

        def read_progress(self, _key):
            return progress

    class Coordinator:
        admissions = Admissions()
        runtime = SimpleNamespace(finish_actor_activation=lambda *_args, **_kwargs: SimpleNamespace(lock_released=True))

        def terminate_goal_proposal(self, key, *, activation, now, status, reason):
            terminal.append((key, status, reason))

        def accept_provider_error(self, **_kwargs):
            raise AssertionError("slow goal failure must not enter L3 fallback")

    driver = CharacterCognitionDriver(
        coordinator=Coordinator(), owner_call=lambda fn: fn(), slots=SimpleNamespace(),
        begin_activation=lambda _entry: object(), on_completed=lambda *_args: None, clock=lambda: 1.0,
    )
    driver._active["child:goal"] = ("goal_proposal", SimpleNamespace(result=lambda: (_ for _ in ()).throw(RuntimeError("offline"))),
        SimpleNamespace(close=lambda: None), None)

    assert driver._accept("child:goal", "goal_proposal", driver._active["child:goal"][1]) is True
    assert terminal[0][0:2] == ("child:goal", "failed")
    assert "RuntimeError" in terminal[0][2]


def test_slow_goal_result_wait_does_not_block_same_actor_fast_admission():
    """A released slow proposal lease must leave the owner able to admit fast work."""
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver

    slow = SimpleNamespace(child_key="child:slow", actor_id="char_a",
        source_kind="goal_proposal_trigger", expires_at=30.0)
    fast = SimpleNamespace(child_key="child:fast", actor_id="char_a",
        source_kind="ingest_siming_output", expires_at=30.0)
    progresses = {slow.child_key: SimpleNamespace(status="provider_pending", stage="goal_proposal",
        frame={}, request_json="{}"), fast.child_key: None}
    activations = []
    active_actor = set()
    fast_provider_requests = []

    class Admissions:
        def read(self, key):
            return {slow.child_key: slow, fast.child_key: fast}[key]

        def read_progress(self, key):
            return progresses[key]

        def list_pending(self, **_kwargs):
            return (slow, fast)

    class Runtime:
        _l2 = SimpleNamespace(_gateway=object())
        _l3 = SimpleNamespace(_gateway=object())

        def finish_actor_activation(self, handle, *, reason):
            active_actor.remove(handle.actor_id)
            return SimpleNamespace(lock_released=True)

        def activation_is_current(self, *_args):
            return True

    class Coordinator:
        admissions = Admissions()
        runtime = Runtime()

        def _entry(self, key, activation, now):
            return self.admissions.read(key)

        def _validate_provider_pin(self, actor_id, frame):
            return None

        def validate_l2_attention_pending(self, progress, *, now):
            assert progress is progresses[fast.child_key]
            assert now == 10.0

        def prepare_goal_proposal(self, key, *, activation, now):
            return progresses[key]

        def begin_entry(self, key, *, activation, now):
            progresses[key] = SimpleNamespace(status="stage_ready", stage="entry", frame={})
            return progresses[key]

        def prepare_l2(self, key, *, activation, now):
            progress = SimpleNamespace(status="provider_pending", stage="l2",
                frame={}, request_json='{"fast":true}')
            progresses[key] = progress
            fast_provider_requests.append(key)
            return progress

    coordinator = Coordinator()
    driver = CharacterCognitionDriver(
        coordinator=coordinator, owner_call=lambda fn: fn(), slots=SimpleNamespace(),
        begin_activation=lambda entry: (
            None if entry.actor_id in active_actor else
            (active_actor.add(entry.actor_id),
             activations.append(entry.child_key),
             SimpleNamespace(actor_id=entry.actor_id))[2]),
        on_completed=lambda *_args: None, clock=lambda: 10.0,
    )

    # The slow request reaches provider dispatch, then releases its actor lease.
    assert driver._prepare(slow.child_key) == (
        "goal_proposal", b"{}", coordinator.runtime._l3._gateway)
    assert driver._handles == {}
    # The same actor's fast cognition reaches its own provider boundary meanwhile.
    assert driver._prepare(fast.child_key) == ("l2", b'{"fast":true}', coordinator.runtime._l2._gateway)
    assert activations == [slow.child_key, fast.child_key]
    assert fast_provider_requests == [fast.child_key]
