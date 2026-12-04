# M2-2 Morale input blockers at current A tip

## Result

Both B-reported interface defects have fixes on A's branch. They are not absent from A's implementation. They remain unavailable to B's common baseline until the merge executor selectively transfers the relevant Pool and Organization inputs into `integration`.

| B reference | A implementation | Verification |
|---|---|---|
| R-B-002, Pool initialization lacks historical time | `d2db862ff11fe26b3cada65048e2e96d7dfc30d6` adds backward-compatible optional `event_time`, stores it on the event, and includes it in the idempotency digest. `4b2caed10e5edee433f2004cb55761eab4d56b9a` and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` pass casualty time through Morale initialization/refold. | Exact-commit Pool tests: `22 passed, 2 warnings`. See `m2-2-pool-initialize-event-time-20261203.md`. |
| R-B-003, registered hierarchical Organization ref rejected | `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b` accepts non-empty colon-separated path segments while retaining malformed-reference rejection. | Exact-commit Organization qualification tests: `40 passed, 2 warnings`, including durable reopen/read of `organization:garrison:east@1` and malformed IDs. See `m2-2-organization-hierarchical-ref-20261203.md`. |

## Current-tip verification

At A code tip `9051bfca2493fbdb63aed9cbae376ed8ebbafff2`, the combined focused run of `tests/test_pool_runtime.py` and `tests/test_organization_qualification_runtime.py` returned `62 passed, 2 warnings`.

- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend` and `app.__file__` resolved inside the A worktree.
- Raw output: `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-01/`.
- P-1 five-family scan of the staged evidence/handoff and current code/test slice returned `patterns-scanned=5 credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m2-2-b-morale-input-p1-20261204-01/p1-scan.log`.

### Fresh recheck at A tip `1c0d2d5e`

- Re-ran Pool, Morale refold, and Organization qualification tests together. Result: `68 passed, 2 warnings`.
- Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`; `app.__file__` resolved to the A worktree.
- Pytest temporary files and raw output are under `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-03/` (`environment.log`, `focused.log`, and `pytest/`).
- This rechecks A-side code at the current branch tip. It does not establish that either fix is present on `integration` or on B's latest remote branch.
- P-1 scan of the staged documentation additions found `patterns-scanned=5 credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-03/p1-scan.log`.

## Integration boundary and dependencies

The verified remote A branch contains both fix commits. No integration or main ref was changed. At the observed `origin/integration` tip, the Organization qualification authority, event schema registration, and historical read implementation already exist; the A-vs-integration runtime diff for that module is the hierarchical-reference pattern change. The Pool runtime and Morale refold runtime are absent from `origin/integration`, so `d2db862f` alone cannot be applied as a usable Morale dependency. Pool/Morale dependencies require a selective merge plan covering the relevant foundational commits rather than only the final timestamp fix.

For the narrow Organization reference fix, the required implementation commit is `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`; the existing Organization history/schema implementation does not need to be reintroduced based on the current integration tree comparison. For Pool/Morale, A has not declared a minimal integration closure in this note because the runtime is absent from integration and must be transferred as a coherent unit by the merge executor.

## Limits

This verifies the A-side interfaces only. It does not verify B's positive Morale `GameplayReadAs` path, selector/session/clock wiring, cross-role or cross-faction isolation, or checkpoint + tail reader. It does not verify a merged integration baseline, full backend suite, Harness all, production Gate values, or complete siege. M2-2/U7 remains incomplete.
