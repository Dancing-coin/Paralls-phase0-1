from pathlib import Path
import json
import sys
from types import SimpleNamespace

import pytest


VERIFICATION_ROOT = Path(__file__).resolve().parents[1]
if str(VERIFICATION_ROOT) not in sys.path:
    sys.path.insert(0, str(VERIFICATION_ROOT))

import verify_harness_embodied_task as verifier


def test_harness_embodied_task_verifier_declares_real_chain_results() -> None:
    source = (
        Path(__file__).resolve().parents[1] / "verify_harness_embodied_task.py"
    ).read_text(encoding="utf-8")
    assert "overall_harness_embodied_task_passed" in source
    assert '"real_session_authority"' in source
    assert '"failure_and_recovery"' in source
    assert '"capability_and_redaction"' in source
    assert '"godot_projection_evidence"' in source


def test_harness_embodied_task_verifier_isolates_persistent_character_agent_state() -> None:
    source = (
        Path(__file__).resolve().parents[1] / "verify_harness_embodied_task.py"
    ).read_text(encoding="utf-8")
    assert "verification_env" in source
    assert '"PARALLS_HEAVENLY_GRAPH_PATH": ":memory:"' in source
    assert "env=verification_env" in source


def test_harness_embodied_task_keeps_pytest_evidence_when_godot_probe_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    output = tmp_path / "verification"
    output.mkdir()
    results = iter((SimpleNamespace(returncode=0), SimpleNamespace(returncode=1)))
    monkeypatch.setattr(verifier, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(verifier, "verification_dir", lambda _root: output)
    monkeypatch.setattr(verifier, "resolve_python_exe", lambda _requested: "python")
    monkeypatch.setattr(verifier, "resolve_godot_exe", lambda _requested: "godot")
    monkeypatch.setattr(verifier, "run_command", lambda *_args, **_kwargs: next(results))
    monkeypatch.setattr(
        sys,
        "argv",
        ["verify_harness_embodied_task.py", "--godot-exe", "godot", "--python-exe", "python"],
    )

    assert verifier.main() == 1

    report = json.loads((output / "harness-embodied-task-report.json").read_text(encoding="utf-8"))
    results_by_id = {result["id"]: result for result in report["results"]}
    assert results_by_id["real_session_authority"]["status"] == "proved"
    assert results_by_id["failure_and_recovery"]["status"] == "proved"
    assert results_by_id["capability_and_redaction"]["status"] == "proved"
    assert results_by_id["godot_projection_evidence"]["status"] == "missing"
    assert results_by_id["focused_pytest"]["status"] == "proved"
