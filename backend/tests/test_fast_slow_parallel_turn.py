import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import monotonic_ns

import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.planning.l3_planner import CharacterAgentL3Service
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.models.character_agent_runtime import CharacterInterpretation
from test_cognition_completion_revision import perceived, runtime


def test_unadmitted_fast_laya_choice_emits_no_command(monkeypatch, tmp_path):
    endpoint = "http://127.0.0.1:1"
    monkeypatch.setenv("CHARACTER_LAYA_ENDPOINT", endpoint)
    monkeypatch.delenv("CHARACTER_LAYA_INPUT_MAX_LEN", raising=False)
    provider = LayaSystemOneProvider(
        endpoint=endpoint,
        option_tokenizer=lambda text: [0] * len(text.split()),
        tokenizer_sha256="sha256:test-tokenizer",
    )

    def choose_observe(payload):
        assert "observe" in payload["questions"]["choice"]["criteria"]
        return {"answers": {"choice": {"choice": "observe"}}, "usage": {"input_tokens": 10, "output_tokens": 0, "state_tokens": 8, "state_tokens_dropped": 0, "truncated": False, "truncated_questions": []}}

    monkeypatch.setattr(provider, "_post", choose_observe)
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=tmp_path / "sessions.sqlite3"))
    rt._l3 = CharacterAgentL3Service(gateway=CharacterModelGateway())
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        job = advance.next_job
        request = json.loads(job.request_json)
        assert request["route"]["route_mode"] == "laya_systemone"
        assert not request["context"]["candidate_mapping"]["observe"]["admission_evidence"]
        output = provider.complete(request)
        decided = rt.commit_cognition_result(job, output=output)
        assert decided.next_job.task_kind == "l2_reasoning"
        assert decided.result == []
        timeline = rt.get_session_timeline("char_a")
        assert not any(event["event_type"] == "character_agent_execution_request" for event in timeline)
        replay = rt.commit_cognition_result(job, output=output)
        assert replay.replayed and replay.result == []
        assert rt.get_session_timeline("char_a") == timeline
    finally:
        rt.close()


def test_l3_cannot_admit_one_target_with_another_targets_host_proof():
    from app.character_agent.models.decision_context import DecisionContext

    chosen, other = "inspect_object:obj_letter", "inspect_object:obj_table"
    context = DecisionContext.freeze(
        actor_id="char_a", turn_id="turn-1", source_event_refs=["event:1"], input_revision_pins={},
        visible_evidence={}, available_actions=[chosen, other], semantic_state={},
    )
    interpretation = CharacterInterpretation(
        actor_id="char_a", interpreted_summary="Two objects are visible.",
        interpretation_type="observation", salience_score=0.5, ambiguity_level="low",
        risk_level="low", opportunity_level="low",
    )
    proof = {
        "candidate_id": other, "contract_ref": "host:inspect-table:1",
        "contract_version": "action-admission.v1", "action_definition_revision": "inspect:1",
        "candidate_revision_pins": {"catalog": 1}, "expires_at": 100,
        "risk_level": "low", "reversible": True,
    }
    plan = {
        "candidates": [chosen, other],
        "filter_results": [{"candidate": chosen, "persona_passed": True, "logic_passed": True,
                            "gain_loss_score": 1.0}],
        "candidate_mapping": {chosen: {
            "candidate_id": chosen, "semantic_intent_id": "inspect_object",
            "admission_evidence": proof, "action_definition_revision": "inspect:1",
            "revision_pins": {"catalog": 1},
        }},
        "model_output": {"selected_intent": chosen, "candidate_digest": "digest"},
        "decision_context": context.model_dump(mode="json"),
        "producer_ts": 99,
    }

    decision = CharacterAgentL3Service().decision_from_plan(plan, interpretation=interpretation)

    assert decision.candidate_id == chosen
    assert decision.admission_status == "reject"
    assert decision.admission_contract_ref is None


def test_ordinary_input_prepares_current_decision_while_full_l2_is_pending():
    rt = runtime()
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

    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )

        assert advance.status == "pending"
        assert advance.next_job.task_kind == "l3_planning"
        assert advance.concurrent_jobs
        assert [job.task_kind for job in advance.concurrent_jobs] == ["l2_reasoning"]
        assert rt.get_session_timeline("char_a")[-1]["event_type"] != "character_interpretation_event"

        l3_output = rt._l3._gateway.complete_prepared_request(advance.next_job.request_json)
        decided = rt.commit_cognition_result(advance.next_job, output=l3_output)

        assert decided.status == "pending"
        assert decided.result is not None
        assert decided.next_job.task_kind == "l2_reasoning"
        assert not decided.concurrent_jobs
        timeline = rt.get_session_timeline("char_a")
        assert any(event["event_type"] == "character_agent_execution_request" for event in timeline)
        assert not any(event["event_type"] == "character_interpretation_event" and
                       event["producer_ts"] == 300 for event in timeline)

        l2_job = decided.next_job
        l2_output = rt._l2._gateway.complete_prepared_request(l2_job.request_json)
        completed = rt.commit_cognition_result(l2_job, output=l2_output)

        assert completed.status == "completed"
        assert completed.result == decided.result
        assert any(event["event_type"] == "character_interpretation_event" and
                   event["producer_ts"] == 300 for event in rt.get_session_timeline("char_a"))
    finally:
        rt.close()


@pytest.mark.parametrize("l2_returns_first", [False, True])
def test_assisted_decision_preserves_both_lane_results(l2_returns_first):
    rt = runtime()
    rt.set_control_mode("char_a", "player_priority_assisted")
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
    try:
        turn = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        decision_job = turn.next_job
        slow_job, = turn.concurrent_jobs
        gateway = rt._l3._gateway
        planned = rt.commit_cognition_result(
            decision_job, output=gateway.complete_prepared_request(decision_job.request_json),
        )
        assert planned.next_job.task_kind == "l3_planning"
        assert planned.next_job.job_id != decision_job.job_id
        assert planned.concurrent_jobs == (slow_job,)
        suggestion_job = planned.next_job
        slow_output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        if l2_returns_first:
            deferred = rt.commit_cognition_result(slow_job, output=slow_output)
            assert deferred.status == "pending"
            assert deferred.next_job == suggestion_job
            assert rt._pending_suggestions == []
        assert not any(event["event_type"] == "character_interpretation_event"
                       and event["producer_ts"] == 300 for event in rt.get_session_timeline("char_a"))

        suggested = rt.commit_cognition_result(
            suggestion_job, output=gateway.complete_prepared_request(suggestion_job.request_json),
        )
        assert len(rt._pending_suggestions) == 1
        if not l2_returns_first:
            assert suggested.status == "pending"
            assert suggested.next_job == slow_job
            assert not any(event["event_type"] == "character_interpretation_event"
                           and event["producer_ts"] == 300 for event in rt.get_session_timeline("char_a"))
            suggested = rt.commit_cognition_result(slow_job, output=slow_output)
        assert suggested.status == "completed"
        timeline = rt.get_session_timeline("char_a")
        assert sum(event["event_type"] == "character_interpretation_event"
                   and event["producer_ts"] == 300 for event in timeline) == 1
        assert sum(event["event_type"] == "character_agent_suggestion_packet"
                   for event in timeline) == 1
        assert all(
            event["event_type"] != "character_agent_execution_request" for event in timeline
        )
    finally:
        rt.close()


def test_ordinary_inputs_are_durably_admitted_while_actor_has_pending_work(tmp_path):
    store = CharacterAgentSessionStore(database_path=tmp_path / "sessions.sqlite3")
    rt = runtime(session_store=store)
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
    first_event = perceived(ts=300)
    queued_event = perceived(ts=301)

    try:
        first = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=first_event,
            parallel_decision=True,
        )
        queued = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=queued_event,
            parallel_decision=True,
        )
        duplicate = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=queued_event,
            parallel_decision=True,
        )

        assert first.status == "pending"
        assert queued.status == "requeued" and queued.reason == "actor_busy"
        assert duplicate.status == "requeued" and duplicate.reason == "actor_busy"
        first_admission = store.read_receipt(
            "char_a",
            kind="cognition_turn_admission",
            key=first_event.source_candidate_event_id,
        )
        queued_admission = store.read_receipt(
            "char_a",
            kind="cognition_turn_admission",
            key=queued_event.source_candidate_event_id,
        )
        assert first_admission["payload"] == first_event.model_dump(mode="json")
        assert queued_admission["payload"] == queued_event.model_dump(mode="json")
        assert first_admission["turn_id"] != queued_admission["turn_id"]
        assert len(store.list_receipts("char_a", "cognition_turn_admission")) == 2
    finally:
        rt.close()


def test_queued_ordinary_input_resumes_from_durable_admission_after_reopen(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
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

    try:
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
        assert queued.status == "requeued" and queued.reason == "actor_busy"
        rt.cancel_cognition_turn(active.next_job.turn_id, reason="test_cancel")
    finally:
        rt.close()

    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        (admission,) = rt.pending_cognition_input_admissions()
        assert admission.source_ref == queued_event.source_candidate_event_id
        resumed = rt.resume_admitted_cognition_input(admission)
        assert resumed.status == "pending"
        assert resumed.next_job is not None
        assert resumed.next_job.turn_id == admission.turn_id
        assert resumed.next_job.actor_id == "char_a"
        request = json.loads(resumed.next_job.request_json)
        assert request["context"]["input_received_monotonic_ns"] == admission.input_received_monotonic_ns
        assert len(rt._session_store.list_receipts("char_a", "cognition_turn_admission")) == 2
    finally:
        rt.close()


@pytest.mark.parametrize("resume_at", [1020, 1030])
def test_queued_input_keeps_original_deadline_on_reopen(tmp_path, monkeypatch, resume_at):
    module = "app.character_agent.runtime.runtime_loop"
    monkeypatch.setattr(f"{module}.monotonic", lambda: 100)
    monkeypatch.setattr(f"{module}.time", lambda: 1000)
    db_path = tmp_path / "sessions.sqlite3"
    first = runtime(session_store=CharacterAgentSessionStore(database_path=db_path))
    event = perceived(ts=301)
    try:
        active = first.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=perceived(ts=300),
            parallel_decision=True,
        )
        assert active.status == "pending"
        queued = first.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=event,
            deadline_monotonic=130, parallel_decision=True,
        )
        assert queued.reason == "actor_busy"
        first.cancel_cognition_turn(active.next_job.turn_id, reason="test_cancel")
    finally:
        first.close()

    # A machine restart changes the origin of the monotonic clock.
    monkeypatch.setattr(f"{module}.monotonic", lambda: 5)
    monkeypatch.setattr(f"{module}.time", lambda: resume_at)
    reopened = runtime(session_store=CharacterAgentSessionStore(database_path=db_path))
    try:
        (admission,) = reopened.pending_cognition_input_admissions()
        before = reopened.get_session_timeline("char_a")
        result = reopened.resume_admitted_cognition_input(admission)

        if resume_at < 1030:
            assert result.status == "pending"
            assert result.next_job.deadline_monotonic == 15
            return
        assert result.status == "zero_write"
        assert result.reason == "deadline_expired"
        assert result.next_job is None
        assert reopened.get_session_timeline("char_a") == before
        assert not reopened.pending_cognition_input_admissions()
    finally:
        reopened.close()


def test_concurrent_duplicate_input_admission_keeps_one_durable_turn(tmp_path, monkeypatch):
    monkeypatch.setattr("app.character_agent.runtime.runtime_loop.monotonic_ns", lambda: 100)
    database_path = tmp_path / "sessions.sqlite3"
    first = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    first._record_interpretation_event(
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
    second = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    event = perceived(ts=300)
    barrier = Barrier(2)

    try:
        for instance in (first, second):
            read_receipt = instance._session_store.read_receipt
            synchronized_reads = {"admission_checked": False}

            def synchronized_read(
                actor_id, *, kind, key, read_receipt=read_receipt,
                synchronized_reads=synchronized_reads,
            ):
                receipt = read_receipt(actor_id, kind=kind, key=key)
                if (kind == "cognition_turn_admission" and key == event.source_candidate_event_id
                        and not synchronized_reads["admission_checked"]):
                    synchronized_reads["admission_checked"] = True
                    barrier.wait()
                return receipt

            instance._session_store.read_receipt = synchronized_read

        def prepare(instance):
            return instance.prepare_cognition_job(
                source_kind="ingest_character_perceived_event",
                payload=event,
                parallel_decision=True,
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            advances = tuple(executor.map(prepare, (first, second)))

        assert sorted(advance.status for advance in advances) == ["pending", "requeued"]
        receipt = first._session_store.read_receipt(
            "char_a", kind="cognition_turn_admission", key=event.source_candidate_event_id,
        )
        assert receipt["source_ref"] == event.source_candidate_event_id
        assert receipt["payload"] == event.model_dump(mode="json")
        assert len(first._session_store.list_receipts("char_a", "cognition_turn_admission")) == 1
    finally:
        first.close()
        second.close()


def test_committed_fast_lane_recovers_only_the_pending_slow_lane_after_reopen(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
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
    event = perceived(ts=300)

    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=event,
            parallel_decision=True,
        )
        fast_job = advance.next_job
        (slow_job,) = advance.concurrent_jobs
        frozen_slow_request = slow_job.request_json
        slow_checkpoint = rt._session_store.read_receipt(
            "char_a",
            kind="cognition_turn_lane",
            key=f"{event.source_candidate_event_id}:slow_analysis",
        )
        assert slow_checkpoint["source_revision_vector"] == dict(slow_job.source_revision_vector)
        assert slow_checkpoint["read_set_digest"] == slow_job.read_set_digest
        fast_output = rt._l3._gateway.complete_prepared_request(fast_job.request_json)
        decided = rt.commit_cognition_result(fast_job, output=fast_output)
        assert decided.status == "pending"
        assert decided.next_job == slow_job
        assert decided.result is not None
        committed_execution_count = sum(
            event["event_type"] == "character_agent_execution_request"
            for event in rt.get_session_timeline("char_a")
        )
        committed_percept_count = sum(
            entry["event_type"] == "character_perceived_event"
            and entry["payload"].get("source_candidate_event_id") == event.source_candidate_event_id
            for entry in rt.get_session_timeline("char_a")
        )
    finally:
        rt.close()


    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        (admission,) = rt.pending_cognition_input_admissions()
        resumed = rt.resume_admitted_cognition_input(admission)
        assert resumed.status == "pending"
        assert resumed.next_job is not None
        assert resumed.next_job.lane == "slow_analysis"
        assert resumed.next_job.task_kind == "l2_reasoning"
        assert resumed.next_job.request_json == frozen_slow_request
        assert resumed.next_job.source_revision_vector == slow_job.source_revision_vector
        assert resumed.next_job.read_set_digest == slow_job.read_set_digest
        assert not resumed.concurrent_jobs

        l2_output = rt._l2._gateway.complete_prepared_request(resumed.next_job.request_json)
        completed = rt.commit_cognition_result(resumed.next_job, output=l2_output)
        assert completed.status == "completed"
        receipt = rt._session_store.read_receipt(
            "char_a", kind="cognition_stage", key=f"{slow_job.job_id}/effects",
        )
        assert receipt is not None
        proposal = receipt["plan"]["after"]["cognition_proposal"]
        assert proposal["proposal_id"] == slow_job.job_id
        assert proposal["source_refs"] == [event.source_candidate_event_id]
        assert proposal["base_read_set"] == dict(slow_job.source_revision_vector)
        assert {"character_turn_stage_recorded", "character_interpretation_event"} <= {
            recorded["event_type"] for recorded in receipt["events"]
        }
        assert sum(
            entry["event_type"] == "character_agent_execution_request"
            for entry in rt.get_session_timeline("char_a")
        ) == committed_execution_count
        assert sum(
            entry["event_type"] == "character_perceived_event"
            and entry["payload"].get("source_candidate_event_id") == event.source_candidate_event_id
            for entry in rt.get_session_timeline("char_a")
        ) == committed_percept_count
        terminal = rt._session_store.read_receipt(
            "char_a", kind="cognition_turn_terminal", key=event.source_candidate_event_id,
        )
        assert terminal["status"] == "completed"
    finally:
        rt.close()

    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        assert not rt.pending_cognition_input_admissions()
        replay = rt.resume_admitted_cognition_input(admission)
        assert replay.status == "zero_write"
        assert replay.reason == "input_already_terminal"
    finally:
        rt.close()


def test_assisted_recovery_recognizes_both_lanes_after_lost_terminal_receipt(tmp_path):
    db_path = tmp_path / "session.sqlite3"
    store = CharacterAgentSessionStore(database_path=db_path)
    rt = runtime(session_store=store)
    event = perceived(ts=300)
    rt.set_control_mode("char_a", "player_priority_assisted")
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=event, parallel_decision=True,
        )
        while advance.next_job.lane == "fast_decision":
            job = advance.next_job
            output = rt._l3._gateway.complete_prepared_request(job.request_json)
            advance = rt.commit_cognition_result(job, output=output)
        slow_job = advance.next_job
        output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        store._connection.execute(
            "CREATE TRIGGER fail_terminal BEFORE INSERT ON character_session_receipts "
            "WHEN NEW.kind = 'cognition_turn_terminal' "
            "BEGIN SELECT RAISE(ABORT, 'terminal_write_failed'); END"
        )
        with pytest.raises(sqlite3.IntegrityError, match="terminal_write_failed"):
            rt.commit_cognition_result(slow_job, output=output)
        assert store.read_receipt("char_a", kind="cognition_stage", key=f"{slow_job.job_id}/effects")
        assert not rt._character_turn_has_stage("char_a", f"decision:{event.source_candidate_event_id}", "execution")
        store._connection.execute("DROP TRIGGER fail_terminal")
    finally:
        rt.close()

    reopened = runtime(session_store=CharacterAgentSessionStore(database_path=db_path))
    try:
        (admission,) = reopened.pending_cognition_input_admissions()
        before = reopened.get_session_timeline("char_a")
        result = reopened.resume_admitted_cognition_input(admission)
        assert result.status == "zero_write", result
        assert result.reason == "input_already_committed"
        assert reopened.get_session_timeline("char_a") == before
        assert not reopened.pending_cognition_input_admissions()
    finally:
        reopened.close()


def test_perceived_l2_stage_and_effects_rollback_together(tmp_path):
    store = CharacterAgentSessionStore(database_path=tmp_path / "session.sqlite3")
    rt = runtime(session_store=store)
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=perceived(ts=300),
            parallel_decision=True,
        )
        fast_job = advance.next_job
        output = rt._l3._gateway.complete_prepared_request(fast_job.request_json)
        decided = rt.commit_cognition_result(fast_job, output=output)
        slow_job = decided.next_job
        output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        before = rt.get_session_timeline("char_a")
        store._connection.execute(
            "CREATE TRIGGER fail_l2 BEFORE INSERT ON character_session_events "
            "WHEN NEW.event_type = 'character_interpretation_event' "
            "BEGIN SELECT RAISE(ABORT, 'interpretation_write_failed'); END"
        )

        with pytest.raises(sqlite3.IntegrityError, match="interpretation_write_failed"):
            rt.commit_cognition_result(slow_job, output=output)

        assert rt.get_session_timeline("char_a") == before
        assert store.read_receipt("char_a", kind="cognition_stage", key=f"{slow_job.job_id}/effects") is None
    finally:
        rt.close()


def test_both_committed_lanes_recover_terminal_after_terminal_receipt_write_crash(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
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
    event = perceived(ts=300)

    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=event,
            parallel_decision=True,
        )
        fast_job = advance.next_job
        (slow_job,) = advance.concurrent_jobs
        slow_output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        waiting = rt.commit_cognition_result(slow_job, output=slow_output)
        assert waiting.status == "pending"
        assert waiting.next_job == fast_job

        save_receipt = rt._session_store.save_receipt

        def fail_terminal_write(actor_id, *, kind, key, receipt, event_id=None):
            if kind == "cognition_turn_terminal":
                raise OSError("simulated response-boundary crash")
            return save_receipt(actor_id, kind=kind, key=key, receipt=receipt, event_id=event_id)

        rt._session_store.save_receipt = fail_terminal_write
        fast_output = rt._l3._gateway.complete_prepared_request(fast_job.request_json)
        with pytest.raises(OSError, match="simulated response-boundary crash"):
            rt.commit_cognition_result(fast_job, output=fast_output)
        rt._session_store.save_receipt = save_receipt
        assert rt._session_store.read_receipt(
            "char_a", kind="cognition_turn_terminal", key=event.source_candidate_event_id,
        ) is None
        execution_count = sum(
            entry["event_type"] == "character_agent_execution_request"
            for entry in rt.get_session_timeline("char_a")
        )
        interpretation_count = sum(
            entry["event_type"] == "character_interpretation_event"
            and entry["producer_ts"] == event.producer_ts
            for entry in rt.get_session_timeline("char_a")
        )
    finally:
        rt.close()

    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        (admission,) = rt.pending_cognition_input_admissions()
        recovered = rt.resume_admitted_cognition_input(admission)
        assert recovered.status == "zero_write"
        assert recovered.reason == "input_already_committed"
        terminal = rt._session_store.read_receipt(
            "char_a", kind="cognition_turn_terminal", key=event.source_candidate_event_id,
        )
        assert terminal["status"] == "completed"
        assert sum(
            entry["event_type"] == "character_agent_execution_request"
            for entry in rt.get_session_timeline("char_a")
        ) == execution_count
        assert sum(
            entry["event_type"] == "character_interpretation_event"
            and entry["producer_ts"] == event.producer_ts
            for entry in rt.get_session_timeline("char_a")
        ) == interpretation_count
    finally:
        rt.close()


def test_ordinary_input_without_committed_interpretation_decides_while_l2_is_pending():
    rt = runtime()
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )

        assert advance.status == "pending"
        assert advance.next_job.task_kind == "l3_planning"
        l2_job, = advance.concurrent_jobs
        assert l2_job.task_kind == "l2_reasoning"
        interpretation = json.loads(advance.next_job.request_json)["context"]["interpretation"]
        assert interpretation["interpretation_type"] == "unknown"
        assert interpretation["risk_level"] == "unknown"

        l3_output = rt._l3._gateway.complete_prepared_request(advance.next_job.request_json)
        decided = rt.commit_cognition_result(advance.next_job, output=l3_output)
        assert decided.status == "pending"
        assert decided.result
        timeline = rt.get_session_timeline("char_a")
        assert any(event["event_type"] == "character_agent_execution_request" for event in timeline)
        assert not any(event["event_type"] == "character_interpretation_event" for event in timeline)

        l2_output = rt._l2._gateway.complete_prepared_request(l2_job.request_json)
        completed = rt.commit_cognition_result(l2_job, output=l2_output)
        assert completed.status == "completed"
        assert completed.result == decided.result
        assert any(event["event_type"] == "character_interpretation_event"
                   for event in rt.get_session_timeline("char_a"))
    finally:
        rt.close()


def test_slow_l2_completion_before_fast_l3_waits_for_decision_then_commits_once():
    rt = runtime()
    rt._record_interpretation_event(
        "char_a", 100,
        CharacterInterpretation(
            actor_id="char_a", interpreted_summary="A trusted person approaches.",
            interpretation_type="social_signal", salience_score=0.4,
            ambiguity_level="low", risk_level="low", opportunity_level="medium",
        ),
    )
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        fast_job = advance.next_job
        (slow_job,) = advance.concurrent_jobs

        slow_output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        waiting = rt.commit_cognition_result(slow_job, output=slow_output)

        assert waiting.status == "pending"
        assert waiting.next_job == fast_job
        assert not any(event["event_type"] == "character_interpretation_event"
                       and event["producer_ts"] == 300 for event in rt.get_session_timeline("char_a"))

        fast_output = rt._l3._gateway.complete_prepared_request(fast_job.request_json)
        completed = rt.commit_cognition_result(fast_job, output=fast_output)

        assert completed.status == "completed"
        assert completed.result
        timeline = rt.get_session_timeline("char_a")
        assert sum(event["event_type"] == "character_agent_execution_request"
                   for event in timeline) == 1
        assert sum(event["event_type"] == "character_interpretation_event"
                   and event["producer_ts"] == 300 for event in timeline) == 1
        assert rt.commit_cognition_result(slow_job, output=slow_output).replayed
    finally:
        rt.close()


def test_parallel_cancel_rejects_both_late_provider_completions_without_writes():
    rt = runtime()
    rt._record_interpretation_event(
        "char_a", 100,
        CharacterInterpretation(
            actor_id="char_a", interpreted_summary="A trusted person approaches.",
            interpretation_type="social_signal", salience_score=0.4,
            ambiguity_level="low", risk_level="low", opportunity_level="medium",
        ),
    )
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        fast_job = advance.next_job
        (slow_job,) = advance.concurrent_jobs
        before = rt._session_store.list_all_events()

        cancelled = rt.cancel_cognition_turn(fast_job.turn_id, reason="test_cancel")
        fast_output = rt._l3._gateway.complete_prepared_request(fast_job.request_json)
        slow_output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)

        assert cancelled.status == "requeued"
        assert rt.commit_cognition_result(fast_job, output=fast_output).status == "zero_write"
        assert rt.commit_cognition_result(slow_job, output=slow_output).status == "zero_write"
        assert rt._session_store.list_all_events() == before
    finally:
        rt.close()


def test_fast_decision_laya_measurement_is_completed_at_l4_owner(monkeypatch, tmp_path):
    session_path = tmp_path / "sessions.sqlite3"
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=session_path))
    rt._record_interpretation_event(
        "char_a", 100,
        CharacterInterpretation(
            actor_id="char_a", interpreted_summary="A trusted person approaches.",
            interpretation_type="social_signal", salience_score=0.4,
            ambiguity_level="low", risk_level="low", opportunity_level="medium",
        ),
    )
    gateway = rt._l3._gateway
    complete = gateway.complete_prepared_request

    def complete_with_measurement(request_json):
        output = complete(request_json)
        request = json.loads(request_json)
        if request["task_kind"] == "l3_planning":
            input_received_ns = request["context"]["input_received_monotonic_ns"]
            output["laya_evidence"] = {
                "measurement": {
                    "input_received_monotonic_ns": input_received_ns,
                    "decision_ready_monotonic_ns": monotonic_ns(),
                    "l4_accepted_monotonic_ns": None,
                    "commitment_started_monotonic_ns": None,
                    "queue_wait_ms": 7.5,
                    "local_queue_wait_ms": 2.0,
                },
            }
        return output

    monkeypatch.setattr(gateway, "complete_prepared_request", complete_with_measurement)

    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        decision_job = advance.next_job
        output = gateway.complete_prepared_request(decision_job.request_json)
        decided = rt.commit_cognition_result(decision_job, output=output)

        execution = next(
            event["payload"]["stage_event"]["payload"]
            for event in rt.get_session_timeline("char_a")
            if event["event_type"] == "character_turn_stage_recorded"
            and event["payload"].get("stage") == "execution"
        )
        measurement = execution["laya_evidence"]["measurement"]
        assert measurement["input_received_monotonic_ns"] > 0
        assert measurement["decision_ready_monotonic_ns"] > measurement["input_received_monotonic_ns"]
        assert measurement["l4_accepted_monotonic_ns"] >= measurement["decision_ready_monotonic_ns"]
        assert measurement["commitment_started_monotonic_ns"] >= measurement["l4_accepted_monotonic_ns"]
        assert measurement["queue_wait_ms"] == 7.5
        assert measurement["local_queue_wait_ms"] == 2.0
        assert decided.result

        turn_id = execution["execution_ref"].removeprefix("execution:")
        rt.close()
        rt = runtime(session_store=CharacterAgentSessionStore(database_path=session_path))
        restored = rt._turn_coordinator._load_context("char_a", turn_id)
        assert restored is not None
        restored_measurement = restored.stage_events["execution"].payload["laya_evidence"]["measurement"]
        assert restored_measurement == measurement
    finally:
        rt.close()


def test_l4_contract_rejection_does_not_persist_execution_commitment(monkeypatch):
    rt = runtime()
    rt._record_interpretation_event(
        "char_a", 100,
        CharacterInterpretation(
            actor_id="char_a", interpreted_summary="A trusted person approaches.",
            interpretation_type="social_signal", salience_score=0.4,
            ambiguity_level="low", risk_level="low", opportunity_level="medium",
        ),
    )

    def reject_contract(**kwargs):
        raise ValueError("execution_contract_invalid")

    monkeypatch.setattr(rt._l4_executor, "build_execution_contract", reject_contract)
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        decision_job = advance.next_job
        output = rt._l3._gateway.complete_prepared_request(decision_job.request_json)
        with pytest.raises(ValueError, match="execution_contract_invalid"):
            rt.commit_cognition_result(decision_job, output=output)

        timeline = rt.get_session_timeline("char_a")
        assert not any(
            event["event_type"] == "character_turn_stage_recorded"
            and event["payload"].get("stage") == "execution"
            for event in timeline
        )
        assert not any(event["event_type"] == "character_agent_execution_request" for event in timeline)
        assert rt.pending_cognition_jobs() == ()
    finally:
        rt.close()


def test_parallel_slow_result_is_stale_after_committed_fast_decision_context_changes():
    rt = runtime()
    rt._record_interpretation_event(
        "char_a", 100,
        CharacterInterpretation(
            actor_id="char_a", interpreted_summary="A trusted person approaches.",
            interpretation_type="social_signal", salience_score=0.4,
            ambiguity_level="low", risk_level="low", opportunity_level="medium",
        ),
    )
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )
        (slow_job,) = advance.concurrent_jobs
        fast_output = rt._l3._gateway.complete_prepared_request(advance.next_job.request_json)
        decided = rt.commit_cognition_result(advance.next_job, output=fast_output)
        assert decided.status == "pending" and decided.result

        rt.set_background_mode("char_a", "active")
        before = rt._session_store.list_all_events()
        slow_output = rt._l2._gateway.complete_prepared_request(slow_job.request_json)
        stale = rt.commit_cognition_result(slow_job, output=slow_output)

        assert stale.status == "requeued" and stale.reason == "stale_context"
        assert rt._session_store.list_all_events() == before
        assert decided.result
    finally:
        rt.close()


@pytest.mark.parametrize(("reason", "status"), [
    ("activation_invalid", "stale"), ("deadline_expired", "expired"),
])
def test_rejected_recovered_input_releases_ordinary_attention(tmp_path, monkeypatch, reason, status):
    from time import monotonic

    from app.character_agent.models.attention import AttentionResourcePolicy
    from app.character_agent.runtime import runtime_loop
    from app.character_agent.services.attention_ledger import AttentionLedgerOwner

    database_path = tmp_path / "session.db"
    policy = AttentionResourcePolicy(
        policy_revision="test-policy", capacity=8, max_concurrent_tasks=2,
        recovery_units_per_minute=1,
    )
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        owner = AttentionLedgerOwner(store=rt._session_store, resource_policy=policy)
        rt.set_perceived_l2_attention(owner, profile_revision="test-profile")
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=perceived(ts=300),
            activation_lock_ref="activation:before-restart", activation_token="token",
            activation_is_current=lambda _ref, _token: True, parallel_decision=True,
            deadline_monotonic=monotonic() + 60,
        )
        [job] = advance.concurrent_jobs
        rt.reserve_perceived_l2_attention(job)
        assert owner.read_reservation(job.actor_id, job.job_id)["status"] == "admitted"
    finally:
        rt.close()

    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database_path))
    try:
        owner = AttentionLedgerOwner(store=rt._session_store, resource_policy=policy)
        rt.set_perceived_l2_attention(owner, profile_revision="test-profile")
        [admission] = rt.pending_cognition_input_admissions()
        if reason == "deadline_expired":
            now = admission.expires_at_unix + 5
            monkeypatch.setattr(runtime_loop, "time", lambda: now)
        before = rt.get_session_timeline(job.actor_id)
        save_receipt = rt._session_store.save_receipt

        def fail_terminal_write(actor_id, *, kind, key, receipt):
            if kind == "cognition_turn_terminal":
                raise RuntimeError("terminal receipt write failed")
            return save_receipt(actor_id, kind=kind, key=key, receipt=receipt)

        with monkeypatch.context() as patch:
            patch.setattr(rt._session_store, "save_receipt", fail_terminal_write)
            with pytest.raises(RuntimeError, match="terminal receipt write failed"):
                rt.resume_admitted_cognition_input(admission)
        assert owner.read_reservation(job.actor_id, job.job_id)["status"] == "admitted"
        assert rt.pending_cognition_input_admissions() == (admission,)

        result = rt.resume_admitted_cognition_input(admission)
        assert result.reason == reason
        assert rt.get_session_timeline(job.actor_id) == before
        stale = owner.read_reservation(job.actor_id, job.job_id)
        assert stale["status"] == status
        assert rt.resume_admitted_cognition_input(admission).reason == "input_already_terminal"
        assert owner.read_reservation(job.actor_id, job.job_id) == stale
    finally:
        rt.close()
