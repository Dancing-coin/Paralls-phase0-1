"""Compare serial and parallel contract verification and exercise fail-fast cleanup."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic

from accept_test_phase2 import ROOT, run


def contract(directory):
    results = []
    for workers in (1, 4):
        export = directory / str(workers)
        start = monotonic()
        run(ROOT / "scripts/verification/harness.py", "--suite", "contract", "--parallel", str(workers),
            "--export-evidence", export)
        elapsed = monotonic() - start
        report = json.loads((export / "harness-run-report.json").read_text(encoding="utf-8"))
        assert report["parallel_workers"] == workers
        assert report["overall_harness_passed"] and report["cleanup_status"] == "passed"
        outcomes = [{key: row[key] for key in ("profile", "status", "exit_code", "failed_checks", "failure_kind")}
                    for row in report["profiles"]]
        results.append((elapsed, outcomes))
    (serial, baseline), (parallel, actual) = results
    assert actual == baseline
    print(f"Contract suite: {serial:.2f}s serial, {parallel:.2f}s parallel ({parallel / serial:.1%})")
    return parallel / serial


def fail_fast(directory):
    project = directory / "fixture"
    configs = project / ".harness/profiles"
    configs.mkdir(parents=True)
    for name, code in {
        "fail": "import time; time.sleep(1); raise SystemExit(7)",
        "slow": "import time; time.sleep(30)",
        "godot": "raise SystemExit(99)",
        "boundaries": (
            "import subprocess,sys,time; "
            "subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']); "
            "time.sleep(30)"
        ),
    }.items():
        (project / f"{name}.py").write_text(code, encoding="utf-8")
        (configs / f"{name}.json").write_text(json.dumps({
            "schema_version": 1, "name": name, "script": f"{name}.py",
            "parallel_safe": name != "godot", "requires_godot": name == "godot",
        }), encoding="utf-8")
    (project / ".harness/suites.json").write_text(json.dumps({
        "schema_version": 1, "suites": {"probes": ["fail", "slow", "godot", "boundaries"]},
    }), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    subprocess.run(["git", "add", "."], cwd=project, check=True)
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "-qm", "fixture"], cwd=project, check=True)
    launcher = project / "run.py"
    launcher.write_text(
        "import sys\nfrom pathlib import Path\n"
        + f"sys.path.insert(0, {str(ROOT / 'scripts/verification')!r})\n"
        + "import harness\nharness.repo_root=lambda:Path(__file__).resolve().parent\n"
        + "if __name__ == '__main__': raise SystemExit(harness.main())\n",
        encoding="utf-8",
    )
    export = directory / "fail-fast"
    start = monotonic()
    result = subprocess.run([sys.executable, str(launcher), "--suite", "probes", "--parallel", "2",
                             "--export-evidence", str(export)], cwd=project, timeout=15)
    elapsed = monotonic() - start
    report = json.loads((export / "harness-run-report.json").read_text(encoding="utf-8"))
    assert result.returncode == 1 and report["profiles"][0]["exit_code"] == 7
    assert report["not_executed"] == ["slow", "godot", "boundaries"]
    assert report["cleanup_status"] == "passed"
    assert elapsed < 10
    print(f"Fail-fast: {elapsed:.2f}s")


if __name__ == "__main__":
    print(run("-m", "pytest", "-q",
              "scripts/verification/tests/test_harness_execution.py::"
              "test_boundaries_runs_in_coordinator_while_other_profiles_run_in_workers",
              "scripts/verification/tests/test_harness_execution.py::"
              "test_interrupting_coordinator_cancels_worker_profiles").strip(), flush=True)
    print(run(ROOT / "scripts/verification/check_test_isolation.py").strip(), flush=True)
    with TemporaryDirectory(prefix="paralls-phase3-") as tmp:
        directory = Path(tmp)
        fail_fast(directory)
        ratios = [contract(directory / str(trial)) for trial in range(3)]
        ratio = median(ratios)
        print(f"Median parallel/serial ratio: {ratio:.1%}")
    assert ratio <= 0.4, f"Parallel contract suite exceeded 40% of serial time: {ratio:.1%}"
    print("Phase 3 acceptance passed")
