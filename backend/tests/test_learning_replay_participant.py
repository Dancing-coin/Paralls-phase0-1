"""Receipt-backed private learning facts in the common durable replay cut."""
import asyncio
from copy import deepcopy

import pytest

from app.gameplay.event_store import GameplayEventStore
from test_registered_learning_authority import setup, source
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import _rebuild_after_checkpoint_deletion, capture, tail_call


def participant(store, **kwargs):
    from app.world_runtime.replay_participants import _learning_participant
    return _learning_participant(store, **kwargs)


def validate(store, saved, **kwargs):
    from app.world_runtime.replay_participants import _validate_learning_participant
    return _validate_learning_participant(store, saved, **kwargs)


def test_empty_learning_participant_is_explicit_and_read_only():
    store = GameplayEventStore()
    before = store.export_snapshot()
    saved = participant(store)
    assert saved["streams"] == {} and saved["event_refs"] == []
    validate(store, saved)
    validate(store, None)  # Old manifests with no learning facts stay readable.
    assert store.export_snapshot() == before


def test_learning_historical_cut_excludes_later_commits():
    store, owner, _, request = setup()
    first = owner.settle(request, caller_principal="service:learning")
    cut = store.get_last_global_sequence()
    saved = participant(store)
    evidence = source(store, command="practice:2")
    second = owner.settle(request.model_copy(update=dict(command_id="learn:2", idempotency_key="learn:2",
        evidence_refs=(evidence,), expected_source_revisions={"practice:char_a": 2}, expected_revision=1)),
        caller_principal="service:learning")
    assert second.committed
    before = store.export_snapshot()
    assert participant(store, boundary_sequence=cut) == saved
    validate(store, saved, boundary_sequence=cut)
    row = saved["streams"][owner.stream_id(request.world_ref, request.actor_id)]
    assert row["actor_id"] == "char_a" and row["world_ref"] == request.world_ref
    assert row["revision"] == 1 and row["source_event_refs"] == first.committed_event_ids
    assert row["states"][0]["visibility"]["scope"] == "actor_private:char_a"
    assert participant(store)["streams"][row["stream_id"]]["revision"] == 2
    assert store.export_snapshot() == before


@pytest.mark.parametrize("fault", ["state", "refs", "omitted", "receipt", "transaction"])
def test_learning_corruption_rejects_without_writes(fault, monkeypatch):
    store, owner, _, request = setup()
    receipt = owner.settle(request, caller_principal="service:learning")
    saved = participant(store)
    bad = deepcopy(saved)
    row = bad["streams"][owner.stream_id(request.world_ref, request.actor_id)]
    if fault == "state":
        row["states"][0]["proficiency"] = .99
    elif fault == "refs":
        row["source_event_refs"] = ["forged"]
    elif fault == "omitted":
        bad = None
    elif fault == "receipt":
        original = store.get_by_idempotency
        monkeypatch.setattr(store, "get_by_idempotency", lambda principal, key:
            None if principal == owner.PRINCIPAL else original(principal, key))
    else:
        original = store.get_transaction
        monkeypatch.setattr(store, "get_transaction", lambda ref:
            None if ref == receipt.transaction_id else original(ref))
    before = store.export_snapshot()
    with pytest.raises(ValueError):
        validate(store, bad)
    assert store.export_snapshot() == before


@pytest.mark.asyncio
@pytest.mark.parametrize("learn_before_cut", [False, True])
async def test_learning_application_cut_tail_reopens_and_rejects_tampering(application, learn_before_cut):
    from app.character_agent.skills.catalog import create_runtime_skill_registry
    from app.character_agent.skills.learning_authority import LearningCommitRequest, RegisteredLearningAuthority
    from app.gameplay.settlement_plan import build_atomic_event_batch
    from app.world_runtime.replay_checkpoint import _tail_hash
    from test_registered_learning_authority import rule

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts

    actor = "char_a"
    world = main.character_agent_runtime._learning_world_ref
    registration = rule(world_ref=world)
    practice_stream = f"practice:{actor}"

    def writer():
        return RegisteredLearningAuthority(
            store=main.gameplay_event_store, registry=create_runtime_skill_registry(), rules=[registration],
        )

    def learn():
        practice = main.gameplay_event_store.append_batch(build_atomic_event_batch(
            command_id="practice:learning-replay", principal_ref="authority:practice", stream_id=practice_stream,
            expected_revision=0, event_specs=(("lesson.practice_committed", {
                "actor_id": actor, "world_ref": world, "accepted": True,
            }),), idempotency_key="practice:learning-replay", causation_id="cause", correlation_id="corr",
        ))
        assert practice.committed, practice.failure
        request = LearningCommitRequest(
            command_id="learn:replay", idempotency_key="learning:replay", actor_id=actor, world_ref=world,
            object_id=registration.object_id, rule_digest=registration.digest,
            operation=registration.operation, stage=registration.stage, method=registration.method,
            evidence_refs=tuple(practice.committed_event_ids), expected_source_revisions={practice_stream: 1},
            expected_revision=0, causation_id="cause", correlation_id="corr",
        )
        receipt = writer().settle(request, caller_principal="service:learning")
        assert receipt.committed, receipt.failure
        return request, receipt

    if learn_before_cut:
        request, original = await asyncio.wrap_future(main.runtime_execution.submit(learn))
    checkpoint_ref = "replay:learning"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    stream = RegisteredLearningAuthority.stream_id(world, actor)
    saved_learning = cut.checkpoint.state["participants"]["learning"]
    assert (stream in saved_learning["streams"]) == learn_before_cut
    if not learn_before_cut:
        request, original = await asyncio.wrap_future(main.runtime_execution.submit(learn))
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    tail_ids = {row["event_id"] for row in tail.payload["events"]}
    assert bool(tail_ids.intersection(original.committed_event_ids)) == (not learn_before_cut)
    await main._stop_population_runtime_on_shutdown()
    await start()
    before = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot()))
    replayed = await tail_call(main, tail.payload, checkpoint_ref=checkpoint_ref)
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    learning = replayed.result["participants"]["learning"]
    bad = deepcopy(tail.payload)
    row = next(iter(bad["participants"]["learning"]["streams"].values()))
    row["states"][0]["rank"] = "master"
    bad["digest"] = _tail_hash(bad)
    assert (await tail_call(main, bad, checkpoint_ref=checkpoint_ref)).status != "verified"
    assert await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot())) == before

    def owner_views():
        runtime = main.character_agent_runtime
        return (
            runtime._learning_snapshot(actor),
            runtime._learning_authority.read_snapshot(
                world_ref=world, actor_id=actor, boundary_sequence=cut.checkpoint.last_global_sequence,
            ),
            runtime._learning_snapshot("char_b"),
        )

    views = await asyncio.wrap_future(main.runtime_execution.submit(owner_views))
    current, historical, another_actor = views
    assert current.revision == 1
    assert current.source_event_refs == tuple(original.committed_event_ids)
    assert current.states[0].skill_id == "observation"
    assert current.states[0].visibility["scope"] == "actor_private:char_a"
    assert current.model_dump(mode="json") == learning["streams"][stream]
    assert historical.revision == int(learn_before_cut)
    assert another_actor.revision == 0 and another_actor.states == ()
    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert rebuilt["learning"] == learning
    assert await asyncio.wrap_future(main.runtime_execution.submit(owner_views)) == views

    store = main.gameplay_event_store
    before_retry = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))
    retry = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: writer().settle(request, caller_principal="service:learning"),
    ))
    assert retry == original
    assert await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot)) == before_retry
