# M3-3 recipe finish malformed legacy payload replay

## Scope

Code commit `c5da751823e3941a75d05c3f015de87308ad5ca6` makes `_validated_run_replay` reject a persisted singleton run transaction whose event payload lacks a non-empty string `facility_ref` or `run_ref`. The existing path indexed both fields before `replay_duplicate` validated the transaction, which raised `KeyError`. The repaired path returns `owner_replay_transaction_mismatch` without writing. Event shape and recipe finish/failure behavior are unchanged.

## Verification

- RED reproduced both missing-field cases as escaping `KeyError` exceptions at `construction_production_runtime.py:6001`. Raw output: `F:/paralls-verification/thread-a/m3-3-recipe-finish-malformed-payload-red-20261204-01/red.log`.
- Exact-commit focused tests on detached worktree `F:/codex-temp/a-recipe-finish-payload-verify-c5da7518` returned `61 passed, 2 warnings`. Files: `test_recipe_production_finish_receipts.py`, `test_recipe_production_construction.py`, `test_production_process_adapter.py`, and `test_unified_bakery_failure_recovery.py`. Raw output: `F:/paralls-verification/thread-a/m3-3-recipe-finish-malformed-payload-exact-c5da7518-20261204-01/focused.log`.
- Frozen Ownership, Modifier, Equipment, Inventory and shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`. The registered Production Process adapter selection returned `selected=28 problems=0 improvements=0`. Logs: `F:/paralls-verification/thread-a/m3-3-recipe-finish-selections-c5da7518-20261204-01/`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree. `PYTHONPATH` pointed to that worktree's `backend`; pytest temp, Python cache and raw outputs were on F:.
- P-1 staged-additions scan across the code/test commit and evidence/handoff additions returned `patterns-scanned=5 credential_pattern_hits=0`; raw output: `F:/paralls-verification/thread-a/m3-3-recipe-finish-malformed-payload-p1-20261204-03/p1-scan.log`.

## Limits

Full backend and Harness all were not run. This closes only the malformed legacy payload read in recipe run replay; M3-3, M1-5, M2-2/U7 and Architecture v2 remain incomplete. `integration` and `main` were not modified. The code commit can be reverted with `git revert c5da751823e3941a75d05c3f015de87308ad5ca6`.
