# M3-3 Maintenance obligation open replay receipt validation

## Scope

Code commit `534024b2a048bfc02bb8e86831d7711cd0112086` validates duplicate retries from `open_maintenance_state_obligation` through shared `replay_duplicate`. The branch verifies the durable transaction/event/result vectors and checks the stored obligation event against the request's source, due tick, correlation, stream, policy, and revision. Exact retries retain their existing `duplicate_replayed` result. Persisted event and obligation contracts did not change.

`construction_production_runtime.py` remains unassigned in `BOUNDARIES.md`. This bounded extension was recorded in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. It does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The new test failed because corrupted `resulting_stream_revisions` did not raise, and the retry accepted the damaged result. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-red-20261203-01/red.log`. |
| Focused | Maintenance-state obligation, action, owner, and lifecycle contract tests: `63 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-focused-20261203-01/focused.log`. |
| Registered regression selection | `m3-3-maintenance-open-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. |
| Environment | Python `3.12.2`; `app.__file__` resolved to the A worktree backend. Batch `environment.json` records executable, Python, `PYTHONPATH`, source hashes and source-unchanged result. SQLite `3.43.1`. |
| `git diff --check` | Passed before the code commit. |
| P-1 | Five credential-pattern families scanned across code, test, selection and documentation additions: `credential_pattern_hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-p1-20261203-01/p1-scan-final.log`. |
| Full backend / Harness all | Not run for this bounded increment. |

Registered and frozen selection outputs are under `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-selections-534024b2-20261203-01/`.

## Coverage limits

The regression corrupts the resulting revision map and asserts the full exported store snapshot remains unchanged. Existing tests cover exact retry, changed due tick/revision/source rejection and checkpoint-compatible obligation projection. Other malformed receipt fields and durable reopen for this retry were not exercised here. M3-3 remains in progress. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run.
