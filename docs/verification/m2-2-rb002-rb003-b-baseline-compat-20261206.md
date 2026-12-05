# R-B-002 / R-B-003 compatibility delivery for the B Morale reader baseline

## Scope and commit

- B baseline: `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` on `thread-b/morale-read-as-20261203`.
- Delivery commit: `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`, parented directly by the B baseline.
- Branch: `thread-a/morale-b-compat-20261206`, pushed to `origin/thread-a/morale-b-compat-20261206`.
- Changed paths: Pool runtime and tests, Organization qualification runtime and tests.
- `integration` and `main` were not modified.

## Regression reproduction

On unmodified B baseline `5252b2cf`, the four added cases produced `3 failed, 4 passed`:

- Pool initialization rejected `event_time` as an unexpected keyword.
- Organization qualification rejected `organization:garrison:east@1`.
- Malformed Organization references were already rejected.

The exact pytest log is `F:/paralls-verification/thread-a/rb002-rb003-b-baseline-20261206-01/pytest.log`.

## Change and verification

- `PoolAuthorityService.initialize` now accepts an optional non-negative integer `event_time`. It flows through event persistence and `_append`; an explicit timestamp is included in the idempotency digest. Existing callers without a timestamp retain their behavior.
- Organization qualification accepts registered hierarchical references with non-empty colon-separated segments and a version suffix. Empty segments, missing/multiple version separators, and whitespace remain invalid.
- Under Python `3.12.2`, SQLite `3.43.1`, and `PYTHONPATH=F:/codex-temp/thread-a-morale-input-fix-20261206/backend`, both complete test files returned `60 passed, 2 warnings`, exit `0`. `app.__file__` resolved inside the isolated B-baseline worktree.
- Raw environment and test output are under `F:/paralls-verification/thread-a/rb002-rb003-b-compat-20261206-01/`.
- Verification is against B's reader baseline and the two changed-path test scope. No B reader acceptance suite, frozen architecture selections, full backend, Harness `all`, deployment, live Unreal, or siege run is claimed.

## Consumption

B can cherry-pick only `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` directly onto `5252b2cf`. It is independent of A's other branch commits because it is a child of the exact B baseline and touches only the two reported interfaces and their tests. This does not establish the shared `integration` baseline, full M2-2/U7 acceptance, or Architecture v2 completion.
