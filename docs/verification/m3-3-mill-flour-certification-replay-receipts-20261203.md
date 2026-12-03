# M3-3 Mill-flour certification replay receipt validation

## Scope

Code commit `e25679a9051b248ef4db0e8021aae2bc03844445` validates the durable duplicate receipt before returning success from mill-flour output certification. It keeps the existing event checks and `idempotency_key_reused` rejection. No persisted event fields or event semantics changed.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. This bounded M3-3 extension is covered by the continuing Thread A authorization and was previously noticed in `docs/v2-coordination/comms/2026-12-03-thread-a.md`. It does not establish bilateral file ownership.

## Verification

| Check | Result |
|---|---|
| RED | Before the code fix, `test_inf1am_retry_rejects_corrupt_result_receipt_without_write` returned `committed=True, duplicate_replayed` for a corrupted `resulting_stream_revisions` map. The existing regression test was observed failing before the repair in the preceding implementation run. |
| Exact-commit focused suite | At `e25679a9051b248ef4db0e8021aae2bc03844445`, six certification, custody, mill-flour, market, purchase and application checkpoint/tail test files returned `76 passed, 6 warnings`, exit 0. Raw output: `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-03/focused.log`. |
| Registered selection | `m3-3-mill-flour-certification-replay-receipts.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-04/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree at the exact code commit were verified. Pytest temporary files and raw output were placed on F:. Environment output: `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-03/environment.log`. |
| P-1 | Five credential-pattern families scanned across code, tests, selection and documentation additions: `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-04/p1-scan-final.log`. |
| Invocation corrections | Run `...-01` used the wrong pytest working directory and exited 4 before collection. Run `...-02` named a nonexistent test file and exited 4 before collection. The corrected exact-commit run is `...-03`. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and checks that the store snapshot remains unchanged. Other malformed receipt fields and durable reopen for this exact retry were not exercised. U1-U10 migration status is unchanged. M3-3 remains in progress.

The code slice is independently revertible with `git revert e25679a9051b248ef4db0e8021aae2bc03844445`.
