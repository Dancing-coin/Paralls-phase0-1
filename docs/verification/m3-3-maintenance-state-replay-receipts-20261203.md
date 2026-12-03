# M3-3 Construction maintenance-state replay receipt validation

## Scope

Code commit `ef5bb71cea43c89993e10783c049181eae048efd` routes the `apply_maintenance_state` duplicate branch through shared `replay_duplicate`. It validates the expected proposal digest, command and transaction IDs, event type, transaction/event vector, global sequence range, and resulting stream revisions. Exact retries retain `duplicate_replayed`; no persisted event shape or lifecycle contract changed.

`construction_production_runtime.py` is not assigned to A in `BOUNDARIES.md`. The bounded scope extension was recorded in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not claim bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The new corrupted `resulting_stream_revisions` test failed because the method returned `committed=True, idempotency_status=duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-red-20261203-01/red.log`. |
| Focused | Maintenance-state obligation, action, owner, and lifecycle contract tests: `62 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-final-focused-20261203-01/focused.log`. |
| Registered regression selection | `m3-3-maintenance-state-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. |
| Environment | Python `3.12.2`; `app.__file__` resolved to the A worktree backend. The selection runner batch `environment.json` records the executable, Python, `PYTHONPATH`, source hashes and source-unchanged result. SQLite `3.43.1`. |
| `git diff --check` | Passed before the code commit. |
| P-1 | Five credential-pattern families scanned across code, test, selection and documentation additions: `credential_pattern_hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-p1-20261203-01/p1-scan-final.log`. |
| Full backend / Harness all | Not run for this bounded increment. |

Selection raw output is under `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-selections-ef5bb71c-20261203-01/`. RED and focused output are under `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-red-20261203-01/` and `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-final-focused-20261203-01/`.

## Coverage limits

The regression corrupts the resulting revision map and asserts that the full exported store snapshot remains unchanged. Existing maintenance-state tests cover exact reapply, active-obligation rejection, semantic authorization, and lifecycle behavior. Other malformed receipt fields and durable reopen for this retry were not exercised in this increment. M3-3 remains in progress. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run.
