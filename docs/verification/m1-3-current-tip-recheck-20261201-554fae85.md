# M1-3 Pool/Morale current A-tip recheck

Date: 2026-12-01

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`.
- HEAD: `554fae856d07355434084f80e629a4833859863e`.
- Python: `3.12.2` (`F:\codex-temp\thread-a-python312\Scripts\python.exe`).
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw output: `F:\paralls-verification\thread-a\m1-3-current-tip-20261201-03\`.
- The pre-existing untracked `Godot/` directory was left untouched.

## Focused tests

Ran from the A worktree root with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, Python bytecode disabled, and pytest temporary files under the F-drive run directory:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m1-3-current-tip-20261201-02\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_owner_declaration_registry.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_m6_5_siege_runtime.py
```

Raw result: `96 passed, 6 warnings`, exit `0`. The environment and focused log are retained under `F:\paralls-verification\thread-a\m1-3-current-tip-20261201-02\` and identify the tested HEAD as `554fae856d07355434084f80e629a4833859863e`.

## Selection comparisons

Each selection was run serially with `docs/verification/absorb-main-3bf3418e/compare_selection.py`. The comparer created a previously nonexistent output directory per selection. Results were:

| Selection | Selected | Problems | Improvements | Exit |
|---|---:|---:|---:|---:|
| M1-3 Pool | 49 | 0 | 0 | 0 |
| M1-3 Pool Domain Owner | 1 | 0 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 | 0 |
| Frozen Shared Replay | 990 | 0 | 0 | 0 |

The environment, per-selection logs, batch logs, result JSON files, and exit codes are in `F:\paralls-verification\thread-a\m1-3-current-tip-20261201-03\`. The first earlier attempt in `...-02\pool\` did not produce a comparison because its caller pre-created the comparer output directory. It was a runner setup error and was replaced by the successful fresh-directory run recorded here. During the successful run, pytest created temporary fixture data under a malformed relative path in the worktree `backend/` directory. I moved that run-owned directory to `F:\paralls-verification\thread-a\m1-3-current-tip-20261201-03\pytest-temp-comparer\`. Its contents are retained as diagnostics and are outside the repository.

## Status and limits

- **Verified:** Pool/Morale focused tests and the seven selections listed above at A HEAD `554fae85`.
- **Static or previously evidenced:** the existing M1-3 evidence records Owner declaration, reader inventory, and checkpoint-free Pool replay applicability. This recheck adds no new static call-graph analysis.
- **Not verified:** full backend, Harness all, subject-facing Pool/Morale `read_as`, complete external reader inventory, frozen migration probe, M1-5 temporal scheduling and production content, production Gate values, deployment, live Unreal transport, and complete siege execution.

M1-3 remains in progress. This regression recheck does not close U1-U11 or establish Architecture v2 completion. No runtime, schema, registry, storage-core, shared-boundary, `integration`, `main`, or external documentation repository files were changed.
