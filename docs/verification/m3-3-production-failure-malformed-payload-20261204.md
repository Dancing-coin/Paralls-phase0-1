# M3-3 Production Process failure malformed payload replay

## Scope

Code commit `b5f262ffe46c9a4d7533be771576f99899e98445` validates required fields of a replayed Process result before `validate_production_process_transaction` constructs the lifecycle event vector. A `run_failed` transaction missing `failure_reason` previously raised `KeyError` from `_lifecycle_specs` after receipt lookup. The validator now rejects missing or invalid `facility_ref`, `run_ref`, or `failure_reason` as `owner_replay_transaction_mismatch`. Valid Process event and replay behavior is unchanged.

## Verification

- RED reproduced `KeyError: 'failure_reason'` on a durable-shape `recipe_production@2` failure retry with the malformed event visible in both the transaction and event lookup. Raw output: `F:/paralls-verification/thread-a/m3-3-production-failure-payload-red-20261204-02/red.log`.
- Exact-commit focused tests on detached worktree `F:/codex-temp/a-process-failure-payload-verify-b5f262ff` returned `71 passed, 2 warnings` across `test_production_process_adapter.py` and `test_process_runtime.py`. Raw output: `F:/paralls-verification/thread-a/m3-3-production-failure-payload-exact-b5f262ff-20261204-01/focused.log`.
- Registered Production Process and temporal Process selections returned `28/0/0` and `9/0/0`. Frozen Ownership, Modifier, Equipment, Inventory and shared-replay selections returned `24/12/87/56/990`, each with zero problems and improvements. Logs: `F:/paralls-verification/thread-a/m3-3-production-failure-payload-selections-b5f262ff-20261204-01/`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree. `PYTHONPATH` pointed to that worktree's `backend`; pytest temp, Python cache and raw outputs were on F:.
- P-1 staged-additions scan across this code/test change and evidence/handoff additions returned `patterns-scanned=5 credential_pattern_hits=0`; raw output: `F:/paralls-verification/thread-a/m3-3-production-failure-payload-p1-20261204-01/p1-scan.log`.

## Limits

Full backend and Harness all were not run. This closes the malformed Process failure payload read only; M3-3, M1-5, M2-2/U7 and Architecture v2 remain incomplete. `integration` and `main` were not modified. Revert the code slice with `git revert b5f262ffe46c9a4d7533be771576f99899e98445`.
