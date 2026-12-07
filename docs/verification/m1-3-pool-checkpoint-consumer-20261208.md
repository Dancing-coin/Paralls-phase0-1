# M1-3 Morale casualty refold consumes Pool checkpoints — 2026-12-08

## Baseline and scope

- A branch: `thread-a/ownership-bond-followup-20261121`, source parent `c2dbd22eefa0749f2ced34b5a4395135896be97b`.
- Change: route casualty refold's current Pool projection through `MoraleRefoldAuthority.projection`, which calls the checkpoint-aware `PoolProjector.rebuild_from_store` path. Add a regression that saves a Pool checkpoint and verifies the refold's first projection receives it.
- Selection `docs/verification/selection/m1-3-pool-checkpoint.json` now has 18 nodes and declares `head: working-tree`. It is current-tree evidence, not an exact-source baseline manifest.

## Verification

- Python `3.12.2`: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolves to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- SQLite `3.43.1`.
- Focused command: `python -m pytest -q backend/tests/test_morale_refold_runtime.py backend/tests/test_pool_checkpoint.py`.
- Focused result: `19 passed, 2 warnings`, exit `0`. Raw log: `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-20261208-01/pytest.log`.
- Frozen selection command used `docs/verification/absorb-main-3bf3418e/compare_selection.py` with the manifest above.
- Frozen selection result: `selected=18 problems=0 improvements=0`, exit `0`. Raw output: `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-selection-20261208-02/`.
- `git diff --check` is required before commit. Exact-commit detached-worktree verification is recorded after commit.

## Status and limits

- Verified: Morale casualty refold consumes a saved Pool checkpoint through the normal current-projection path, with the focused tests and registered selection above.
- Static: the code path delegates to `PoolProjector.rebuild_from_store`, whose checkpoint restoration and tail folding are covered by the Pool checkpoint tests.
- Not established: full backend, Harness all, the five frozen cross-domain selections, complete M1-3, U7, U9, deployment, live Unreal, complete siege, production checkpoint scheduling, or production D6 budget.
- This A-side fix does not independently validate B's reported Morale reader composition. B still owns publishing a reachable combined SHA and validating production session/actor binding and delivery-aware principal propagation.
- No integration, main, or B branch was modified.
