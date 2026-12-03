# M3-3 Construction job completion replay receipt validation

## Scope

Code commit `f00e05f92faca225682e81405340a7c768867f3e` validates the complete durable replay receipt before returning duplicate construction-job completion. It retains existing semantic event checks and maps receipt failures to `idempotency_key_reused`. Persisted event shape and normal write behavior are unchanged.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | Before the runtime fix, a corrupted `resulting_stream_revisions` receipt returned `committed=True` and `duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-construction-job-complete-red-20261203-01/red.log`. |
| Focused suite | Construction job runtime/schema, construction runtime/start, and recipe construction tests: `75 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-construction-job-complete-focused-20261203-01/focused.log`. |
| Registered selection | `m3-3-construction-job-complete-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, all `problems=0 improvements=0`. Outputs are under `F:/paralls-verification/thread-a/m3-3-construction-job-complete-selections-f00e05f9-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Pytest temporary paths and output were on F:. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the persisted resulting revision map and asserts the complete store snapshot is unchanged. Existing tests cover exact retry and rejection when a retry changes its command ID. Other malformed receipt fields and durable reopen for this retry were not exercised. U1–U10 Architecture v2 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert f00e05f92faca225682e81405340a7c768867f3e`.
