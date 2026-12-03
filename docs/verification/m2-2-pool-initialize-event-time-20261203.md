# M2-2 Pool initialization event time input

## Scope

Code commit `d2db862ff11fe26b3cada65048e2e96d7dfc30d6` adds a backward-compatible optional `event_time` to `PoolAuthorityService.initialize`. When provided, the value is validated, persisted on `gameplay.pool.initialized`, and included in the idempotency digest. Calls that omit it retain the prior digest and event shape.

## Verification

| Check | Result |
|---|---|
| RED | Before repair, both `initialize(..., event_time=7)` tests failed because the method rejected the keyword. Raw output: `F:/paralls-verification/thread-a/m2-2-pool-init-time-org-ref-red-20261203-01/red.log`. |
| Exact-commit focused suite | `backend/tests/test_pool_runtime.py`: `22 passed, 2 warnings`, exit 0. Raw output: `F:/paralls-verification/thread-a/m2-2-pool-init-time-d2db862f-20261203-01/focused.log`. |
| Registered selection | `m2-2-pool-initialize-event-time.json`: `selected=2 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:/paralls-verification/thread-a/m2-2-pool-init-time-d2db862f-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree at the exact code commit were verified. The test covers durable reopen, same-time retry replay, changed-time same-key rejection, and bool-time rejection. Pytest temp files and output were on F:. Environment: `F:/paralls-verification/thread-a/m2-2-pool-init-time-d2db862f-20261203-01/environment.log`. |
| P-1 | Five credential-pattern families scanned across code, tests, selection and documentation additions: `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/m2-2-pool-init-time-d2db862f-20261203-02/p1-scan-final.log`. |
| Full backend / Harness all | Not run. |

## Remaining M2-2 work

`MoraleRefoldAuthority.initialize` can forward its optional time to this API. The B-owned Morale writer, `GameplayReadAs` assembly, session/clock binding, and `main.py` route are not changed or verified by this input commit. M2-2/U7 remains incomplete.

The code slice is independently revertible with `git revert d2db862ff11fe26b3cada65048e2e96d7dfc30d6`.
