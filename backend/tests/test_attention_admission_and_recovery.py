from pathlib import Path
from contextlib import closing, contextmanager

import pytest

from app.character_agent.services.attention_ledger import (
    AttentionLedgerOwner,
    AttentionTestBootstrapPolicy,
)
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.character_agent.services.cognitive_task_registry import (
    CognitiveTaskCostRegistration,
    CognitiveTaskCostRegistry,
)


def _durable_store(path: Path) -> CharacterAgentSessionStore:
    store = CharacterAgentSessionStore(database_path=path)
    store.initialize_recovery()
    store.initialize_cognition_admissions()
    return store


def test_test_only_admission_is_unknown_cost_and_idempotent_per_actor_job(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice"})
        ),
    )
    request = dict(
        actor_id="actor-a",
        job_id="job-1",
        source_ref="source-1",
        task_class="laya_choice",
        profile_revision="profile-r1",
        policy_revision="policy-r1",
        priority="normal",
        effort="unknown",
        now=10,
        expires_at=20,
    )

    first = owner.admit(**request)
    duplicate = owner.admit(**request)
    other_actor = owner.admit(**{**request, "actor_id": "actor-b"})

    assert first == duplicate
    assert first["test_only"] is True
    assert first["cost_status"] == "unknown"
    assert first["reserved_cost"] is None
    assert other_actor["actor_id"] == "actor-b"
    assert other_actor["receipt_id"] != first["receipt_id"]
    snapshot = owner.snapshot("actor-a")
    assert snapshot["active_reservation_count"] == 1
    assert snapshot["energy_status"] == "unknown"
    assert snapshot["capacity_status"] == "unknown"
    assert snapshot["ambient_load_status"] == "unknown"
    assert snapshot["overload"] == "unknown"
    store.close()


def test_production_attention_policy_debits_and_recovers_durable_energy(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    registry = CognitiveTaskCostRegistry((CognitiveTaskCostRegistration(
        task_class="deep_reasoning", consumer="character_deep_reasoning_driver",
        base_cost=3.0,
    ),))
    owner = AttentionLedgerOwner(
        store=store,
        registry=registry,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 2,
            "recovery_units_per_minute": 1.0,
        },
        work_receipt_validator=lambda actor_id, job_id, ref: (
            actor_id == "actor-a" and job_id.startswith("deep-") and ref.startswith("work:")
        ),
    )
    request = dict(
        actor_id="actor-a", source_ref="source-1", task_class="deep_reasoning",
        profile_revision="attention-policy:authored-v1",
        policy_revision="attention-policy:authored-v1", priority="normal", effort="high",
        now=10, expires_at=100,
    )

    admitted = owner.admit(job_id="deep-1", **request)
    assert admitted["reserved_cost"] == 3.0
    assert admitted["test_only"] is False
    assert owner.snapshot("actor-a")["energy"] == 5.0

    completed = owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=admitted["revision"],
        outcome="completed", work_receipt_ref="work:deep-1", now=20,
    )
    assert completed["spent_cost"] == 3.0
    assert owner.snapshot("actor-a")["energy"] == 5.0
    store.close()

    reopened = _durable_store(path)
    recovered = AttentionLedgerOwner(
        store=reopened,
        registry=registry,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 2,
            "recovery_units_per_minute": 1.0,
        },
    )
    assert recovered.snapshot("actor-a")["energy"] == 5.0
    second = recovered.admit(job_id="deep-2", **{**request, "source_ref": "source-2"})
    assert recovered.snapshot("actor-a")["energy"] == 2.0
    with pytest.raises(ValueError, match="attention_energy_insufficient"):
        recovered.admit(job_id="deep-3", **{**request, "source_ref": "source-3"})
    assert recovered.read_reservation("actor-a", "deep-3") is None
    assert second["reserved_cost"] == 3.0
    reopened.close()


def test_production_recovery_tick_uses_policy_rate_and_is_idempotent(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    registry = CognitiveTaskCostRegistry((CognitiveTaskCostRegistration(
        task_class="deep_reasoning", consumer="character_deep_reasoning_driver",
        base_cost=3.0,
    ),))
    owner = AttentionLedgerOwner(
        store=store,
        registry=registry,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 2,
            "recovery_units_per_minute": 1.0,
        },
        recovery_tick_validator=lambda actor_id, tick_id, source_kind, start, end: actor_id == "actor-a",
        work_receipt_validator=lambda actor_id, job_id, ref: ref == "work:deep-1",
    )
    admitted = owner.admit(
        actor_id="actor-a", job_id="deep-1", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="attention-policy:authored-v1",
        policy_revision="attention-policy:authored-v1", priority="normal", effort="high",
        now=10, expires_at=1000,
    )
    owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=admitted["revision"],
        outcome="completed", work_receipt_ref="work:deep-1", now=20,
    )

    tick = owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="rest-1", source_kind="rest",
        game_time_start=60, game_time_end=180, modifier_refs=(), expected_revision=0,
    )

    assert tick["recovered_amount"] == 2.0
    assert tick["energy_status"] == "available"
    assert owner.snapshot("actor-a")["energy"] == 7.0
    assert owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="rest-1", source_kind="rest",
        game_time_start=60, game_time_end=180, modifier_refs=(), expected_revision=0,
    ) == tick
    assert owner.snapshot("actor-a")["energy"] == 7.0
    capped_tick = owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="rest-2", source_kind="rest",
        game_time_start=180, game_time_end=300, modifier_refs=(), expected_revision=1,
    )
    assert capped_tick["recovered_amount"] == 1.0
    assert owner.snapshot("actor-a")["energy"] == 8.0
    assert owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="rest-1", source_kind="rest",
        game_time_start=60, game_time_end=180, modifier_refs=(), expected_revision=0,
    ) == tick
    assert owner.snapshot("actor-a")["energy"] == 8.0
    store.close()


def test_committed_recovery_replays_after_confirmed_boundary_advances(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    policy = dict(policy_revision="attention-policy:trial", capacity=8.0,
                  max_concurrent_tasks=2, recovery_units_per_minute=1.0)
    old_tick = dict(actor_id="actor-a", tick_id="rest-1", source_kind="rest",
                    game_time_start=60, game_time_end=120, expected_revision=0)
    store = _durable_store(path)
    owner = AttentionLedgerOwner(
        store=store, registry=CognitiveTaskCostRegistry(()), resource_policy=policy,
        recovery_tick_validator=lambda actor, tick, source, start, end: tick == "rest-1",
    )
    committed = owner.apply_recovery_tick(**old_tick)
    store.close()

    reopened = _durable_store(path)
    try:
        owner = AttentionLedgerOwner(
            store=reopened, registry=CognitiveTaskCostRegistry(()), resource_policy=policy,
            recovery_tick_validator=lambda actor, tick, source, start, end: tick == "rest-2",
        )
        assert owner.apply_recovery_tick(**old_tick) == committed
        with pytest.raises(ValueError, match="attention_recovery_tick_conflict"):
            owner.apply_recovery_tick(**dict(old_tick, game_time_end=121))
        with pytest.raises(ValueError, match="attention_recovery_source_unverified"):
            owner.apply_recovery_tick(**dict(old_tick, tick_id="unconfirmed"))
        assert reopened.list_receipts("actor-a", "attention_recovery_tick") == {"rest-1": committed}
    finally:
        reopened.close()


def test_production_admission_serializes_concurrency_limit_across_connections(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / "sessions.sqlite3"
    first_store = _durable_store(path)
    second_store = _durable_store(path)
    registry = CognitiveTaskCostRegistry((CognitiveTaskCostRegistration(
        task_class="ordinary_reasoning", consumer="character_cognition_coordinator",
        base_cost=1.0,
    ),))
    policy = {
        "policy_revision": "attention-policy:authored-v1",
        "capacity": 8.0,
        "max_concurrent_tasks": 1,
        "recovery_units_per_minute": 1.0,
    }
    owners = (
        AttentionLedgerOwner(store=first_store, registry=registry, resource_policy=policy),
        AttentionLedgerOwner(store=second_store, registry=registry, resource_policy=policy),
    )

    def admit(owner: AttentionLedgerOwner, job_id: str) -> str:
        try:
            owner.admit(
                actor_id="actor-a", job_id=job_id, source_ref=f"source:{job_id}",
                task_class="ordinary_reasoning", profile_revision="attention-policy:authored-v1",
                policy_revision="attention-policy:authored-v1", priority="normal", effort="low",
                now=10, expires_at=100,
            )
        except ValueError as error:
            return str(error)
        return "admitted"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda args: admit(*args), zip(owners, ("job-a", "job-b"))))

    assert sorted(outcomes) == ["admitted", "attention_concurrent_task_limit"]
    assert owners[0].snapshot("actor-a")["active_reservation_count"] == 1
    first_store.close()
    second_store.close()


def test_production_recovery_expires_admitted_reservations(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    registry = CognitiveTaskCostRegistry((CognitiveTaskCostRegistration(
        task_class="ordinary_reasoning", consumer="character_cognition_coordinator",
        base_cost=1.0,
    ),))
    owner = AttentionLedgerOwner(
        store=store,
        registry=registry,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 1,
            "recovery_units_per_minute": 1.0,
        },
    )
    admitted = owner.admit(
        actor_id="actor-a", job_id="job-a", source_ref="source:job-a",
        task_class="ordinary_reasoning", profile_revision="attention-policy:authored-v1",
        policy_revision="attention-policy:authored-v1", priority="normal", effort="low",
        now=10, expires_at=20,
    )

    recovered = owner.recover(actor_id="actor-a", now=20)

    assert owner.read_reservation("actor-a", "job-a")["status"] == "expired"
    assert owner.read_reservation("actor-a", "job-a")["released_cost"] == 1.0
    assert recovered["active_reservation_count"] == 0
    assert recovered["energy"] == 8.0
    assert admitted["status"] == "admitted"
    store.close()


def test_production_policy_revision_change_does_not_reinterpret_persisted_energy(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    registry = CognitiveTaskCostRegistry((CognitiveTaskCostRegistration(
        task_class="ordinary_reasoning", consumer="character_cognition_coordinator",
        base_cost=1.0,
    ),))
    first_store = _durable_store(path)
    first_owner = AttentionLedgerOwner(
        store=first_store,
        registry=registry,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 1,
            "recovery_units_per_minute": 1.0,
        },
    )
    first_owner.admit(
        actor_id="actor-a", job_id="job-a", source_ref="source:job-a",
        task_class="ordinary_reasoning", profile_revision="attention-policy:authored-v1",
        policy_revision="attention-policy:authored-v1", priority="normal", effort="low",
        now=10, expires_at=100,
    )
    first_store.close()

    reopened = _durable_store(path)
    revised_owner = AttentionLedgerOwner(
        store=reopened,
        registry=registry,
        work_receipt_validator=lambda actor, job, receipt: (actor, job, receipt) == (
            "actor-a", "job-a", "work:job-a"
        ),
        resource_policy={
            "policy_revision": "attention-policy:authored-v2",
            "capacity": 12.0,
            "max_concurrent_tasks": 2,
            "recovery_units_per_minute": 1.0,
        },
    )

    with pytest.raises(ValueError, match="attention_policy_revision_stale"):
        revised_owner.snapshot("actor-a")
    admitted = revised_owner.read_reservation("actor-a", "job-a")
    with pytest.raises(ValueError, match="attention_policy_revision_stale"):
        revised_owner.settle(
            actor_id="actor-a", job_id="job-a", expected_revision=admitted["revision"],
            outcome="completed", work_receipt_ref="work:job-a", now=20,
        )
    assert revised_owner.read_reservation("actor-a", "job-a") == admitted
    released = revised_owner.release(
        actor_id="actor-a", job_id="job-a", expected_revision=admitted["revision"],
        reason="stale", now=20,
    )
    assert released["status"] == "stale"
    assert released["spent_cost"] is None
    reopened.close()


def test_failed_cognitive_work_releases_its_attention_reservation(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"}),
        ),
    )
    admitted = owner.admit(
        actor_id="actor-a", job_id="deep-job", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="normal", effort="unknown", now=10, expires_at=20,
    )

    failed = owner.release(
        actor_id="actor-a", job_id="deep-job", expected_revision=admitted["revision"],
        reason="failed", now=11,
    )

    assert failed["status"] == "failed"
    assert owner.snapshot("actor-a")["active_reservation_count"] == 0
    store.close()


def test_deep_goal_commit_and_attention_settlement_roll_back_together(tmp_path: Path) -> None:
    from test_character_slow_goal_atomic_acceptance import _admit, _progress

    store = _durable_store(tmp_path / "sessions.sqlite3")
    _admit(store)
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"}),
        ),
    )
    admitted = owner.admit(
        actor_id="char_a", job_id="deep-job", source_ref="source:1",
        task_class="deep_reasoning", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="normal", effort="unknown", now=10, expires_at=50,
    )
    store._connection.execute(
        "CREATE TRIGGER reject_attention_settlement BEFORE INSERT ON character_session_receipts "
        "WHEN NEW.kind='attention_ledger' AND "
        "json_extract(NEW.receipt_json, '$.reservation.status')='completed' "
        "BEGIN SELECT RAISE(ABORT, 'attention_settlement_failure'); END"
    )
    event = {"event_type": "goal_state_event", "producer_ts": 20, "payload": {"primary_goal": "open"}}

    with pytest.raises(Exception, match="attention_settlement_failure"):
        with store.transaction():
            result = store.commit_cognition_goal_proposal(
                actor_id="char_a", key="child:1", expected_revision=0, events=[event],
                before={"primary_goal": "wait"}, after={"primary_goal": "open"},
                progress=_progress(), expected_progress_revision=0,
            )
            owner.settle(
                actor_id="char_a", job_id="deep-job", expected_revision=admitted["revision"],
                outcome="completed", work_receipt_ref="child:1/progress:1", now=20,
            )

    assert store.list_events("char_a") == []
    assert store.read_receipt("char_a", kind="cognition_goal_terminal", key="child:1") is None
    assert store.read_cognition_progress("child:1") is None
    assert owner.read_reservation("char_a", "deep-job")["status"] == "admitted_test_only"
    store.close()


def test_committed_admission_receipt_replays_after_response_loss(tmp_path: Path, monkeypatch) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice"})
        ),
    )
    request = dict(
        actor_id="actor-a", job_id="job-lost-response", source_ref="source-1",
        task_class="laya_choice", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="normal", effort="unknown", now=10, expires_at=20,
    )
    original_transaction = store.transaction
    fail_after_commit = True

    @contextmanager
    def commit_then_lose_response():
        nonlocal fail_after_commit
        outer_transaction = not store._connection.in_transaction
        with original_transaction():
            yield
        if outer_transaction and fail_after_commit:
            fail_after_commit = False
            raise TimeoutError("response_lost_after_commit")

    monkeypatch.setattr(store, "transaction", commit_then_lose_response)
    with pytest.raises(TimeoutError, match="response_lost_after_commit"):
        owner.admit(**request)
    saved = store.read_receipt("actor-a", kind="attention_ledger", key="admit:job-lost-response")
    assert saved is not None

    monkeypatch.setattr(store, "transaction", original_transaction)
    replay = owner.admit(**request)
    assert replay == saved["reservation"]
    assert len(store.list_receipts("actor-a", "attention_ledger")) == 1
    store.close()


def test_committed_settlement_replays_after_response_loss(tmp_path: Path, monkeypatch) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice"})
        ),
    )
    admitted = owner.admit(
        actor_id="actor-a", job_id="job-settlement", source_ref="source-1",
        task_class="laya_choice", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="normal", effort="unknown", now=10, expires_at=20,
    )
    original_transaction = store.transaction
    fail_after_commit = True

    @contextmanager
    def commit_then_lose_response():
        nonlocal fail_after_commit
        outer_transaction = not store._connection.in_transaction
        with original_transaction():
            yield
        if outer_transaction and fail_after_commit:
            fail_after_commit = False
            raise TimeoutError("response_lost_after_commit")

    monkeypatch.setattr(store, "transaction", commit_then_lose_response)
    settlement = dict(
        actor_id="actor-a", job_id="job-settlement", expected_revision=admitted["revision"],
        outcome="completed", work_receipt_ref="work-1", now=11,
    )
    with pytest.raises(TimeoutError, match="response_lost_after_commit"):
        owner.settle(**settlement)
    saved = owner.read_reservation("actor-a", "job-settlement")
    assert saved["status"] == "completed"

    monkeypatch.setattr(store, "transaction", original_transaction)
    assert owner.settle(**settlement) == saved
    assert owner.snapshot("actor-a")["active_reservation_count"] == 0
    store.close()


def test_unknown_task_and_production_unknown_profile_fail_closed(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(store=store)
    request = dict(
        actor_id="actor-a",
        job_id="job-1",
        source_ref="source-1",
        task_class="unregistered_task",
        profile_revision="profile-r1",
        policy_revision="policy-r1",
        priority="normal",
        effort="unknown",
        now=10,
        expires_at=20,
    )

    with pytest.raises(ValueError, match="cognitive_task_class_unknown"):
        owner.admit(**request)
    with pytest.raises(ValueError, match="attention_resource_values_unknown"):
        owner.admit(**{**request, "task_class": "laya_choice"})
    with pytest.raises(ValueError, match="attention_resource_values_unknown"):
        owner.admit(**{
            **request, "job_id": "high-priority-job", "task_class": "laya_choice",
            "priority": "high",
        })
    with pytest.raises(ValueError, match="attention_work_receipt_unverified"):
        owner.settle(
            actor_id="actor-a", job_id="job-1", expected_revision=1,
            outcome="completed", work_receipt_ref="unverified", now=11,
        )
    assert store.list_receipts("actor-a", "attention_ledger") == {}
    store.close()


def test_test_policy_allowlist_and_revision_pins_are_enforced(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice"})
        ),
    )
    request = dict(
        actor_id="actor-a", job_id="job-1", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="normal", effort="unknown",
        now=10, expires_at=20,
    )
    with pytest.raises(ValueError, match="attention_test_task_class_not_allowed"):
        owner.admit(**request)

    admitted = owner.admit(**{**request, "task_class": "laya_choice"})
    with pytest.raises(ValueError, match="attention_reservation_conflict"):
        owner.admit(**{**request, "task_class": "laya_choice", "profile_revision": "profile-r2"})
    assert admitted["profile_revision"] == "profile-r1"
    assert admitted["policy_revision"] == "policy-r1"
    store.close()


def test_cancel_partial_reopen_and_duplicate_receipt_do_not_double_settle(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"})
        ),
    )
    reservation = owner.admit(
        actor_id="actor-a", job_id="deep-1", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="low", effort="unknown",
        now=10, expires_at=20,
    )
    partial = owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=reservation["revision"],
        outcome="partial", work_receipt_ref="work-1", now=11,
    )
    store.close()

    reopened = _durable_store(path)
    recovered_owner = AttentionLedgerOwner(
        store=reopened,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"})
        ),
    )
    assert recovered_owner.read_reservation("actor-a", "deep-1") == partial
    assert recovered_owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=reservation["revision"],
        outcome="partial", work_receipt_ref="work-1", now=11,
    ) == partial
    cancelled = recovered_owner.release(
        actor_id="actor-a", job_id="deep-1", expected_revision=partial["revision"],
        reason="cancelled", now=12,
    )
    assert cancelled["status"] == "cancelled"
    assert cancelled["released_cost"] is None
    reopened.close()


def test_work_receipt_cannot_be_settled_again_for_same_or_different_job(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning", "ordinary_reasoning"})
        ),
    )
    deep = owner.admit(
        actor_id="actor-a", job_id="deep-1", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="low", effort="unknown",
        now=10, expires_at=20,
    )
    partial = owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=deep["revision"],
        outcome="partial", work_receipt_ref="work-unit-1", now=11,
    )
    assert owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=deep["revision"],
        outcome="partial", work_receipt_ref="work-unit-1", now=11,
    ) == partial
    with pytest.raises(ValueError, match="attention_work_receipt_reused"):
        owner.settle(
            actor_id="actor-a", job_id="deep-1", expected_revision=partial["revision"],
            outcome="completed", work_receipt_ref="work-unit-1", now=12,
        )

    ordinary = owner.admit(
        actor_id="actor-a", job_id="ordinary-1", source_ref="source-2",
        task_class="ordinary_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="normal", effort="unknown",
        now=12, expires_at=20,
    )
    with pytest.raises(ValueError, match="attention_work_receipt_reused"):
        owner.settle(
            actor_id="actor-a", job_id="ordinary-1", expected_revision=ordinary["revision"],
            outcome="completed", work_receipt_ref="work-unit-1", now=13,
        )
    store.close()


def test_stale_revision_expiry_and_external_recovery_do_not_write_energy(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"ordinary_reasoning"})
        ),
    )
    reservation = owner.admit(
        actor_id="actor-a", job_id="job-1", source_ref="source-1",
        task_class="ordinary_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="normal", effort="unknown",
        now=10, expires_at=20,
    )
    with pytest.raises(ValueError, match="attention_reservation_revision_conflict"):
        owner.settle(
            actor_id="actor-a", job_id="job-1", expected_revision=99,
            outcome="completed", work_receipt_ref="work-1", now=11,
        )
    with pytest.raises(ValueError, match="attention_reservation_expired"):
        owner.settle(
            actor_id="actor-a", job_id="job-1", expected_revision=reservation["revision"],
            outcome="completed", work_receipt_ref="work-1", now=20,
        )
    before = owner.snapshot("actor-a")
    with pytest.raises(ValueError, match="attention_recovery_source_invalid"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="provider-wait-1", source_kind="provider_wait",
            game_time_start=10, game_time_end=11,
        )
    assert owner.snapshot("actor-a") == before
    store.close()


def test_recovery_ticks_are_idempotent_and_effect_modifiers_are_bounded(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"ordinary_reasoning"})
        ),
    )
    modifier = owner.register_recovery_modifier({
        "actor_id": "actor-a", "source_ref": "status-owner:effect-1",
        "effect_ref": "rest-effect-1", "revision": "effect-r1", "multiplier": 1.25,
        "effective_from": 100, "effective_until": 200,
    })
    modifier_key = f"{modifier['effect_ref']}:{modifier['revision']}"
    assert owner.register_recovery_modifier({
        "actor_id": "actor-a", "source_ref": "status-owner:effect-1",
        "effect_ref": "rest-effect-1", "revision": "effect-r1", "multiplier": 1.25,
        "effective_from": 100, "effective_until": 200,
    }) == modifier
    with pytest.raises(ValueError, match="attention_recovery_modifier_conflict"):
        owner.register_recovery_modifier({
            "actor_id": "actor-a", "source_ref": "status-owner:effect-1",
            "effect_ref": "rest-effect-1", "revision": "effect-r1", "multiplier": 1.3,
            "effective_from": 100, "effective_until": 200,
        })
    tick = owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="world-tick-1", source_kind="rest",
        game_time_start=110, game_time_end=115, modifier_refs=[modifier_key], expected_revision=0,
    )
    assert owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="world-tick-1", source_kind="rest",
        game_time_start=110, game_time_end=115, modifier_refs=[modifier_key], expected_revision=0,
    ) == tick
    assert tick["effective_recovery_multiplier"] == 1.25
    assert tick["recovered_amount"] is None
    assert tick["energy_status"] == "unknown"
    with pytest.raises(ValueError, match="attention_recovery_modifier_invalid"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="world-tick-wrong-revision", source_kind="rest",
            game_time_start=110, game_time_end=115,
            modifier_refs=["rest-effect-1:effect-r2"], expected_revision=1,
        )
    with pytest.raises(ValueError, match="attention_recovery_modifier_invalid"):
        owner.apply_recovery_tick(
            actor_id="actor-b", tick_id="world-tick-2", source_kind="rest",
            game_time_start=110, game_time_end=115, modifier_refs=[modifier_key], expected_revision=0,
        )
    with pytest.raises(ValueError, match="attention_recovery_modifier_invalid"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="world-tick-3", source_kind="rest",
            game_time_start=195, game_time_end=205, modifier_refs=[modifier_key], expected_revision=0,
        )
    store.close()


def test_validated_effect_modifier_applies_only_to_its_full_game_time_interval(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        recovery_modifier_validator=lambda actor_id, modifier: (
            actor_id == "actor-a" and modifier.source_ref == "status-effect-receipt-1"
        ),
        recovery_tick_validator=lambda actor_id, tick_id, source_kind, start, end: (
            actor_id == "actor-a" and tick_id.startswith("world-tick-") and source_kind == "sleep"
            and start < end
        ),
    )
    modifier = owner.register_recovery_modifier({
        "actor_id": "actor-a", "source_ref": "status-effect-receipt-1",
        "effect_ref": "sleep-effect", "revision": "effect-r1", "multiplier": 1.2,
        "effective_from": 100, "effective_until": 150,
    })
    ref = f"{modifier['effect_ref']}:{modifier['revision']}"
    tick = owner.apply_recovery_tick(
        actor_id="actor-a", tick_id="world-tick-1", source_kind="sleep",
        game_time_start=120, game_time_end=130, modifier_refs=[ref], expected_revision=0,
    )
    assert tick["test_only"] is False
    assert tick["effective_recovery_multiplier"] == 1.2
    assert tick["recovered_amount"] is None
    with pytest.raises(ValueError, match="attention_recovery_revision_conflict"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="world-tick-stale", source_kind="sleep",
            game_time_start=130, game_time_end=140, expected_revision=0,
        )
    with pytest.raises(ValueError, match="attention_recovery_modifier_invalid"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="world-tick-crossing", source_kind="sleep",
            game_time_start=140, game_time_end=160, modifier_refs=[ref], expected_revision=1,
        )
    store.close()


def test_expiry_releases_only_through_ledger_owner(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"ordinary_reasoning"})
        ),
    )
    reservation = owner.admit(
        actor_id="actor-a", job_id="job-expired", source_ref="source-1",
        task_class="ordinary_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="normal", effort="unknown",
        now=10, expires_at=20,
    )
    expired = owner.release(
        actor_id="actor-a", job_id="job-expired", expected_revision=reservation["revision"],
        reason="expired", now=20,
    )
    assert expired["status"] == "expired"
    assert expired["reserved_cost"] is None
    assert expired["released_cost"] is None
    store.close()


def test_stale_release_keeps_unknown_cost_and_energy_unchanged(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice"})
        ),
    )
    reservation = owner.admit(
        actor_id="actor-a", job_id="job-stale", source_ref="source-1",
        task_class="laya_choice", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="high", effort="unknown",
        now=10, expires_at=20,
    )
    stale = owner.release(
        actor_id="actor-a", job_id="job-stale", expected_revision=reservation["revision"],
        reason="stale", now=11,
    )
    snapshot = owner.snapshot("actor-a")
    assert stale["status"] == "stale"
    assert stale["reserved_cost"] is None
    assert stale["spent_cost"] is None
    assert stale["released_cost"] is None
    assert snapshot["energy"] is None
    assert snapshot["active_reservation_count"] == 0
    store.close()


def test_reopen_recovery_expires_jobs_without_releasing_unknown_cost(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"})
        ),
    )
    owner.admit(
        actor_id="actor-a", job_id="deep-expiring", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1",
        policy_revision="policy-r1", priority="low", effort="unknown",
        now=10, expires_at=20,
    )
    store.close()

    reopened = _durable_store(path)
    recovered = AttentionLedgerOwner(
        store=reopened,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"deep_reasoning"})
        ),
    )
    snapshot = recovered.recover(actor_id="actor-a", now=20)
    reservation = recovered.read_reservation("actor-a", "deep-expiring")
    assert reservation["status"] == "expired"
    assert reservation["released_cost"] is None
    assert snapshot["active_reservation_count"] == 0
    reopened.close()


def test_production_recovery_requires_validated_external_sources(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(store=store)

    with pytest.raises(ValueError, match="attention_recovery_modifier_source_unverified"):
        owner.register_recovery_modifier({
            "actor_id": "actor-a", "source_ref": "effect-owner:1",
            "effect_ref": "medicine-1", "revision": "r1", "multiplier": 1.1,
            "effective_from": 1, "effective_until": 5,
        })
    with pytest.raises(ValueError, match="attention_recovery_source_unverified"):
        owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="tick-1", source_kind="sleep",
            game_time_start=1, game_time_end=2, expected_revision=0,
        )
    with pytest.raises(ValueError, match="attention_ambient_load_source_unverified"):
        owner.record_ambient_load(
            actor_id="actor-a", load_ref="conflict-1", source_owner="mind-owner",
            source_receipt_ref="receipt-1", revision=1,
        )
    store.close()


def test_ambient_load_only_resolves_against_source_owner_receipt(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    valid_receipts = {"actor-a:source-1", "actor-a:resolved-1"}
    owner = AttentionLedgerOwner(
        store=store,
        ambient_load_receipt_validator=lambda actor_id, source_owner, receipt_ref: (
            source_owner == "mind-owner" and f"{actor_id}:{receipt_ref}" in valid_receipts
        ),
    )
    active = owner.record_ambient_load(
        actor_id="actor-a", load_ref="conflict-1", source_owner="mind-owner",
        source_receipt_ref="source-1", revision=1,
    )
    assert owner.snapshot("actor-a")["ambient_load_refs"] == ["conflict-1"]
    active_snapshot = owner.snapshot("actor-a")
    assert active_snapshot["ambient_load_status"] == "unknown"
    assert active_snapshot["ambient_load"] is None
    assert active_snapshot["energy_status"] == "unknown"
    assert active_snapshot["capacity_status"] == "unknown"
    assert active_snapshot["overload"] == "unknown"
    with pytest.raises(ValueError, match="attention_ambient_load_resolution_unverified"):
        owner.resolve_ambient_load(
            actor_id="actor-a", load_ref="conflict-1", expected_revision=1,
            resolution_receipt_ref="unverified",
        )
    resolved = owner.resolve_ambient_load(
        actor_id="actor-a", load_ref="conflict-1", expected_revision=active["revision"],
        resolution_receipt_ref="resolved-1",
    )
    assert resolved["status"] == "resolved"
    assert resolved["load_amount"] is None
    assert owner.resolve_ambient_load(
        actor_id="actor-a", load_ref="conflict-1", expected_revision=active["revision"],
        resolution_receipt_ref="resolved-1",
    ) == resolved
    assert owner.snapshot("actor-a")["ambient_load_refs"] == []
    store.close()


def test_partial_settlement_requires_registered_pausable_class_and_work_evidence(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        test_bootstrap_policy=AttentionTestBootstrapPolicy(
            allowed_task_classes=frozenset({"laya_choice", "deep_reasoning"})
        ),
        work_receipt_validator=lambda actor_id, job_id, receipt_ref: (
            (actor_id, job_id, receipt_ref) == ("actor-a", "deep-1", "deep-work-receipt")
        ),
    )
    choice = owner.admit(
        actor_id="actor-a", job_id="choice-1", source_ref="source-1",
        task_class="laya_choice", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="normal", effort="unknown", now=10, expires_at=20,
    )
    with pytest.raises(ValueError, match="attention_task_not_pausable"):
        owner.settle(
            actor_id="actor-a", job_id="choice-1", expected_revision=choice["revision"],
            outcome="partial", work_receipt_ref="deep-work-receipt", now=11,
        )

    deep = owner.admit(
        actor_id="actor-a", job_id="deep-1", source_ref="source-1",
        task_class="deep_reasoning", profile_revision="profile-r1", policy_revision="policy-r1",
        priority="low", effort="unknown", now=10, expires_at=20,
    )
    with pytest.raises(ValueError, match="attention_work_receipt_unverified"):
        owner.settle(
            actor_id="actor-a", job_id="deep-1", expected_revision=deep["revision"],
            outcome="partial", work_receipt_ref="unverified", now=11,
        )
    partial = owner.settle(
        actor_id="actor-a", job_id="deep-1", expected_revision=deep["revision"],
        outcome="partial", work_receipt_ref="deep-work-receipt", now=11,
    )
    assert partial["status"] == "partial"
    store.close()



def test_recovery_does_not_turn_an_unused_reservation_into_future_credit(tmp_path: Path) -> None:
    store = _durable_store(tmp_path / "sessions.sqlite3")
    owner = AttentionLedgerOwner(
        store=store,
        resource_policy={
            "policy_revision": "attention-policy:authored-v1",
            "capacity": 8.0,
            "max_concurrent_tasks": 2,
            "recovery_units_per_minute": 1.0,
        },
        recovery_tick_validator=lambda actor, tick, source, start, end: (
            actor, tick, source, start, end
        ) == ("actor-a", "rest-1", "rest", 60, 240),
    )
    request = dict(
        actor_id="actor-a", source_ref="source:goal", task_class="deep_reasoning",
        profile_revision="profile:v1", policy_revision="attention-policy:authored-v1",
        priority="normal", effort="high", expires_at=500,
    )
    try:
        prior = owner.admit(job_id="prior", now=10, **request)
        recovery = owner.apply_recovery_tick(
            actor_id="actor-a", tick_id="rest-1", source_kind="rest",
            game_time_start=60, game_time_end=240, expected_revision=0,
        )
        owner.release(
            actor_id="actor-a", job_id="prior", expected_revision=prior["revision"],
            reason="cancelled", now=245,
        )
        owner.admit(job_id="next", now=250, **request)

        assert recovery["recovered_amount"] == 0.0
        assert owner.snapshot("actor-a")["energy"] == 5.0
    finally:
        store.close()



def test_recovery_serializes_expiry_against_another_connection(tmp_path: Path, monkeypatch) -> None:
    import sqlite3

    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    competing_store = _durable_store(path)
    policy = dict(policy_revision="policy:v1", capacity=8.0, max_concurrent_tasks=2,
                  recovery_units_per_minute=1.0)
    owner = AttentionLedgerOwner(store=store, resource_policy=policy)
    competing_owner = AttentionLedgerOwner(store=competing_store, resource_policy=policy)
    competing_store._connection.execute("PRAGMA busy_timeout=0")
    release = owner.release

    def release_at_expiry(**request):
        try:
            competing_owner.release(
                actor_id="actor-a", job_id="job-a", expected_revision=1,
                reason="cancelled", now=19,
            )
        except sqlite3.OperationalError as exc:
            assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
        return release(**request)

    try:
        owner.admit(
            actor_id="actor-a", job_id="job-a", source_ref="source:a", task_class="deep_reasoning",
            profile_revision="profile:v1", policy_revision="policy:v1",
            priority="normal", effort="standard", now=10, expires_at=20,
        )
        monkeypatch.setattr(owner, "release", release_at_expiry)

        snapshot = owner.recover(actor_id="actor-a", now=20)

        assert snapshot["active_reservation_count"] == 0
        assert competing_owner.read_reservation("actor-a", "job-a")["status"] == "expired"
        assert competing_owner.recover(actor_id="actor-a", now=20) == snapshot
    finally:
        competing_store.close()
        store.close()


def test_attention_snapshot_never_mixes_revision_and_energy_across_connections(tmp_path: Path, monkeypatch) -> None:
    import sqlite3

    path = tmp_path / "sessions.sqlite3"
    store = _durable_store(path)
    competing_store = _durable_store(path)
    competing_store._connection.execute("PRAGMA busy_timeout=0")
    policy = dict(policy_revision="policy:v1", capacity=8.0, max_concurrent_tasks=2,
                  recovery_units_per_minute=1.0)
    owner = AttentionLedgerOwner(store=store, resource_policy=policy)
    competing_owner = AttentionLedgerOwner(store=competing_store, resource_policy=policy)
    list_receipts = store.list_receipts
    attempted_release = False

    def read_during_release(actor_id, kind):
        nonlocal attempted_release
        receipts = list_receipts(actor_id, kind)
        if kind == "attention_ledger" and not attempted_release:
            attempted_release = True
            try:
                competing_owner.release(
                    actor_id="actor-a", job_id="job-a", expected_revision=1,
                    reason="cancelled", now=11,
                )
            except sqlite3.OperationalError as exc:
                assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
        return receipts

    try:
        owner.admit(
            actor_id="actor-a", job_id="job-a", source_ref="source:a", task_class="deep_reasoning",
            profile_revision="profile:v1", policy_revision="policy:v1",
            priority="normal", effort="standard", now=10, expires_at=20,
        )
        before = owner.snapshot("actor-a")
        monkeypatch.setattr(store, "list_receipts", read_during_release)
        during = owner.snapshot("actor-a")
        competing_owner.release(
            actor_id="actor-a", job_id="job-a", expected_revision=1, reason="cancelled", now=11,
        )
        after = owner.snapshot("actor-a")
        assert before["active_reservation_count"] == 1
        assert after["active_reservation_count"] == 0
        assert during in (before, after)
    finally:
        competing_store.close()
        store.close()


def test_verified_recovery_rejects_test_only_modifier_after_reopen(tmp_path: Path) -> None:
    path = tmp_path / "sessions.sqlite3"
    with closing(_durable_store(path)) as store:
        fixture_owner = AttentionLedgerOwner(
            store=store,
            test_bootstrap_policy=AttentionTestBootstrapPolicy(
                allowed_task_classes=frozenset({"ordinary_reasoning"}),
            ),
        )
        fixture_owner.register_recovery_modifier({
            "actor_id": "actor-a", "source_ref": "fixture:rest",
            "effect_ref": "rest-effect", "revision": "effect-r1", "multiplier": 2.0,
            "effective_from": 60, "effective_until": 120,
        })

    with closing(_durable_store(path)) as store:
        owner = AttentionLedgerOwner(
            store=store,
            resource_policy=dict(
                policy_revision="policy-r1", capacity=8.0, max_concurrent_tasks=2,
                recovery_units_per_minute=1.0,
            ),
            recovery_tick_validator=lambda *args: args == ("actor-a", "rest-1", "rest", 60, 120),
        )
        tick = dict(
            actor_id="actor-a", tick_id="rest-1", source_kind="rest",
            game_time_start=60, game_time_end=120, expected_revision=0,
        )
        before = owner.snapshot("actor-a")
        with pytest.raises(ValueError, match="attention_recovery_modifier_source_unverified"):
            owner.apply_recovery_tick(**tick, modifier_refs=("rest-effect:effect-r1",))
        assert owner.snapshot("actor-a") == before
        assert owner.apply_recovery_tick(**tick)["revision"] == 1
