"""Acceptance for the incremental harness and exact pytest node selection."""
from __future__ import annotations

from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]


def run(*args: str | Path, cwd: Path = ROOT) -> str:
    result = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def quick_acceptance(directory: Path) -> None:
    db = directory / "cache.db"
    args = ("scripts/verification/harness.py", "--suite", "quick", "--use-cache", "--cache-db", db)
    run("scripts/verification/init_cache_db.py", "--cache-db", db)
    cold = run(*args, "--export-evidence", directory / "cold")
    start = monotonic()
    warm = run(*args, "--export-evidence", directory / "warm")
    elapsed = monotonic() - start
    assert "缓存命中 0 个" in cold and "所有测试已缓存" in warm
    for label, expected in (("cold", 0.0), ("warm", 1.0)):
        result = json.loads((directory / label / "harness-run-report.json").read_text(encoding="utf-8"))
        assert result["overall_harness_passed"] and result["profiles"][0]["cache_hit_rate"] == expected
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT last_result FROM test_cache").fetchall() == [("passed",)]
    print(f"Quick suite warm run: {elapsed:.2f}s")
    assert elapsed < 5, f"Warm run exceeded 5s: {elapsed:.2f}s"


def dependencies_acceptance(directory: Path) -> None:
    directory.mkdir()
    files = {
        ".gitignore": ".harness/\n__pycache__/\n.env\n",
        "backend/app/__init__.py": "",
        "backend/app/first.py": "VALUE = 1\n",
        "backend/app/models/__init__.py": "VALUE = 2\n",
        "backend/tests/test_first.py": "from app.first import VALUE\ndef test_first(): assert VALUE == 1\n",
        "backend/tests/test_source_file.py": (
            "from pathlib import Path\n"
            "def test_source_file(): assert 'VALUE' in Path('backend/app/models/__init__.py').read_text()\n"
        ),
        "backend/tests/helpers.py": "from app.models import VALUE\n",
        "backend/tests/test_second.py": "from helpers import VALUE\ndef test_second(): assert VALUE > 0\n",
    }
    for ref, source in files.items():
        path = directory / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(directory)], check=True)
    subprocess.run(["git", "-C", str(directory), "add", "."], check=True)
    run(ROOT / "scripts/verification/analyze_dependencies.py", "--root", directory)
    run(ROOT / "scripts/verification/analyze_dependencies.py", "--root", directory, "--verify")

    fixture = directory / ".harness" / "run.py"
    fixture.write_text("""
import sys
from pathlib import Path
import pytest
from cache_manager import TestCacheManager
from run_cached_pytest import IncrementalSelection

root = Path.cwd()
selection = IncrementalSelection(root, TestCacheManager(root / ".harness/cache.db"), "backend-contract")
status = selection.finish(pytest.main(["-q", "-p", "no:cacheprovider", "backend/tests"], plugins=[selection]))
assert status == 0 and selection.total == 3 and selection.skipped == int(sys.argv[1]), selection.metrics()
""", encoding="utf-8")
    env_file = directory / ".env"
    bootstrap = (
        "import runpy,sys; sys.path[:0] = sys.argv[1:3]; sys.argv = sys.argv[3:]; "
        "runpy.run_path(sys.argv[0],run_name='__main__')"
    )
    model = directory / "backend/app/models/__init__.py"
    original = model.read_bytes()
    try:
        for hits, source in ((0, original), (3, original), (1, b"VALUE = 3\n"), (3, original)):
            model.write_bytes(source)
            run("-B", "-c", bootstrap, ROOT / "scripts/verification", directory / "backend", fixture, str(hits),
                cwd=directory)
        env_file.write_text("DIALOGUE_MODE=stub\n", encoding="utf-8")
        run("-B", "-c", bootstrap, ROOT / "scripts/verification", directory / "backend", fixture, "0",
            cwd=directory)
    finally:
        model.write_bytes(original)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="paralls-phase2-") as tmp:
        directory = Path(tmp)
        dependencies_acceptance(directory / "fixture")
        quick_acceptance(directory)
    print("Phase 2 acceptance passed")
