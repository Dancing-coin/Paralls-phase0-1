"""Production composition coverage for the durable slow-goal path."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.verification.population_godot_runner import child_environment


def test_production_lifespan_runs_triggered_slow_goal_to_terminal_receipt(tmp_path):
    (tmp_path / "roster.json").write_text(
        json.dumps({"actor_ids": ["char_a", "char_b", "char_c", *[f"resident_{i:05d}" for i in range(97)]]}),
        encoding="utf-8",
    )
    code = r'''
import asyncio, sys, time
from contextlib import ExitStack
from pathlib import Path
from threading import Event
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "backend" / "tests"))
from scripts.verification.population_mixed_backend import configure
from test_cognition_completion_revision import source_args


async def run():
    with ExitStack() as stack:
        main, _, _ = configure(Path(sys.argv[1]), stack, mode="one_x", provider_mode="local_probe")
        stack.enter_context(patch.object(main, "start_population_runtime", lambda: None))
        started = Event()
        release = Event()

        class GenerativeProvider:
            def complete(self, request):
                started.set()
                assert release.wait(10)
                frame = {
                    "primary_goal": "persist continuity",
                    "goal_portfolio": [],
                }
                return {"active_goal_frame": frame, "evidence_refs": request["context"]["evidence_refs"]}

        async with main.component_app.router.lifespan_context(main.component_app):
            def prepare():
                rt = main.character_agent_runtime
                payload = source_args(rt, "ingest_siming_output")["payload"].model_dump(mode="json")
                rt._l1.apply_siming_output(rt._plan_siming_entry(payload)["normalized_payload"])
                rt.set_background_mode("char_a", "active")
                rt._refresh_weak_supervision_state(actor_id="char_a", producer_ts=0, reason_summary="private snapshot ready")
                rt.ingest_character_perceived_event(__import__("app.models.character_perceived", fromlist=["CharacterPerceivedEvent"]).CharacterPerceivedEvent(
                    actor_id="char_a", percept_channel="visual", producer_ts=100,
                    room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
                    perceived_summary="a failed task is visible", source_candidate_event_id="percept:100",
                    clarity_score=1.0, certainty_score=1.0,
                ))
                main.character_agent_runtime._l3._gateway._router.resolve_route = lambda route_override=None: {
                    "route_mode": "online_default", "provider_kind": "openai_compatible"
                }
                main.character_agent_runtime._l3._gateway._provider = GenerativeProvider()
                for index in range(3):
                    rt.record_settlement_result(actor_id="char_a", producer_ts=101 + index, payload={
                        "result_id": f"failure:{index}", "result_type": "constraint_state_result",
                        "settlement_status": "rejected", "action_profile": "open",
                        "constraint_summary": "blocked", "causation_id": f"cause:{index}",
                        "correlation_id": f"cause:{index}",
                    })
                sources = [event for event in rt._session_store.list_events("char_a")
                           if event['event_type'] == 'character_goal_proposal_trigger']
                assert len(sources) == 1
                admissions = main._character_cognition_driver.coordinator.admissions
                key = admissions.key_for(source_event_id=sources[0]['event_id'], actor_id='char_a',
                    delivery_id='goal-proposal:' + sources[0]['event_id'])
                return rt._session_store.event_count("char_a"), key

            before, key = await asyncio.wrap_future(main.runtime_execution.submit(prepare))
            deadline = time.monotonic() + 10
            progress = None
            while time.monotonic() < deadline and not started.is_set():
                await asyncio.sleep(0.02)
            if not started.is_set():
                progress = await asyncio.wrap_future(main.runtime_execution.submit(
                    lambda: main._character_cognition_driver.coordinator.admissions.read_progress(key)))
                raise AssertionError(f'production slow-goal provider was not dispatched: {progress}')
            def read_pending():
                admissions = main._character_cognition_driver.coordinator.admissions
                entries = admissions.list_pending(limit=32)
                entry = next((item for item in entries if item.source_kind == "goal_proposal_trigger"), None)
                return None if entry is None else (entry.child_key, admissions.read_progress(entry.child_key))
            key = progress = None
            while time.monotonic() < deadline:
                pending = await asyncio.wrap_future(main.runtime_execution.submit(read_pending))
                if pending is not None and pending[1] is not None:
                    key, progress = pending
                    break
                await asyncio.sleep(0.02)
            release.set()
            assert progress is not None
            assert progress.status == "provider_pending", progress
            while time.monotonic() < deadline:
                def read_terminal():
                    admissions = main._character_cognition_driver.coordinator.admissions
                    return admissions.read_progress(key), admissions.store.read_receipt("char_a", kind="cognition_goal_terminal", key=key)
                progress, terminal = await asyncio.wrap_future(main.runtime_execution.submit(read_terminal))
                if terminal is not None:
                    break
                await asyncio.sleep(0.02)
            assert terminal is not None
            assert progress.status == "completed", (progress.status, progress.reason, terminal)
            def read_deep_admission_state():
                coordinator = main._character_cognition_driver.coordinator
                entry = coordinator.admissions.read(key)
                attention_receipts = coordinator.attention_owner.store.list_receipts(
                    "char_a", "attention_ledger",
                )
                return entry.payload, attention_receipts
            admission_payload, attention_receipts = await asyncio.wrap_future(
                main.runtime_execution.submit(read_deep_admission_state)
            )
            assert "deep_cognition_job" not in admission_payload
            assert not attention_receipts
            def read_events():
                events = main.character_agent_runtime._session_store.list_events("char_a")
                return [event for event in events if event.get("event_type") == "goal_state_event"
                        and event.get("producer_ts") == 103]
            events = await asyncio.wrap_future(main.runtime_execution.submit(read_events))
            assert len(events) == 1, (events, progress, terminal)
            assert main.character_agent_runtime._session_store.event_count("char_a") >= before

asyncio.run(run())
'''
    result = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[2],
        env=child_environment(), capture_output=True, text=True, encoding="utf-8", timeout=35,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(("capacity", "cancel"), [(1.0, False), (8.0, False), (8.0, True)])
def test_production_fast_turn_completes_while_slow_goal_provider_is_pending(tmp_path, capacity, cancel):
    (tmp_path / "roster.json").write_text(
        json.dumps({"actor_ids": ["char_a", "char_b", "char_c", *[f"resident_{i:05d}" for i in range(97)]]}),
        encoding="utf-8",
    )
    code = r'''
import asyncio, sys, time
from contextlib import ExitStack
from pathlib import Path
from threading import Event
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "backend" / "tests"))
from scripts.verification.population_mixed_backend import configure
from test_cognition_completion_revision import source_args
from app.character_agent.gateway.model_provider import CharacterModelProvider
from app.models.character_perceived import CharacterPerceivedEvent
from app.services.cognition_wait import finish_cognition_wait


async def run():
    with ExitStack() as stack:
        main, _, _ = configure(Path(sys.argv[1]), stack, mode="one_x", provider_mode="local_probe")
        stack.enter_context(patch.object(main, "start_population_runtime", lambda: None))
        capacity = float(sys.argv[2])
        cancel = sys.argv[3] == "True"
        main.settings = main.settings.model_copy(update={
            "character_attention_durable_l2_enabled": True,
            "character_attention_capacity_units": capacity,
        })
        slow_started, release_slow = Event(), Event()
        release_perceived_l2 = Event()
        fast_task_kinds = []
        offline = CharacterModelProvider(provider_kind="local")

        class MixedProvider:
            def complete(self, request):
                if request.get("output_contract") == "goal_proposal:v1":
                    slow_started.set()
                    assert release_slow.wait(10)
                    return {
                        "active_goal_frame": {"primary_goal": "persist continuity", "goal_portfolio": []},
                        "evidence_refs": request["context"]["evidence_refs"],
                    }
                fast_task_kinds.append(request["task_kind"])
                output = offline._offline_complete(request)
                if request["task_kind"] == "l2_reasoning":
                    if cancel:
                        assert release_perceived_l2.wait(10)
                    output.update(cognition_status="model", fallback_mode="")
                return output

        async with main.component_app.router.lifespan_context(main.component_app):
            try:
                def prepare_slow():
                    rt = main.character_agent_runtime
                    payload = source_args(rt, "ingest_siming_output")["payload"].model_dump(mode="json")
                    rt._l1.apply_siming_output(rt._plan_siming_entry(payload)["normalized_payload"])
                    rt.set_background_mode("char_a", "active")
                    rt._refresh_weak_supervision_state(actor_id="char_a", producer_ts=0, reason_summary="private snapshot ready")
                    rt.ingest_character_perceived_event(CharacterPerceivedEvent(
                        actor_id="char_a", percept_channel="visual", producer_ts=100,
                        room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
                        perceived_summary="a failed task is visible", source_candidate_event_id="percept:100",
                        clarity_score=1.0, certainty_score=1.0,
                    ))
                    rt._l3._gateway._router.resolve_route = lambda route_override=None: {
                        "route_mode": "online_default", "provider_kind": "deepseek"
                    }
                    rt._l2._gateway._provider = MixedProvider()
                    rt._l3._gateway._provider = rt._l2._gateway._provider
                    for index in range(3):
                        rt.record_settlement_result(actor_id="char_a", producer_ts=101 + index, payload={
                            "result_id": f"failure:{index}", "result_type": "constraint_state_result",
                            "settlement_status": "rejected", "action_profile": "open",
                            "constraint_summary": "blocked", "causation_id": f"cause:{index}",
                            "correlation_id": f"cause:{index}",
                        })
                    source = next(event for event in rt._session_store.list_events("char_a")
                        if event["event_type"] == "character_goal_proposal_trigger")
                    admissions = main._character_cognition_driver.coordinator.admissions
                    key = admissions.key_for(source_event_id=source["event_id"], actor_id="char_a",
                        delivery_id="goal-proposal:" + source["event_id"])
                    return key

                key = await asyncio.wrap_future(main.runtime_execution.submit(prepare_slow))
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and not slow_started.is_set():
                    await asyncio.sleep(0.02)
                assert slow_started.is_set(), "production slow provider was not dispatched"

                def prepare_fast_turn():
                    rt = main.character_agent_runtime
                    event = CharacterPerceivedEvent(
                        actor_id="char_a", percept_channel="visual", producer_ts=200,
                        room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
                        perceived_summary="a new fast-loop fact", source_candidate_event_id="percept:200",
                        clarity_score=1.0, certainty_score=1.0,
                    )
                    return rt.prepare_cognition_job(source_kind="ingest_character_perceived_event",
                        payload=event, deadline_monotonic=time.monotonic() + 20, parallel_decision=True)

                advance = await asyncio.wrap_future(main.runtime_execution.submit(prepare_fast_turn))
                assert advance.status == "pending" and advance.next_job is not None, (advance.status, advance.reason)
                (slow_job,) = advance.concurrent_jobs

                async def owner_call(command):
                    return await asyncio.wrap_future(main.runtime_execution.submit(command))

                async def cancel_after_fast(_decision):
                    await owner_call(lambda: main.character_agent_runtime.cancel_cognition_turn(slow_job.turn_id))
                    release_perceived_l2.set()

                advance = await finish_cognition_wait(
                    runtime=main.character_agent_runtime, advance=advance,
                    owner_call=owner_call, slots=main._dialogue_provider_slots,
                    on_decision_ready=cancel_after_fast if cancel else None,
                )
                assert advance.status == ("zero_write" if cancel else "completed"), advance
                assert "l3_planning" in fast_task_kinds, fast_task_kinds
                assert ("l2_reasoning" in fast_task_kinds) == (capacity >= 2), fast_task_kinds
                ledger = main._character_cognition_driver.coordinator.attention_owner
                reservation = await owner_call(lambda: ledger.read_reservation("char_a", slow_job.job_id))
                if cancel:
                    assert reservation["status"] == "cancelled", reservation
                    assert reservation["spent_cost"] is None
                    assert reservation["released_cost"] == 2
                    assert await owner_call(lambda: ledger.store.read_receipt(
                        "char_a", kind="cognition_stage", key=f"{slow_job.job_id}/effects")) is None
                elif capacity >= 2:
                    assert reservation["status"] == "completed", reservation
                    assert reservation["spent_cost"] == 2
                    assert reservation["work_receipt_ref"] == f"{slow_job.job_id}/effects"
                else:
                    assert reservation is None

                release_slow.set()
                terminal = None
                progress = None
                while time.monotonic() < deadline:
                    def read_terminal():
                        admissions = main._character_cognition_driver.coordinator.admissions
                        return admissions.read_progress(key), admissions.store.read_receipt(
                            "char_a", kind="cognition_goal_terminal", key=key)
                    progress, terminal = await asyncio.wrap_future(main.runtime_execution.submit(read_terminal))
                    if terminal is not None:
                        break
                    await asyncio.sleep(0.02)
                assert terminal is not None, progress
                assert progress.status == "stale", (progress.status, progress.reason, terminal)
                slow_events = await asyncio.wrap_future(main.runtime_execution.submit(lambda: [
                    event for event in main.character_agent_runtime._session_store.list_events("char_a")
                    if event.get("event_type") == "goal_state_event" and event.get("producer_ts") == 103
                ]))
                assert slow_events == [], slow_events
            finally:
                release_slow.set()
                release_perceived_l2.set()

asyncio.run(run())
'''
    result = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path), str(capacity), str(cancel)],
        cwd=Path(__file__).resolve().parents[2],
        env=child_environment(), capture_output=True, text=True, encoding="utf-8", timeout=35,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("scenario", [
    "sufficient", "insufficient", "duplicate_trigger", "expired_before_dispatch", "final_requests_tool",
    "unsupported_final", "ungrounded_action", "ungrounded_relationship", "composite_draft", "output_limit", "provider_qwen",
    "same_percept_evidence", "new_percept_evidence", "deep_commits_first", "unbased_relationship",
])
def test_production_deep_proposal_commits_cognition_goal_and_receipt_atomically(tmp_path, scenario):
    (tmp_path / "roster.json").write_text(
        json.dumps({"actor_ids": ["char_a", "char_b", "char_c", *[f"resident_{i:05d}" for i in range(97)]]}),
        encoding="utf-8",
    )
    code = r'''
import asyncio, sys, time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "backend" / "tests"))
sys.path.insert(0, str(Path.cwd()))
from scripts.verification.population_mixed_backend import configure
from test_character_agent_activation_handoff import active_dialogue_decision
from test_cognition_completion_revision import source_args
from test_composite_action_plan import _plan, _projection
from app.character_agent.gateway.model_provider import CharacterModelCallEvidence, CharacterModelProvider
from app.character_agent.services.attention_ledger import AttentionLedgerOwner
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.character_agent.models.turn_context import CharacterTurnContext
from app.models.character_agent_runtime import CharacterIntentDecision
from app.models.character_perceived import CharacterPerceivedEvent

uses_percept_evidence = sys.argv[2] in {
    "same_percept_evidence", "new_percept_evidence", "deep_commits_first", "unbased_relationship",
}


class DeepProvider:
    def __init__(self):
        self._evidence = None
        self.roles = []

    @property
    def last_call_evidence(self):
        return self._evidence

    def complete(self, request):
        job = request["context"]["job"]
        role = request["context"]["model_role"]
        self.roles.append(role)
        config = request["context"]["model_configuration"]
        self._evidence = CharacterModelCallEvidence(
            task_kind="l3_planning",
            provider_kind="qwen" if sys.argv[2] == "provider_qwen" else "openai_compatible",
            model_name=config["model_ref"], endpoint_host="test-provider",
            transport_attempted=True, transport_succeeded=True, fallback_used=False,
            actual_model_ref=config["model_ref"], usage_output_tokens=24,
        )
        round_id = request["context"]["round_id"]
        if role == "ordinary":
            return {
                "job_id": job["job_id"], "actor_id": job["actor_id"],
                "round_id": round_id, "model_role": role, "status": "partial",
                "analysis_summary": "Compare the committed trigger against its frozen source.",
                "tool_calls": [{
                    "call_id": "read-trigger", "tool_id": "read_frozen_evidence",
                    "arguments": {"evidence_ref": job["source_refs"][0]},
                }, {
                    "call_id": "read-settlement", "tool_id": "read_frozen_evidence",
                    "arguments": {"evidence_ref": job["source_refs"][-1] if uses_percept_evidence else "failure:0"},
                }, {
                    "call_id": "read-goal-history", "tool_id": "read_frozen_goal_history",
                    "arguments": {},
                }],
            }
        if sys.argv[2] == "output_limit":
            return CharacterModelProvider()._normalize_deepseek_response({
                "choices": [{"finish_reason": "length", "message": {"content": '{"proposal":'}}],
            })
        actor_id = job["actor_id"]
        evidence_ref = job["source_refs"][0]
        if uses_percept_evidence:
            evidence_ref = job["source_refs"][-1]
        proposal = {
            "proposal_id": "deep-proposal:production",
            "job_id": job["job_id"], "actor_id": actor_id,
            "source_refs": job["source_refs"], "base_read_set": job["base_read_set"],
            "read_set_digest": job["read_set_digest"], "evidence_refs": [evidence_ref],
            "hypothesis_comparison": [{
                "hypothesis": "Repeated failure indicates a persistent constraint.",
                "supporting_evidence_refs": [evidence_ref], "disposition": "retain",
            }, {
                "hypothesis": "A transient obstruction caused the repeated failures.",
                "disposition": "uncertain",
            }],
            "subjective_assessments": [{
                "domain": "belief", "interpretation": "The current route may remain blocked.",
                "confidence": 0.7, "evidence_refs": [evidence_ref],
            }],
            "interpretation": {
                "actor_id": actor_id, "interpreted_summary": "The route may remain blocked.",
                "interpretation_type": "environmental_change", "salience_score": 0.7,
                "ambiguity_level": "medium", "risk_level": "medium", "opportunity_level": "low",
                "belief_deltas": [{"proposition_key": "route:persistent_block", "state": "suspected", "confidence": 0.7}],
                "social_deltas": [], "higher_order_deltas": [], "dynamic_state_delta": {},
                "goal_hints": [], "reasoning_trace_summary": "Compared repeated outcomes with the frozen trigger.",
                "cognition_status": "model", "fallback_mode": None,
                "share_info_draft": {
                    "text": "The route remains blocked.", "claim_kind": "inference",
                    "evidence_refs": [evidence_ref],
                    "recipient_relevance_refs": [evidence_ref],
                },
            },
            "active_goal_frame": {"primary_goal": "find a viable route"},
            "strategy_reassessment": "Preserve the destination and seek a different route.",
            "action_proposals": [],
        }
        if sys.argv[2] == "ungrounded_action":
            proposal["action_proposals"] = [{
                "proposal_id": "action:route-change", "semantic_action": "move_to_alternate_route",
                "capability_refs": ["capability:move"], "evidence_refs": [evidence_ref],
            }]
        if sys.argv[2] == "composite_draft":
            assert request["context"]["action_capability_projection"]["actor_id"] == actor_id
            assert request["context"]["action_capability_tick"] == 20
            plan = _plan()
            proposal["action_proposals"] = [{
                "proposal_id": "action:composite", "semantic_action": "move_then_guard",
                "capability_refs": [step.capability_ref for step in plan.steps],
                "step_refs": [step.step_id for step in plan.steps], "evidence_refs": [evidence_ref],
                "composite_plan": plan.model_dump(mode="json"),
            }]
        if sys.argv[2] == "unsupported_final":
            proposal["hypothesis_comparison"][0]["supporting_evidence_refs"] = []
        if sys.argv[2] in {"ungrounded_relationship", "unbased_relationship"}:
            proposal["interpretation"]["social_deltas"] = [{
                "entity_id": "char_b", "trust_baseline": 0.2,
            }]
        result = {
            "job_id": job["job_id"], "actor_id": actor_id,
            "round_id": round_id, "model_role": role, "status": "final",
            "analysis_summary": "The goal remains valid but the blocked route should change.",
            "proposal": proposal,
        }
        if uses_percept_evidence:
            if sys.argv[2] == "new_percept_evidence":
                proposal["evidence_refs"].append(job["source_refs"][1])
            proposal["subjective_assessments"].append({
                "domain": "relationship",
                "interpretation": "char_b may distrust the blocked route.",
                "confidence": 0.5,
                "evidence_refs": [evidence_ref],
            })
            proposal["interpretation"]["belief_deltas"].append({
                "proposition_key": "route:alternate_open", "state": "suspected", "confidence": 0.4,
            })
            proposal["interpretation"]["higher_order_deltas"] = [{
                "subject_actor_id": "char_b", "proposition_key": "route:blocked",
                "meta_belief": "B expects blockage", "confidence": 0.8,
            }]
            proposal["interpretation"]["dynamic_state_delta"] = {
                "vigilance_level": 0.9, "stress_load": 0.7,
            }
        if sys.argv[2] == "final_requests_tool":
            if self.roles.count("deep") == 1:
                result["status"] = "partial"
                result["proposal"] = None
                result["tool_calls"] = [{
                    "call_id": "deep-read-trigger", "tool_id": "read_frozen_evidence",
                    "arguments": {"evidence_ref": evidence_ref},
                }]
            else:
                assert request["context"]["round_history"][-1]["tool_results"][0]["call_id"] == "deep-read-trigger"
        return result

async def run():
    scenario = sys.argv[2]
    insufficient_attention = scenario == "insufficient"
    from app.config import settings as deployment_settings
    slow_goal_ttl_seconds = deployment_settings.character_slow_goal_ttl_seconds
    with ExitStack() as stack:
        main, _, _ = configure(Path(sys.argv[1]), stack, mode="one_x", provider_mode="local_probe")
        main.settings = main.settings.model_copy(update={
            "character_deep_ordinary_model_ref": "shared-model",
            "character_deep_ordinary_reasoning_effort": "low",
            "character_deep_model_ref": "shared-model",
            "character_deep_reasoning_effort": "high",
            "character_deep_max_tool_calls": 4 if scenario == "final_requests_tool" else 3,
            "character_deep_max_model_calls": 3 if scenario == "final_requests_tool" else 2,
            "character_slow_goal_ttl_seconds": slow_goal_ttl_seconds,
            "character_attention_capacity_units": 2.0 if insufficient_attention else 8.0,
        })
        stack.enter_context(patch.object(main, "start_population_runtime", lambda: None))
        async with main.component_app.router.lifespan_context(main.component_app):
            provider = DeepProvider()
            rt = main.character_agent_runtime
            if scenario == "composite_draft":
                rt.set_action_capability_reader(lambda actor_id: (_projection(), 20, 0))
            rt._l3._gateway._router.resolve_route = lambda route_override=None: {
                "route_mode": "online_default",
                "provider_kind": "qwen" if scenario == "provider_qwen" else "openai_compatible",
            }
            rt._l3._gateway._provider = provider
            admissions = main._character_cognition_driver.coordinator.admissions
            attention_owner = main._character_cognition_driver.coordinator.attention_owner
            goal_event_counts = []
            shared_source = []
            held_completion = []

            if scenario == "sufficient":
                finish_projections = rt._finish_session_projections

                def check_committed_projection(actor_id, **kwargs):
                    if rt._session_store.list_receipts(actor_id, "cognition_deep_proposal"):
                        assert not rt._session_store._connection.in_transaction, "Deep projection must run after session commit"
                    return finish_projections(actor_id, **kwargs)

                rt._finish_session_projections = check_committed_projection

            def prepare():
                payload = source_args(rt, "ingest_siming_output")["payload"].model_dump(mode="json")
                rt._l1.apply_siming_output(rt._plan_siming_entry(payload)["normalized_payload"])
                rt.set_background_mode("char_a", "active")
                rt._refresh_weak_supervision_state(actor_id="char_a", producer_ts=0, reason_summary="private snapshot ready")
                percept = CharacterPerceivedEvent(
                    actor_id="char_a", percept_channel="visual", producer_ts=100,
                    room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
                    perceived_summary="a failed task is visible", source_candidate_event_id="percept:100",
                    target_actor_id="char_b" if uses_percept_evidence else "",
                    clarity_score=1.0, certainty_score=1.0,
                )
                if scenario == "deep_commits_first":
                    rt.ingest_character_perceived_event(percept.model_copy(update={"source_candidate_event_id": "seed:99", "producer_ts": 99}))
                    activation = rt.activate_actor("char_a", active_dialogue_decision(), producer_ts=99)
                    assert activation.committed, activation
                if uses_percept_evidence:
                    from app.character_agent.gateway.model_gateway import CharacterPreparedCompletion
                    from test_cognition_completion_revision import ModelGateway

                    class OrdinaryGateway(ModelGateway):
                        def complete_prepared_request(self, request_json):
                            output = super().complete_prepared_request(request_json)
                            if output.get("cognition_status") == "model":
                                output["belief_deltas"] = [{
                                    "proposition_key": "route:persistent_block",
                                    "state": "suspected", "confidence": 0.2,
                                }]
                                output["social_deltas"] = [{"entity_id": "char_b", "trust_baseline": 0.2}]
                                output["higher_order_deltas"] = [{
                                    "subject_actor_id": "char_b", "proposition_key": "route:blocked",
                                    "meta_belief": "B suspects blockage", "confidence": 0.3,
                                }]
                            return output

                    ordinary = OrdinaryGateway()
                    with patch.object(rt._l2, "_gateway", ordinary), patch.object(rt._l3, "_gateway", ordinary):
                        advance = rt.prepare_cognition_job(
                            source_kind="ingest_character_perceived_event", payload=percept, parallel_decision=True,
                        )
                        [slow] = advance.concurrent_jobs
                        while advance.next_job is not None and advance.next_job.lane == "fast_decision":
                            fast = advance.next_job
                            advance = rt.commit_cognition_result(
                                fast, output=ordinary.complete_prepared_request(fast.request_json),
                            )
                        assert advance.next_job == slow, advance
                        completion = CharacterPreparedCompletion(
                            output=ordinary.complete_prepared_request(slow.request_json),
                            actual_model_ref="ordinary-other-model",
                        )
                        if scenario == "deep_commits_first":
                            held_completion.append((slow, completion))
                        else:
                            committed = rt.commit_cognition_result(slow, output=completion)
                            assert committed.status == "completed", committed
                            stage = rt._session_store.read_receipt(
                                "char_a", kind="cognition_stage", key=f"{slow.job_id}/effects",
                            )
                            assert stage["plan"]["after"]["cognition_proposal"]["model_ref"] == "ordinary-other-model"
                    shared_source.append(next(event for event in rt._session_store.list_events("char_a")
                        if event["event_type"] == "character_perceived_event" and event["producer_ts"] == 100))
                else:
                    rt.ingest_character_perceived_event(percept)
                if scenario != "deep_commits_first":
                    activation = rt.activate_actor(
                        "char_a", active_dialogue_decision(), producer_ts=100,
                    )
                    assert activation.committed, activation
                if uses_percept_evidence:
                    conflict_refs = ["conflict:route"]
                    if scenario == "new_percept_evidence":
                        rt.record_character_perceived_event_without_cognition(percept.model_copy(update={
                            "producer_ts": 101, "source_candidate_event_id": "percept:101",
                            "perceived_summary": "a second failure is visible",
                        }))
                        conflict_refs = [event["event_id"] for event in rt._session_store.list_events("char_a")
                            if event["event_type"] == "character_perceived_event" and event["producer_ts"] == 101]
                        assert len(conflict_refs) == 1
                    rt._maybe_emit_slow_goal_trigger(
                        actor_id="char_a", producer_ts=102, source_event=shared_source[0],
                        source_stage="percept_conflict",
                        payload={"slow_goal_trigger_kind": "context_conflict", "conflict_refs": conflict_refs},
                    )
                    source = next(event for event in rt._session_store.list_events("char_a")
                                  if event["event_type"] == "character_goal_proposal_trigger")
                    return source, rt._session_store.event_count("char_a")
                for index in range(3):
                    rt.record_settlement_result(actor_id="char_a", producer_ts=101 + index, payload={
                        "result_id": f"failure:{index}", "result_type": "constraint_state_result",
                        "settlement_status": "rejected", "action_profile": "open",
                        "constraint_summary": "blocked", "causation_id": f"cause:{index}",
                        "correlation_id": f"cause:{index}",
                    })
                source = next(event for event in rt._session_store.list_events("char_a")
                    if event["event_type"] == "character_goal_proposal_trigger")
                if scenario == "duplicate_trigger":
                    first_trigger = source["payload"]["goal_proposal_trigger"]
                    original_event = rt._session_store.read_event(
                        "char_a", event_id=source["payload"]["settlement_event_ref"],
                    )
                    rt._maybe_emit_slow_goal_trigger(
                        actor_id="char_a", producer_ts=104, source_event=original_event,
                        payload={"slow_goal_trigger_kind": "context_conflict",
                                 "conflict_refs": list(reversed(first_trigger["evidence_refs"][1:]))},
                    )
                    triggers = [event for event in rt._session_store.list_events("char_a")
                                if event["event_type"] == "character_goal_proposal_trigger"]
                    assert triggers == [source], triggers
                    pending = [entry for entry in admissions.list_pending() if entry.source_kind == "goal_proposal_trigger"]
                    assert len(pending) == 1 and pending[0].source_event["event_id"] == source["event_id"]
                    reservations = rt._session_store.list_receipts("char_a", "attention_ledger")
                    assert len(reservations) == 1, reservations
                goal_event_counts.append(sum(
                    event["event_type"] == "goal_state_event"
                    for event in rt._session_store.list_events("char_a")
                ))
                if scenario == "expired_before_dispatch":
                    entry = next(entry for entry in admissions.list_pending()
                                 if entry.source_event["event_id"] == source["event_id"])
                    job = entry.payload["deep_cognition_job"]
                    reservation = attention_owner.read_reservation("char_a", job["job_id"])
                    ttl = entry.expires_at - entry.admitted_at
                    assert ttl == 30.0, ttl
                    assert job["expires_at"] == reservation["expires_at"] == entry.expires_at
                    expired_wall_time = lambda: time.time() + 31
                    main._character_cognition_driver.clock = expired_wall_time
                    stack.enter_context(patch.object(main, "time", expired_wall_time))
                return source, rt._session_store.event_count("char_a")

            source, source_event_count = await asyncio.wrap_future(main.runtime_execution.submit(prepare))
            key = admissions.key_for(source_event_id=source["event_id"], actor_id="char_a",
                delivery_id="goal-proposal:" + source["event_id"])
            if insufficient_attention:
                def read_denial():
                    return (
                        admissions.read(key),
                        rt._session_store.read_receipt("char_a", kind="cognition_goal_admission_denied", key=key),
                        rt._session_store.list_receipts("char_a", "attention_ledger"),
                    )
                admission, denial, reservations = await asyncio.wrap_future(main.runtime_execution.submit(read_denial))
                assert admission is None, admission
                assert not reservations, reservations
                assert provider.roles == [], provider.roles
                assert denial["reason"] == "attention_energy_insufficient"
                assert denial["source_event_id"] == source["event_id"]
                return
            if scenario == "deep_commits_first":
                def release_ordinary_lane():
                    [held] = held_completion
                    assert admissions.read(key) is not None
                    assert admissions.read_progress(key) is None
                    assert provider.roles == []
                    return rt.cancel_cognition_turn(held[0].turn_id, reason="superseded_input")
                await asyncio.wrap_future(main.runtime_execution.submit(release_ordinary_lane))
            deadline = time.monotonic() + 12
            terminal = None
            while time.monotonic() < deadline:
                def read_terminal():
                    progress = admissions.read_progress(key)
                    entry = admissions.read(key)
                    receipt = admissions.store.read_receipt("char_a", kind="cognition_goal_terminal", key=key)
                    recent = [event["event_type"] for event in rt._session_store.list_events("char_a")[-8:]]
                    return entry is not None, progress, receipt, recent
                has_admission, progress, terminal, recent = await asyncio.wrap_future(main.runtime_execution.submit(read_terminal))
                if terminal is not None:
                    break
                await asyncio.sleep(0.02)
            assert terminal is not None, (has_admission, provider.roles, recent)
            if scenario == "expired_before_dispatch":
                assert progress.status == "stale" and progress.revision == 1
                assert progress.reason == "cognition_admission_expired"
                assert progress.request_json is None and provider.roles == []
                assert terminal["outcome"] == "stale"
                reservation = await asyncio.wrap_future(main.runtime_execution.submit(
                    lambda: attention_owner.read_reservation("char_a", f"deep-goal:char_a:{source['event_id']}")
                ))
                assert reservation["status"] == "expired"
                return
            if scenario in {
                "unsupported_final", "ungrounded_action", "ungrounded_relationship",
                "unbased_relationship", "output_limit",
            }:
                assert progress.status == "failed" and terminal["outcome"] == "failed", progress
                expected_reason = ("deep_cognition_output_budget_exhausted" if scenario == "output_limit"
                                   else "provider_error:ValueError")
                assert progress.reason == expected_reason, progress.reason
                assert provider.roles == ["ordinary", "deep"]
                database_path, event_count, receipt, reservation = await asyncio.wrap_future(main.runtime_execution.submit(
                    lambda: (
                        rt._session_store._database_path, rt._session_store.event_count("char_a"),
                        rt._session_store.read_receipt("char_a", kind="cognition_deep_proposal", key=key),
                        attention_owner.read_reservation("char_a", f"deep-goal:char_a:{source['event_id']}"),
                    )
                ))
                assert reservation["status"] == "failed"
                assert receipt is None
                assert event_count == source_event_count
                reopened = CharacterAgentSessionStore(database_path=database_path)
                try:
                    assert reopened.event_count("char_a") == source_event_count
                    assert reopened.read_receipt("char_a", kind="cognition_goal_terminal", key=key) == terminal
                finally:
                    reopened.close()
                return
            assert progress.status == "completed", (progress.status, progress.reason)
            if uses_percept_evidence:
                def read_commit():
                    return (
                        rt._session_store._database_path,
                        rt._session_store.read_receipt("char_a", kind="cognition_deep_proposal", key=key),
                        rt._session_store.list_events("char_a"),
                    )
                path, receipt, events = await asyncio.wrap_future(main.runtime_execution.submit(read_commit))
                if scenario == "deep_commits_first":
                    [held] = held_completion
                    def late_commit():
                        completion = rt.commit_cognition_result(held[0], output=held[1])
                        stage = rt._session_store.read_receipt("char_a", kind="cognition_stage", key=f"{held[0].job_id}/effects")
                        return completion, stage, rt._session_store.list_events("char_a")
                    completion, stage, after = await asyncio.wrap_future(main.runtime_execution.submit(late_commit))
                    assert stage is None and after == events, completion
                    assert receipt["proposal"]["model_ref"] == "shared-model"
                    reopened = CharacterAgentSessionStore(database_path=path)
                    try:
                        assert reopened.list_events("char_a") == events
                        assert reopened.read_receipt("char_a", kind="cognition_deep_proposal", key=key) == receipt
                    finally:
                        reopened.close()
                    return
                beliefs = [event["payload"] for event in events if event["event_type"] == "knowledge_belief_event"]
                expected_confidences = [0.2] if scenario == "same_percept_evidence" else [0.2, 0.7]
                assert [item["confidence"] for item in beliefs
                        if item["proposition_key"] == "route:persistent_block"] == expected_confidences, beliefs
                assert any(item["proposition_key"] == "route:alternate_open" for item in beliefs), beliefs
                emitted_event_types = {event["event_type"] for event in events if event["producer_ts"] == 102}
                assert "social_cognition_event" not in emitted_event_types
                assert ("higher_order_belief_event" in emitted_event_types) == (scenario == "new_percept_evidence")
                assert receipt["deep_proposal"]["subjective_assessments"][-1]["domain"] == "relationship"
                assert receipt["proposal"]["interpretation"]["social_deltas"] == []
                assert receipt["proposal"]["interpretation"]["dynamic_state_delta"]["vigilance_level"] == 0.9
                assert receipt["proposal"]["model_ref"] == "shared-model"
                dynamic = [event["payload"] for event in events if event["event_type"] == "dynamic_state_event"][-1]
                expected_vigilance = 0.25 if scenario == "same_percept_evidence" else 0.9
                assert dynamic["vigilance_level"] == expected_vigilance and dynamic["stress_load"] == 0.7, dynamic
                reopened = CharacterAgentSessionStore(database_path=path)
                try:
                    assert reopened.read_receipt("char_a", kind="cognition_deep_proposal", key=key) == receipt
                    assert reopened.list_events("char_a") == events
                finally:
                    reopened.close()
                return
            expected_roles = ["ordinary", "deep", "deep"] if scenario == "final_requests_tool" else ["ordinary", "deep"]
            assert provider.roles == expected_roles, provider.roles
            event_types = await asyncio.wrap_future(main.runtime_execution.submit(
                lambda: [event["event_type"] for event in rt._session_store.list_events("char_a")]
            ))
            assert "knowledge_belief_event" in event_types
            assert "character_interpretation_event" in event_types
            assert event_types.count("goal_state_event") == goal_event_counts[0] + 1
            stored = await asyncio.wrap_future(main.runtime_execution.submit(lambda: (
                rt._session_store._database_path,
                rt._session_store.read_receipt("char_a", kind="cognition_deep_proposal", key=key),
                rt._session_store.event_count("char_a"),
            )))
            database_path, proposal_receipt, event_count = stored
            assert proposal_receipt["deep_proposal"]["proposal_id"] == "deep-proposal:production"
            if scenario == "composite_draft":
                [draft] = proposal_receipt["deep_proposal"]["action_proposals"]
                assert draft["execution_authorized"] is False
                assert draft["composite_plan"] == _plan().model_dump(mode="json")
                def review_choices():
                    def read(actor_id="char_a", child_key=key, action_id="action:composite"):
                        return rt.review_deep_composite_choice(
                            actor_id=actor_id, child_key=child_key, action_proposal_id=action_id,
                        )

                    def rejects(expected, **choice):
                        try:
                            read(**choice)
                        except ValueError as error:
                            assert expected in str(error), error
                        else:
                            raise AssertionError(f"expected {expected}")

                    assert read().model_dump(mode="json") == _plan().model_dump(mode="json")
                    reopened = CharacterAgentSessionStore(database_path=database_path)
                    try:
                        with patch.object(rt, "_session_store", reopened):
                            assert read().model_dump(mode="json") == draft["composite_plan"]
                    finally:
                        reopened.close()
                    with patch("app.character_agent.runtime.runtime_loop.time",
                               return_value=proposal_receipt["proposal"]["expires_at"]):
                        rejects("deep_composite_proposal_expired")
                    rejects("deep_composite_receipt_missing", child_key="uncommitted")
                    rejects("deep_composite_receipt_missing", actor_id="char_b")
                    rejects("deep_composite_choice_missing", action_id="action:unknown")
                    for projection, tick, generation, reason in (
                        (_projection().model_copy(update={"runtime_id": "other"}), 21, 0,
                         "composite_action_runtime_mismatch"),
                        (_projection().model_copy(update={"revision": "capabilities:8"}), 21, 0,
                         "composite_action_capability_revision_stale"),
                        (_projection(), 90, 0, "composite_action_expired"),
                        (_projection(), 21, 1, "composite_action_cancelled"),
                    ):
                        rt.set_action_capability_reader(
                            lambda actor_id: (projection, tick, generation)
                        )
                        rejects(reason)
                    assert rt._session_store.event_count("char_a") == event_count
                    assert rt._session_store.read_receipt(
                        "char_a", kind="cognition_deep_proposal", key=key,
                    ) == proposal_receipt

                await asyncio.wrap_future(main.runtime_execution.submit(review_choices))
            job_id = proposal_receipt["deep_proposal"]["job_id"]
            assert proposal_receipt["proposal"]["model_ref"] == "shared-model"
            tool_results = proposal_receipt["round_history"][0]["tool_results"]
            assert [result["call_id"] for result in tool_results] == ["read-trigger", "read-settlement", "read-goal-history"]
            assert tool_results[1]["evidence_refs"] == ["failure:0"]
            assert tool_results[1]["result"]["result_id"] == "failure:0"
            assert tool_results[1]["result"]["settlement_status"] == "rejected"
            assert isinstance(tool_results[2]["result"], list)
            assert proposal_receipt["round_history"][-1]["model_evidence"]["actual_model_ref"] == "shared-model"
            speech_draft = proposal_receipt["proposal"]["interpretation"]["share_info_draft"]
            assert speech_draft["producer"] == "deep_model"
            assert speech_draft["producer_task_ref"] == "deep-proposal:production"
            assert speech_draft["model_ref"] == "shared-model"

            def consume_deep_speech_through_l4():
                interpretation, interpretation_ref = rt._latest_committed_interpretation("char_a")
                assert interpretation_ref
                assert interpretation.share_info_draft.producer == "deep_model"
                evidence_ref = interpretation.share_info_draft.evidence_refs[0]
                snapshot = rt._get_snapshot_for_observatory("char_a", 200).model_copy(update={
                    "visible_target_sources": {
                        "char_b": [evidence_ref],
                        "character:char_b": [evidence_ref],
                    },
                })
                decision = CharacterIntentDecision(
                    actor_id="char_a", selected_intent="share_info", persona_passed=True,
                    logic_passed=True, gain_loss_passed=True, rationale="Share the retained analysis.",
                    semantic_action_id="action:speak", target_refs=["character:char_b"],
                )
                handle, activation_receipt = rt.begin_actor_activation(
                    "char_a", active_dialogue_decision(), producer_ts=200,
                )
                assert handle is not None, activation_receipt
                try:
                    turn_context = CharacterTurnContext.begin(
                        actor_id="char_a", source_event_ref="speech-after-deep:input",
                        producer_ts=200, causation_id="speech-after-deep:cause",
                        correlation_id="speech-after-deep:correlation",
                        input_revision_vector={"l1_input": 200},
                        memory_revision_vector={"memory": 0},
                        policy_revision="policy:test", snapshot_revision=200,
                    )
                    validation = rt._share_info_validation(
                        snapshot, interpretation, decision, turn_context,
                    )
                    assert validation["proposal"] is not None, validation
                    assert validation["proposal"].producer == "deep_model", validation["proposal"]
                    assert validation["proposal"].task_ref == "deep-proposal:production", validation["proposal"]
                    assert validation["speech_lease"] is not None, validation
                    contract = rt._l4_executor.build_execution_contract(
                        snapshot, interpretation, decision, turn_context,
                        share_info_proposal=validation["proposal"],
                        available_source_refs=validation["available_source_refs"],
                        available_recipient_relevance_refs=validation[
                            "available_recipient_relevance_refs"
                        ],
                        now_monotonic=validation["now_monotonic"],
                        speech_lease=validation["speech_lease"],
                    )
                    speech_state = contract.allowed_realization_hints["presentation"]["speech_state"]
                    assert speech_state["utterance_request"] == "我怀疑The route remains blocked.。"
                    assert contract.speech_lease is not None, contract.model_dump(mode="json")
                finally:
                    rt.finish_actor_activation(handle, reason="completed")

            await asyncio.wrap_future(main.runtime_execution.submit(consume_deep_speech_through_l4))
            reservation = await asyncio.wrap_future(main.runtime_execution.submit(
                lambda: attention_owner.read_reservation("char_a", job_id)
            ))
            assert reservation["test_only"] is False
            assert reservation["status"] == "completed"
            assert reservation["work_receipt_ref"] == f"{key}/progress:{progress.revision}"
            reopened = CharacterAgentSessionStore(database_path=database_path)
            try:
                assert reopened.read_receipt("char_a", kind="cognition_goal_terminal", key=key) == terminal
                assert reopened.read_receipt("char_a", kind="cognition_deep_proposal", key=key) == proposal_receipt
                assert reopened.event_count("char_a") == event_count
                assert reopened.read_cognition_progress(key)["status"] == "completed"
                trigger = source["payload"]["goal_proposal_trigger"]
                delegation_key = admissions.goal_delegation_key(
                    goal_revision=trigger["goal_revision"], evidence_refs=trigger["evidence_refs"],
                    source_event_id=source["event_id"],
                )
                assert reopened.read_receipt(
                    "char_a", kind="cognition_goal_delegation", key=delegation_key,
                ) == {"admission_key": key}
                reopened_attention = AttentionLedgerOwner(store=reopened)
                assert reopened_attention.read_reservation("char_a", job_id)["status"] == "completed"
            finally:
                reopened.close()

asyncio.run(run())
'''
    env = child_environment()
    if scenario == "expired_before_dispatch":
        env["CHARACTER_SLOW_GOAL_TTL_SECONDS"] = "30"
    script = tmp_path / "verify_deep_proposal.py"
    script.write_text(code, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(script), str(tmp_path), scenario],
        cwd=Path(__file__).resolve().parents[2],
        env=env, capture_output=True, text=True, encoding="utf-8", timeout=40,
    )
    assert result.returncode == 0, result.stderr[-2500:]
