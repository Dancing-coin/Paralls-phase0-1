import asyncio
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic

import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.models.attention import AttentionResourcePolicy
from app.character_agent.planning.l3_planner import CharacterAgentL3Service
from app.character_agent.services.attention_ledger import AttentionLedgerOwner
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.services.dialogue_continuation import DialogueProviderSlots
from app.services.cognition_wait import finish_cognition_wait
from scripts.verification.population_godot_runner import child_environment
from test_cognition_completion_revision import perceived, runtime


@pytest.mark.parametrize("scenario", ["complete", "restart", "cancel", "provider_error", "wait", "wait_replay", "lost_activation"])
def test_laya_choice_is_charged_only_against_the_original_durable_work(tmp_path, monkeypatch, scenario):
    endpoint = "http://127.0.0.1:1"
    monkeypatch.setenv("CHARACTER_LAYA_ENDPOINT", endpoint)
    monkeypatch.delenv("CHARACTER_LAYA_INPUT_MAX_LEN", raising=False)
    provider = LayaSystemOneProvider(
        endpoint=endpoint,
        option_tokenizer=lambda text: [0] * len(text.split()),
        tokenizer_sha256="sha256:test-tokenizer",
    )
    monkeypatch.setattr(provider, "_post", lambda _payload: {
        "answers": {"choice": {"choice": "observe"}},
        "usage": {"input_tokens": 10, "output_tokens": 0, "state_tokens": 8,
                  "state_tokens_dropped": 0, "truncated": False, "truncated_questions": []},
    })
    database = tmp_path / "session.db"
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=database))
    rt._l3 = CharacterAgentL3Service(gateway=CharacterModelGateway())
    try:
        store = rt._session_store
        ledger = AttentionLedgerOwner(
            store=store,
            resource_policy=AttentionResourcePolicy(
                policy_revision="trial", capacity=8, max_concurrent_tasks=2, recovery_units_per_minute=1,
            ),
            work_receipt_validator=lambda actor, job, ref: (
                ref == f"laya-work:{job}" and store.read_receipt(actor, kind="cognition_laya_work", key=job) is not None
            ),
        )
        rt.set_perceived_laya_attention(ledger, profile_revision="trial-profile")
        activation = (dict(activation_lock_ref="activation:before-restart", activation_token="token",
                           activation_is_current=lambda _ref, _token: True)
                      if scenario == "lost_activation" else {})
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event", payload=perceived(ts=300), parallel_decision=True,
            deadline_monotonic=monotonic() + 60, **activation,
        )
        job = advance.next_job
        if scenario in {"wait", "wait_replay"}:
            if scenario == "wait_replay":
                assert rt.prepare_perceived_laya_attention(job) is None
                paid_output = provider.complete(json.loads(job.request_json))
                rt._finish_perceived_laya_work(rt._pending_cognition["char_a"], job, paid_output)
            calls = []
            def complete(request_json):
                calls.append(request_json)
                return provider.complete(json.loads(request_json))
            monkeypatch.setattr(rt._l3._gateway, "complete_prepared_request", complete)
            slots = DialogueProviderSlots()
            async def owner_call(command):
                return command()
            try:
                decision = asyncio.run(finish_cognition_wait(
                    runtime=rt, advance=advance, owner_call=owner_call, slots=slots,
                ))
            finally:
                slots._executor.shutdown(wait=True)
            assert decision.status == "completed" and decision.result == []
            assert len(calls) == (0 if scenario == "wait_replay" else 1)
            assert ledger.read_reservation("char_a", job.job_id)["status"] == "completed"
            return

        assert rt.prepare_perceived_laya_attention(job) is None
        reservation = ledger.read_reservation("char_a", job.job_id)
        assert reservation["task_class"] == "laya_choice"
        assert reservation["status"] == "admitted"
        if scenario == "lost_activation":
            rt.close()
            rt = runtime(session_store=CharacterAgentSessionStore(database_path=database))
            store = rt._session_store
            ledger = AttentionLedgerOwner(store=store, resource_policy=ledger.resource_policy)
            rt.set_perceived_laya_attention(ledger, profile_revision="trial-profile")
            [admission] = rt.pending_cognition_input_admissions()
            save_receipt = store.save_receipt

            def fail_terminal_write(actor_id, *, kind, key, receipt):
                if kind == "cognition_turn_terminal":
                    raise RuntimeError("terminal receipt write failed")
                return save_receipt(actor_id, kind=kind, key=key, receipt=receipt)

            with monkeypatch.context() as patch:
                patch.setattr(store, "save_receipt", fail_terminal_write)
                with pytest.raises(RuntimeError, match="terminal receipt write failed"):
                    rt.resume_admitted_cognition_input(admission)
            assert ledger.read_reservation(job.actor_id, job.job_id) == reservation

            assert rt.resume_admitted_cognition_input(admission).reason == "activation_invalid"
            released = ledger.read_reservation(job.actor_id, job.job_id)
            assert released["status"] == "stale"
            assert released["spent_cost"] is None
            assert released["released_cost"] == reservation["reserved_cost"]
            assert store.read_receipt(job.actor_id, kind="cognition_laya_work", key=job.job_id) is None
            assert rt.resume_admitted_cognition_input(admission).reason == "input_already_terminal"
            assert ledger.read_reservation(job.actor_id, job.job_id) == released
            return

        output = provider.complete(json.loads(job.request_json))
        if scenario in {"cancel", "provider_error"}:
            if scenario == "cancel":
                rt.cancel_cognition_turn(job.turn_id)
                assert rt.commit_cognition_result(job, output=output).status == "zero_write"
            else:
                rt.commit_cognition_result(job, error=ValueError("provider failure"))
            ended = ledger.read_reservation("char_a", job.job_id)
            assert ended["status"] == ("cancelled" if scenario == "cancel" else "failed")
            assert ended["spent_cost"] is None
            assert ended["released_cost"] == reservation["reserved_cost"]
            assert store.read_receipt("char_a", kind="cognition_laya_work", key=job.job_id) is None
            return

        if scenario == "restart":
            rt._finish_perceived_laya_work(rt._pending_cognition["char_a"], job, output)
            rt.close()
            rt = runtime(session_store=CharacterAgentSessionStore(database_path=database))
            rt._l3 = CharacterAgentL3Service(gateway=CharacterModelGateway())
            store = rt._session_store
            ledger = AttentionLedgerOwner(store=store, resource_policy=ledger.resource_policy)
            rt.set_perceived_laya_attention(ledger, profile_revision="trial-profile")
            [admission] = rt.pending_cognition_input_admissions()
            recovered = rt.resume_admitted_cognition_input(admission)
            job = recovered.next_job
            with pytest.raises(ValueError, match="cognition_laya_work_stale"):
                rt.prepare_perceived_laya_attention(job)
            rt.cancel_cognition_turn(job.turn_id, reason="stale_context")
            paid = ledger.read_reservation("char_a", job.job_id)
            assert paid["status"] == "completed" and paid["spent_cost"] == reservation["reserved_cost"]
            assert store.read_receipt("char_a", kind="cognition_laya_work", key=job.job_id)["output"] == output
            return

        decision = rt.commit_cognition_result(job, output=output)
        assert decision.result == []
        work = store.read_receipt("char_a", kind="cognition_laya_work", key=job.job_id)
        assert work["output"]["selected_intent"] == "observe"
        settled = ledger.read_reservation("char_a", job.job_id)
        assert settled["status"] == "completed"
        assert settled["spent_cost"] == reservation["reserved_cost"]
        assert rt.commit_cognition_result(job, output=output).replayed
        assert ledger.read_reservation("char_a", job.job_id) == settled
    finally:
        rt.close()
    reopened = CharacterAgentSessionStore(database_path=database)
    try:
        assert reopened.read_receipt("char_a", kind="cognition_laya_work", key=job.job_id) == work
        assert AttentionLedgerOwner(store=reopened).read_reservation("char_a", job.job_id) == settled
    finally:
        reopened.close()



def test_main_wires_laya_work_to_the_shared_attention_owner(tmp_path):
    (tmp_path / "roster.json").write_text(json.dumps({"actor_ids": [
        "char_a", "char_b", "char_c", *[f"resident_{i:05d}" for i in range(97)],
    ]}), encoding="utf-8")
    code = """
import asyncio
import json
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from scripts.verification.population_mixed_backend import configure

sys.path.insert(0, "backend/tests")
from test_cognition_completion_revision import perceived
from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.services.cognition_wait import finish_cognition_wait


async def run():
    with ExitStack() as stack:
        main, _, _ = configure(Path(sys.argv[1]), stack, mode="one_x", provider_mode="local_probe")
        assert not main.settings.character_attention_durable_laya_enabled
        main.settings = main.settings.model_copy(update={"character_attention_durable_laya_enabled": True})
        stack.enter_context(patch.object(main, "start_population_runtime", lambda: None))
        async with main.component_app.router.lifespan_context(main.component_app):
            rt = main.character_agent_runtime
            ledger = main._character_cognition_driver.coordinator.attention_owner
            provider = LayaSystemOneProvider(
                endpoint="http://127.0.0.1:1",
                option_tokenizer=lambda text: [0] * len(text.split()),
                tokenizer_sha256="sha256:test-tokenizer",
            )
            stack.enter_context(patch.object(provider, "_post", lambda _payload: {
                "answers": {"choice": {"choice": "observe"}},
                "usage": {"input_tokens": 10, "output_tokens": 0, "state_tokens": 8,
                          "state_tokens_dropped": 0, "truncated": False, "truncated_questions": []},
            }))

            async def owner_call(command):
                return await asyncio.wrap_future(main.runtime_execution.submit(command))

            def prepare():
                stack.enter_context(patch.object(rt._l3._gateway._router, "resolve_route",
                    lambda route_override=None: {"route_mode": "test", "provider_kind": "laya"}))
                stack.enter_context(patch.object(rt._l3._gateway, "complete_prepared_request",
                    lambda request: provider.complete(json.loads(request))))
                return rt.prepare_cognition_job(
                    source_kind="ingest_character_perceived_event", payload=perceived(ts=300),
                    parallel_decision=True,
                )

            advance = await owner_call(prepare)
            assert advance.status == "pending", advance
            job = advance.next_job
            result = await finish_cognition_wait(runtime=rt, advance=advance, owner_call=owner_call,
                                                 slots=main._dialogue_provider_slots)
            assert result.status == "completed", result
            reservation = await owner_call(lambda: ledger.read_reservation(job.actor_id, job.job_id))
            assert reservation["status"] == "completed", reservation
            assert reservation["work_receipt_ref"] == f"laya-work:{job.job_id}"
            assert reservation["spent_cost"] == reservation["reserved_cost"]


asyncio.run(run())
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)], cwd=Path(__file__).resolve().parents[2],
        env=child_environment(), capture_output=True, text=True, encoding="utf-8", timeout=35,
    )
    assert result.returncode == 0, result.stderr
