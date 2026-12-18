from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verify_model_provider_readiness as verifier
from common import verification_dir
from run_context import attempt_scope, run_scope


@pytest.mark.parametrize("use_attempt", [False, True])
def test_verifier_writes_reports_in_current_run_scope(tmp_path, monkeypatch, use_attempt):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(verifier, "PROJECT_ROOT", project)
    report = verifier.build_model_provider_readiness_report(env={})
    monkeypatch.setattr(verifier, "build_model_provider_readiness_report", lambda: report)

    with run_scope(project) as run:
        if use_attempt:
            with attempt_scope(run, "model-provider-readiness", 1) as output:
                assert verifier.main() == 0
        else:
            output = verification_dir(project)
            assert verifier.main() == 0

        json_path = output / "model-provider-readiness-report.json"
        markdown_path = output / "model-provider-readiness-report.md"
        assert json.loads(json_path.read_text(encoding="utf-8")) == report.to_dict()
        assert markdown_path.read_text(encoding="utf-8").startswith("# Model Provider Readiness Report")
        assert not (project / ".harness").exists()

    assert not run.evidence_root.exists()
