# A current mixed-worktree selection refresh

Date: 2026-12-11

## Source and environment

- A branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Source scope: current A mixed, uncommitted worktree.
- Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Source identity and runtime environment logs are under `F:\paralls-verification\thread-a\a-all-registered-frozen-current-20261211-01\`.

## Selection results

The frozen-baseline comparer `docs/verification/absorb-main-3bf3418e/compare_selection.py` was run sequentially against each of the 157 JSON manifests currently in `docs/verification/selection/`. Aggregate result: **157 manifests, 1,180 selected nodes, 0 problems, 0 improvements, all exit codes 0**.

The five frozen selections were also run. Results in selected/problems/improvements order:

| Selection | Result |
|---|---:|
| Ownership | 24/0/0 |
| Modifier | 12/0/0 |
| Equipment | 87/0/0 |
| Inventory | 56/0/0 |
| shared-replay | 990/0/0 |

Raw per-manifest logs and `registered-summary.csv` are in `F:\paralls-verification\thread-a\a-all-registered-frozen-current-20261211-01\registered\`. Frozen logs and `frozen-summary.csv` are in the sibling `frozen\` directory.

## Limits

- Results bind the mixed uncommitted A worktree. They do not verify an individual commit, clean checkout, branch publication, integration, full backend, Harness all, or M8.
- The full backend was not run. This evidence does not replace the latest recorded full-backend failures.
- No source or selection manifests were changed for this run. No commit, push, merge, or ref update occurred.
