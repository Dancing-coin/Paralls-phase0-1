# M3-3 Facility operational verification replay receipt validation

## Scope

Code commit `1724c7736f303828bcdb228c9a36ff3d2f05e465` validates the persisted duplicate receipt before returning success from `verify_facility_operationally`. It preserves the existing `idempotency_key_reused` contract, request/event comparisons and persisted event shape. A corrupted resulting-revision map is rejected without writes.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. This bounded extension is registered in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing Thread A authorization. It does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | Before the runtime fix, a corrupted `resulting_stream_revisions` receipt returned `committed=True, duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-red-20261203-01/red.log`. |
| Focused suite | `backend/tests/test_inf1ai_facility_operational_verification.py`: `22 passed, 2 warnings`, exit 0. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-focused-20261203-01/focused.log`. |
| Registered selection | `m3-3-facility-operational-verification-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each with zero problems and improvements. Raw summaries: `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-selections-1724c773-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Pytest output and temporary paths were on F:. |
| P-1 | Five credential-pattern families scanned across code, test, selection, and documentation additions: `credential_pattern_hits=0`. Final scan output: `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-selections-1724c773-20261203-01/p1-scan-final.log`. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and asserts the complete store snapshot is unchanged. Existing tests cover exact duplicate replay and the reused-key error contract. Other malformed receipt fields and durable reopen for this retry were not exercised. U1-U10 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert 1724c7736f303828bcdb228c9a36ff3d2f05e465`.
