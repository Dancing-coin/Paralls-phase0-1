# M3-3 Facility public-use replay receipt validation

## Scope

Code commit `49052663bcb47ad198684681d662c3184439ee12` validates the durable duplicate receipt in `enable_facility_public_use` before returning replay success. It preserves the existing `facility_public_use_idempotency_key_reused` contract, request/event comparisons, and persisted event shape.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. This bounded M3-3 extension is covered by the continuing Thread A authorization and recorded in `docs/v2-coordination/comms/2026-12-03-thread-a.md`. It does not establish bilateral file ownership.

## Verification

| Check | Result |
|---|---|
| RED | Before repair, a corrupted `resulting_stream_revisions` map returned `committed=True, duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-red-20261203-01/red.log`. |
| Exact-commit focused suite | At `49052663bcb47ad198684681d662c3184439ee12`, the public-use, operational-verification and lifecycle-family test files returned `20 passed, 2 warnings`, exit 0. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-01/focused.log`. |
| Registered selection | `m3-3-facility-public-use-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree at the exact code commit were verified. Pytest temporary files and raw output were placed on F:. Environment output: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-01/environment.log`. |
| P-1 | Five credential-pattern families scanned across code, test, selection and documentation additions: `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-02/p1-scan-final.log`. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and checks that the complete store snapshot remains unchanged. Other malformed receipt fields and durable reopen for this retry were not exercised. The separate reinforced-mill public-use command has not been audited by this slice. U1-U10 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert 49052663bcb47ad198684681d662c3184439ee12`.
