from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import hashlib
import json
import multiprocessing
import os
import re
from pathlib import Path
import subprocess
import time

from init_cache_db import DEFAULT_CACHE_DB

from common import (artifact_path, evidence_revision, repo_root, resolve_python_exe,
                    run_command, verification_dir, write_json)
from evidence import collect_harness_changes, extract_failed_checks
from registry import load_profile_registry, select_profiles
from run_context import attempt_scope, current_run, run_scope


def _resolve_godot_exe(explicit: str | None) -> str | None:
    for value in (explicit, os.environ.get("GODOT_EXE")):
        if value and Path(value).is_file():
            return value
    return None


def _profile_command(profile: str, project_root: Path, python_exe: str,
                     godot_exe: str | None, profiles=None) -> list[str]:
    config = (profiles or load_profile_registry(project_root).profiles)[profile]
    command = [python_exe, str(project_root / str(config["script"]))]
    if config.get("requires_godot"):
        if godot_exe:
            command.extend(["--godot-exe", godot_exe])
        command.extend(["--python-exe", python_exe])
    return command


def _profiles_for_selection(selection: str, registry) -> list[str]:
    return select_profiles(registry, profile=selection)


def _source_dirty_paths(project_root: Path) -> list[str]:
    """列出相对 HEAD 的当前脏路径供定位；不是 dirty 起点的逐文件运行差异。"""
    paths = set()
    for arguments in (['diff', '--name-only', '-z', 'HEAD', '--'],
                      ['ls-files', '--others', '--exclude-standard', '-z']):
        output = subprocess.check_output(['git', *arguments], cwd=project_root, stderr=subprocess.DEVNULL)
        paths.update(path for path in output.decode('utf-8', errors='replace').split('\0') if path)
    return sorted(paths)


def _write_harness_report(project_root: Path, profiles: list[dict[str, object]], *,
                          overall_passed: bool, run_id: str | None = None,
                          suite_id: str | None = None, profile_configs=None,
                          revision: str | None = None, pending=None, parallel_workers=1) -> dict[str, Path]:
    root = verification_dir(project_root)
    run_id = run_id or current_run(project_root).run_id
    report = {"schema_version": 2, "run_id": run_id, "suite_id": suite_id,
              "revision": revision, "overall_harness_passed": overall_passed,
              "cleanup_status": "pending", "profiles": profiles,
              "parallel_workers": parallel_workers,
              "execution_mode": "parallel" if parallel_workers > 1 else "serial",
              "not_executed": pending or [], **collect_harness_changes(project_root)}
    report['failure_digest_artifacts'] = [
        row['failure_digest'] for row in profiles if row.get('failure_digest')]
    json_path = root / "harness-run-report.json"
    markdown_path = root / "harness-run-report.md"
    manifest_path = root / "run-manifest.json"
    write_json(json_path, report)
    write_json(manifest_path, {**report, "profile_exit_codes": [
        {"profile": row["profile"], "exit_code": row["exit_code"]} for row in profiles]})
    lines = ["# Harness Run Report", "", f"Run: {run_id}; suite: {suite_id}", "",
             "| Profile | Status | Failure |", "| --- | --- | --- |"]
    lines.extend(f"| {row['profile']} | {row.get('status')} | {row.get('failure_kind')} |" for row in profiles)
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": markdown_path, "manifest": manifest_path, "run_dir": root}


def _publish_artifacts(parent: Path, attempt_root: Path, run_id: str) -> None:
    index_path = parent / ".harness-artifacts.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {"run_id": run_id, "artifacts": {}}
    if index.get("run_id") != run_id:
        raise ValueError("artifact index run mismatch")
    artifacts = index["artifacts"]
    for path in attempt_root.iterdir():
        if path.is_file() and not path.name.startswith("."):
            artifacts[path.name] = path.relative_to(parent).as_posix()
    child_index = attempt_root / ".harness-artifacts.json"
    if child_index.exists():
        payload = json.loads(child_index.read_text(encoding="utf-8"))
        if payload.get("run_id") != run_id:
            raise ValueError("child artifact index run mismatch")
        for key, ref in payload["artifacts"].items():
            resolved = (attempt_root / ref).resolve()
            if not resolved.is_relative_to(attempt_root):
                raise ValueError("child artifact reference escapes scope")
            artifacts[key] = resolved.relative_to(parent).as_posix()
    write_json(index_path, index)


def _execute_profile(project_root, run, profile, config, python_exe, godot_exe, revision,
                     *, cache_db=None, cancel=None):
    command = _profile_command(profile, project_root, python_exe, godot_exe, {profile: config})
    result = {"schema_version": 2, "run_id": run.run_id, "profile": profile,
              "revision": revision, "attempt": 0, "attempts": 0, "command": command,
              "exit_code": 1, "status": "failed", "failure_kind": None,
              "failed_checks": [], "duration_seconds": 0.0}
    if config.get("requires_godot") and not godot_exe:
        return {**result, "status": "blocked", "failure_kind": "environment",
                "message": "Godot executable not found. Set GODOT_EXE or pass --godot-exe."}
    parent = verification_dir(project_root)
    max_attempts = max(1, int(config.get("max_attempts", 1)))
    for attempt in range(1, max_attempts + 1):
        start = time.monotonic()
        with attempt_scope(run, profile, attempt) as directory:
            for key in ("failure_digest", "evidence", "message", "failed_checks"):
                result.pop(key, None)
            result.update(attempt=attempt, attempts=attempt, status="failed", failure_kind=None,
                          exit_code=1, failed_checks=[])
            try:
                scan = {"env": {"HARNESS_PARALLEL_SCAN": "1"}} if cancel is not None and profile == "boundaries" else {}
                outcome = run_command(command, project_root, directory / "command.log", **scan,
                                      timeout_seconds=float(config.get("timeout_seconds", 900)),
                                      **({"cancel": cancel} if cancel is not None else {}))
                workers = config.get("pytest_workers")
                if outcome.returncode == 0 and profile == "backend-contract" and (cache_db is not None or workers is not None):
                    pytest_args = ["-q", "-p", "no:cacheprovider", "--basetemp", str(directory / "pytest"), "backend/tests"]
                    report = directory / "pytest-cache.json"
                    if cache_db is not None:
                        pytest_command = [
                            python_exe, "-m", "scripts.verification.run_cached_pytest",
                            "--cache-db", str(cache_db), "--profile", profile, "--report", str(report),
                            "--revision", revision, "--", *pytest_args,
                        ]
                        pytest_env = {}
                    else:
                        pytest_command = [python_exe, "-m", "scripts.verification.run_backend_pytest", *pytest_args]
                        pytest_env = {"PYTEST_WORKERS": str(workers)}
                    outcome = run_command(pytest_command, project_root, directory / "pytest.log", env=pytest_env,
                                          timeout_seconds=3600,
                                          **({"cancel": cancel} if cancel is not None else {}))
                    if report.is_file():
                        result.update(json.loads(report.read_text(encoding="utf-8")))
                        _print_cache_counts(profile, result)
                result["exit_code"] = outcome.returncode
                # 只打印受限诊断尾部；完整受限日志留在本轮目录供显式导出。
                print(outcome.stdout[-4000:], end="")
                failure = "timeout" if outcome.returncode == 124 else "process" if outcome.returncode else None
                if outcome.returncode == 130 and cancel is not None and cancel.is_set():
                    result.update(status="cancelled", failure_kind="cancelled")
                    return result
                ref = str(config.get("result_artifact", ""))
                if ref:
                    prefix = ".harness/verification/"
                    if not ref.startswith(prefix):
                        raise ValueError("result_artifact must use the evidence namespace")
                    report_path = (directory / ref[len(prefix):]).resolve()
                    if not report_path.is_relative_to(directory):
                        raise ValueError("result_artifact escapes attempt")
                    try:
                        payload = json.loads(report_path.read_text(encoding="utf-8"))
                        if not isinstance(payload, dict):
                            raise ValueError("report is not an object")
                        key = config.get("success_key")
                        if key and payload.get(key) is not True:
                            if failure != "timeout":
                                failure = "assertion"
                        elif outcome.returncode and failure != "timeout":
                            failure = "process"
                        result["failed_checks"] = extract_failed_checks(payload)
                        result["evidence"] = {"path": report_path.relative_to(run.evidence_root).as_posix(),
                                              "sha256": hashlib.sha256(report_path.read_bytes()).hexdigest()}
                    except (OSError, ValueError) as exc:
                        failure = "evidence"
                        result["message"] = str(exc)
                if cancel is None and evidence_revision(project_root) != revision:
                    failure = "evidence"
                    result["message"] = "Source inputs changed during verification"
                    try:
                        result["source_dirty_paths"] = _source_dirty_paths(project_root)
                    except (OSError, subprocess.CalledProcessError):
                        result["source_change_diagnostic_error"] = "git_paths_unavailable"
                result["failure_kind"] = failure
                result["status"] = "failed" if failure else "passed"
                if failure and not result["exit_code"]:
                    result["exit_code"] = 1
            except RuntimeError as exc:
                result.update(status="failed", failure_kind="cleanup", message=str(exc))
            except (OSError, ValueError) as exc:
                result.update(exit_code=1, status="blocked", failure_kind="environment", message=str(exc))
            result["duration_seconds"] = round(time.monotonic() - start, 3)
            write_json(directory / "profile-result.json", result)
            if result['status'] != 'passed':
                digest_path = directory / f'{profile}-failure-digest.json'
                write_json(digest_path, {**result, 'summary_status': 'structured_checks_extracted'
                                        if result['failed_checks'] else 'profile_failed_without_structured_checks'})
                result['failure_digest'] = digest_path.relative_to(parent).as_posix()
            if result["status"] == "passed" and cancel is None:
                _publish_artifacts(parent, directory, run.run_id)
        print(f"harness_profile={profile} status={result['status']} failure={result['failure_kind']}")
        # 默认不猜测故障是否瞬时；仅显式配置且归类为进程故障的退出码可重试。
        if not (result["failure_kind"] == "process" and result["exit_code"] in config.get("retry_exit_codes", [])):
            break
    return result


def _print_cache_counts(profile, counts):
    total = counts["test_count"]
    skipped = counts["skipped_count"]
    if total and skipped == total:
        print(f"Profile {profile}: 所有测试已缓存，跳过执行")
    else:
        print(f"Profile {profile}: 运行 {total - skipped}/{total} 个测试（缓存命中 {skipped} 个）")


def _execute_profile_with_cache(project_root, run, profile, config, python_exe, godot_exe, revision, cache_db, *, cancel=None):
    execute = (project_root, run, profile, config, python_exe, godot_exe, revision)
    options = {"cancel": cancel} if cancel is not None else {}
    if profile == "backend-contract":
        return _execute_profile(*execute, cache_db=cache_db, **options)
    if profile != "harness-smoke":
        return _execute_profile(*execute, **options)

    from cache_manager import SourceHashes, TestCacheManager
    from run_cached_pytest import environment_hash

    # These offline tests exercise the harness implementation and manifests as a group.
    verification = project_root / "scripts/verification"
    inputs = sorted(verification.glob("*.py")) + sorted((verification / "tests").rglob("*.py"))
    manifests = project_root / ".harness"
    inputs += sorted(manifests.glob("*.json"))
    inputs += sorted((manifests / "profiles").glob("*.json"))
    inputs = [p for p in inputs if p.name != "test-dependencies.json"]
    fingerprint = SourceHashes(project_root).fingerprint(inputs)
    fingerprint = hashlib.sha256((fingerprint + environment_hash() + python_exe).encode()).hexdigest()[:16]
    cache = TestCacheManager(cache_db)
    prefix = "profile:harness-smoke:"
    count = next((int(node.removeprefix(prefix)) for node, saved in cache.passed_entries(profile)
                  if saved == fingerprint and node.startswith(prefix)), 0)
    if count:
        row = {"schema_version": 2, "run_id": run.run_id, "profile": profile,
               "revision": revision, "status": "passed", "exit_code": 0, "failure_kind": None,
               "attempt": 0, "attempts": 0, "duration_seconds": 0.0, "failed_checks": [],
               "test_count": count, "skipped_count": count, "cache_hit_rate": 1.0}
    else:
        row = _execute_profile(*execute, **options)
        directory = verification_dir(project_root) / "profiles" / profile / str(row["attempt"])
        log = directory / "command.log"
        match = re.search(r"(?m)^(\d+) passed in ", log.read_text(encoding="utf-8")) if log.is_file() else None
        count = int(match[1]) if match else 0
        row.update(test_count=count, skipped_count=0, cache_hit_rate=0.0)
        if row["status"] == "passed" and count:
            cache.update_cache(f"{prefix}{count}", "passed", fingerprint,
                               [p.relative_to(project_root) for p in inputs], profile)
    _print_cache_counts(profile, row)
    return row


_WORKER_CANCEL = None


def _initialize_worker(cancel):
    global _WORKER_CANCEL
    _WORKER_CANCEL = cancel


def _run_worker(inputs, cache_db):
    if _WORKER_CANCEL.is_set():
        return None
    if cache_db is not None:
        return _execute_profile_with_cache(*inputs, cache_db, cancel=_WORKER_CANCEL)
    return _execute_profile(*inputs, cancel=_WORKER_CANCEL)


def _execute_profiles_parallel(selected, profiles, inputs_for, cache_db, workers, rows):
    independent = [name for name in selected
                   if profiles[name].get("parallel_safe") and not profiles[name].get("requires_godot")
                   and not (name == "backend-contract" and cache_db is not None)
                   and not (name == "harness-smoke" and os.name != "nt")]
    serial = [name for name in selected if name not in independent]
    if len(independent) < 2:
        serial = selected
    else:
        coordinator_profile = "boundaries" if "boundaries" in independent else None
        worker_profiles = [name for name in independent if name != coordinator_profile]
        context = multiprocessing.get_context("spawn")
        cancel = context.Event()
        completed = {}
        with ProcessPoolExecutor(max_workers=min(workers, len(worker_profiles)), mp_context=context,
                                 initializer=_initialize_worker, initargs=(cancel,)) as pool:
            # Start the filesystem scans before the shorter manifest checks.
            preferred = ("boundaries", "godot-project", "docs")
            schedule = [name for name in preferred if name in worker_profiles]
            schedule.extend(name for name in worker_profiles if name not in preferred)
            futures = {pool.submit(_run_worker, inputs_for(name), cache_db): name for name in schedule}

            def collect_workers():
                worker_results = {}
                for future in as_completed(futures):
                    if future.cancelled():
                        continue
                    try:
                        row = future.result()
                    except BaseException:
                        cancel.set()
                        for pending in futures:
                            pending.cancel()
                        raise
                    if row is None or row["status"] == "cancelled":
                        continue
                    worker_results[futures[future]] = row
                    if row["status"] != "passed":
                        cancel.set()
                        for pending in futures:
                            pending.cancel()
                return worker_results

            try:
                with ThreadPoolExecutor(max_workers=1) as monitor:
                    workers_done = monitor.submit(collect_workers)
                    try:
                        if coordinator_profile is not None:
                            row = _execute_profile(*inputs_for(coordinator_profile), cancel=cancel)
                            if row["status"] != "cancelled":
                                completed[coordinator_profile] = row
                            if row["status"] != "passed":
                                cancel.set()
                                for pending in futures:
                                    pending.cancel()
                        completed.update(workers_done.result())
                    except BaseException:
                        cancel.set()
                        for pending in futures:
                            pending.cancel()
                        raise
            finally:
                cancel.set()
        project_root, run, _, _, _, _, revision = inputs_for(independent[0])
        source_changed = evidence_revision(project_root) != revision
        for name in independent:
            if name not in completed:
                continue
            row = completed[name]
            if source_changed and row["status"] == "passed":
                row.update(status="failed", exit_code=1, failure_kind="evidence",
                           message="Source inputs changed during verification")
            rows.append(row)
            if row["status"] == "passed" and row["attempt"]:
                parent = verification_dir(project_root)
                _publish_artifacts(parent, parent / "profiles" / name / str(row["attempt"]), run.run_id)
        if any(row["status"] != "passed" for row in rows):
            return
    for name in serial:
        inputs = inputs_for(name)
        row = (_execute_profile_with_cache(*inputs, cache_db) if cache_db is not None else _execute_profile(*inputs))
        rows.append(row)
        if row["status"] != "passed":
            break


def main() -> int:
    parser = argparse.ArgumentParser()
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--profile", action="append")
    selection.add_argument("--suite")
    parser.add_argument("--godot-exe")
    parser.add_argument("--python-exe")
    parser.add_argument("--export-evidence", type=Path)
    parser.add_argument("--use-cache", action="store_true")
    parser.add_argument("--cache-db", type=Path, default=DEFAULT_CACHE_DB)
    parser.add_argument("--parallel", type=int, default=1)
    args = parser.parse_args()
    if args.parallel < 1:
        parser.error("--parallel must be positive")
    project_root = repo_root()
    rows = []
    exit_code = 1
    try:
        if args.parallel > 1:
            with ThreadPoolExecutor(max_workers=1) as startup:
                snapshot = startup.submit(evidence_revision, project_root)
                registry = load_profile_registry(project_root)
                revision = snapshot.result()
        else:
            registry = load_profile_registry(project_root)
            revision = evidence_revision(project_root)
        selections = args.profile or [None]
        selected = list(dict.fromkeys(
            name for profile in selections for name in select_profiles(registry, profile=profile, suite=args.suite)
        ))
        selection_id = args.suite or ",".join(args.profile or ["boundaries"])
        use_cache = args.use_cache or (args.suite is not None and args.suite in registry.cache_enabled_suites)
        with run_scope(project_root, export_to=args.export_evidence) as run:
            def inputs_for(profile):
                config = dict(registry.profiles[profile])
                # Existing suites use the static contract check. Explicit backend runs also execute pytest.
                if not args.profile or len(args.profile) != 1 or args.profile[0] != profile:
                    config.pop("pytest_workers", None)
                return (project_root, run, profile, config,
                        resolve_python_exe(args.python_exe), _resolve_godot_exe(args.godot_exe), revision)

            cache_db = args.cache_db if use_cache else None
            try:
                if args.parallel > 1:
                    _execute_profiles_parallel(selected, registry.profiles, inputs_for, cache_db, args.parallel, rows)
                    rows.sort(key=lambda row: selected.index(row["profile"]))
                else:
                    for profile in selected:
                        inputs = inputs_for(profile)
                        row = (_execute_profile_with_cache(*inputs, cache_db) if cache_db is not None
                               else _execute_profile(*inputs))
                        rows.append(row)
                        if row["status"] != "passed":
                            break
            except KeyboardInterrupt:
                completed = {row["profile"] for row in rows}
                rows.append({"schema_version": 2, "run_id": run.run_id, "profile": "<cancelled>",
                             "attempt": 0, "attempts": 0, "exit_code": 130,
                             "status": "cancelled", "failure_kind": "cancelled",
                             "failed_checks": [], "duration_seconds": 0.0,
                             "revision": revision})
                exit_code = 130
                _write_harness_report(project_root, rows, overall_passed=False, run_id=run.run_id,
                                      suite_id=selection_id, revision=revision,
                                      pending=[name for name in selected if name not in completed],
                                      parallel_workers=args.parallel)
                raise
            exit_code = 0 if len(rows) == len(selected) and all(row["status"] == "passed" for row in rows) else 1
            _write_harness_report(project_root, rows, overall_passed=exit_code == 0, run_id=run.run_id,
                                  suite_id=selection_id, revision=revision,
                                  pending=[name for name in selected if name not in {row["profile"] for row in rows}],
                                  parallel_workers=args.parallel)
        print(f"overall_harness_passed={exit_code == 0} cleanup_status={'passed' if run.owns_root else 'delegated'}")
    except KeyboardInterrupt:
        print("harness_status=cancelled")
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"harness_status=failed error={exc}")
        return 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
