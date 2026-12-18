from __future__ import annotations

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.life_state_runtime import CaseDeathLifeStateCaller
from app.gameplay.action_consequence_runtime import WorldDeathConfirmationIntent
from app.gameplay.p5.investigation_conflict import InvestigationConflictAuthority
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from test_p5_investigation_conflict import _registry
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.models.fact_type import FACT_TYPE_REGISTRY
from app.models.siming_heavenly_graph import HeavenlyGraphScope, HeavenlyNodeQuery
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.services.in_memory_heavenly_graph import InMemoryHeavenlyGraphAdapter


def _seed(store=None, actor_ref="character:death:1") -> tuple[GameplayEventStore, str]:
    store = store or GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    batch = build_atomic_event_batch(
        command_id="case-death:source",
        principal_ref="authority:p5:investigation-conflict",
        stream_id="gameplay:conflict:attempt-death",
        expected_revision=0,
        event_specs=(("gameplay.conflict.terminal_outcome_recorded", {
            "actor_ref": actor_ref, "terminal_kind": "case_death",
        }),),
        idempotency_key="case-death:source",
        causation_id="event:terminal:1",
        correlation_id="case-death:source",
    )
    result = store.append_batch(batch)
    assert result.committed
    terminal_id = result.committed_event_ids[0]
    terminal_stream = "gameplay:conflict:attempt-death"
    command = GameplayCommandEnvelope(
        command_id="case-death:confirm", command_type="gameplay.conflict.confirm_world_death",
        command_version=1, principal_ref="authority:p5:investigation-conflict",
        actor_ref=actor_ref, project_ref="project:case",
        transaction_id="transaction:case-death:confirm", idempotency_key="case-death:confirm",
        expected_revisions={terminal_stream: 1}, causation_id=terminal_id,
        correlation_id="case-death:source", source_ref=terminal_id, submitted_at="now",
    )
    confirmation = InvestigationConflictAuthority(registry=_registry(), store=store).confirm_world_death(
        command=command,
        intent=WorldDeathConfirmationIntent(
            source_event_id=terminal_id, target_actor_ref=actor_ref,
            expected_source_revision=1, confirmation_ref="confirmation:1", confirmed=True,
            policy_revision="policy:case-death@1",
        ),
    )
    assert confirmation.committed
    assert confirmation.receipt is not None
    return store, confirmation.receipt.committed_event_ids[0]


def _advance_source(store: GameplayEventStore, confirmation_id: str) -> None:
    confirmation = store.get_event(confirmation_id)
    batch = build_atomic_event_batch(
        command_id="case-death:unrelated-source-advance",
        principal_ref="authority:p5:investigation-conflict",
        stream_id=confirmation.stream_id,
        expected_revision=confirmation.stream_revision,
        read_stream_revisions={confirmation.stream_id: confirmation.stream_revision},
        event_specs=(("gameplay.conflict.world_death_commit_rejected", {
            "source_event_id": confirmation.payload["source_event_id"],
            "target_actor_ref": confirmation.payload["target_actor_ref"],
            "confirmation_ref": "confirmation:unrelated",
            "confirmed": False,
            "policy_revision": "policy:case-death@1",
            "source_revision": confirmation.stream_revision,
            "visibility_policy": "project",
        }),),
        idempotency_key="case-death:unrelated-source-advance",
        causation_id=confirmation_id,
        correlation_id="case-death:unrelated-source-advance",
        pinned_revisions={"source": confirmation.stream_revision},
    )
    assert store.append_batch(batch).committed


def test_case_death_caller_writes_canonical_life_state() -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    result = caller.record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:death:1",
        idempotency_key="life-state:death:1",
        causation_id=confirmation_id,
        correlation_id="life-state:death:1",
    )
    assert result.result.committed
    event = store.get_event(result.result.committed_event_ids[0])
    assert event.event_type == "gameplay.machine.transitioned"
    assert event.payload["to_state"] == "dead"
    assert event.payload["fact_type"] == "fact:character:*:lifestate"
    assert event.payload["from_state"] == "unknown"
    assert event.schema_version == 2


def test_morale_reader_accepts_machine_case_death_after_legacy_life_state():
    from decimal import Decimal

    from app.gameplay.morale_refold_runtime import MoraleRefoldAuthority
    from app.gameplay.pool_runtime import PoolDefinition

    store, confirmation_id = _seed()
    actor_ref = "character:death:1"
    legacy_alive = build_atomic_event_batch(
        command_id="life-state:legacy-alive",
        principal_ref="authority:character:life-state:presence-admission",
        stream_id=f"gameplay:character:life:{actor_ref}",
        expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": actor_ref,
            "from_state": "unknown",
            "to_state": "alive",
        }),),
        idempotency_key="life-state:legacy-alive",
        causation_id="legacy-presence",
        correlation_id="life-state:legacy-alive",
        schema_version=2,
    )
    assert store.append_batch(legacy_alive).committed
    legacy_event = store.read_stream(f"gameplay:character:life:{actor_ref}")[0]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:machine-death",
        idempotency_key="life-state:machine-death",
        causation_id=confirmation_id,
        correlation_id="life-state:machine-death",
    )
    assert result.result.committed
    machine_event = store.get_event(result.result.committed_event_ids[0])
    authority = MoraleRefoldAuthority(
        store=store,
        definitions={("organization:garrison:east@1", "role:garrison-defender@1"): PoolDefinition(
            fact_type="fact:unit:garrison-east:morale",
            lower=Decimal("0"),
            upper=Decimal("100"),
            initial=Decimal("100"),
            aggregation_mode="distribution",
            refold_model_ref="morale_refold@1",
        )},
    )

    history = [legacy_event, machine_event]

    assert authority._verified_casualty_actor(machine_event) == actor_ref
    assert authority._life_state_at(actor_ref, history) == ("dead", 2)


def test_morale_refolds_after_machine_case_death_and_replays_after_reopen(tmp_path) -> None:
    from decimal import Decimal

    from app.gameplay.m6_5_siege_runtime import build_m6_5_siege_runtime
    from test_m6_5_siege_runtime import MORALE_FACT, ORGANIZATION, ROLE, _append, _morale_pool

    path = tmp_path / "casualty.sqlite"
    registry = create_stormnight_event_schema_registry()
    definitions = {(ORGANIZATION, ROLE): _morale_pool()}
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    actor_ref, survivor_ref = "character:casualty", "character:survivor"
    roster_stream = f"gameplay:organization:{ORGANIZATION}"
    try:
        for member_ref in (actor_ref, survivor_ref):
            _append(
                store,
                principal="actor_gameplay.organization_domain",
                stream_id=roster_stream,
                event_type="gameplay.organization.membership_delegation_recorded@1",
                payload={
                    "organization_ref": ORGANIZATION,
                    "member_ref": member_ref,
                    "role_ref": ROLE,
                    "provenance_ref": f"provenance:{member_ref}@1",
                    "source_revision_pin": store.get_stream_head(roster_stream),
                    "delegation_state": "active",
                },
                command_id=f"garrison:{member_ref}",
            )
            _append(
                store,
                principal="authority:character:life-state:presence-admission",
                stream_id=f"gameplay:character:life:{member_ref}",
                event_type="gameplay.character.life_state_changed",
                payload={"actor_ref": member_ref, "from_state": "unknown", "to_state": "alive"},
                command_id=f"alive:{member_ref}",
            )

        runtime = build_m6_5_siege_runtime(store=store, morale_definitions=definitions)
        assert runtime.morale.initialize(
            organization_ref=ORGANIZATION,
            role_ref=ROLE,
            command_id="morale:init",
            idempotency_key="morale:init",
        ).committed
        _, confirmation_id = _seed(store, actor_ref=actor_ref)
        death = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
            confirmation_event_id=confirmation_id,
            expected_source_revision=2,
            command_id="life-state:machine-death",
            idempotency_key="life-state:machine-death",
            causation_id=confirmation_id,
            correlation_id="life-state:machine-death",
        ).result
        assert death.committed
        death_event = store.get_event(death.committed_event_ids[0])
        assert death_event.event_type == "gameplay.machine.transitioned"
        assert "actor_ref" not in death_event.payload
        assert runtime.morale.projection(MORALE_FACT).value == Decimal("100")

        dispatched = GameplayOutboxDispatcher(
            store=store,
            bus=InMemoryAuthorityEventBus(),
            after_transaction_dispatched=runtime.after_transaction_dispatched,
        ).dispatch_pending(topic=death_event.event_type)
        assert dispatched.published_count == 1
        assert dispatched.failed_count == 0
        assert runtime.morale.projection(MORALE_FACT).value == Decimal("50")
        _, adjustment = store.read_stream(MORALE_FACT)
        assert adjustment.event_type == "gameplay.pool.adjusted"
        assert adjustment.causation_id == death_event.event_id
        assert adjustment.transaction_id != death.transaction_id
        assert adjustment.global_sequence > death_event.global_sequence
        transaction = store.get_transaction(adjustment.transaction_id)
        assert transaction is not None
        assert {
            key: revision for key, revision in transaction.pinned_revisions.items()
            if key.startswith("input:")
        } == {
            f"input:{roster_stream}": 2,
            f"input:gameplay:character:life:{actor_ref}": 2,
            f"input:gameplay:character:life:{survivor_ref}": 1,
        }
        last_sequence = store.get_last_global_sequence()
    finally:
        store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        runtime = build_m6_5_siege_runtime(store=reopened, morale_definitions=definitions)
        assert runtime.morale.projection(MORALE_FACT).value == Decimal("50")
        death_transaction = reopened.get_transaction(death.transaction_id)
        assert death_transaction is not None
        (duplicate,) = runtime.after_transaction_dispatched(death_transaction)
        assert duplicate.committed and duplicate.idempotency_status == "duplicate_replayed"
        assert duplicate.transaction_id == adjustment.transaction_id
        assert duplicate.committed_event_ids == [adjustment.event_id]
        assert reopened.get_last_global_sequence() == last_sequence
    finally:
        reopened.close()


@pytest.mark.parametrize("source_kind", ["confirmation", "terminal"])
def test_case_death_rejects_incomplete_source_receipt_without_writing(source_kind: str) -> None:
    store, confirmation_id = _seed()
    confirmation = store.get_event(confirmation_id)
    source_event_id = (
        confirmation_id
        if source_kind == "confirmation"
        else confirmation.payload["source_event_id"]
    )
    source = store.get_event(source_event_id)
    transaction = store.get_transaction(source.transaction_id)
    assert transaction is not None
    record = transaction.idempotency_record
    receipt_key = (record.principal_ref, record.idempotency_key)
    receipt = store.get_by_idempotency(*receipt_key)
    assert receipt is not None
    store._idempotency_results[receipt_key] = receipt.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )
    before = store.export_snapshot()

    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:damaged-source",
        idempotency_key="life-state:damaged-source",
        causation_id=confirmation_id,
        correlation_id="life-state:damaged-source",
    )

    assert not result.result.committed
    expected_error = (
        "life_state_confirmation_invalid"
        if source_kind == "confirmation"
        else "life_state_terminal_source_invalid"
    )
    assert result.result.failure.error_code == expected_error
    assert store.export_snapshot() == before


def test_committed_life_state_event_reaches_registered_graph_projector() -> None:
    store, confirmation_id = _seed()
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:projected-death",
        idempotency_key="life-state:projected-death",
        causation_id=confirmation_id,
        correlation_id="life-state:projected-death",
    )
    assert result.result.committed

    event_type = "gameplay.machine.transitioned"
    assert event_type in FACT_TYPE_REGISTRY.event_types()
    graph = InMemoryHeavenlyGraphAdapter()
    projector = HeavenlyAuthorityEventProjector(
        graph,
        scope_resolver=lambda _event: HeavenlyGraphScope(
            world_id="world:demo", session_id="session:demo", story_branch_id="branch:main"
        ),
    )
    bus = InMemoryAuthorityEventBus()
    bus.subscribe(event_type, projector.project)

    dispatched = GameplayOutboxDispatcher(store=store, bus=bus).dispatch_pending()
    assert dispatched.failed_count == 0
    assert dispatched.published_count == 1
    nodes = graph.query_nodes(
        HeavenlyNodeQuery(
            scope=HeavenlyGraphScope(
                world_id="world:demo", session_id="session:demo", story_branch_id="branch:main"
            ),
            valid_at=100,
            node_types=["causal_event"],
        )
    )
    assert len(nodes) == 1
    assert nodes[0].attributes["event_type"] == event_type
    assert nodes[0].attributes["domain"] == "machine"


def test_case_death_caller_exact_retry_changed_duplicate_and_stale_are_zero_write() -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    request = dict(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:death:2",
        idempotency_key="life-state:death:2",
        causation_id=confirmation_id,
        correlation_id="life-state:death:2",
    )
    first = caller.record_confirmed_case_death(**request)
    duplicate = caller.record_confirmed_case_death(**request)
    changed = caller.record_confirmed_case_death(**{**request, "command_id": "life-state:changed"})
    stale = caller.record_confirmed_case_death(**{**request, "expected_source_revision": 3, "idempotency_key": "life-state:stale"})
    assert first.result.committed
    assert duplicate.result.committed and duplicate.result.idempotency_status == "duplicate_replayed"
    assert not changed.result.committed and changed.result.failure.error_code == "life_state_idempotency_key_reused"
    assert not stale.result.committed and stale.result.failure.error_code == "life_state_confirmation_stale"
    assert len(store.read_events(event_type="gameplay.machine.transitioned")) == 1


def test_case_death_does_not_infer_from_unconfirmed_source() -> None:
    store, confirmation_id = _seed()
    event = store.get_event(confirmation_id)
    forged = event.model_copy(update={"payload": {**event.payload, "confirmed": False}}, deep=True)
    store._events_by_id[confirmation_id] = forged
    store._events = [forged if item.event_id == confirmation_id else item for item in store._events]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:rejected",
        idempotency_key="life-state:rejected",
        causation_id=confirmation_id,
        correlation_id="life-state:rejected",
    )
    assert not result.result.committed
    assert result.result.failure.error_code == "life_state_confirmation_invalid"
    assert not store.read_events(event_type="gameplay.character.life_state_changed")


def test_case_death_rejects_missing_terminal_and_wrong_actor_terminal() -> None:
    store, confirmation_id = _seed()
    confirmation = store.get_event(confirmation_id)
    missing = confirmation.model_copy(update={"payload": {**confirmation.payload, "source_event_id": "event:missing-terminal"}}, deep=True)
    store._events_by_id[confirmation_id] = missing
    store._events = [missing if item.event_id == confirmation_id else item for item in store._events]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:missing-terminal", idempotency_key="life-state:missing-terminal",
        causation_id=confirmation_id, correlation_id="life-state:missing-terminal",
    )
    assert not result.result.committed
    assert result.result.failure.error_code == "life_state_terminal_source_missing"

    store, confirmation_id = _seed()
    terminal_id = store.get_event(confirmation_id).payload["source_event_id"]
    terminal = store.get_event(terminal_id)
    forged_terminal = terminal.model_copy(update={"payload": {**terminal.payload, "actor_ref": "character:other"}}, deep=True)
    store._events_by_id[terminal_id] = forged_terminal
    store._events = [forged_terminal if item.event_id == terminal_id else item for item in store._events]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:wrong-actor", idempotency_key="life-state:wrong-actor",
        causation_id=confirmation_id, correlation_id="life-state:wrong-actor",
    )
    assert not result.result.committed
    assert result.result.failure.error_code == "life_state_terminal_source_invalid"


def test_case_death_rejects_forged_source_transaction_and_second_dead_transition() -> None:
    store, confirmation_id = _seed()
    confirmation = store.get_event(confirmation_id)
    forged = confirmation.model_copy(update={"transaction_id": "transaction:forged"}, deep=True)
    store._events_by_id[confirmation_id] = forged
    store._events = [forged if item.event_id == confirmation_id else item for item in store._events]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:forged-owner", idempotency_key="life-state:forged-owner",
        causation_id=confirmation_id, correlation_id="life-state:forged-owner",
    )
    assert not result.result.committed
    assert result.result.failure.error_code == "life_state_confirmation_invalid"

    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    first = caller.record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:first-dead", idempotency_key="life-state:first-dead",
        causation_id=confirmation_id, correlation_id="life-state:first-dead",
    )
    second = caller.record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:second-dead", idempotency_key="life-state:second-dead",
        causation_id=confirmation_id, correlation_id="life-state:second-dead",
    )
    assert first.result.committed
    assert not second.result.committed
    assert second.result.failure.error_code == "life_state_already_dead"


@pytest.mark.parametrize("corruption", ["transaction", "event_identity", "principal", "sequence", "revision", "payload_digest"])
def test_case_death_duplicate_rejects_corrupted_receipt_or_transaction(corruption: str) -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    request = dict(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:receipt-check", idempotency_key="life-state:receipt-check",
        causation_id=confirmation_id, correlation_id="life-state:receipt-check",
    )
    first = caller.record_confirmed_case_death(**request)
    assert first.result.committed
    key = ("authority:character:life-state", request["idempotency_key"])
    receipt = store._idempotency_results[key]
    if corruption == "transaction":
        store._idempotency_results[key] = receipt.model_copy(update={"transaction_id": "transaction:unrelated"}, deep=True)
    elif corruption == "sequence":
        store._idempotency_results[key] = receipt.model_copy(update={"global_sequence_range": (1, 1)}, deep=True)
    elif corruption == "revision":
        store._idempotency_results[key] = receipt.model_copy(update={"resulting_stream_revisions": {}}, deep=True)
    elif corruption == "payload_digest":
        index = next(i for i, batch in enumerate(store._transactions) if batch.transaction_id == receipt.transaction_id)
        batch = store._transactions[index]
        record = batch.idempotency_record.model_copy(update={"payload_digest": "tampered-digest"}, deep=True)
        store._transactions[index] = batch.model_copy(update={"idempotency_record": record}, deep=True)
    elif corruption == "event_identity":
        event_id = receipt.committed_event_ids[0]
        event = store.get_event(event_id)
        store._events_by_id[event_id] = event.model_copy(update={"transaction_id": "transaction:unrelated"}, deep=True)
    else:
        index = next(i for i, batch in enumerate(store._transactions) if batch.transaction_id == receipt.transaction_id)
        batch = store._transactions[index]
        record = batch.idempotency_record.model_copy(update={"principal_ref": "authority:unrelated"}, deep=True)
        store._transactions[index] = batch.model_copy(update={"idempotency_record": record}, deep=True)
    before = store.get_last_global_sequence()
    retry = caller.record_confirmed_case_death(**request)
    assert not retry.result.committed
    assert retry.result.failure.error_code == "life_state_idempotency_key_reused"
    assert store.get_last_global_sequence() == before


def test_case_death_exact_and_changed_retry_after_unrelated_source_advance() -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    request = dict(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:advanced", idempotency_key="life-state:advanced",
        causation_id=confirmation_id, correlation_id="life-state:advanced",
    )
    first = caller.record_confirmed_case_death(**request)
    assert first.result.committed
    _advance_source(store, confirmation_id)
    before = store.get_last_global_sequence()
    duplicate = caller.record_confirmed_case_death(**request)
    changed = caller.record_confirmed_case_death(**{**request, "correlation_id": "correlation:changed"})
    assert duplicate.result.committed
    assert duplicate.result.idempotency_status == "duplicate_replayed"
    assert duplicate.result.committed_event_ids == first.result.committed_event_ids
    assert not changed.result.committed
    assert changed.result.failure.error_code == "life_state_idempotency_key_reused"
    assert store.get_last_global_sequence() == before


def test_case_death_life_state_durable_reopen_receipt_recovery_after_source_advance(tmp_path) -> None:
    source, confirmation_id = _seed()
    path = tmp_path / "life-state.db"
    durable = DurableGameplayEventStore(path, event_schema_registry=create_stormnight_event_schema_registry())
    for batch in source.read_transactions():
        assert durable.append_batch(batch).committed
    caller = CaseDeathLifeStateCaller(store=durable)
    first = caller.record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:durable", idempotency_key="life-state:durable",
        causation_id=confirmation_id, correlation_id="life-state:durable",
    )
    assert first.result.committed
    _advance_source(durable, confirmation_id)
    checkpoint = durable.get_last_global_sequence()
    durable.close()
    reopened = DurableGameplayEventStore(path, event_schema_registry=create_stormnight_event_schema_registry())
    restored = CaseDeathLifeStateCaller(store=reopened)
    duplicate = restored.record_confirmed_case_death(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life-state:durable", idempotency_key="life-state:durable",
        causation_id=confirmation_id, correlation_id="life-state:durable",
    )
    assert duplicate.result.committed and duplicate.result.idempotency_status == "duplicate_replayed"
    assert reopened.get_last_global_sequence() == checkpoint
    reopened.close()


@pytest.mark.parametrize("invalid_revision", [True, 2.0, "2", -1])
def test_case_death_caller_rejects_non_strict_source_revision(invalid_revision: object) -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)

    result = caller.record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=invalid_revision,  # type: ignore[arg-type]
        command_id="life-state:invalid-revision",
        idempotency_key=f"life-state:invalid-revision:{invalid_revision!s}",
        causation_id=confirmation_id,
        correlation_id="life-state:invalid-revision",
    )

    assert not result.result.committed
    assert result.result.failure is not None
    assert result.result.failure.error_code == "life_state_confirmation_revision_invalid"
    assert not store.read_events(event_type="gameplay.character.life_state_changed")


def test_case_death_caller_recovers_after_lost_append_response() -> None:
    store, confirmation_id = _seed()
    caller = CaseDeathLifeStateCaller(store=store)
    original_append = store.append_batch
    lost = {"raised": False}

    def append_then_lose_response(batch):
        result = original_append(batch)
        if not lost["raised"]:
            lost["raised"] = True
            raise TimeoutError("simulated caller response loss")
        return result

    store.append_batch = append_then_lose_response  # type: ignore[method-assign]
    request = dict(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:lost-response",
        idempotency_key="life-state:lost-response",
        causation_id=confirmation_id,
        correlation_id="life-state:lost-response",
    )
    with pytest.raises(TimeoutError):
        caller.record_confirmed_case_death(**request)
    recovered = caller.record_confirmed_case_death(**request)
    assert recovered.result.committed
    assert recovered.result.idempotency_status == "duplicate_replayed"
    assert len(store.read_events(event_type="gameplay.machine.transitioned")) == 1



def test_alive_death_reopen_uses_original_cut_and_rejects_tampered_receipt(tmp_path):
    from test_population_activation_presence_service import _proposal, _service_with_store

    path = tmp_path / "alive-death.sqlite"
    store = DurableGameplayEventStore(path)
    _, service = _service_with_store(store)
    spawned = service.commit_and_spawn(
        _proposal(), presence_idempotency_key="presence:before-death", presence_expected_revision=0,
    )
    assert spawned.life_state is not None and spawned.life_state.committed
    _, confirmation_id = _seed(store, "character:char_a")
    request = dict(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="death:after-alive", idempotency_key="death:after-alive",
        causation_id=confirmation_id, correlation_id="death:after-alive",
    )
    first = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(**request)
    death = store.get_event(first.result.committed_event_ids[0])
    from app.gameplay.life_state_runtime import canonical_life_state_payload

    assert death.schema_version == 2
    assert death.payload["from_state"] == "alive"
    assert canonical_life_state_payload(store, death)["policy_revision"] == "policy:character-life-state-case-death@2"
    _advance_source(store, confirmation_id)
    before = store.get_last_global_sequence()
    store.close()

    reopened = DurableGameplayEventStore(path)
    caller = CaseDeathLifeStateCaller(store=reopened)
    duplicate = caller.record_confirmed_case_death(**request)
    assert duplicate.result.committed
    assert duplicate.result.idempotency_status == "duplicate_replayed"
    assert duplicate.result.committed_event_ids == first.result.committed_event_ids
    event_id = first.result.committed_event_ids[0]
    stored = reopened.get_event(event_id)
    forged = stored.model_copy(update={"transaction_id": "transaction:forged"}, deep=True)
    original_get_event = reopened.get_event
    reopened.get_event = lambda requested: forged if requested == event_id else original_get_event(requested)
    rejected = caller.record_confirmed_case_death(**request)
    assert not rejected.result.committed
    assert rejected.result.failure.error_code == "life_state_idempotency_key_reused"
    assert reopened.get_last_global_sequence() == before
    reopened.close()


def test_historical_schema1_death_receipt_retains_unknown_semantics():
    store, confirmation_id = _seed()
    request = dict(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="death:historical", idempotency_key="death:historical",
        causation_id=confirmation_id, correlation_id="death:historical",
    )
    historical = store.append_batch(build_atomic_event_batch(
        command_id=request["command_id"], principal_ref="authority:character:life-state",
        stream_id="gameplay:character:life:character:death:1", expected_revision=0,
        schema_version=1,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": "character:death:1", "from_state": "unknown", "to_state": "dead",
            "source_confirmation_event_id": confirmation_id,
            "source_confirmation_revision": 2,
            "policy_revision": "policy:character-life-state-case-death@1",
            "visibility_policy": "project",
        }),), idempotency_key=request["idempotency_key"],
        causation_id=confirmation_id, correlation_id=request["correlation_id"],
    ))
    assert historical.committed
    before = store.get_last_global_sequence()
    duplicate = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(**request)
    assert duplicate.result.committed
    assert duplicate.result.idempotency_status == "duplicate_replayed"
    assert duplicate.result.committed_event_ids == historical.committed_event_ids
    assert store.get_event(historical.committed_event_ids[0]).schema_version == 1
    assert store.get_last_global_sequence() == before


def test_case_death_emits_machine_transition_v2_fact() -> None:
    store, confirmation_id = _seed()
    confirmation = store.get_event(confirmation_id)
    terminal_id = confirmation.payload["source_event_id"]
    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:machine-v2-death",
        idempotency_key="life-state:machine-v2-death",
        causation_id=confirmation_id,
        correlation_id="life-state:machine-v2-death",
    )

    assert result.result.committed
    event = store.get_event(result.result.committed_event_ids[0])
    assert event.event_type == "gameplay.machine.transitioned"
    assert event.schema_version == 2
    assert event.stream_id == "gameplay:character:life:character:death:1"
    assert event.payload == {
        "fact_type": "fact:character:*:lifestate",
        "from_state": "unknown",
        "to_state": "dead",
        "condition_ref": "policy:character-life-state-case-death@2",
        "condition_revision": 2,
        "evidence_refs": [confirmation_id, terminal_id],
    }


def test_case_death_reads_legacy_prefix_before_machine_v2_tail() -> None:
    store, confirmation_id = _seed()
    actor_ref = "character:death:1"
    legacy = build_atomic_event_batch(
        command_id="legacy-life:alive",
        principal_ref="population.presence_authority",
        stream_id=f"gameplay:character:life:{actor_ref}",
        expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": actor_ref,
            "from_state": "unknown",
            "to_state": "alive",
            "policy_revision": "policy:character-life-state-presence-admission@1",
            "visibility_policy": "project",
        }),),
        idempotency_key="legacy-life:alive",
        causation_id="presence:legacy",
        correlation_id="legacy-life:alive",
        schema_version=2,
    )
    assert store.append_batch(legacy).committed

    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:machine-v2-after-legacy",
        idempotency_key="life-state:machine-v2-after-legacy",
        causation_id=confirmation_id,
        correlation_id="life-state:machine-v2-after-legacy",
    )

    assert result.result.committed
    event = store.get_event(result.result.committed_event_ids[0])
    assert event.event_type == "gameplay.machine.transitioned"
    assert event.payload["from_state"] == "alive"


def test_case_death_rejects_legacy_event_after_machine_cutover_without_writes() -> None:
    store, confirmation_id = _seed()
    actor_ref = "character:death:1"
    stream_id = f"gameplay:character:life:{actor_ref}"
    machine_result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="machine-life:dead",
        idempotency_key="machine-life:dead",
        causation_id=confirmation_id,
        correlation_id="machine-life:dead",
    )
    assert machine_result.result.committed
    legacy_event = build_atomic_event_batch(
        command_id="legacy-life:late",
        principal_ref="population.presence_authority",
        stream_id=stream_id,
        expected_revision=1,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": actor_ref,
            "from_state": "dead",
            "to_state": "dead",
            "policy_revision": "policy:character-life-state-case-death@2",
            "visibility_policy": "project",
        }),),
        idempotency_key="legacy-life:late",
        causation_id="presence:late",
        correlation_id="legacy-life:late",
        schema_version=2,
    )
    assert store.append_batch(legacy_event).committed
    before = store.export_snapshot()

    result = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id="life-state:reject-after-cutover",
        idempotency_key="life-state:reject-after-cutover",
        causation_id=confirmation_id,
        correlation_id="life-state:reject-after-cutover",
    )

    assert not result.result.committed
    assert result.result.failure.error_code == "life_state_legacy_event_after_cutover"
    assert store.export_snapshot() == before


def test_legacy_life_state_receipt_replays_exactly_after_writer_cutover() -> None:
    store, confirmation_id = _seed()
    confirmation = store.get_event(confirmation_id)
    terminal_id = confirmation.payload["source_event_id"]
    command_id = "life-state:legacy-receipt"
    legacy_payload = {
        "actor_ref": "character:death:1",
        "from_state": "unknown",
        "to_state": "dead",
        "source_confirmation_event_id": confirmation_id,
        "source_confirmation_revision": 2,
        "policy_revision": "policy:character-life-state-case-death@2",
        "visibility_policy": "project",
    }
    original = build_atomic_event_batch(
        command_id=command_id,
        principal_ref="authority:character:life-state",
        stream_id="gameplay:character:life:character:death:1",
        expected_revision=0,
        read_stream_revisions={confirmation.stream_id: 2},
        event_specs=(("gameplay.character.life_state_changed", legacy_payload),),
        idempotency_key=command_id,
        causation_id=confirmation_id,
        correlation_id=command_id,
        pinned_revisions={"confirmation": 2},
        schema_version=2,
    )
    appended = store.append_batch(original)
    assert appended.committed
    before = store.get_last_global_sequence()

    duplicate = CaseDeathLifeStateCaller(store=store).record_confirmed_case_death(
        confirmation_event_id=confirmation_id,
        expected_source_revision=2,
        command_id=command_id,
        idempotency_key=command_id,
        causation_id=confirmation_id,
        correlation_id=command_id,
    )

    assert duplicate.result.committed
    assert duplicate.result.idempotency_status == "duplicate_replayed"
    assert duplicate.result.committed_event_ids == appended.committed_event_ids
    assert store.get_last_global_sequence() == before
