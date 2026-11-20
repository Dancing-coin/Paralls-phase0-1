import json
from time import monotonic_ns

import pytest

from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.models.character_agent_runtime import CharacterInterpretation
from test_cognition_completion_revision import perceived, runtime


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


def test_ordinary_input_without_committed_interpretation_completes_l2_then_l3():
    rt = runtime()
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
            parallel_decision=True,
        )

        assert advance.status == "pending"
        assert advance.next_job.task_kind == "l2_reasoning"
        assert not advance.concurrent_jobs

        l2_output = rt._l2._gateway.complete_prepared_request(advance.next_job.request_json)
        planned = rt.commit_cognition_result(advance.next_job, output=l2_output)

        assert planned.status == "pending"
        assert planned.next_job.task_kind == "l3_planning"
        assert any(event["event_type"] == "character_interpretation_event" and
                   event["producer_ts"] == 300 for event in rt.get_session_timeline("char_a"))

        l3_output = rt._l3._gateway.complete_prepared_request(planned.next_job.request_json)
        completed = rt.commit_cognition_result(planned.next_job, output=l3_output)

        assert completed.status == "completed"
        assert completed.result
        assert any(event["event_type"] == "character_agent_execution_request"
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
        assert measurement["l4_accepted_monotonic_ns"] > measurement["decision_ready_monotonic_ns"]
        assert measurement["commitment_started_monotonic_ns"] > measurement["l4_accepted_monotonic_ns"]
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
