# M1-3 Pool/Morale current A-tip recheck

Date: 2026-12-01

## Scope

This recheck records Pool/Morale focused tests and the registered M1-3 and frozen selections at A HEAD `de6d5b97f7ea5cbc4f67a2242c6fa6a338b844d6`. It does not complete M1-3 or any Architecture v2 unit.

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`.
- HEAD: `de6d5b97f7ea5cbc4f67a2242c6fa6a338b844d6`, equal to `origin/thread-a/ownership-bond-followup-20261121` before this documentation update.
- Python: `F:\codex-temp\thread-a-python312\Scripts\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw output: `F:\paralls-verification\thread-a\m1-3-current-tip-20261201-01\`.
- Run output, pytest temporary files, and Python temporary files were placed on F:. `Godot/` was present as user-owned untracked data and was not modified or staged.

## Commands and results

The focused command was run from the A worktree root with `PYTHONPATH=<A worktree>\backend` and Python bytecode/cache disabled:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m1-3-current-tip-20261201-01\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_owner_declaration_registry.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_m6_5_siege_runtime.py
```

Raw result: `96 passed, 6 warnings in 3.80s`, exit `0`.

Each registered selection was run with `docs/verification/absorb-main-3bf3418e/compare_selection.py` and its own output directory. Results:

| Selection | Selected | Problems | Improvements | Exit |
|---|---:|---:|---:|---:|
| M1-3 Pool | 49 | 0 | 0 | 0 |
| M1-3 Pool Domain Owner | 1 | 0 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 | 0 |
| Frozen Shared Replay | 990 | 0 | 0 | 0 |

The final shared-replay log reports `selected=990 problems=0 improvements=0`. Per-selection commands, output, and exit markers are retained in the raw output directory.

## Status and limits

- **Verified:** current-tip Pool/Morale focused tests, M1-3 Pool selection, Pool Domain Owner selection, and the five frozen selections listed above.
- **Static or previously evidenced:** U1 Morale D8 native declaration evidence remains limited to that subdomain. This recheck does not expand its scope.
- **Not verified:** full backend, Harness all, M1-3 completion, subject-facing Pool/Morale `read_as`, complete external reader inventory, frozen migration probe, M1-5 temporal scheduling and production content, production Gate values, deployment, live Unreal transport, and complete siege execution.

M1-3 remains in progress. The selections establish regression evidence for the current Pool/Morale implementation and do not establish Architecture v2 completion. No runtime, schema, registry, storage-core, shared-boundary, `integration`, `main`, or external documentation repository files were changed.
