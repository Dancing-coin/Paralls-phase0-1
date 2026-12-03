# M3-3 Frost due-finish replay receipt validation

## Scope

Code commit `4be76d4a5d7ce57b1762063501ef9b105769865f` validates the stored result receipt in both `settle_frost_due_finish` and `settle_canonical_frost_due_finish` through the existing `replay_duplicate` helper. The retries also verify that the committed `run_finished` event still matches the source command. Invalid receipts return a rejected result and do not append events. Persisted event shapes and source admission rules are unchanged.

The two retry branches are in an unassigned runtime according to `BOUNDARIES.md`. Scope was recorded in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not claim bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | Both new tests failed because each path returned `duplicate_replayed` after its resulting revision receipt was corrupted. Raw output: `F:/paralls-verification/thread-a/m3-3-frost-replay-red-20261203-01/red.log`. |
| Focused | `tests/test_infra_regional_ecology.py`, `tests/test_infra_hazard_propagation.py`, and `tests/test_construction_production_run_receipts.py`: `52 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-frost-replay-final-focused-20261203-01/focused.log`. |
| Registered regression selection | `m3-3-frost-replay-receipts.json`: `selected=2 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. |
| Environment | Python `3.12.2`; `app.__file__` resolved to the A worktree backend. The selection runner's batch `environment.json` records executable, Python, `PYTHONPATH`, source hashes and source-unchanged result. SQLite `3.43.1`. |
| `git diff --check` | Passed before the code commit. |
| P-1 | Five credential-pattern families scanned across code, test, selection and documentation additions: `credential_pattern_hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-frost-replay-p1-20261203-01/p1-scan-final.log`. |
| Full backend / Harness all | Not run for this bounded increment. |

The RED and final selection raw outputs are under `F:/paralls-verification/thread-a/m3-3-frost-replay-red-20261203-01/` and `F:/paralls-verification/thread-a/m3-3-frost-replay-selections-4be76d4a-20261203-01/`. Focused output and environment record are under `F:/paralls-verification/thread-a/m3-3-frost-replay-final-focused-20261203-01/`.

## Coverage limits

The corruption vector changes `resulting_stream_revisions`; both tests assert the event list and full exported store snapshot are unchanged. Existing tests continue to cover exact retry, changed source rejection, source conflicts, and canonical checkpoint-plus-tail projection. This increment does not cover every malformed receipt field or durable reopen for these two Frost branches. It closes only these two R2 candidates; M3-3 remains in progress. The full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run.
