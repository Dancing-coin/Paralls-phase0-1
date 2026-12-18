from __future__ import annotations

import asyncio
from contextlib import closing
from dataclasses import replace
import json
import sqlite3

import pytest

from app.gameplay.contract_runtime import ContractAuthorityService, ContractProjector, ContractRuntimeError, ContractTermsDefinition, ContractTermsRegistry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore, encode_durable_json
from test_debt_runtime import _issue, _setup
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import _rebuild_after_checkpoint_deletion, capture, tail_call


def _service(store: GameplayEventStore | None = None) -> tuple[GameplayEventStore, ContractAuthorityService]:
    if store is None:
        store = GameplayEventStore()
    terms = ContractTermsRegistry()
    terms.register(ContractTermsDefinition("terms:delivery:v1", "simple_service", 2, completion_evidence_kind="delivery_proof"))
    return store, ContractAuthorityService(store=store, terms_registry=terms, policy_authorities={"authority:contracts"})


def _create(service: ContractAuthorityService, *, command_id: str = "cmd:create", idempotency_key: str = "create"):
    return service.create_contract(
        command_id=command_id,
        contract_id="contract:delivery:1",
        contract_type="simple_service",
        terms_ref="terms:delivery:v1",
        party_refs=("actor:buyer", "actor:carrier"),
        idempotency_key=idempotency_key,
        causation_id="cause",
        correlation_id="corr",
    )


def test_registered_typed_contract_terms_create_replayable_active_record() -> None:
    store, service = _service()
    result = _create(service)
    assert result.committed
    projection = ContractProjector().rebuild(store.read_events())
    record = projection.contracts["contract:delivery:1"]
    assert record.status == "active"
    assert record.party_refs == ("actor:buyer", "actor:carrier")
    assert record.terms_ref == "terms:delivery:v1"


def test_unknown_or_mismatched_terms_reject_without_contract_event() -> None:
    store, service = _service()
    before = store.read_events()
    with pytest.raises(ContractRuntimeError, match="contract_terms_unknown"):
        service.create_contract(command_id="cmd:unknown", contract_id="contract:unknown", contract_type="simple_service", terms_ref="terms:unknown", party_refs=("actor:a", "actor:b"), idempotency_key="unknown", causation_id="cause", correlation_id="corr")
    assert store.read_events() == before
    with pytest.raises(ContractRuntimeError, match="contract_terms_type_mismatch"):
        service.create_contract(command_id="cmd:mismatch", contract_id="contract:mismatch", contract_type="simple_transfer", terms_ref="terms:delivery:v1", party_refs=("actor:a", "actor:b"), idempotency_key="mismatch", causation_id="cause", correlation_id="corr")
    assert store.read_events() == before


def test_policy_authority_can_fulfill_or_terminate_but_untrusted_cannot() -> None:
    store, service = _service()
    _create(service)
    before = store.read_events()
    with pytest.raises(ContractRuntimeError, match="contract_policy_denied"):
        service.fulfill_contract_by_policy(command_id="cmd:bad", contract_id="contract:delivery:1", authority_ref="actor:carrier", idempotency_key="bad", causation_id="cause", correlation_id="corr")
    assert store.read_events() == before
    fulfilled = service.fulfill_contract_by_policy(command_id="cmd:fulfill", contract_id="contract:delivery:1", authority_ref="authority:contracts", idempotency_key="fulfill", causation_id="cause", correlation_id="corr")
    assert fulfilled.committed
    assert ContractProjector().rebuild(store.read_events()).contracts["contract:delivery:1"].status == "fulfilled"
    replay = service.fulfill_contract_by_policy(command_id="cmd:fulfill", contract_id="contract:delivery:1", authority_ref="authority:contracts", idempotency_key="fulfill", causation_id="cause", correlation_id="corr")
    assert replay.idempotency_status == "duplicate_replayed"

    second_store, second_service = _service()
    _create(second_service)
    terminated = second_service.terminate_contract_by_policy(command_id="cmd:terminate", contract_id="contract:delivery:1", authority_ref="authority:contracts", reason="impossible", idempotency_key="terminate", causation_id="cause", correlation_id="corr")
    assert terminated.committed
    assert ContractProjector().rebuild(second_store.read_events()).contracts["contract:delivery:1"].status == "terminated"


def test_registered_service_completion_evidence_fulfills_contract_in_one_batch() -> None:
    store, service = _service()
    _create(service)
    before = store.read_events()
    with pytest.raises(ContractRuntimeError, match="contract_completion_evidence_invalid"):
        service.complete_simple_service_by_policy(
            command_id="cmd:wrong-evidence",
            contract_id="contract:delivery:1",
            authority_ref="authority:contracts",
            completion_evidence_kind="arrival_photo",
            completion_evidence_ref="evidence:wrong",
            idempotency_key="wrong-evidence",
            causation_id="cause",
            correlation_id="corr",
        )
    assert store.read_events() == before

    with pytest.raises(ContractRuntimeError, match="contract_policy_denied"):
        service.complete_simple_service_by_policy(
            command_id="cmd:untrusted",
            contract_id="contract:delivery:1",
            authority_ref="actor:carrier",
            completion_evidence_kind="delivery_proof",
            completion_evidence_ref="evidence:untrusted",
            idempotency_key="untrusted",
            causation_id="cause",
            correlation_id="corr",
        )
    assert store.read_events() == before

    completed = service.complete_simple_service_by_policy(
        command_id="cmd:complete",
        contract_id="contract:delivery:1",
        authority_ref="authority:contracts",
        completion_evidence_kind="delivery_proof",
        completion_evidence_ref="evidence:delivered:1",
        idempotency_key="complete",
        causation_id="cause",
        correlation_id="corr",
    )
    assert completed.committed
    assert [event.event_type for event in store.read_transactions()[-1].events] == [
        "gameplay.contract.service_completion_recorded",
        "gameplay.contract.record_fulfilled",
    ]
    record = ContractProjector().rebuild(store.read_events()).contracts["contract:delivery:1"]
    assert record.status == "fulfilled"
    assert record.completion_evidence_ref == "evidence:delivered:1"

    replay = service.complete_simple_service_by_policy(
        command_id="cmd:complete",
        contract_id="contract:delivery:1",
        authority_ref="authority:contracts",
        completion_evidence_kind="delivery_proof",
        completion_evidence_ref="evidence:delivered:1",
        idempotency_key="complete",
        causation_id="cause",
        correlation_id="corr",
    )
    assert replay.idempotency_status == "duplicate_replayed"


def _g1_contract_command(kind: str, store: GameplayEventStore | None = None):
    store, service = _service(store)
    common = dict(command_id=f"cmd:g1:{kind}", idempotency_key=f"g1:{kind}", causation_id="cause", correlation_id="corr")
    if kind == "create":
        return store, service.create_contract, common | dict(contract_id="contract:delivery:1", contract_type="simple_service", terms_ref="terms:delivery:v1", party_refs=("actor:buyer", "actor:carrier"))
    assert _create(service).committed
    policy = dict(contract_id="contract:delivery:1", authority_ref="authority:contracts")
    if kind == "fulfill":
        return store, service.fulfill_contract_by_policy, common | policy
    if kind == "terminate":
        return store, service.terminate_contract_by_policy, common | policy | dict(reason="impossible")
    return store, service.complete_simple_service_by_policy, common | policy | dict(completion_evidence_kind="delivery_proof", completion_evidence_ref="evidence:delivered")


@pytest.mark.parametrize("kind", ["create", "fulfill", "terminate", "complete"])
def test_g1_contract_replay_boundaries(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, command, args = _g1_contract_command(kind)
    first = command(**args)
    assert first.committed
    before = store.read_events()
    assert command(**args) == first.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
    with pytest.raises(ContractRuntimeError, match="^idempotency_key_reused$"):
        command(**(args | {"command_id": "cmd:changed"}))
    monkeypatch.setattr(store, "get_by_idempotency", lambda *_: None)
    with pytest.raises(ContractRuntimeError, match="^contract_idempotency_missing_result$"):
        command(**args)
    assert store.read_events() == before


@pytest.mark.parametrize("kind", ["create", "fulfill", "terminate", "complete"])
def test_g1_contract_stale_commit_rejects_without_partial_writes(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, command, args = _g1_contract_command(kind)
    before = store.read_events()
    append = store.append_batch

    def append_with_stale_revision(batch):
        revision = batch["expected_stream_revisions"]["gameplay:contracts"]
        batch["expected_stream_revisions"]["gameplay:contracts"] = revision + 1
        return append(batch)

    monkeypatch.setattr(store, "append_batch", append_with_stale_revision)
    result = command(**args)
    assert not result.committed
    assert result.failure is not None and result.failure.error_code == "revision_conflict"
    assert store.read_events() == before


@pytest.mark.parametrize("kind", ["create", "fulfill", "terminate", "complete"])
def test_generic_contract_exact_retry_after_projection_read_race(tmp_path, monkeypatch, kind):
    path = tmp_path / "contract.sqlite3"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, reader, args = _g1_contract_command(kind, first)
        _, writer, _ = _g1_contract_command(kind, second)
        original_read = first.read_events
        committed = None

        def read_after_winner():
            nonlocal committed
            if committed is None:
                committed = writer(**args)
                assert committed.committed
            return original_read()

        monkeypatch.setattr(first, "read_events", read_after_winner)
        result = reader(**args)
        assert committed is not None
        replay = committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert result == replay
        snapshot = second.export_snapshot()
        assert first.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        _, authority = _service(reopened)
        read_reopened = getattr(authority, reader.__name__)
        assert read_reopened(**args) == replay
        assert reopened.export_snapshot() == snapshot


@pytest.mark.parametrize("damaged", [False, True], ids=["intact", "event-count-mismatch"])
def test_generic_contract_validates_append_time_duplicate(tmp_path, monkeypatch, damaged):
    path = tmp_path / "contract.sqlite3"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, reader, args = _g1_contract_command("complete", first)
        _, writer, _ = _g1_contract_command("complete", second)
        original_append = first.append_batch
        committed = None
        snapshot = None

        def append_after_winner(batch):
            nonlocal committed, snapshot
            committed = writer(**args)
            assert committed.committed and len(committed.committed_event_ids) == 2
            if damaged:
                modified = committed.model_copy(update={"committed_event_ids": committed.committed_event_ids[:-1]})
                with closing(sqlite3.connect(path)) as connection, connection:
                    updated = connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(modified.model_dump_json()), committed.transaction_id),
                    )
                    assert updated.rowcount == 1
            snapshot = second.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(first, "append_batch", append_after_winner)
        if damaged:
            with pytest.raises(ContractRuntimeError, match="^owner_replay_event_count_mismatch$"):
                reader(**args)
        else:
            result = reader(**args)
            assert committed is not None
            replay = committed.model_copy(update={"idempotency_status": "duplicate_replayed"})
            assert result == replay
        assert first.export_snapshot() == snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        _, authority = _service(reopened)
        read_reopened = authority.complete_simple_service_by_policy
        if damaged:
            with pytest.raises(ContractRuntimeError, match="^owner_replay_event_count_mismatch$"):
                read_reopened(**args)
        else:
            assert read_reopened(**args) == replay
        assert reopened.export_snapshot() == snapshot


@pytest.mark.parametrize("kind", ["create", "fulfill", "terminate", "complete"])
def test_generic_contract_rejects_append_after_projection_changes(tmp_path, monkeypatch, kind):
    path = tmp_path / "contract.sqlite3"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, reader, args = _g1_contract_command(kind, first)
        _, writer, _ = _g1_contract_command(kind, second)
        original_read = first.read_events
        winner = None
        snapshot = None

        def read_then_write():
            nonlocal winner, snapshot
            history = original_read()
            if winner is None:
                winner = writer(**(args | {"command_id": "cmd:winner", "idempotency_key": "winner"}))
                assert winner.committed
                snapshot = second.export_snapshot()
            return history

        with monkeypatch.context() as patches:
            patches.setattr(first, "read_events", read_then_write)
            result = reader(**args)
        assert not result.committed
        assert result.failure is not None and result.failure.error_code == "revision_conflict"
        assert first.export_snapshot() == snapshot
    with closing(DurableGameplayEventStore(path)) as reopened:
        assert reopened.export_snapshot() == snapshot
        projection = ContractProjector().rebuild(reopened.read_events())
        assert projection.contracts["contract:delivery:1"].status == {
            "create": "active", "fulfill": "fulfilled", "terminate": "terminated", "complete": "fulfilled",
        }[kind]


@pytest.mark.parametrize("debt_arrival", ["before-snapshot", "after-snapshot"])
def test_contract_revision_fence_includes_debt_on_shared_stream(tmp_path, monkeypatch, debt_arrival):
    path = tmp_path / "contract.sqlite3"
    stream = "gameplay:contracts"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        _, contract = _service(first)
        _, debt = _setup(second)
        original_read = first.read_events
        assert first.get_stream_head(stream) == 0

        def issue():
            winner = _issue(debt)
            assert winner.committed and winner.resulting_stream_revisions[stream] == 1
            history = second.read_events()
            assert stream not in ContractProjector().rebuild(history).source_revision_vector
            return second.export_snapshot()

        if debt_arrival == "before-snapshot":
            issue()
            result = _create(contract)
            assert result.committed
            assert result.resulting_stream_revisions[stream] == 2
            snapshot = first.export_snapshot()
        else:
            snapshot = None

            def read_then_issue():
                nonlocal snapshot
                history = original_read()
                if snapshot is None:
                    snapshot = issue()
                return history

            with monkeypatch.context() as patches:
                patches.setattr(first, "read_events", read_then_issue)
                result = _create(contract)
            assert not result.committed
            assert result.failure is not None and result.failure.error_code == "revision_conflict"
            assert first.export_snapshot() == snapshot
    with closing(DurableGameplayEventStore(path)) as reopened:
        assert reopened.export_snapshot() == snapshot
        history = reopened.read_events()
        projected = ContractProjector().rebuild(history)
        assert ("contract:delivery:1" in projected.contracts) == (debt_arrival == "before-snapshot")


@pytest.mark.asyncio
async def test_generic_contract_application_store_rebuilds_after_checkpoint_deletion(application, record_property):
    main, start, advance = application
    stream = "gameplay:contracts"
    principal = "actor_gameplay.contract_domain"
    contract_id = "contract:delivery:1"
    checkpoint_ref = "replay:legacy-generic-contract"
    completion = dict(
        command_id="cmd:complete", contract_id=contract_id, authority_ref="authority:contracts",
        completion_evidence_kind="delivery_proof", completion_evidence_ref="evidence:delivered:1",
        idempotency_key="complete", causation_id="cause", correlation_id="corr",
    )
    projector = ContractProjector()

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    def owner():
        _, service = _service(main.gameplay_event_store)
        return service

    def assert_no_app_participant(manifest):
        assert not any("contract" in key for key in manifest)
        assert not any("contract" in key for key in manifest["versions"])

    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    store = main.gameplay_event_store
    assert isinstance(store, DurableGameplayEventStore)
    assert store.get_stream_head(stream) == 0
    created = await execute(lambda: _create(owner()))
    assert created.committed and created.resulting_stream_revisions == {stream: 1}
    (created_id,) = created.committed_event_ids
    created_event = store.get_event(created_id)
    assert created_event.event_type == "gameplay.contract.record_created"
    assert created_event.visibility_policy == "authority_only"
    active = projector.rebuild(store.read_stream(stream))
    assert active.source_revision_vector == {stream: 1}
    assert active.contracts[contract_id].status == "active"
    assert active.contracts[contract_id].source_event_id == created_id
    assert active.contracts[contract_id].completion_evidence_ref is None

    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    assert cut.checkpoint.last_global_sequence == created_event.global_sequence
    assert cut.checkpoint.source_revision_vector[stream] == 1
    assert created_id in cut.checkpoint.applied_event_ids
    assert_no_app_participant(cut.checkpoint.state["participants"])

    completed = await execute(lambda: owner().complete_simple_service_by_policy(**completion))
    assert completed.committed and completed.resulting_stream_revisions == {stream: 3}
    completion_events = [store.get_event(event_id) for event_id in completed.committed_event_ids]
    assert [event.stream_revision for event in completion_events] == [2, 3]
    assert [event.event_type for event in completion_events] == [
        "gameplay.contract.service_completion_recorded", "gameplay.contract.record_fulfilled",
    ]
    assert all(event.visibility_policy == "authority_only" for event in completion_events)
    transaction = store.get_transaction(completed.transaction_id)
    assert list(transaction.events) == completion_events
    assert transaction.idempotency_record.principal_ref == principal
    fulfilled = projector.rebuild(store.read_stream(stream))
    assert fulfilled.source_revision_vector == {stream: 3}
    assert fulfilled.contracts[contract_id] == replace(
        active.contracts[contract_id],
        status="fulfilled", completion_evidence_ref=completion["completion_evidence_ref"],
        source_event_id=completion_events[-1].event_id,
    )
    assert projector.rebuild(store.read_stream(stream), checkpoint_at=cut.checkpoint.last_global_sequence) == fulfilled

    await main._stop_population_runtime_on_shutdown()
    await start()
    assert main.gameplay_event_store is not store
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    assert [row["event_id"] for row in tail.payload["events"]] == completed.committed_event_ids
    assert tail.payload["from_revisions"][stream] == 1 and tail.payload["to_revisions"][stream] == 3
    assert_no_app_participant(tail.payload["participants"])
    verified = await tail_call(main, tail.payload, checkpoint_ref=checkpoint_ref)
    assert verified.status == "verified", verified.diagnostics
    assert_no_app_participant(verified.result["participants"])
    owner_before_deletion = await execute(lambda: projector.rebuild(main.gameplay_event_store.read_stream(stream)))
    assert owner_before_deletion == fulfilled

    stable_store = main.gameplay_event_store
    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert_no_app_participant(rebuilt)
    reopened = main.gameplay_event_store
    assert reopened is not stable_store
    rebuilt_tail = await tail_call(main, checkpoint_ref=f"{checkpoint_ref}:rebuilt")
    assert rebuilt_tail.status == "verified", rebuilt_tail.diagnostics
    assert rebuilt_tail.payload["result_digest"] == verified.result["full_digest"]
    assert rebuilt_tail.payload["to_sequence"] == tail.payload["to_sequence"]
    rebuilt_owner = await execute(lambda: projector.rebuild(reopened.read_stream(stream)))
    assert rebuilt_owner == owner_before_deletion

    def retry():
        service = owner()
        return _create(service), service.complete_simple_service_by_policy(**completion)

    before_retry = await execute(reopened.export_snapshot)
    for replayed, original, key in zip(await execute(retry), (created, completed), ("create", "complete")):
        assert replayed == original.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
        assert reopened.get_by_idempotency(principal, key) == original
    assert await execute(reopened.export_snapshot) == before_retry
    assert reopened.get_last_global_sequence() == tail.payload["to_sequence"]
    record_property("legacy_contract_r3", json.dumps(dict(
        head=tail.payload["to_sequence"], application_digest=rebuilt_tail.payload["result_digest"],
        contract_status=rebuilt_owner.contracts[contract_id].status, contract_revision=3,
        transaction_ids=[created.transaction_id, completed.transaction_id],
        split_owner_projection_equals_full=True, exact_receipts_no_write=True, application_contract_participant=False,
    )))
