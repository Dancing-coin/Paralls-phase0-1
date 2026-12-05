# Production durable-reopen retry regression

## Scope

This record isolates and fixes the sole difference reported by the 132-manifest registered-selection run at A tip `b45d37a4730df36c5bc31dee87bdd383e42fdc4f`. The failure was outside OwnerCommitBuilder. The fix canonicalizes the `reservation_refs` field in the run-start payload to its JSON-persisted list representation before exact replay comparison.

## Environment

- Python `3.12.2`, interpreter `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite `3.43.1`

## Causal isolation

- At parent checkpoint `19e7ffc8`, the isolated node `test_run_exact_retry_survives_durable_reopen[start]` returned `1 passed, 2 warnings`.
- At `df5291c3`, the same isolated node failed because exact comparison saw the pre-persistence tuple and post-reopen JSON list as unequal.
- The payload builder now emits `reservation_refs` as a list, matching the durable JSON representation.

## Verification

- With the A-worktree `PYTHONPATH`, environment check reported Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` above.
- The initial supplemental pytest command referenced nonexistent `backend/tests/test_construction_production_process_adapter.py` and exited `4` during collection. No tests ran in that invocation. The corrected command used repository files and returned `154 passed, 2 warnings`, exit `0`. Raw output is under `F:\paralls-verification\thread-a\m31-postfix-target-20261205-01\` and `...\m31-postfix-target-20261205-02\`.
- All 132 registered selection manifests (852 node occurrences) returned `problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, each `problems=0 improvements=0`. Raw comparison output is under `F:\paralls-verification\thread-a\m31-postfix-20261205-01\`.
- Earlier focused runs returned `21 passed, 2 warnings` for the durable receipt test file, `109 passed, 2 warnings` for Production/Process adapter, runtime and receipt coverage, `63 passed, 2 warnings` for Pool and Organization qualification tests, and `3 passed, 2 warnings` for durable-reopen operation variants. Registered `m1-5-production-process-adapter.json` returned `selected=39 problems=0 improvements=0`.
- Full backend, Harness `all`, deployment, live Unreal transport and complete siege were not run.

Raw pytest output is under `F:\paralls-verification\thread-a\m31-fix-20261205-target-pytest-temp\`, `m31-fix-20261205-adapter-pytest-temp\`, `morale-inputs-20261205-pytest-temp\`, `m31-fix-20261205-current-receipt-pytest-temp\`, `m31-postfix-target-20261205-01\`, and `m31-postfix-target-20261205-02\`. The M1-5 selection comparison output is under `F:\paralls-verification\thread-a\m31-m15-selection-fix-20261205-01\`. The post-fix 132 registered manifests and frozen five selection output is under `F:\paralls-verification\thread-a\m31-postfix-20261205-01\`.

## Status

The previously isolated registered-selection regression is resolved at the tested working tree. M3-1 remains `待门禁` because broad backend gate, U1-U10 reassessment and other Architecture v2 acceptance criteria remain open. This record does not claim Architecture v2 completion or integration readiness.
