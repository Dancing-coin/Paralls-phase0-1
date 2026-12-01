from __future__ import annotations

from pathlib import Path

import pytest

from app.character_agent.profile.registry import CharacterProfileRegistry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.batch import ContinuityMergeAuthority
from app.population_continuity.models import (
    ActivationGrant,
    PendingChange,
    BatchIntentCandidate,
    PopulationBatchPlan,
    WorldModeProfile,
)
from app.population_continuity.world import WorldContinuityRuntime
from app.population_continuity.vertical import BakeryDistrictPopulationFixture
from app.world_runtime.scheduling import RuntimePopulationPolicy, RuntimeWakeUpCandidate
from app.population_continuity.roster import load_population_roster
from app.population_continuity.siming_contracts import PopulationCadenceInput, PopulationProjection, PopulationReadSet
from app.services.siming_population_capability import PopulationSimulationCapability
from app.character_agent.models.simulation_seed import CharacterContinuityReceipt


SAMPLE_ACTOR_IDS = load_population_roster().actor_ids


PROFILE_DIR = (
    Path(__file__).resolve().parents[1].parent / "assets" / "characters" / "profiles"
)


def registry() -> CharacterProfileRegistry:
    return CharacterProfileRegistry.from_directory(PROFILE_DIR)


def proposal(**overrides: object):
    values = {
        "proposal_id": "proposal:1",
        "profile_ref": "character:char_a",
        "world_ref": "world:bakery",
        "package_revision": "package:bakery-authored-agents:v1",
        "policy_revision": "policy:population:v1",
        "activation_reason": "bakery-district",
        "scope_grant": ("actor:self", "organization:summary"),
        "cadence_class": "simulation",
        "expected_revisions": {"population:world:bakery": 0},
        "idempotency_key": "activation:1",
        "correlation_id": "corr:activation:1",
        "source_ref": "population:planner",
    }
    values.update(overrides)
    from app.population_continuity.models import ActivationProposal

    return ActivationProposal(**values)


def mode() -> WorldModeProfile:
    return WorldModeProfile(
        world_ref="world:bakery",
        mode="simulation",
        revision="mode:simulation:v1",
        cadence_class="daily",
        batch_limit=3,
        wake_budget=5,
        catch_up_limit=2,
        allowed_intent_kinds=("work", "supply", "inspection"),
        survival_mode="narrative",
        degraded_threshold=2,
    )


def candidate(actor: str, *, claim: str = "slot:bakery:1", key: str | None = None):
    return BatchIntentCandidate(
        intent_ref=f"intent:{actor}:{key or '1'}",
        profile_ref=actor,
        intent_kind="work",
        payload={
            "stream_ref": f"population:{actor}",
            "event_type": "population.intent.proposed",
        },
        priority=1,
        claim_refs=(claim,),
        expected_revisions={f"population:{actor}": 0},
        policy_revision=mode().revision,
        package_revision="package:bakery-authored-agents:v1",
        idempotency_key=key or f"intent:{actor}:1",
        correlation_id="corr:batch:1",
        source_ref="population:planner",
        privacy_scope="actor:self",
    )


def test_p3a_activation_uses_existing_profile_and_zero_writes_denials() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    receipt = authority.commit(proposal())
    assert receipt.committed and receipt.profile_ref == "character:char_a"
    assert receipt.identity_digest.startswith("sha256:")
    assert (
        authority.projection("world:bakery")["character:char_a"]["status"] == "active"
    )
    before = len(store.read_events())
    denied = authority.commit(
        proposal(
            proposal_id="proposal:unknown",
            profile_ref="character:npc:1",
            idempotency_key="activation:unknown",
        )
    )
    assert (
        not denied.committed
        and denied.zero_write
        and len(store.read_events()) == before
    )


def test_p3a_suspend_requeue_and_duplicate_are_replayable() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    authority.commit(proposal())
    suspended = authority.suspend(
        "world:bakery", "character:char_a", expected_revision=1
    )
    assert suspended.committed
    requeued = authority.requeue(
        "world:bakery", "character:char_a", expected_revision=2
    )
    assert requeued.committed
    duplicate = authority.commit(proposal())
    assert duplicate.committed and duplicate.idempotency_status == "duplicate_replayed"


def test_activation_commit_changed_duplicate_rejected_without_write() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    first = authority.commit(proposal())
    assert first.committed
    before = store.get_last_global_sequence()
    changed = authority.commit(proposal(proposal_id="proposal:changed", activation_reason="changed"))
    assert not changed.committed
    assert changed.stop_reason == "activation_idempotency_key_reused"
    assert changed.zero_write
    assert store.get_last_global_sequence() == before


@pytest.mark.parametrize("corruption", ["receipt", "transaction", "event"])
def test_activation_duplicate_rejects_corrupted_receipt_membership(corruption: str) -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    first = authority.commit(proposal())
    assert first.committed
    key = ("population:planner", "activation:1")
    persisted = store._idempotency_results[key]
    if corruption == "receipt":
        store._idempotency_results[key] = persisted.model_copy(update={"transaction_id": "transaction:other"}, deep=True)
    elif corruption == "transaction":
        index = next(i for i, batch in enumerate(store._transactions) if batch.transaction_id == persisted.transaction_id)
        store._transactions[index] = store._transactions[index].model_copy(update={"command_id": "proposal:other"}, deep=True)
    else:
        event_id = persisted.committed_event_ids[0]
        event = store.get_event(event_id)
        store._events_by_id[event_id] = event.model_copy(update={"command_id": "proposal:other"}, deep=True)
    before = store.get_last_global_sequence()
    duplicate = authority.commit(proposal())
    assert not duplicate.committed
    assert duplicate.stop_reason == "activation_idempotency_key_reused"
    assert store.get_last_global_sequence() == before


def test_activation_commit_duplicate_survives_durable_reopen(tmp_path) -> None:
    source = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=source)
    first = authority.commit(proposal())
    assert first.committed
    path = tmp_path / "activation.db"
    durable = DurableGameplayEventStore(path)
    for batch in source.read_transactions():
        assert durable.append_batch(batch).committed
    checkpoint = durable.get_last_global_sequence()
    durable.close()
    reopened = DurableGameplayEventStore(path)
    duplicate = ProfileActivationAuthority(registry=registry(), store=reopened).commit(proposal())
    assert duplicate.committed
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert duplicate.committed_event_ids == first.committed_event_ids
    assert reopened.get_last_global_sequence() == checkpoint
    reopened.close()


def test_activation_lock_records_replayable_schedule_pending_then_releases() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    locked = authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
    assert locked.committed
    pending = authority.record_pending(
        PendingChange(
            change_ref="pending:1", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
            payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:pending-plan"}, privacy_scope="actor:self",
        )
    )
    assert pending.committed and pending.zero_write is False
    assert authority.pending_projection("world:bakery")["pending:1"]["status"] == "recorded"
    released = authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=2)
    assert released.committed
    assert store.read_events()[-1].payload["pending_change_refs"] == ["pending:1"]
    assert authority.pending_projection("world:bakery")["pending:1"]["status"] == "released"


@pytest.mark.parametrize("operation", ["lock", "release", "suspend"])
@pytest.mark.parametrize("durable", [False, True])
def test_activation_rejects_corrupted_duplicate_receipt_without_writes(monkeypatch, tmp_path, operation, durable) -> None:
    store = DurableGameplayEventStore(tmp_path / "activation.db") if durable else GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    if operation == "lock":
        first = authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
        retry = lambda: authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
    elif operation == "release":
        lock = authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
        assert lock.committed
        first = authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=1)
        retry = lambda: authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=1)
    else:
        first = authority.suspend("world:bakery", "character:char_a", expected_revision=0)
        retry = lambda: authority.suspend("world:bakery", "character:char_a", expected_revision=0)
    assert first.committed
    original = store.get_by_idempotency
    def corrupted(principal, key):
        result = original(principal, key)
        return result.model_copy(update={"resulting_stream_revisions": {"population:world:bakery": 999}}) if result else None
    monkeypatch.setattr(store, "get_by_idempotency", corrupted)
    before = store.get_last_global_sequence()
    rejected = retry()
    assert not rejected.committed and rejected.zero_write
    assert rejected.stop_reason == "owner_replay_transaction_mismatch"
    assert store.get_last_global_sequence() == before
    if durable:
        store.close()


def test_activation_lease_never_reads_or_replays_global_history(monkeypatch) -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    def forbidden(*args, **kwargs):
        raise AssertionError("runtime activation consumed history")
    monkeypatch.setattr(store, "read_events", forbidden)
    monkeypatch.setattr(store, "read_stream", forbidden)
    monkeypatch.setattr(GameplayProjectionReplay, "full_replay", forbidden)
    monkeypatch.setattr(GameplayProjectionReplay, "continue_replay", forbidden)
    locked = authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
    pending = authority.record_pending(PendingChange(
        change_ref="pending:lease", lock_ref="lock:world:bakery:character:char_a",
        profile_ref="character:char_a", expected_revision=0,
        payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:lease"}, privacy_scope="actor:self",
    ))
    released = authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=2)
    for sequence, receipt in enumerate((locked, pending, released), 1):
        assert receipt.committed and receipt.evidence_kind == "commit"
        assert receipt.replay_hash == ""
        assert receipt.global_sequence_range == (sequence, sequence)
        event = store.get_event(receipt.committed_event_ids[0])
        batch = store.get_transaction(event.transaction_id)
        key = batch.idempotency_record
        result = store.get_by_idempotency(key.principal_ref, key.idempotency_key)
        assert result is not None
        assert receipt.committed_event_ids == tuple(result.committed_event_ids)
        assert receipt.global_sequence_range == result.global_sequence_range
        assert receipt.revision_vector == result.resulting_stream_revisions
    assert getattr(authority, "_replay_result", None) is None


@pytest.mark.parametrize("durable", [False, True])
def test_activation_explicit_audit_preserves_other_owners_and_original_commit_cut(tmp_path, monkeypatch, durable) -> None:
    store = DurableGameplayEventStore(tmp_path / "activation.db") if durable else GameplayEventStore()
    try:
        authority = ProfileActivationAuthority(registry=registry(), store=store)
        reads = []
        original_read_events = store.read_events
        def observe(*args, **kwargs):
            reads.append(kwargs)
            return original_read_events(*args, **kwargs)
        monkeypatch.setattr(store, "read_events", observe)
        committed = authority.commit(proposal())
        for index in reversed(range(100)):
            command = f"external:{index:03d}"
            batch = build_atomic_event_batch(
                command_id=command, principal_ref="other-owner", stream_id="gameplay:other",
                expected_revision=99-index, event_specs=[("gameplay.other.changed", {"value": index})],
                idempotency_key=command, causation_id=command, correlation_id=command,
            )
            assert store.append_batch(batch).committed
        locked = authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=1)
        released = authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=2)
        duplicate = authority.commit(proposal())
        assert reads == []
        assert duplicate.idempotency_status == "duplicate_replayed"
        assert duplicate.global_sequence_range == committed.global_sequence_range
        events = original_read_events()
        assert [event.event_id for event in events] != sorted(event.event_id for event in events)
        if durable:
            store.close()
            store = DurableGameplayEventStore(tmp_path / "activation.db")
            authority = ProfileActivationAuthority(registry=registry(), store=store)
        for receipt in (locked, released, duplicate):
            audited = authority.audit_receipt(receipt)
            cutoff = receipt.global_sequence_range[1]
            expected = GameplayProjectionReplay(projector_id="population-activation", projector_version="1").full_replay(events[:cutoff])
            assert expected.succeeded
            assert audited.evidence_kind == "full_replay"
            assert audited.replay_hash == expected.projection_hash
            assert audited.model_dump(exclude={"evidence_kind", "replay_hash"}) == receipt.model_dump(exclude={"evidence_kind", "replay_hash"})
            assert receipt.replay_hash == ""
        assert getattr(authority, "_replay_result", None) is None
    finally:
        if durable:
            store.close()


def test_activation_audit_rejects_uncommitted_missing_and_corrupt_evidence(monkeypatch) -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    rejected = authority.commit(proposal(profile_ref="character:missing"))
    assert rejected.evidence_kind == "none" and rejected.global_sequence_range is None
    with pytest.raises(ValueError, match="activation_audit_requires_commit"):
        authority.audit_receipt(rejected)
    receipt = authority.commit(proposal())
    before = store.get_last_global_sequence()
    for forged in (
        receipt.model_copy(update={"committed_event_ids": ("missing",)}),
        receipt.model_copy(update={"revision_vector": {"population:world:bakery": 88}}),
        receipt.model_copy(update={"global_sequence_range": (1, 2)}),
    ):
        with pytest.raises(ValueError, match="activation_audit_commit_mismatch"):
            authority.audit_receipt(forged)
    original = store.read_events()
    monkeypatch.setattr(store, "read_events", lambda **_: [])
    with pytest.raises(ValueError, match="activation_audit_commit_mismatch"):
        authority.audit_receipt(receipt)
    monkeypatch.setattr(store, "read_events", lambda **_: [original[0].model_copy(update={"stream_revision": 2})])
    with pytest.raises(ValueError):
        authority.audit_receipt(receipt)
    assert store.get_last_global_sequence() == before


def test_activation_schedule_pending_rejects_free_form_payload_without_writes() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0).committed
    before = len(store.read_events())
    denied = authority.record_pending(
        PendingChange(
            change_ref="pending:free-form", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
            payload={"kind": "free_form_world_write"}, privacy_scope="actor:self",
        )
    )
    assert denied.zero_write and denied.stop_reason == "pending_change_kind_unsupported"
    assert len(store.read_events()) == before


def test_activation_schedule_pending_duplicate_is_idempotent() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0).committed
    change = PendingChange(
        change_ref="pending:replay", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
        payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:replay-plan"}, privacy_scope="actor:self",
    )
    first = authority.record_pending(change)
    duplicate = authority.record_pending(change)
    assert first.committed and duplicate.committed and duplicate.idempotency_status == "duplicate_replayed"


@pytest.mark.parametrize("durable", [False, True])
def test_activation_schedule_pending_rejects_corrupted_duplicate_receipt(monkeypatch, tmp_path, durable) -> None:
    store = DurableGameplayEventStore(tmp_path / "pending.db") if durable else GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0).committed
    change = PendingChange(
        change_ref="pending:corrupt", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
        payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:corrupt-plan"}, privacy_scope="actor:self",
    )
    first = authority.record_pending(change)
    assert first.committed
    original = store.get_by_idempotency
    def corrupted(principal, key):
        result = original(principal, key)
        if result is not None and key == "pending:pending:corrupt":
            return result.model_copy(update={"resulting_stream_revisions": {"population:world:bakery": 999}})
        return result
    monkeypatch.setattr(store, "get_by_idempotency", corrupted)
    before = store.get_last_global_sequence()
    rejected = authority.record_pending(change)
    assert not rejected.committed and rejected.zero_write
    assert rejected.stop_reason == "owner_replay_transaction_mismatch"
    assert store.get_last_global_sequence() == before
    if durable:
        store.close()


def test_activation_schedule_pending_privacy_scope_filters_view() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0).committed
    assert authority.record_pending(PendingChange(
        change_ref="pending:scope", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
        payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:scope-plan"}, privacy_scope="actor:self",
    )).committed
    assert authority.pending_view_for(world_ref="world:bakery", reader_scope="public") == {}
    assert authority.pending_view_for(world_ref="world:bakery", reader_scope="actor:self")["pending:scope"]["plan_digest"] == "sha256:scope-plan"


def test_activation_schedule_pending_checkpoint_tail_replay_matches_full() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0).committed
    assert authority.record_pending(PendingChange(
        change_ref="pending:replay", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=0,
        payload={"kind": "schedule_gated_supply", "plan_digest": "sha256:replay-plan"}, privacy_scope="actor:self",
    )).committed
    events = store.read_events()
    replay = GameplayProjectionReplay(projector_id="population-activation", projector_version="1")
    checkpoint = replay.create_checkpoint(events[:1])
    assert replay.full_replay(events).projection_hash == replay.checkpoint_plus_tail_replay(checkpoint, events[1:]).projection_hash


def test_activation_lock_stale_pending_or_release_is_zero_write() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    authority.lock(world_ref="world:bakery", profile_ref="character:char_a", expected_revision=0)
    pending = authority.record_pending(
        PendingChange(change_ref="pending:stale", lock_ref="lock:world:bakery:character:char_a", profile_ref="character:char_a", expected_revision=1, payload={}, privacy_scope="actor:self")
    )
    assert pending.zero_write and pending.stop_reason == "revision_conflict"
    released = authority.release_lock(lock_ref="lock:world:bakery:character:char_a", expected_revision=2)
    assert released.zero_write and released.stop_reason == "revision_conflict"


def test_p3a_requires_an_explicit_matching_package_scope_grant_when_configured() -> (
    None
):
    store = GameplayEventStore()
    grant = ActivationGrant(
        profile_ref="character:char_a",
        world_ref="world:bakery",
        package_revision="package:bakery-authored-agents:v1",
        policy_revision="policy:population:v1",
        scope_grant=("actor:self",),
    )
    authority = ProfileActivationAuthority(
        registry=registry(), store=store, grants=(grant,)
    )
    denied = authority.commit(proposal())
    assert (
        not denied.committed
        and denied.zero_write
        and denied.stop_reason == "package_scope_grant_denied"
    )
    allowed = authority.commit(proposal(scope_grant=("actor:self",)))
    assert allowed.committed


def test_p3b_mode_pause_resume_due_and_catch_up_without_implicit_tick() -> None:
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    authority.commit(proposal())
    runtime = WorldContinuityRuntime(store=store, mode=mode())
    assert runtime.pause(reason="maintenance").committed
    assert runtime.resume().committed
    due = runtime.evaluate_due(
        actor_ref="character:char_a", obligation_refs=("obligation:wage:1",)
    )
    assert (
        due.zero_write
        and due.envelopes[0].command_type == "population.obligation.evaluate"
    )
    full, tail = runtime.replay_equivalence()
    assert full == tail


def test_p3b_budget_degrades_only_selection_through_existing_policy() -> None:
    runtime = WorldContinuityRuntime(
        store=GameplayEventStore(),
        mode=mode().model_copy(update={"wake_budget": 1, "degraded_threshold": 2}),
    )
    policy = RuntimePopulationPolicy(
        max_active_actors_per_tick=3,
        wake_up_batch_size=2,
        degraded_population_threshold=2,
    )
    selected = runtime.select_actors(
        candidates=[
            RuntimeWakeUpCandidate(actor_id="char_b", continuity_priority=2),
            RuntimeWakeUpCandidate(actor_id="char_a", continuity_priority=1),
        ],
        policy=policy,
    )
    assert selected == ("char_b",)


def test_p3c_shuffled_determinism_contention_and_atomic_failure() -> None:
    store_a = GameplayEventStore()
    store_b = GameplayEventStore()
    plan = PopulationBatchPlan(
        batch_ref="batch:1",
        world_ref="world:bakery",
        policy_revision=mode().revision,
        package_revision="package:bakery-authored-agents:v1",
        deterministic_seed="seed:1",
        input_digest="sha256:input",
        budget=3,
        candidates=(candidate("character:char_b"), candidate("character:char_a")),
    )
    first = ContinuityMergeAuthority(
        store=store_a, registry=registry(), mode=mode()
    ).merge(plan)
    shuffled = plan.model_copy(update={"candidates": tuple(reversed(plan.candidates))})
    second = ContinuityMergeAuthority(
        store=store_b, registry=registry(), mode=mode()
    ).merge(shuffled)
    assert first.replay_hash == second.replay_hash == ""
    assert first.zero_write and second.zero_write
    assert first.stop_reason == second.stop_reason == "legacy_population_merge_retired"
    assert store_a.read_events() == store_b.read_events() == []
    stale = plan.model_copy(
        update={
            "candidates": (
                candidate("character:char_a").model_copy(
                    update={"expected_revisions": {"population:character:char_a": 9}}
                ),
            )
        }
    )
    before = len(store_a.read_events())
    failed = ContinuityMergeAuthority(
        store=store_a, registry=registry(), mode=mode()
    ).merge(stale)
    assert (
            not failed.committed
            and failed.zero_write
            and failed.stop_reason == "legacy_population_merge_retired"
            and len(store_a.read_events()) == before
    )


def test_p3b_survival_modes_are_explicit() -> None:
    for survival_mode in ("disabled", "narrative", "simulation"):
        profile = mode().model_copy(update={"survival_mode": survival_mode})
        assert (
            WorldContinuityRuntime(
                store=GameplayEventStore(), mode=profile
            ).mode.survival_mode
            == survival_mode
        )


def test_p3c_privacy_denial_is_atomic_and_zero_write() -> None:
    store = GameplayEventStore()
    invalid = candidate("character:char_a").model_copy(
        update={"privacy_scope": "private:memory"}
    )
    plan = PopulationBatchPlan(
        batch_ref="batch:private",
        world_ref="world:bakery",
        policy_revision=mode().revision,
        package_revision="package:bakery-authored-agents:v1",
        deterministic_seed="seed",
        input_digest="sha256:input",
        budget=1,
        candidates=(invalid,),
    )
    receipt = ContinuityMergeAuthority(
        store=store, registry=registry(), mode=mode()
    ).merge(plan)
    assert (
        not receipt.committed
        and receipt.zero_write
            and receipt.stop_reason == "legacy_population_merge_retired"
        and store.read_events() == []
    )


def test_p3d_bakery_district_fixture_uses_existing_profiles_and_replays(
    tmp_path: Path,
) -> None:
    result = BakeryDistrictPopulationFixture.create(profile_dir=PROFILE_DIR).run()
    assert result["replay_equal"]
    assert result["batch"]["committed"] is True
    assert result["batch"]["owner_receipt_ref"] == "actor_gameplay.organization_domain"
    assert result["batch_duplicate"]["committed"] is True
    assert result["batch_duplicate"]["idempotency_status"] == "duplicate_replayed"
    assert result["revision_conflict"]["zero_write"] is True
    assert result["revision_conflict"]["stop_reason"] == "source_revision_stale"
    assert result["privacy_denial"]["zero_write"] is True
    assert result["privacy_denial"]["stop_reason"] == "schedule_privacy_denied"
    assert result["rejected_input"]["accepted"] is False
    assert result["rejected_input"]["error_code"] == "schedule_work_order_missing"
    assert result["zero_write"] is True
    assert result["scope_redaction"]["public"]["active_profiles"] == [
        "character:char_a",
        "character:char_b",
        "character:char_c",
    ]
    assert result["restricted_market"]["supplier_quote"] == "fixed-quote"


class _ContinuityRecorder:
    def __init__(self, *, conflict_actor: str | None = None) -> None:
        self.commands: list[object] = []
        self.revisions: dict[str, int] = {}
        self.conflict_actor = conflict_actor

    def current_revision(self, actor_ref: str) -> int:
        return self.revisions.get(actor_ref, 0)

    def apply_command(self, command: object) -> CharacterContinuityReceipt:
        self.commands.append(command)
        before = self.revisions.get(command.actor_ref, 0)
        if command.actor_ref == self.conflict_actor:
            return CharacterContinuityReceipt(
                receipt_ref=f"requeued:{command.command_id}", command_id=command.command_id,
                actor_ref=command.actor_ref, status="requeued",
                character_revision_before=before + 1, character_revision_after=before + 1,
                refusal_reason="character_revision_conflict",
            )
        self.revisions[command.actor_ref] = before + 1
        return CharacterContinuityReceipt(
            receipt_ref=f"continuity:{command.command_id}", command_id=command.command_id,
            actor_ref=command.actor_ref, status="committed",
            character_revision_before=before, character_revision_after=before + 1,
        )


def _twelve_actor_read_set(*, catch_up_limit: int = 12, budget: int = 12) -> PopulationReadSet:
    cadence = PopulationCadenceInput(
        cadence_id="cadence:town:1", world_ref="world:town", world_mode_ref="mode:town",
        world_mode_revision="mode:town:v1", cadence_source_ref="world:town", cadence_source_revision=1,
        window_start=100, window_end=101, base_checkpoint_ref="checkpoint:town:1",
        base_checkpoint_digest="sha256:checkpoint", base_revision_vector={"world:town": 1},
        policy_revision="policy:town:v1", selector_revision="selector:town:v1",
        ruleset_revision="rules:town:v1", deterministic_seed="seed:town:1",
        catch_up_limit=catch_up_limit, budget=budget, report_scope="public",
    )
    projections = tuple(
        PopulationProjection(
            ref=f"projection:{actor_id}:W0", scope="public", revision_vector={"world:town": 1},
            payload={
                "actor_ref": f"character:{actor_id}", "candidate_kind": "routine_work",
                "dynamic_state": {"routine_cursor": 100}, "presentation_seed": {"slot": actor_id},
                "starvation_credit": 0.1,
            },
        )
        for actor_id in SAMPLE_ACTOR_IDS
    )
    return PopulationReadSet.from_inputs(cadence, projections)


def test_twelve_residents_receive_b0_continuity_without_memory_claims() -> None:
    continuity = _ContinuityRecorder()
    result = PopulationSimulationCapability(continuity_port=continuity).run_default_decision_cycle(
        _twelve_actor_read_set().cadence, _twelve_actor_read_set()
    )
    assert result.status == "accepted"
    assert result.report.continuity_committed_count == 12
    assert len(continuity.commands) == 12
    assert len(result.seed_candidates) == 12
    assert all(not seed.memory_candidates for seed in result.seed_candidates)


def test_twelve_residents_defer_after_budget_and_requeue_on_revision_conflict() -> None:
    read_set = _twelve_actor_read_set(catch_up_limit=12, budget=3)
    continuity = _ContinuityRecorder(conflict_actor="character:char_a")
    result = PopulationSimulationCapability(continuity_port=continuity).run_default_decision_cycle(
        read_set.cadence, read_set
    )
    assert result.status == "requeue"
    assert result.reason == "character_continuity_requeued"
    assert result.report.continuity_requeue_count == 1
    assert result.decision is not None
    assert len(result.decision.deferred_candidates) == 9


def test_explicit_b0_projection_does_not_call_character_core() -> None:
    base = _twelve_actor_read_set()
    projection = base.projections[0].model_copy(
        update={
            "payload": {
                **base.projections[0].payload,
                "fidelity_tier": "B0",
                "from_tick": base.cadence.window_start,
                "to_tick": base.cadence.window_end,
                "simulation_tick_cursor": base.cadence.window_end,
                "actor_revision": 0,
                "state_deltas": {"fatigue": 0.1},
                "scope": "public",
                "source_revision_vector": dict(base.cadence.base_revision_vector),
                "idempotency_key": f"b0:{base.cadence.cadence_id}:character:char_a",
            }
        },
        deep=True,
    )
    projection = projection.model_copy(update={"scope": "public"}, deep=True)
    read_set = PopulationReadSet.from_inputs(base.cadence, (projection,))
    continuity = _ContinuityRecorder()

    result = PopulationSimulationCapability(continuity_port=continuity).run_default_decision_cycle(
        read_set.cadence, read_set
    )

    assert result.status == "accepted"
    assert continuity.commands == []

@pytest.mark.parametrize('corruption', ['duplicate_sequence', 'zero_sequence', 'duplicate_event_id', 'stream_revision_gap'])
def test_activation_audit_rejects_corrupt_other_owner_prefix(monkeypatch, corruption):
    store = GameplayEventStore()
    authority = ProfileActivationAuthority(registry=registry(), store=store)
    assert authority.commit(proposal()).committed
    batch = build_atomic_event_batch(command_id='other', principal_ref='other-owner', stream_id='gameplay:other',
        expected_revision=0, event_specs=[('gameplay.other.changed', {'value': 1})],
        idempotency_key='other', causation_id='other', correlation_id='other')
    assert store.append_batch(batch).committed
    receipt = authority.lock(world_ref='world:bakery', profile_ref='character:char_a', expected_revision=1)
    events = store.read_events()
    update = {
        'duplicate_sequence': {'global_sequence': 1},
        'zero_sequence': {'global_sequence': 0},
        'duplicate_event_id': {'event_id': events[0].event_id},
        'stream_revision_gap': {'stream_revision': 2},
    }[corruption]
    events[1] = events[1].model_copy(update=update)
    monkeypatch.setattr(store, 'read_events', lambda **_: events)
    with pytest.raises(ValueError, match='activation_audit_'):
        authority.audit_receipt(receipt)
    assert receipt.evidence_kind == 'commit' and receipt.replay_hash == ''
