# M3-3 Production Process start missing snapshot replay

## Scope

Code commit `9051bfca2493fbdb63aed9cbae376ed8ebbafff2` makes `_lifecycle_specs` reject a `run_started` result without an object-valued `recipe_snapshot` as `production_process_definition_source_missing`. The prior direct payload index raised `KeyError` during a duplicate retry. Valid package admission and Process lifecycle output remain unchanged.

## Verification

- RED reproduced `KeyError: 'recipe_snapshot'` during duplicate validation of a Process-enabled start transaction. Raw output: `F:/paralls-verification/thread-a/m3-3-production-start-snapshot-payload-red-20261204-01/red.log`.
- Exact-commit tests on detached worktree `F:/codex-temp/a-process-start-snapshot-verify-9051bfca` returned `72 passed, 2 warnings` across `test_production_process_adapter.py` and `test_process_runtime.py`. Raw output: `F:/paralls-verification/thread-a/m3-3-process-start-snapshot-exact-9051bfca-20261204-01/focused.log`.
- Registered Production Process and temporal Process selections returned `28/0/0` and `9/0/0`. Frozen Ownership, Modifier, Equipment, Inventory and shared-replay selections returned `24/12/87/56/990`, each with zero problems and improvements. Logs: `F:/paralls-verification/thread-a/m3-3-process-start-snapshot-selections-9051bfca-20261204-01/`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree. `PYTHONPATH` pointed to that worktree's `backend`; pytest temp, Python cache and raw outputs were on F:.
- P-1 final scan across this code/test change and staged evidence/handoff additions returned `patterns-scanned=5 credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m2-2-b-morale-input-p1-20261204-01/p1-scan.log`.

## Limits

Full backend and Harness all were not run. This closes only malformed `run_started.recipe_snapshot` validation; M3-3, M1-5, M2-2/U7 and Architecture v2 remain incomplete. `integration` and `main` were not modified. Revert the code slice with `git revert 9051bfca2493fbdb63aed9cbae376ed8ebbafff2`.
