# M2-2 B Morale blocker and current integration audit

## Baselines

- A branch before this note was `a6aaee54aa540334673af4cedb66069364da07ea`. Commit `0c49002a4bb8cd0ab1bafa9d07a223cb4b94e264` records documentation only.
- `origin/integration` was fetched and resolved to `cd79102589670d64ac8d8b342dd91673c4d710e3` (`integration-2026-12-03`). No integration or main ref was changed.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw A output is under `F:/paralls-verification/thread-a/m2-2-b-morale-input-blockers-current-tip-20261204-02/`.

## Organization qualification dependency closure

The qualification input delivery is already in the fetched integration history. Its four integration commits are:

1. `f3c59c8ab52f7a7be534a97088a06bb210a87d2c` adds optional persisted `GameplayEvent.event_time`.
2. `a1e835d9db546ff8f7834bd6237556ba4fa6109a` carries forward validated Owner duplicate receipts.
3. `ee5eef2bd51088c0f08c5b66d0e0394d5c9f1d50` adds the Organization qualification runtime, event schema registration, historical query, checkpoint-tail tests, Organization graph-domain assertion, and selection.
4. `95b649f7dde982b19d386670f46384e7ce378c78` preserves domain replay errors in the qualification delivery.

All four are ancestors of `cd79102589670d64ac8d8b342dd91673c4d710e3`. This is the minimal qualification contract already delivered to integration, independent of other A migrations. The report that this qualification delivery remains only on A is stale for the fetched integration baseline. A B checkout based before `cd791025` may still need to refresh its baseline.

The remaining R-B-003 delta is `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`. It changes the organization-reference validator and adds tests for `organization:garrison:east@1`, durable reopen, same-reference reads, and malformed IDs. The commit applies cleanly on `cd791025`. In a detached worktree at that integration SHA, cherry-picking it produced test commit `9761ce2f836c134dd838a60f94ba70a301b10d4b`; `test_organization_qualification_runtime.py` returned `40 passed, 2 warnings`. Raw output is under `F:/paralls-verification/thread-a/orgqual-int-verify-20261204-01/`.

## R-B-002 and A-tip revalidation

A's Pool initialization fix is `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`. It adds optional `event_time`, persists it, and includes it in the idempotency digest. Morale timestamp forwarding is in `4b2caed10e5edee433f2004cb55761eab4d56b9a` and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31`.

The fetched integration tree does not contain `pool_runtime.py` or `morale_refold_runtime.py`. These timestamp commits therefore cannot be integrated alone as a usable Morale dependency. The merger needs a coherent Pool/Morale dependency selection from A. No code or runtime was transferred into integration by this audit.

At A code tip `a6aaee54`, `backend/tests/test_pool_runtime.py` and `backend/tests/test_organization_qualification_runtime.py` returned `62 passed, 2 warnings`, exit 0. This verifies the A-side interfaces, not B's reader.

## Completion boundary

- **Verified**: qualification delivery ancestry on current integration; isolated application of `7fa0ea22` and 40 qualification tests; A Pool/qualification tests with 62 passes.
- **Static only**: Pool and Morale runtime files are absent from the fetched integration tree; commit dependency closure for their integration is not included in this qualification delivery.
- **Still open**: B's positive Morale `GameplayReadAs`, selector/session/authoritative-clock binding, cross-role and cross-faction behavior, checkpoint + tail reader verification, and a shared integration baseline containing the Pool/Morale closure. M2-2/U7 remains incomplete.

P-1 scanned the staged evidence and coordination additions across five credential-pattern families and found zero hits. Raw output is `F:/paralls-verification/thread-a/m2-2-b-morale-blockers-integration-current-20261204/p1-scan.log`.
