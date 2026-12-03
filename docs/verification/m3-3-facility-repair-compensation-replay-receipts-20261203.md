# M3-3 Facility repair compensation replay receipt validation

## Scope

Code commit `32f1e98c1a849af1de0acc0a1ee2c0bc8192a162` validates the complete durable replay receipt before returning a duplicate facility repair compensation. It retains the existing event-level request checks and maps receipt failures to `idempotency_key_reused`. Persisted event shape and the normal write path are unchanged.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | Before the runtime fix, a corrupted `resulting_stream_revisions` receipt returned `committed=True` and `duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-red-20261203-02/red.log`. |
| GREEN regression | The same test passed after the fix: `1 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-green-20261203-01/green.log`. |
| Focused suite | Facility repair/compensation, maintenance-state owner/action/obligation, construction runtime/content and recipe content/construction/run receipt tests: `160 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-focused-20261203-01/focused.log`. |
| Registered selection | `m3-3-facility-repair-replay-receipts.json`: `selected=2 problems=0 improvements=0`. It retains the settlement receipt node and adds the compensation receipt node. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, all `problems=0 improvements=0`. Outputs are under `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-selections-32f1e98c-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Pytest temporary paths and output were on F:. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the persisted resulting revision map and asserts the exported store snapshot is unchanged. Exact duplicate behavior and the existing semantic event checks were covered by the focused suite. Other malformed receipt fields and durable reopen for this compensation retry were not exercised. U1–U10 Architecture v2 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert 32f1e98c1a849af1de0acc0a1ee2c0bc8192a162`.
