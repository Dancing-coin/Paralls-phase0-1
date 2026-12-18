# M5-3 current-tip verification

## Baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- Code and docs tip: `3d81875fe9cb0b6a989feee3606bbb81090e515e`
- Python: `F:/codex-temp/thread-a-python312/Scripts/python.exe`, version `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Run output: `F:/paralls-verification/thread-a/m5-3-platform-event-current-tip-20261129-01/`
- The pre-run worktree had only the pre-existing untracked `Godot/` directory.

## Verified

At the exact tip above:

| Check | Result |
|---|---|
| Package migration, schema registry, and M6-5 package-consumer tests | `223 passed, 6 warnings`, exit 0 |
| M5-3 frozen selection | `selected=23 problems=0 improvements=0` |
| Ownership frozen selection | `selected=24 problems=0 improvements=0` |
| Modifier frozen selection | `selected=12 problems=0 improvements=0` |
| Equipment frozen selection | `selected=87 problems=0 improvements=0` |
| Inventory frozen selection | `selected=56 problems=0 improvements=0` |
| shared-replay frozen selection | `selected=990 problems=0 improvements=0` |

Raw pytest output is `pytest.log`; comparator summaries are `m5-3.log` and `frozen-*.log` in the run directory. Per-batch manifests and invocation records are retained under each selection directory. `git diff --check` returned exit 0 before this evidence update.

## Not verified

- The tests and selections do not verify a production deployment or an authoritative source for package pins, archive directories, or Gate numeric values.
- No complete siege run, live Unreal transport, or backend full suite was run for this check.
- `pack.migrated` remains an L4 platform control-plane event. No gameplay Owner was added.
- M5-3 remains in progress pending deployment-owned world context, initial package pins, archive locations, trusted hashes, and production startup/replay evidence.

## 2026-12-11 M5-3 archive and migration compatibility recheck

A static review of the formal package contract and current runtime found:
- Save data pins the full resolved package path and content hash.
- The migration contract switches interpretation only at a committed pack.migrated event. Events before it use the old package set and events after it use the new set.
- Current load_package_archive calls load_pack for every archived package directory, then verifies the package identity and trusted content hash. Strict invariant validation applied indiscriminately would therefore prevent old pack versions from loading for replay.
- The current loader only accepts manifest schema_version 1. The formal pack schema also documents schema_version 1. This audit found no basis for inventing schema_version 2 as an invariant-policy switch.

A mixed A-worktree runtime check of backend/tests/test_package_migration_runtime.py returned 22 passed, 1 warning in 0.39s, exit 0. It includes archive identity/hash pinning, package migration history, old package set before the migration sequence, new set at/after the sequence, durable reopen, and rejection without writing. M5-3 selection returned selected=23 problems=0 improvements=0; frozen shared-replay returned selected=990 problems=0 improvements=0. Raw logs, environment and exit files are in F:/paralls-verification/thread-a/a-package-archive-migration-contract-20261211-01/.

This verifies the current migration and archive behavior only. It does not validate any new invariant policy. Next implementation needs a version-aware admission path that keeps archived package hashes and old replay interpretation intact, then migrates active package content and emits the already-registered platform control event. New package versions must also have Owner and primitive runtime evidence for every newly declared invariant. No code or package files were changed.
