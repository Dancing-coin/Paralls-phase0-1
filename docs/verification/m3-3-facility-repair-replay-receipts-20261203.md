# M3-3 Facility repair replay receipt validation

## Scope

Code commit `12a10dc1435fc628710a2e2e2f91f29996e4b311` validates the shared durable receipt before returning a duplicate facility repair. Existing request/event checks and the `idempotency_key_reused` error contract remain. Persisted event shape and the normal write path did not change.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded M3-3 R2 extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The regression returned `committed=True` for a receipt with corrupted `resulting_stream_revisions`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-repair-red-20261203-01/red.log`. |
| Focused suite | Facility repair/compensation, maintenance-state obligation/action/owner, and construction content tests: `103 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-repair-verification-20261203-02/focused.log`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are in `F:/paralls-verification/thread-a/m3-3-facility-repair-verification-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pytest temp files and logs were directed to F. |
| `git diff --check` | Passed. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and asserts the complete exported store snapshot is unchanged. Existing tests cover exact duplicate replay, changed-request rejection, projection tampering and compensation lifecycle. Other malformed receipt fields and durable reopen for the retry were not exercised. M3-3 remains in progress.
