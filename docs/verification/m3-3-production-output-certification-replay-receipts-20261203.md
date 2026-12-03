# M3-3 Production output certification replay receipt validation

## Scope

Code commit `3abda0b3e0e8ffad28d16f1bcaefa699ddda2b6a` validates the durable duplicate receipt in `settle_production_output_certification` before returning replay success. It retains the existing family, correlation and causation checks, `idempotency_key_reused` result, and persisted event shape.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. This bounded extension is registered in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing Thread A authorization. It does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | Before the fix, a corrupted `resulting_stream_revisions` receipt returned `committed=True, duplicate_replayed`. Raw output: `F:/paralls-verification/thread-a/m3-3-production-output-certification-red-20261203-01/red.log`. |
| Focused suite | Certification, custody, mill-flour certification, market eligibility, reinforced-mill purchase and application checkpoint/tail files: `75 passed, 6 warnings`, exit 0. Raw output: `F:/paralls-verification/thread-a/m3-3-production-output-certification-selections-3abda0b3-20261203-01/focused.log`. |
| Registered selection | `m3-3-production-output-certification-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each with zero problems and improvements. Raw summaries: `F:/paralls-verification/thread-a/m3-3-production-output-certification-selections-3abda0b3-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree at commit `3abda0b3` were verified. Pytest output and temporary paths were on F:. |
| P-1 | Five credential-pattern families scanned across code, tests, selection and documentation additions: `credential_pattern_hits=0`. Final scan output: `F:/paralls-verification/thread-a/m3-3-production-output-certification-selections-3abda0b3-20261203-01/p1-scan-final.log`. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and asserts that the complete store snapshot remains unchanged. Existing tests cover exact retry, changed correlation, event validation and checkpoint/tail projection. Other malformed receipt fields and durable reopen for this retry were not exercised. U1-U10 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert 3abda0b3e0e8ffad28d16f1bcaefa699ddda2b6a`.
