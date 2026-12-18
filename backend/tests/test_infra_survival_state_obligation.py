from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore, encode_durable_json
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.semantic_effects import EffectApplication, ResistanceProfile, StateDefinition
from app.gameplay.semantic_registry import SemanticRegistry
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.gameplay.survival_runtime import SurvivalAuthority, SurvivalState, SurvivalStateExpiryPolicy
from app.world_runtime.obligations import ObligationLifecycleRegistration, ObligationSettlementCoordinator
from app.world_runtime.simulation_clock import SimulationClock


def _command(*, expected_revision: int = 0, key: str = "survival-state:apply:1") -> GameplayCommandEnvelope:
    return GameplayCommandEnvelope(
        command_id=f"command:{key}",
        command_type="gameplay.survival.apply_state",
        command_version=1,
        principal_ref="actor_gameplay.survival_domain",
        actor_ref="character:ava",
        project_ref="project:demo",
        idempotency_key=key,
        expected_revisions={"gameplay:survival:character:ava": expected_revision},
        causation_id="cause:survival-state:1",
        correlation_id="corr:survival-state:1",
        source_ref="proposal:semantic:frost:1",
        submitted_at="2026-08-13T00:00:00Z",
        pinned_revisions={"semantic": 1},
        payload={},
    )


def _application() -> EffectApplication:
    return EffectApplication(
        effect_ref="effect:cold_exposure",
        target_component_ref="character:ava",
        magnitude=100,
        stack_key="cold",
        expires_at_tick=8,
        causal_chain_id="chain:cold:1",
    )


def _resistance() -> ResistanceProfile:
    return ResistanceProfile(
        effect_ref="effect:cold_exposure",
        source_ref="character:ava",
        modifier_basis_points=2_500,
        revision=1,
    )


def _state(*, policy: str = "add", limit: int = 2) -> StateDefinition:
    return StateDefinition(
        state_ref="state:cold",
        stack_policy=policy,
        stack_limit=limit,
        expiry_policy="scheduled",
    )


def test_survival_scheduled_state_application_commits_state_and_open_obligation() -> None:
    store = GameplayEventStore()

    result = SurvivalAuthority(store=store).apply_effect_state(
        command=_command(),
        application=_application(),
        resistance=_resistance(),
        definition=_state(),
    )

    assert result.committed is True
    assert [event.event_type for event in store.read_events()] == [
        "gameplay.survival.state_applied",
        "gameplay.survival.obligation_opened",
    ]
    projection = SurvivalAuthority(store=store).projector()
    assert projection.states[("character:ava", "state:cold")].stacks == 1
    assert projection.open_obligations["obligation:survival:state:character:ava:state:cold"] == 8


@pytest.mark.parametrize(
    ("fault", "error_code"),
    [
        ("intact", None),
        ("changed_request", "idempotency_key_reused"),
        ("missing_companion", "owner_replay_event_missing"),
        ("omitted_companion", "owner_replay_event_count_mismatch"),
        ("wrong_sequence", "owner_replay_transaction_mismatch"),
        ("wrong_revision", "owner_replay_transaction_mismatch"),
    ],
)
def test_survival_scheduled_state_validates_durable_retry_receipt(
    tmp_path: Path, fault: str, error_code: str | None,
) -> None:
    database = tmp_path / "survival-state.db"
    command = _command()
    application = _application()
    resistance = _resistance()
    definition = _state()
    with closing(DurableGameplayEventStore(database)) as store:
        original = SurvivalAuthority(store=store).apply_effect_state(
            command=command, application=application, resistance=resistance, definition=definition,
        )
        assert original.committed
        state_event, obligation_event = store.read_events()
        assert state_event.event_type == "gameplay.survival.state_applied"
        assert obligation_event.event_type == "gameplay.survival.obligation_opened"

    if fault == "changed_request":
        application = application.model_copy(update={"magnitude": 101})
    elif fault == "missing_companion":
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("DELETE FROM events WHERE event_id=?", (obligation_event.event_id,))
    elif fault != "intact":
        overrides = {
            "omitted_companion": {"committed_event_ids": [state_event.event_id]},
            "wrong_sequence": {
                "global_sequence_range": (state_event.global_sequence, obligation_event.global_sequence + 1),
            },
            "wrong_revision": {
                "resulting_stream_revisions": {obligation_event.stream_id: obligation_event.stream_revision + 1},
            },
        }
        damaged = original.model_copy(update=overrides[fault])
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (encode_durable_json(damaged.model_dump_json()), original.transaction_id),
            )

    with closing(DurableGameplayEventStore(database)) as store:
        before = store.export_snapshot()
        retried = SurvivalAuthority(store=store).apply_effect_state(
            command=command, application=application, resistance=resistance, definition=definition,
        )
        assert store.export_snapshot() == before
        if error_code is None:
            assert retried == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            assert not retried.committed and retried.failure is not None
            assert retried.failure.error_code == error_code


def test_survival_fatigue_owner_row_commits_through_the_existing_state_obligation_spine() -> None:
    store = GameplayEventStore()
    application = _application().model_copy(
        update={"effect_ref": "effect:fatigue_exposure", "stack_key": "fatigue"}
    )
    definition = StateDefinition(
        state_ref="state:fatigued",
        stack_policy="refresh",
        stack_limit=1,
        expiry_policy="scheduled",
        transform_targets=("state:recovering",),
    )

    result = SurvivalAuthority(store=store).apply_effect_state(
        command=_command(key="survival-fatigue:apply:1"),
        application=application,
        resistance=_resistance().model_copy(update={"effect_ref": "effect:fatigue_exposure"}),
        definition=definition,
    )

    assert result.committed is True
    assert [event.event_type for event in store.read_events()] == [
        "gameplay.survival.state_applied",
        "gameplay.survival.obligation_opened",
    ]
    projection = SurvivalAuthority(store=store).projector()
    assert projection.states[("character:ava", "state:fatigued")].stacks == 1
    assert projection.open_obligations["obligation:survival:state:character:ava:state:fatigued"] == 8


def test_survival_fatigue_owner_row_replays_duplicate_and_rejects_changed_input() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    definition = StateDefinition(
        state_ref="state:fatigued", stack_policy="refresh", stack_limit=1,
        expiry_policy="scheduled", transform_targets=("state:recovering",),
    )
    application = _application().model_copy(update={"effect_ref": "effect:fatigue_exposure", "stack_key": "fatigue"})
    resistance = _resistance().model_copy(update={"effect_ref": "effect:fatigue_exposure"})
    command = _command(key="survival-fatigue:duplicate")

    assert authority.apply_effect_state(command=command, application=application, resistance=resistance, definition=definition).committed
    duplicate = authority.apply_effect_state(command=command, application=application, resistance=resistance, definition=definition)
    changed = authority.apply_effect_state(
        command=command,
        application=application.model_copy(update={"magnitude": 101}),
        resistance=resistance,
        definition=definition,
    )

    assert duplicate.idempotency_status == "duplicate_replayed"
    assert not changed.committed and changed.failure and changed.failure.error_code == "idempotency_key_reused"
    assert len(store.read_events()) == 2


def test_survival_fatigue_owner_row_rejects_stale_revision_and_forged_contract_without_write(monkeypatch) -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    definition = StateDefinition(
        state_ref="state:fatigued", stack_policy="refresh", stack_limit=1,
        expiry_policy="scheduled", transform_targets=("state:recovering",),
    )
    application = _application().model_copy(update={"effect_ref": "effect:fatigue_exposure", "stack_key": "fatigue"})
    resistance = _resistance().model_copy(update={"effect_ref": "effect:fatigue_exposure"})
    assert authority.apply_effect_state(
        command=_command(key="survival-fatigue:one"), application=application, resistance=resistance, definition=definition
    ).committed
    stale = authority.apply_effect_state(
        command=_command(expected_revision=0, key="survival-fatigue:stale"), application=application, resistance=resistance, definition=definition
    )
    original = SemanticRegistry.require_closed_state_owner_contract
    monkeypatch.setattr(
        SemanticRegistry,
        "require_closed_state_owner_contract",
        classmethod(lambda cls, *, effect_ref, state_ref: original(effect_ref=effect_ref, state_ref=state_ref).model_copy(update={"projection_scope": "authority_only"})),
    )
    forged = authority.apply_effect_state(
        command=_command(expected_revision=2, key="survival-fatigue:forged"), application=application, resistance=resistance, definition=definition
    )

    assert stale.failure and stale.failure.error_code == "revision_conflict"
    assert forged.failure and forged.failure.error_code == "survival_state_owner_mapping_unregistered"
    assert len(store.read_events()) == 2


def test_survival_fatigue_owner_row_replays_full_and_checkpoint_tail() -> None:
    store = GameplayEventStore()
    checkpoint_events = store.read_events()
    definition = StateDefinition(
        state_ref="state:fatigued", stack_policy="refresh", stack_limit=1,
        expiry_policy="scheduled", transform_targets=("state:recovering",),
    )
    assert SurvivalAuthority(store=store).apply_effect_state(
        command=_command(key="survival-fatigue:replay"),
        application=_application().model_copy(update={"effect_ref": "effect:fatigue_exposure", "stack_key": "fatigue"}),
        resistance=_resistance().model_copy(update={"effect_ref": "effect:fatigue_exposure"}),
        definition=definition,
    ).committed
    replay = GameplayProjectionReplay(projector_id="inf1s-fatigue", projector_version="1")

    full = replay.full_replay(store.read_events())
    tail = replay.checkpoint_plus_tail_replay(replay.create_checkpoint(checkpoint_events), store.read_events())

    assert full.succeeded and tail.succeeded and full.projection_hash == tail.projection_hash


def test_due_survival_state_expiry_is_selected_by_clock_and_settled_by_existing_coordinator() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    policy = SurvivalStateExpiryPolicy()
    obligation = policy.build_obligation(actor_ref="character:ava", state_ref="state:cold", due_tick=8, expected_revision=2, status="due")
    due = SimulationClock(world_ref="world:demo", catch_up_budget=1).advance(8, (obligation,)).due
    coordinator = ObligationSettlementCoordinator(
        store=store,
        lifecycle_registrations=(
            ObligationLifecycleRegistration(
                policy_ref=policy.policy_ref,
                policy_revision=policy.policy_revision,
                owner_ref="actor_gameplay.survival_domain",
                stream_pattern="gameplay:survival:{actor_ref}",
                opened_event_type="gameplay.survival.obligation_opened",
                settled_event_type="gameplay.survival.obligation_settled",
                cancelled_event_type="gameplay.survival.obligation_cancelled",
                visibility_scope="project",
            ),
        ),
    )

    plan = coordinator.plan_settle(
        obligation=due[0],
        fragments=(
            SurvivalAuthority.build_state_expiry_fragment(
                obligation=due[0],
                actor_ref="character:ava",
                state_ref="state:cold",
                expected_revision=2,
            ),
        ),
        principal_ref="world_runtime.caller",
    )

    assert plan.ready and plan.owner_commit_batch is not None
    result = authority.commit_obligation_batch(plan.owner_commit_batch)
    assert result.committed is True
    assert [event.event_type for event in store.read_events()][-2:] == [
        "gameplay.survival.state_expired",
        "gameplay.survival.obligation_settled",
    ]


def _apply_twice(*, policy: str, limit: int) -> SurvivalAuthority:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state(policy=policy, limit=limit))
    result = authority.apply_effect_state(
        command=_command(expected_revision=2, key=f"survival-state:{policy}:2"),
        application=_application().model_copy(update={"expires_at_tick": 9}),
        resistance=_resistance(),
        definition=_state(policy=policy, limit=limit),
    )
    assert result.committed is True
    return authority


def test_survival_state_add_policy_increments_stacks() -> None:
    assert _apply_twice(policy="add", limit=2).projector().states[("character:ava", "state:cold")].stacks == 2


def test_survival_state_replace_policy_resets_stacks() -> None:
    assert _apply_twice(policy="replace", limit=1).projector().states[("character:ava", "state:cold")].stacks == 1


def test_survival_state_refresh_policy_retains_stacks() -> None:
    assert _apply_twice(policy="refresh", limit=2).projector().states[("character:ava", "state:cold")].stacks == 1


def test_survival_state_reject_policy_is_zero_write_at_limit() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state(policy="reject", limit=1))
    rejected = authority.apply_effect_state(
        command=_command(expected_revision=2, key="survival-state:reject:2"),
        application=_application(),
        resistance=_resistance(),
        definition=_state(policy="reject", limit=1),
    )
    assert rejected.committed is False
    assert rejected.failure is not None and rejected.failure.error_code == "state_stack_limit"
    assert len(store.read_events()) == 2


def test_survival_state_duplicate_revision_and_forged_owner_are_zero_write() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    first = authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    duplicate = authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    stale = authority.apply_effect_state(
        command=_command(expected_revision=0, key="survival-state:stale"),
        application=_application(),
        resistance=_resistance(),
        definition=_state(),
    )
    forged = authority.apply_effect_state(
        command=_command(key="survival-state:forged").model_copy(update={"principal_ref": "client:forged"}),
        application=_application(),
        resistance=_resistance(),
        definition=_state(),
    )
    assert first.committed and duplicate.idempotency_status == "duplicate_replayed"
    assert stale.failure is not None and stale.failure.error_code == "revision_conflict"
    assert forged.failure is not None and forged.failure.error_code == "survival_state_owner_required"
    assert len(store.read_events()) == 2


def test_survival_state_rejects_forged_shared_owner_contract_without_write(monkeypatch) -> None:
    store = GameplayEventStore()
    original = SemanticRegistry.require_closed_state_owner_contract

    def forged(cls, *, effect_ref: str, state_ref: str):
        return original(effect_ref=effect_ref, state_ref=state_ref).model_copy(
            update={"stream_pattern": "gameplay:forged:{actor_ref}"}
        )

    monkeypatch.setattr(SemanticRegistry, "require_closed_state_owner_contract", classmethod(forged))
    result = SurvivalAuthority(store=store).apply_effect_state(
        command=_command(), application=_application(), resistance=_resistance(), definition=_state()
    )

    assert not result.committed
    assert result.failure is not None and result.failure.error_code == "survival_state_owner_mapping_unregistered"
    assert store.read_events() == []


def test_survival_state_dispel_cancels_only_committed_open_obligation() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    policy = SurvivalStateExpiryPolicy()
    obligation = policy.build_obligation(actor_ref="character:ava", state_ref="state:cold", due_tick=8, expected_revision=2, status="open")
    coordinator = ObligationSettlementCoordinator(
        store=store,
        lifecycle_registrations=(
            ObligationLifecycleRegistration(
                policy_ref=policy.policy_ref,
                policy_revision=policy.policy_revision,
                owner_ref="actor_gameplay.survival_domain",
                stream_pattern="gameplay:survival:{actor_ref}",
                opened_event_type="gameplay.survival.obligation_opened",
                settled_event_type="gameplay.survival.obligation_settled",
                cancelled_event_type="gameplay.survival.obligation_cancelled",
                visibility_scope="project",
            ),
        ),
    )

    plan = coordinator.plan_cancel(
        obligation=obligation,
        fragment=SurvivalAuthority.build_state_dispel_fragment(
            obligation=obligation,
            actor_ref="character:ava",
            state_ref="state:cold",
            expected_revision=2,
            reason_ref="reason:remedy",
        ),
        principal_ref="world_runtime.caller",
        reason_ref="reason:remedy",
    )

    assert plan.ready and plan.owner_commit_batch is not None
    result = authority.commit_obligation_batch(plan.owner_commit_batch)
    assert result.committed is True
    assert [event.event_type for event in store.read_events()][-2:] == [
        "gameplay.survival.state_dispelled",
        "gameplay.survival.obligation_cancelled",
    ]
    assert ("character:ava", "state:cold") not in authority.projector().states


def test_survival_state_transform_cancels_prior_expiry_and_rebuilds_from_checkpoint_tail() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    policy = SurvivalStateExpiryPolicy()
    obligation = policy.build_obligation(actor_ref="character:ava", state_ref="state:cold", due_tick=8, expected_revision=2, status="open")
    coordinator = ObligationSettlementCoordinator(
        store=store,
        lifecycle_registrations=(
            ObligationLifecycleRegistration(
                policy_ref=policy.policy_ref,
                policy_revision=policy.policy_revision,
                owner_ref="actor_gameplay.survival_domain",
                stream_pattern="gameplay:survival:{actor_ref}",
                opened_event_type="gameplay.survival.obligation_opened",
                settled_event_type="gameplay.survival.obligation_settled",
                cancelled_event_type="gameplay.survival.obligation_cancelled",
                visibility_scope="project",
            ),
        ),
    )
    replacement = SurvivalState(state_ref="state:recovering", effect_ref="effect:remedy", stacks=1, effective_magnitude=50)
    plan = coordinator.plan_cancel(
        obligation=obligation,
        fragment=SurvivalAuthority.build_state_transform_fragment(
            obligation=obligation,
            actor_ref="character:ava",
            state_ref="state:cold",
            replacement=replacement,
            expected_revision=2,
            reason_ref="reason:remedy",
        ),
        principal_ref="world_runtime.caller",
        reason_ref="reason:remedy",
    )

    assert plan.ready and plan.owner_commit_batch is not None
    result = authority.commit_obligation_batch(plan.owner_commit_batch)
    assert result.committed is True
    assert authority.projector().states[("character:ava", "state:recovering")] == replacement
    assert coordinator.replay().projection_hash == coordinator.replay(checkpoint_at=2).projection_hash
    assert {entry.audience for entry in store.list_outbox()} == {"project"}


def test_survival_state_public_projection_redacts_effect_and_obligation_details() -> None:
    store = GameplayEventStore()
    authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())

    public = authority.project_states(scope="public")
    authority_only = authority.project_states(scope="authority")

    assert public == {"character:ava": ({"state_ref": "state:cold", "stacks": 1},)}
    assert authority_only["character:ava"][0]["effect_ref"] == "effect:cold_exposure"
    assert authority_only["character:ava"][0]["expiry_obligation_id"] == "obligation:survival:state:character:ava:state:cold"


def test_survival_owner_rejects_batch_events_diverging_from_fragment() -> None:
    store = GameplayEventStore(); authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    obligation = SurvivalStateExpiryPolicy().build_obligation(actor_ref="character:ava", state_ref="state:cold", due_tick=8, expected_revision=2, status="due")
    coordinator = ObligationSettlementCoordinator(store=store, lifecycle_registrations=(ObligationLifecycleRegistration(policy_ref="policy:survival_state_expiry", policy_revision="1", owner_ref=SurvivalAuthority._PRINCIPAL, stream_pattern="gameplay:survival:{actor_ref}", opened_event_type="gameplay.survival.obligation_opened", settled_event_type="gameplay.survival.obligation_settled", cancelled_event_type="gameplay.survival.obligation_cancelled", visibility_scope="project"),))
    fragment = authority.build_state_expiry_fragment(obligation=obligation, actor_ref="character:ava", state_ref="state:cold", expected_revision=2)
    plan = coordinator.plan_settle(obligation=obligation, fragments=(fragment,), principal_ref="world_runtime.caller")
    assert plan.ready and plan.owner_commit_batch is not None
    forged = plan.owner_commit_batch.model_copy(update={"events": [plan.owner_commit_batch.events[0].model_copy(update={"payload": {"tampered": True}}), *plan.owner_commit_batch.events[1:]]}, deep=True)
    result = authority.commit_obligation_batch(forged)
    assert not result.committed and result.failure and result.failure.error_code == "survival_owner_commit_fragment_mismatch"
    assert result.transaction_id == f"transaction:{forged.command_id}"
    assert result.failure.message == "survival_owner_commit_fragment_mismatch"
    assert result.failure.failed_stage == "survival_obligation_commit"
    assert result.idempotency_status == "rejected" and not result.committed_event_ids
    assert len(store.read_events()) == 2


def test_survival_owner_rejects_batch_event_order_change() -> None:
    store = GameplayEventStore(); authority = SurvivalAuthority(store=store)
    authority.apply_effect_state(command=_command(), application=_application(), resistance=_resistance(), definition=_state())
    obligation = SurvivalStateExpiryPolicy().build_obligation(actor_ref="character:ava", state_ref="state:cold", due_tick=8, expected_revision=2, status="due")
    coordinator = ObligationSettlementCoordinator(store=store, lifecycle_registrations=(ObligationLifecycleRegistration(policy_ref="policy:survival_state_expiry", policy_revision="1", owner_ref=SurvivalAuthority._PRINCIPAL, stream_pattern="gameplay:survival:{actor_ref}", opened_event_type="gameplay.survival.obligation_opened", settled_event_type="gameplay.survival.obligation_settled", cancelled_event_type="gameplay.survival.obligation_cancelled", visibility_scope="project"),))
    fragment = authority.build_state_expiry_fragment(obligation=obligation, actor_ref="character:ava", state_ref="state:cold", expected_revision=2)
    plan = coordinator.plan_settle(obligation=obligation, fragments=(fragment,), principal_ref="world_runtime.caller")
    assert plan.ready and plan.owner_commit_batch is not None
    reversed_batch = plan.owner_commit_batch.model_copy(update={"events": list(reversed(plan.owner_commit_batch.events))}, deep=True)
    result = authority.commit_obligation_batch(reversed_batch)
    assert not result.committed and result.failure and result.failure.error_code == "survival_owner_commit_fragment_mismatch"
    assert result.transaction_id == f"transaction:{reversed_batch.command_id}"
    assert result.failure.message == "survival_owner_commit_fragment_mismatch"
    assert result.failure.failed_stage == "survival_obligation_commit"
    assert result.idempotency_status == "rejected" and not result.committed_event_ids
    assert len(store.read_events()) == 2
