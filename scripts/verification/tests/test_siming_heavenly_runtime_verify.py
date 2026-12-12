from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verify_siming_heavenly_runtime as verifier  # noqa: E402

from verify_siming_heavenly_runtime import (  # noqa: E402
    LiveEvidence,
    PreflightResult,
    _collect_result_ids,
    evaluate_live_evidence,
    live_preflight,
)


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def test_live_probe_enrolls_authorized_connection(monkeypatch):
    calls = []
    monkeypatch.setattr(verifier, 'request_enrollment', lambda **kwargs: calls.append(kwargs) or 'enrollment')
    monkeypatch.setattr(verifier, 'GameplayMirrorGodotLaunchHandoff',
        lambda *, enrollment: type('Handoff', (), {'child_environment': lambda self: {'credential': enrollment}})())
    assert verifier._probe_enrollment_env() == {'credential': 'enrollment'}
    assert calls[0]['launch_profile_ref'] == 'siming-heavenly-runtime'


def test_restart_enrollment_is_written_for_the_probe(tmp_path, monkeypatch):
    monkeypatch.setattr(verifier, '_probe_enrollment_env', lambda: {
        'PARALLS_GAMEPLAY_MIRROR_ENROLLMENT_JSON': '{"credential":"fresh"}'})
    path = tmp_path / 'restart-enrollment.json'
    verifier._write_restart_enrollment(path)
    assert json.loads(path.read_text(encoding='utf-8')) == {'credential': 'fresh'}


def valid_live_evidence(tmp_path: Path) -> LiveEvidence:
    captures = []
    for name in (
        "siming-heavenly-before-destruction.png",
        "siming-heavenly-after-destruction.png",
        "siming-heavenly-char-b-reaction.png",
    ):
        path = tmp_path / name
        path.write_bytes(b"\x89PNG\r\n\x1a\nmeaningful")
        captures.append(path)
    return LiveEvidence(
        result_ids={
            "preflight_live_ready",
            "authority_removed_from_surface",
            "godot_object_disappeared",
            "char_b_observed",
            "char_b_restart_recalled",
            "cross_actor_isolated",
            "summary_free_context_rebuilt",
            "n3_divergence",
            "n4_terminal",
            "n5_unreachable",
            "o2_to_o6",
            "online_private_confrontation",
            "validator_accepted",
            "resource_signature_recorded",
            "single_dispatch",
            "char_b_visible_reaction",
            "outcome_written_back",
        },
        before_capture=captures[0],
        after_capture=captures[1],
        reaction_capture=captures[2],
        provider_audit={
            "provider": "openai_responses",
            "route_id": "primary",
            "model": "gpt-5.4-mini",
            "request_id": "req_live_123",
        },
        graph_payload={
            "node_ids": ["N3", "N4", "N5", "O2", "O6"],
            "char_b": {"Event": True, "Observation": True},
        },
    )


def test_preflight_rejects_disabled_or_fake_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHARACTER_MODEL_PROVIDER_KIND", "local")
    monkeypatch.setenv("SIMING_LLM_MODE", "disabled")
    result = live_preflight(project_root())
    assert result.ok is False
    assert "online_siming_llm_required" in result.reasons


def test_missing_online_configuration_is_recorded_as_passed_but_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verifier, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(verifier, "verification_dir", lambda _root: tmp_path)
    monkeypatch.setattr(verifier, "live_preflight", lambda *_args: PreflightResult(
        False, ("siming_heavenly_mode_active_required", "online_api_key_required"),
        {"godot_exe_present": True, "sqlite_parent_writable": True},
    ))
    monkeypatch.setattr(sys, "argv", ["verify_siming_heavenly_runtime.py"])

    assert verifier.main() == 0
    report = json.loads((tmp_path / "siming-heavenly-runtime-report.json").read_text(encoding="utf-8"))
    assert report["overall_siming_heavenly_runtime_passed"] is True
    assert report["skipped"] is True
    assert report["skip_reasons"] == ["siming_heavenly_mode_active_required", "online_api_key_required"]


def test_non_online_preflight_blocker_is_not_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verifier, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(verifier, "verification_dir", lambda _root: tmp_path)
    monkeypatch.setattr(verifier, "live_preflight", lambda *_args: PreflightResult(
        False, ("sqlite_parent_not_writable",), {"godot_exe_present": True},
    ))
    monkeypatch.setattr(sys, "argv", ["verify_siming_heavenly_runtime.py"])

    assert verifier.main() == 1
    report = json.loads((tmp_path / "siming-heavenly-runtime-report.json").read_text(encoding="utf-8"))
    assert report["overall_siming_heavenly_runtime_passed"] is False
    assert report.get("skipped") is not True


def test_preflight_rejects_route_configuration_without_an_enabled_online_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SIMING_LLM_MODE", "http")
    monkeypatch.setenv("SIMING_LLM_ROUTES_JSON", '[{"route_id":"disabled","provider":"disabled","enabled":false}]')

    result = live_preflight(project_root())

    assert result.ok is False
    assert "online_http_route_required" in result.reasons


def test_report_requires_all_three_nonblank_captures(tmp_path: Path) -> None:
    evidence = valid_live_evidence(tmp_path)
    evidence.reaction_capture.unlink()
    assert evaluate_live_evidence(evidence).overall is False


def test_live_profile_uses_real_rendering_for_meaningful_captures() -> None:
    source = (project_root() / "scripts" / "verification" / "verify_siming_heavenly_runtime.py").read_text(
        encoding="utf-8"
    )

    assert '"--headless"' not in source
    assert '"--render-thread", "safe"' in source
    assert '"--rendering-method", "gl_compatibility"' in source


def test_live_profile_passes_online_character_model_configuration() -> None:
    source = (project_root() / "scripts" / "verification" / "verify_siming_heavenly_runtime.py").read_text(
        encoding="utf-8"
    )

    assert '"CHARACTER_MODEL_PROVIDER_KIND": "deepseek"' in source
    assert '"CHARACTER_MODEL_API_KEY": _effective_siming_config()["api_key"]' in source
    assert '"CHARACTER_MODEL_REQUIRE_ONLINE": "1"' in source
    assert '"CHARACTER_GRAPH_REQUIRE_CONTINUITY": "1"' in source
    assert '"CHARACTER_MODEL_ENDPOINT": _effective_siming_config()["endpoint"]' in source
    assert '"CHARACTER_MODEL_ROUTE_OVERRIDE": "local_only"' in source
    assert '"SIMING_LLM_ADVISORY_DISABLED": "1"' in source
    assert '"SIMING_LLM_ADVISORY_DISABLED": ""' in source
    assert source.index('_ensure_live_backend(root, python_exe, runtime_env)') < source.index(
        '_ensure_live_backend(root, python_exe, online_character_env)'
    )
    assert 'for suffix in ("", "-wal", "-shm", "-journal")' in source


def test_live_verifier_checks_durable_restart_boundary_before_stopping_backend() -> None:
    source = (project_root() / "scripts" / "verification" / "verify_siming_heavenly_runtime.py").read_text(
        encoding="utf-8"
    )

    assert source.index("_wait_for_restart_boundary(db_path)") < source.index(
        "stop_backend(backend_process)"
    )
    assert '"siming_heavenly_restart_ready", 900' in source
    assert '"siming_heavenly_godot_complete", 900' in source


def test_godot_probe_waits_for_staging_ack_with_runtime_timeout() -> None:
    source = (project_root() / "scripts" / "verification" / "SimingHeavenlyRuntimeProbe.gd").read_text(
        encoding="utf-8"
    )

    assert '_wait_until(Callable(self, "_staging_ack_backend_ready"), RUNTIME_EVENT_TIMEOUT_MS)' in source
    assert '_wait_until(Callable(self, "_staging_ack_backend_ready"), _controller.autotest_request_timeout_ms)' not in source


def test_wait_marker_stops_when_godot_emits_a_terminal_failure(tmp_path: Path) -> None:
    process, lines = verifier._start_logged_process(
        [
            sys.executable,
            "-c",
            "import time; print('siming_heavenly_staging_request_timeout', flush=True); time.sleep(1)",
        ],
        tmp_path,
        tmp_path / "godot.log",
        {},
    )
    started = time.monotonic()
    try:
        reached_success = verifier._wait_marker(
            process, lines, "siming_heavenly_restart_ready", 0.7
        )
    finally:
        process.terminate()
        process.wait(timeout=2)

    assert reached_success is False
    assert time.monotonic() - started < 0.35


def test_wait_marker_classifies_provider_unavailability_without_waiting_for_timeout(tmp_path: Path) -> None:
    process, lines = verifier._start_logged_process(
        [
            sys.executable,
            "-c",
            "import time; print('siming_heavenly_staging_provider_unavailable_failed', flush=True); time.sleep(1)",
        ],
        tmp_path,
        tmp_path / "godot.log",
        {},
    )
    failure: dict[str, str] = {}
    started = time.monotonic()
    try:
        reached_success = verifier._wait_marker(
            process,
            lines,
            "siming_heavenly_restart_ready",
            0.7,
            failure_state=failure,
        )
    finally:
        process.terminate()
        process.wait(timeout=2)

    assert reached_success is False
    assert time.monotonic() - started < 0.35
    assert failure == {
        "marker": "siming_heavenly_staging_provider_unavailable_failed",
        "stage": "staging_provider_unavailable",
        "reason": "failed",
    }


def test_wait_marker_preserves_provider_timeout_reason_from_structured_probe_failure(tmp_path: Path) -> None:
    process, lines = verifier._start_logged_process(
        [
            sys.executable,
            "-c",
            "import json, time; print('siming_heavenly_runtime_failure:' + json.dumps({'marker': 'siming_heavenly_staging_provider_unavailable_failed', 'provider_reason': 'llm_unavailable:SimingLlmProviderTimeout'}), flush=True); time.sleep(1)",
        ],
        tmp_path,
        tmp_path / "godot.log",
        {},
    )
    failure: dict[str, str] = {}
    try:
        reached_success = verifier._wait_marker(
            process,
            lines,
            "siming_heavenly_restart_ready",
            0.7,
            failure_state=failure,
        )
    finally:
        process.terminate()
        process.wait(timeout=2)

    assert reached_success is False
    assert failure == {
        "marker": "siming_heavenly_staging_provider_unavailable_failed",
        "stage": "staging_provider_unavailable",
        "reason": "failed",
        "provider_reason": "llm_unavailable:SimingLlmProviderTimeout",
    }


def test_wait_marker_ignores_normal_probe_progress_markers(tmp_path: Path) -> None:
    process, lines = verifier._start_logged_process(
        [
            sys.executable,
            "-c",
            "print('siming_heavenly_probe_started', flush=True); print('siming_heavenly_restart_ready', flush=True)",
        ],
        tmp_path,
        tmp_path / "godot.log",
        {},
    )
    try:
        assert verifier._wait_marker(
            process, lines, "siming_heavenly_restart_ready", 0.7
        ) is True
    finally:
        process.wait(timeout=2)


def test_runtime_failure_report_preserves_terminal_marker_and_stage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verifier, "verification_dir", lambda _root: tmp_path)

    assert verifier._write_report(
        tmp_path,
        None,
        PreflightResult(ok=True),
        "siming_heavenly_staging_request_timeout",
    ) == 1

    report = json.loads((tmp_path / "siming-heavenly-runtime-report.json").read_text(encoding="utf-8"))
    assert report["overall_siming_heavenly_runtime_passed"] is False
    assert report["runtime_failure"] == {
        "marker": "siming_heavenly_staging_request_timeout",
        "stage": "staging_request",
        "reason": "timeout",
    }


def test_runtime_failure_report_preserves_provider_timeout_reason(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verifier, "verification_dir", lambda _root: tmp_path)

    assert verifier._write_report(
        tmp_path,
        None,
        PreflightResult(ok=True),
        {
            "marker": "siming_heavenly_staging_provider_unavailable_failed",
            "stage": "staging_provider_unavailable",
            "reason": "failed",
            "provider_reason": "llm_unavailable:SimingLlmProviderTimeout",
        },
    ) == 1

    report = json.loads((tmp_path / "siming-heavenly-runtime-report.json").read_text(encoding="utf-8"))
    assert report["runtime_failure"] == {
        "marker": "siming_heavenly_staging_provider_unavailable_failed",
        "stage": "staging_provider_unavailable",
        "reason": "failed",
        "provider_reason": "llm_unavailable:SimingLlmProviderTimeout",
    }


def test_probe_derives_observation_and_ack_scope_from_authority_payload() -> None:
    source = (project_root() / "scripts" / "verification" / "SimingHeavenlyRuntimeProbe.gd").read_text(
        encoding="utf-8"
    )

    assert "_authority_scope = _scope_from_payload(payload)" in source
    assert "_apply_authority_scope(emitter)" in source
    assert '"room_id": str(_staging_request["room_id"])' in source
    assert '"scene_id": "room_demo"' not in source
    assert '"room_id": "room_demo"' not in source


def test_probe_stops_on_a_real_heavenly_provider_failure() -> None:
    source = (project_root() / "scripts" / "verification" / "SimingHeavenlyRuntimeProbe.gd").read_text(
        encoding="utf-8"
    )

    assert "bus.siming_debug_event_received.connect(_on_siming_debug_event_received)" in source
    assert 'payload.get("no_action_reason", "")' in source
    assert '"siming_heavenly_staging_provider_unavailable_failed"' in source
    assert '"siming_heavenly_runtime_failure:%s"' in source


def test_collect_result_ids_derives_phase_seven_proof_from_graph_semantics() -> None:
    correlation_id = "interact:live"

    def artifact(
        node_id: str,
        node_type: str,
        attributes: dict[str, object],
        *,
        owner_actor_id: str | None = None,
    ) -> dict[str, object]:
        return {
            "node_id": node_id,
            "node_type": node_type,
            "attributes": attributes,
            "provenance": {"correlation_id": correlation_id},
            "scope": {
                "graph_namespace": "actor_private" if owner_actor_id else "siming_heavenly",
                "owner_actor_id": owner_actor_id,
            },
        }

    graph_payload = {
        "artifacts": [
            artifact(
                "fact:letter:removed",
                "memory:world_fact",
                {
                    "world_anchor_id": "obj_letter",
                    "state_value": "removed_from_surface",
                    "authority_result_ref": "object_result:obj_letter:10",
                },
            ),
            artifact(
                "actor-memory:event:char_b:1",
                "actor_memory:event",
                {"record": {"actor_id": "char_b", "refs": ["object_result:obj_letter:10"]}},
                owner_actor_id="char_b",
            ),
            artifact(
                "actor-memory:observation:char_b:1",
                "actor_memory:observation",
                {
                    "record": {
                        "actor_id": "char_b",
                        "observed_entity_id": "obj_letter",
                        "refs": ["object_result:obj_letter:10"],
                    },
                },
                owner_actor_id="char_b",
            ),
            artifact(
                "runtime:N3:main",
                "runtime_story_node",
                {"blueprint_id": "N3", "lifecycle": "resolved", "outcome_semantic": "resolved_with_divergence"},
            ),
            artifact(
                "runtime:N4:main",
                "runtime_story_node",
                {"blueprint_id": "N4", "lifecycle": "aborted", "closure_reason": "closed_by_player_choice", "terminal": True},
            ),
            artifact(
                "runtime:N5:main",
                "runtime_story_node",
                {"blueprint_id": "N5", "reachability": "unreachable_by_ledger"},
            ),
            artifact("obligation:O2", "memory:storyline_obligation", {"entry_id": "obligation:O2", "lifecycle": "transformed"}),
            artifact("obligation:O6", "memory:storyline_obligation", {"entry_id": "obligation:O6", "lifecycle": "open"}),
            artifact(
                "adaptive_bridge_audit:private",
                "adaptive_bridge_audit",
                {
                    "proposal": {"pattern": "private_confrontation"},
                    "validation": {"accepted": True},
                },
            ),
            artifact(
                "story_staging:private",
                "memory:intervention_outcome",
                {"stage": "staging", "staging_status": "staged", "realization_signature": "resource-signature"},
            ),
            artifact(
                "heavenly_dispatch:private",
                "memory:intervention_outcome",
                {"stage": "dispatch"},
            ),
            artifact(
                "story_outcome:object_result:obj_letter:10",
                "memory:storyline_obligation",
                {
                    "entry_id": "story_outcome:object_result:obj_letter:10",
                    "record_type": "outcome_port",
                    "supporting_fact_refs": ["object_result:obj_letter:10"],
                },
            ),
        ],
    }

    result_ids = _collect_result_ids(
        "siming_heavenly_restart_ready\nsiming_heavenly_godot_complete",
        graph_payload,
        preflight_ready=True,
    )

    assert result_ids == {
        "preflight_live_ready",
        "authority_removed_from_surface",
        "godot_object_disappeared",
        "char_b_observed",
        "char_b_restart_recalled",
        "cross_actor_isolated",
        "summary_free_context_rebuilt",
        "n3_divergence",
        "n4_terminal",
        "n5_unreachable",
        "o2_to_o6",
        "online_private_confrontation",
        "validator_accepted",
        "resource_signature_recorded",
        "single_dispatch",
        "char_b_visible_reaction",
        "outcome_written_back",
    }


def test_restart_boundary_requires_durable_graph_chain_before_backend_stop() -> None:
    correlation_id = "interact:boundary"

    def artifact(
        node_id: str,
        node_type: str,
        attributes: dict[str, object],
        *,
        owner_actor_id: str | None = None,
    ) -> dict[str, object]:
        return {
            "node_id": node_id,
            "node_type": node_type,
            "attributes": attributes,
            "provenance": {"correlation_id": correlation_id},
            "scope": {
                "graph_namespace": "actor_private" if owner_actor_id else "siming_heavenly",
                "owner_actor_id": owner_actor_id,
            },
        }

    payload = {
        "artifacts": [
            artifact(
                "fact:letter:removed",
                "memory:world_fact",
                {
                    "world_anchor_id": "obj_letter",
                    "state_value": "removed_from_surface",
                    "authority_result_ref": "object_result:letter:1",
                },
            ),
            artifact(
                "event:char_b:1",
                "actor_memory:event",
                {"record": {"actor_id": "char_b", "refs": ["object_result:letter:1"]}},
                owner_actor_id="char_b",
            ),
            artifact(
                "observation:char_b:1",
                "actor_memory:observation",
                {
                    "record": {
                        "actor_id": "char_b",
                        "observed_entity_id": "obj_letter",
                        "refs": ["object_result:letter:1"],
                    }
                },
                owner_actor_id="char_b",
            ),
            artifact(
                "adaptive_bridge_audit:private",
                "adaptive_bridge_audit",
                {
                    "proposal": {"pattern": "private_confrontation"},
                    "validation": {"accepted": True},
                },
            ),
            artifact(
                "heavenly_proposal:private",
                "memory:intervention_outcome",
                {
                    "stage": "proposal",
                    "selected_node_ref": "runtime:bridge:private",
                    "staging_request": {"node_id": "runtime:bridge:private"},
                },
            ),
            artifact(
                "heavenly_selection:private",
                "memory:intervention_outcome",
                {"stage": "selection", "selected_node_ref": "runtime:bridge:private"},
            ),
            artifact(
                "heavenly_staging_ack:character",
                "memory:intervention_outcome",
                {
                    "stage": "staging_ack",
                    "staging_ack": {"source": "character", "accepted": True},
                },
            ),
            artifact(
                "heavenly_staging_ack:esm",
                "memory:intervention_outcome",
                {
                    "stage": "staging_ack",
                    "staging_ack": {"source": "esm", "accepted": True},
                },
            ),
        ]
    }
    for item in payload["artifacts"]:
        if item["node_id"] in {"event:char_b:1", "observation:char_b:1"}:
            item["provenance"]["correlation_id"] = "char_b:private:1"

    assert hasattr(verifier, "_restart_boundary_ready")
    if hasattr(verifier, "_restart_boundary_ready"):
        assert verifier._restart_boundary_ready(payload) is True
        payload["artifacts"] = [
            item
            for item in payload["artifacts"]
            if item["node_id"] != "heavenly_staging_ack:esm"
        ]
        assert verifier._restart_boundary_ready(payload) is False
