# M1-3 Morale casualty refold consumes Pool checkpoints — 2026-12-08

## Baseline and scope

- A branch: `thread-a/ownership-bond-followup-20261121`, source parent `c2dbd22eefa0749f2ced34b5a4395135896be97b`, implementation commit `6c2fca9617156276abca29a32fa58084b0982398`.
- Change: route casualty refold's current Pool projection through `MoraleRefoldAuthority.projection`, which calls the checkpoint-aware `PoolProjector.rebuild_from_store` path. Add a regression that saves a Pool checkpoint and verifies the refold's first projection receives it.
- Selection `docs/verification/selection/m1-3-pool-checkpoint.json` now has 18 nodes and declares `head: working-tree`. It is current-tree evidence, not an exact-source baseline manifest.

## Verification

- Exact-commit verification used a detached worktree at `6c2fca9617156276abca29a32fa58084b0982398` and Python `3.12.2` at `D:\python\python.exe`. The previously used `F:\codex-temp\paralls-g0-py312\Scripts\python.exe` path was absent and was not used for the exact-commit result.
- Exact-commit `PYTHONPATH=F:\codex-temp\a-m1-3-checkpoint-verify-6c2fca96\backend`; `app.__file__` resolved inside that detached worktree.
- SQLite `3.43.1`.
- Focused command: `python -m pytest -q backend/tests/test_morale_refold_runtime.py backend/tests/test_pool_checkpoint.py`.
- Initial working-tree result: `19 passed, 2 warnings`, exit `0`. Exact-commit focused result: `19 passed, 1 warning in 0.98s`, exit `0`. Exact-commit raw log: `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-commit-6c2fca96-20261208-03/pytest.log`.
- Frozen selection command used `docs/verification/absorb-main-3bf3418e/compare_selection.py` with the manifest above.
- Working-tree frozen selection result: `selected=18 problems=0 improvements=0`, exit `0`. Exact-commit selection result: `selected=18 problems=0 improvements=0`, exit `0`. Exact-commit raw output: `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-commit-6c2fca96-20261208-02/`.
- `git diff --check` passed before commit. Exact-commit detached-worktree verification completed, and its temporary worktree was removed.

## Status and limits

- Verified: Morale casualty refold consumes a saved Pool checkpoint through the normal current-projection path, with the focused tests and registered selection above.
- Static: the code path delegates to `PoolProjector.rebuild_from_store`, whose checkpoint restoration and tail folding are covered by the Pool checkpoint tests.
- Not established: full backend, Harness all, the five frozen cross-domain selections, complete M1-3, U7, U9, deployment, live Unreal, complete siege, production checkpoint scheduling, or production D6 budget.
- This A-side fix does not independently validate B's reported Morale reader composition. B still owns publishing a reachable combined SHA and validating production session/actor binding and delivery-aware principal propagation.
- Commit `6c2fca9617156276abca29a32fa58084b0982398` was pushed to `origin/thread-a/ownership-bond-followup-20261121`. No integration, main, or B branch was modified.
