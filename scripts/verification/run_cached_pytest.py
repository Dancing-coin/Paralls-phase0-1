"""Run backend pytest with exact-node incremental selection."""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

if __package__:
    from .analyze_dependencies import GRAPH_PATH, build_dependency_graph, write_graph
    from .cache_manager import SourceHashes, TestCacheManager
    from .common import evidence_revision
else:
    from analyze_dependencies import GRAPH_PATH, build_dependency_graph, write_graph
    from cache_manager import SourceHashes, TestCacheManager
    from common import evidence_revision

ROOT = Path(__file__).resolve().parents[2]


def environment_hash(root: Path = ROOT) -> str:
    # Hash settings without storing their values. Exclude run-owned paths and shell internals.
    variables = {key: value for key, value in os.environ.items()
                 if not key.startswith("HARNESS_") and key not in {
                     "PARALLS_HEAVENLY_GRAPH_PATH", "PYTHONDONTWRITEBYTECODE", "_", "SHLVL",
                 }}
    settings_paths = (".env", "backend/.env", "backend/.env.vla", "backend/.env.tts")
    settings = {ref: hashlib.sha256((root / ref).read_bytes()).hexdigest()
                for ref in settings_paths if (root / ref).is_file()}
    packages = sorted((dist.metadata["Name"], dist.version) for dist in importlib.metadata.distributions())
    inputs = [sys.executable, sys.version, variables, packages, settings]
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def repository_files(root):
    paths = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=root
    )
    return {Path(os.fsdecode(path)) for path in paths.split(b"\0") if path and (root / os.fsdecode(path)).is_file()}


class IncrementalSelection:
    def __init__(self, root, cache, profile):
        self.root = root
        self.cache = cache
        self.profile = profile
        self.hashes = SourceHashes(root)
        files = repository_files(root)
        self.app_files = {p for p in files if p.is_relative_to("backend/app") and p.suffix == ".py"}
        self.hashes.preload(self.app_files)
        candidates = (self.app_files | {p for p in files if p.is_relative_to("backend/tests")})
        self.dynamic_sources = set()
        for path in candidates:
            if path.suffix == ".py":
                source = (root / path).read_bytes()
                if any(token in source for token in
                       (b"import_module", b"__import__", b"spec_from_file_location", b"runpy",
                        b"read_text", b"read_bytes", b"glob(", b"open(", b"subprocess")):
                    self.dynamic_sources.add(path.as_posix())
        shared = self.hashes.fingerprint(files - self.app_files)
        self.context = shared + environment_hash(root)
        self.snapshot = self.hashes.fingerprint(self.app_files)
        # Source stamps cover added/deleted tests and changed import topology.
        self.graph_key = hashlib.sha256((shared + self.snapshot).encode()).hexdigest()
        self.skipped = 0
        self.total = 0
        self.results = {}
        self.pending = {}

    def _graph(self):
        path = self.root / GRAPH_PATH
        stamp = path.with_suffix(".json.stamp")
        if stamp.exists() and path.exists():
            payload = path.read_bytes()
            stamp_value = f"{self.graph_key} {hashlib.sha256(payload).hexdigest()}"
            if stamp.read_text(encoding="utf-8") == stamp_value:
                return json.loads(payload)
        graph = build_dependency_graph(self.root)
        payload = write_graph(path, graph)
        # The CLI writes the same graph, but does not certify its input snapshot.
        stamp.write_text(f"{self.graph_key} {hashlib.sha256(payload).hexdigest()}", encoding="utf-8")
        return graph

    def pytest_collection_modifyitems(self, config, items):
        graph = self._graph()
        known = self.cache.passed_entries(self.profile)
        app_refs = {p.as_posix() for p in self.app_files}
        all_app_refs = tuple(sorted(app_refs))
        selections = []
        deselected = []
        self.total = len(items)

        @lru_cache(maxsize=None)
        def fingerprint(dependencies):
            source = self.hashes.fingerprint(dependencies)
            return hashlib.sha256((self.context + source).encode()).hexdigest()[:16]

        for item in items:
            _, _, name = item.nodeid.partition("::")
            path = item.path.relative_to(self.root).as_posix()
            key = f"{path}::{name.partition('[')[0]}"
            refs = graph.get(key)
            if refs is None or not self.dynamic_sources.isdisjoint(refs):
                dependencies = all_app_refs
            else:
                dependencies = tuple(ref for ref in refs if ref in app_refs)
            current = fingerprint(dependencies)
            if (item.nodeid, current) in known:
                deselected.append(item)
            else:
                selections.append(item)
                self.pending[item.nodeid] = (current, refs or [path])
        self.skipped = len(deselected)
        config.hook.pytest_deselected(items=deselected)
        items[:] = selections

    def pytest_runtest_logreport(self, report):
        if report.failed or report.skipped or getattr(report, "wasxfail", False):
            self.results[report.nodeid] = "failed" if report.failed else "skipped"
        elif report.when == "call":
            self.results[report.nodeid] = "passed"

    def finish(self, status):
        if status == 5 and self.total and self.skipped == self.total:
            status = 0
        if status == 0:
            self.cache.update_many(self.profile, [
                (node, result, *self.pending[node])
                for node, result in self.results.items() if node in self.pending
            ])
        return int(status)

    def metrics(self):
        return {"skipped_count": self.skipped, "test_count": self.total,
                "cache_hit_rate": self.skipped / self.total if self.total else 0.0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-db", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    import pytest

    pytest.hookimpl(trylast=True)(IncrementalSelection.pytest_collection_modifyitems)
    selection = IncrementalSelection(ROOT, TestCacheManager(args.cache_db), args.profile)
    pytest_args = args.pytest_args
    if pytest_args[:1] == ["--"]:
        pytest_args = pytest_args[1:]
    status = pytest.main(pytest_args, plugins=[selection])
    if evidence_revision(ROOT) != args.revision:
        print("Source inputs changed during pytest verification")
        return 1
    status = selection.finish(status)
    args.report.write_text(json.dumps(selection.metrics()), encoding="utf-8")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
