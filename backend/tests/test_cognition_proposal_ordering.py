from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.character_agent.storage.session_store import CharacterAgentSessionStore
from test_character_cognition_coordinator import setup


def _ready_l2(tmp_path, *, model_ref=None, output_overrides=None):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.0)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.0)
    coordinator.prepare_l2(child.child_key, activation=handle, now=112.0)
    output = {
        "interpreted_summary": "A hostile person has drawn a knife.",
        "interpretation_type": "threat_assessment",
        "salience_score": 0.9,
        "ambiguity_level": "medium",
        "risk_level": "high",
        "opportunity_level": "low",
        "attention_target": "char_b",
        "inner_prompt_candidate": "protect the player",
        "belief_deltas": [{"proposition_key": "b_armed", "proposition": "B is armed", "state": "suspected", "confidence": 0.8}],
        "social_deltas": [{"entity_id": "char_b", "suspicion_baseline": 0.8}],
        "higher_order_deltas": [{"subject_actor_id": "char_b", "proposition_key": "a_fears_b", "meta_belief": "A may fear B", "confidence": 0.4}],
        "dynamic_state_delta": {"fear": 0.7, "stress_load": 0.6},
        "goal_hints": [{"goal": "protect_player", "source": "model", "strength": 0.9, "evidence_tags": ["armed_threat"]}],
        "reasoning_trace_summary": "knife observed near player",
    }
    output.update(output_overrides or {})
    accept_args = {} if model_ref is None else {"model_ref": model_ref}
    coordinator.accept_l2(child.child_key, activation=handle, now=113.0, output=output, **accept_args)
    return rt, admissions, coordinator, child, handle, output


def test_l2_commit_receipt_contains_complete_frozen_proposal_and_is_idempotent(tmp_path):
    rt, admissions, coordinator, child, handle, output = _ready_l2(tmp_path)
    before = rt._session_store.event_count("char_a")
    pending = coordinator.freeze_l2(child.child_key, activation=handle, now=114.0)
    proposal = pending.plan["after"]["cognition_proposal"]

    assert proposal["actor_id"] == "char_a"
    assert proposal["producer"] == "l2_reasoner"
    assert proposal["task_class"] == "l2_full"
    assert proposal["source_refs"]
    assert proposal["base_read_set"] == dict(pending.frame["actor_pin"])
    assert proposal["created_at"] == 114.0
    assert proposal["expires_at"] == admissions.read(child.child_key).expires_at
    assert proposal["interpretation"]["interpreted_summary"] == output["interpreted_summary"]
    assert proposal["interpretation"]["risk_level"] == output["risk_level"]
    assert proposal["interpretation"]["ambiguity_level"] == output["ambiguity_level"]
    assert proposal["interpretation"]["attention_target"] == output["attention_target"]
    assert proposal["interpretation"]["belief_deltas"][0]["proposition_key"] == "b_armed"
    assert proposal["interpretation"]["social_deltas"][0]["entity_id"] == "char_b"
    assert proposal["interpretation"]["higher_order_deltas"][0]["subject_actor_id"] == "char_b"
    assert proposal["interpretation"]["dynamic_state_delta"]["fear"] == 0.7
    assert proposal["interpretation"]["goal_hints"] == output["goal_hints"]

    ready = coordinator.resume_l2(child.child_key, activation=handle, now=115.0)
    assert rt._session_store.event_count("char_a") > before
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    reopened = coordinator.resume_l2(child.child_key, activation=handle, now=116.0)
    assert reopened == ready
    assert reopened.frame["cognition_proposal"] == proposal
    assert rt._session_store.event_count("char_a") == before + len(pending.plan["events"])
    rt.close()


def test_l2_speech_draft_carries_host_pinned_model_and_producer_task(tmp_path):
    rt, admissions, coordinator, child, handle, output = _ready_l2(
        tmp_path, model_ref="provider-a/model-v3", output_overrides={
            "share_info_draft": {
                "text": "The messenger reached the gate.",
                "claim_kind": "perceived_fact",
                "evidence_refs": ["event:messenger"],
                "recipient_relevance_refs": ["goal:char_b:gate"],
            },
        },
    )
    pending = coordinator.freeze_l2(child.child_key, activation=handle, now=115.0)
    proposal = pending.plan["after"]["cognition_proposal"]
    draft = proposal["interpretation"]["share_info_draft"]

    assert pending.plan["after"]["cognition_proposal"]["model_ref"] == "provider-a/model-v3"
    assert draft["model_ref"] == "provider-a/model-v3"
    assert draft["producer_task_ref"] == proposal["proposal_id"]
    database_path = rt._session_store._database_path
    coordinator.resume_l2(child.child_key, activation=handle, now=116.0)
    rt.close()
    rt, _, coordinator, _, handle = setup(tmp_path)
    reopened = coordinator.resume_l2(child.child_key, activation=handle, now=117.0)
    reopened_draft = reopened.frame["cognition_proposal"]["interpretation"]["share_info_draft"]
    assert reopened_draft["model_ref"] == "provider-a/model-v3"
    assert reopened_draft["producer_task_ref"] == proposal["proposal_id"]
    assert rt._session_store._database_path == database_path
    rt.close()


def test_cancelled_l2_provider_job_has_zero_write(tmp_path):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    # The L2 result is durable as progress, but no domain event is committed yet.
    count = rt._session_store.event_count("char_a")
    cancelled = coordinator.cancel(child.child_key, activation=handle, now=114.0, reason="superseded_input")
    assert cancelled.status == "cancelled"
    assert rt._session_store.event_count("char_a") == count
    with pytest.raises(ValueError, match="terminal"):
        coordinator.freeze_l2(child.child_key, activation=handle, now=115.0)
    rt.close()


def test_alternate_model_result_for_same_evidence_cannot_be_counted_twice(tmp_path):
    rt, admissions, coordinator, child, handle, output = _ready_l2(tmp_path)
    key = child.child_key
    try:
        accepted = admissions.read_progress(key)
        writes = admissions.store._connection.total_changes
        assert coordinator.accept_l2(key, activation=handle, now=114.0, output=output) == accepted
        with pytest.raises(ValueError, match="cognition_progress_completion_conflict"):
            coordinator.accept_l2(key, activation=handle, now=114.0,
                output={**output, "dynamic_state_delta": {"fear": 0.1}})
        assert admissions.store._connection.total_changes == writes
        frozen = coordinator.freeze_l2(key, activation=handle, now=115.0)
        proposal = frozen.plan["after"]["cognition_proposal"]
        assert proposal["source_refs"] == [admissions.read(key).source_event["event_id"]]
        assert proposal["task_class"] == "l2_full"
        assert proposal["model_ref"] is None
        assert proposal["interpretation"]["dynamic_state_delta"]["fear"] == 0.7
    finally:
        rt.close()


def test_same_source_evidence_under_new_delivery_is_not_committed_twice(tmp_path):
    rt, admissions, coordinator, child, handle, output = _ready_l2(
        tmp_path, model_ref="provider-a/model-v1",
    )
    try:
        coordinator.freeze_l2(child.child_key, activation=handle, now=114.0)
        first = coordinator.resume_l2(child.child_key, activation=handle, now=115.0)
        assert first.frame["cognition_proposal"]["model_ref"] == "provider-a/model-v1"
        first_l2_events = [event for event in rt.get_session_timeline("char_a")
            if event["event_type"] in {"character_interpretation_event", "dynamic_state_event"}]

        entry = admissions.read(child.child_key)
        duplicate_delivery_id = entry.delivery_id + ":retry-from-another-model"
        duplicate_payload = dict(entry.payload, delivery_id=duplicate_delivery_id)
        duplicate = admissions.admit(
            source_event=entry.source_event,
            actor_id=entry.actor_id,
            delivery_id=duplicate_delivery_id,
            source_kind=entry.source_kind,
            payload=duplicate_payload,
            source_pins=entry.source_pins,
            now=116.0,
            expires_at=entry.expires_at + 100.0,
            producer_ts=entry.producer_ts,
            parent_effect_key=entry.parent_effect_key,
        )
        coordinator.begin_entry(duplicate.child_key, activation=handle, now=117.0)
        coordinator.resume_entry(duplicate.child_key, activation=handle, now=118.0)
        pending = coordinator.prepare_l2(duplicate.child_key, activation=handle, now=119.0)
        coordinator.accept_l2(duplicate.child_key, activation=handle, now=120.0,
            output={**output, "interpreted_summary": "alternate model paraphrase"},
            model_ref="provider-b/model-v2")
        coordinator.freeze_l2(duplicate.child_key, activation=handle, now=121.0)
        before = rt.get_session_timeline("char_a")
        writes = admissions.store._connection.total_changes

        with pytest.raises(ValueError, match="cognition_proposal_duplicate_evidence"):
            coordinator.resume_l2(duplicate.child_key, activation=handle, now=122.0)

        after = rt.get_session_timeline("char_a")
        assert len(after) == len(before)
        assert admissions.store._connection.total_changes == writes
        assert first.status == "stage_ready"
        assert len(first_l2_events) >= 1
        assert pending.stage == "l2"
    finally:
        rt.close()


def test_late_l2_proposal_cannot_overwrite_newer_dynamic_state(tmp_path):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    pending = coordinator.freeze_l2(child.child_key, activation=handle, now=114.0)
    rt._append_session_event("char_a", "dynamic_state_event", 301, {
        **rt.get_dynamic_state_record("char_a").storage_dump(),
        "affect_state": {**rt.get_dynamic_state_record("char_a").storage_dump()["affect_state"], "fear": 0.1},
    })
    timeline = rt.get_session_timeline("char_a")
    count = len(timeline)

    with pytest.raises(ValueError, match="cognition_entry_stale_pin"):
        coordinator.resume_l2(child.child_key, activation=handle, now=115.0)

    assert len(rt.get_session_timeline("char_a")) == count
    assert rt.get_dynamic_state_record("char_a").storage_dump()["affect_state"]["fear"] == 0.1
    assert admissions.read_progress(child.child_key).plan == pending.plan
    rt.close()


def test_l2_expiry_at_commit_boundary_has_zero_writes(tmp_path):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    try:
        pending = coordinator.freeze_l2(child.child_key, activation=handle, now=114.0)
        writes = admissions.store._connection.total_changes
        with pytest.raises(ValueError, match="cognition_admission_expired"):
            coordinator.resume_l2(child.child_key, activation=handle, now=child.expires_at)
        assert admissions.read_progress(child.child_key) == pending
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()


def test_cancellation_between_resume_read_and_transaction_prevents_l2_effects(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    key = child.child_key
    store = admissions.store
    coordinator.freeze_l2(key, activation=handle, now=114.0)
    timeline = rt.get_session_timeline("char_a")
    transaction = store.transaction

    @contextmanager
    def cancel_before_transaction():
        monkeypatch.setattr(store, "transaction", transaction)
        cancelled = coordinator.cancel(key, activation=handle, now=115.0, reason="superseded_input")
        assert cancelled.status == "cancelled"
        with transaction():
            yield

    try:
        monkeypatch.setattr(store, "transaction", cancel_before_transaction)
        with pytest.raises(ValueError, match="cognition_progress_conflict"):
            coordinator.resume_l2(key, activation=handle, now=115.0)
        assert rt.get_session_timeline("char_a") == timeline
        assert store.read_receipt("char_a", kind="cognition_stage", key=f"{key}/l2/effects") is None
    finally:
        rt.close()


def test_l2_receipt_committed_before_cancel_survives_response_loss(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    key = child.child_key
    pending = coordinator.freeze_l2(key, activation=handle, now=114.0)

    def lost_response(**_):
        raise OSError("lost response after stage commit")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(admissions, "advance_progress", lost_response)
            with pytest.raises(OSError, match="lost response"):
                coordinator.resume_l2(key, activation=handle, now=115.0)
        saved = rt.get_session_timeline("char_a")
        assert admissions.read_progress(key) == pending
        with pytest.raises(ValueError, match="cognition_stage_already_committed"):
            coordinator.cancel(key, activation=handle, now=116.0, reason="superseded_input")
    finally:
        rt.close()

    rt, _, coordinator, _, handle = setup(tmp_path)
    try:
        ready = coordinator.resume_l2(key, activation=handle, now=117.0)
        assert ready.status == "stage_ready"
        assert ready.frame["cognition_proposal"] == pending.plan["after"]["cognition_proposal"]
        assert rt.get_session_timeline("char_a") == saved
    finally:
        rt.close()


def test_l2_provider_retry_after_stage_commit_and_reopen_has_zero_writes(tmp_path):
    rt, _, coordinator, child, handle, output = _ready_l2(tmp_path, model_ref="provider-a/model-v1")
    key = child.child_key
    coordinator.freeze_l2(key, activation=handle, now=114.0)
    committed = coordinator.resume_l2(key, activation=handle, now=115.0)
    rt.close()

    rt, admissions, coordinator, _, handle = setup(tmp_path)
    try:
        writes = admissions.store._connection.total_changes
        replay = coordinator.accept_l2(key, activation=handle, now=116.0,
            output=output, model_ref="provider-a/model-v1")
        assert replay == committed
        with pytest.raises(ValueError, match="cognition_progress_completion_conflict"):
            coordinator.accept_l2(key, activation=handle, now=116.0,
                output=output, model_ref="provider-b/model-v2")
        assert admissions.store._connection.total_changes == writes
    finally:
        rt.close()


def test_l2_acceptance_rechecks_read_set_inside_progress_transaction(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    key = child.child_key
    store = admissions.store
    coordinator.begin_entry(key, activation=handle, now=110.0)
    coordinator.resume_entry(key, activation=handle, now=111.0)
    pending = coordinator.prepare_l2(key, activation=handle, now=112.0)
    transaction = store.transaction

    @contextmanager
    def advance_timeline_before_transaction():
        monkeypatch.setattr(store, 'transaction', transaction)
        rt._append_session_event(child.actor_id, 'test_new_perception', 301, {})
        with transaction():
            yield

    try:
        monkeypatch.setattr(store, 'transaction', advance_timeline_before_transaction)
        with pytest.raises(ValueError, match='cognition_provider_stale_pin'):
            coordinator.accept_l2(key, activation=handle, now=113.0,
                output={'interpreted_summary': 'Result for the preceding read set.'})
        assert admissions.read_progress(key) == pending
        assert store.read_receipt(child.actor_id, kind='cognition_stage', key=f'{key}/l2/effects') is None
    finally:
        rt.close()


def test_l2_freeze_does_not_persist_a_plan_after_its_read_set_changes(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle, _ = _ready_l2(tmp_path)
    key = child.child_key
    store = admissions.store
    ready = admissions.read_progress(key)
    transaction = store.transaction

    @contextmanager
    def advance_timeline_before_transaction():
        monkeypatch.setattr(store, "transaction", transaction)
        rt._append_session_event(child.actor_id, "test_new_perception", 301, {})
        with transaction():
            yield

    try:
        monkeypatch.setattr(store, "transaction", advance_timeline_before_transaction)
        with pytest.raises(ValueError, match="cognition_provider_stale_pin"):
            coordinator.freeze_l2(key, activation=handle, now=114.0)
        assert admissions.read_progress(key) == ready
        assert store.read_receipt(child.actor_id, kind="cognition_stage", key=f"{key}/l2/effects") is None
    finally:
        rt.close()


def test_concurrent_cognition_commits_cannot_both_claim_the_same_actor_revision(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"
    first_store = CharacterAgentSessionStore(database_path=database_path)
    first_store.initialize_recovery()
    second_store = CharacterAgentSessionStore(database_path=database_path)
    second_store.initialize_recovery()
    barrier = Barrier(2)

    def commit(store, key):
        barrier.wait()
        try:
            store.commit_cognition_stage(
                actor_id="char_a",
                key=key,
                expected_revision=0,
                events=[{
                    "event_type": "cognition_test_event",
                    "producer_ts": 1,
                    "payload": {"proposal": key},
                }],
                before={"revision": 0},
                after={"revision": 1},
            )
        except ValueError as error:
            return str(error)
        return "committed"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(commit, first_store, "proposal:first")
            second = pool.submit(commit, second_store, "proposal:second")
            outcomes = {first.result(), second.result()}

        assert outcomes == {"committed", "character_revision_conflict"}
        assert first_store.event_count("char_a") == 1
        assert sum(
            first_store.read_receipt("char_a", kind="cognition_stage", key=key) is not None
            for key in ("proposal:first", "proposal:second")
        ) == 1
    finally:
        first_store.close()
        second_store.close()
