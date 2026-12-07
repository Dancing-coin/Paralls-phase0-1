# M1-3 Facility/Production Pool checkpoint consumer — 2026-12-08

## Scope

- Commit `e10de192` routes Facility integrity and layered gate reads through `PoolProjector.rebuild_from_store`.
- The paths now restore the newest compatible checkpoint and fold the event tail for initialization and signed-impact revision checks.
- No shared storage core, model, economy, inventory, integration, main, or B branch files were changed.

## Verification

- Python `3.12.2` from `D:\python\python.exe`.
- `PYTHONPATH` pointed to this A worktree backend and `app.__file__` resolved under `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- RED before implementation: two layered checkpoint tests failed because all observed `checkpoint` arguments were `None`.
- Current-worktree focused command covered Facility layered, Facility integrity, signed siege input, and Pool checkpoint tests. Result `62 passed, 5 warnings`, exit `0`.
- Detached worktree at commit `e10de192` ran the same command. Result `62 passed, 5 warnings`, exit `0`. The temporary worktree was removed.
- Registered Pool checkpoint selection used `docs/verification/selection/m1-3-pool-checkpoint.json`. Result `selected=18 problems=0 improvements=0`, exit `0`. Raw output is under `F:\paralls-verification\thread-a\m1-3-facility-pool-consumer-20261208-02\`.
- Frozen cross-domain selections were run after the code commit on the same A tip. Ownership `selected=24 problems=0 improvements=0`, Modifier `12/0/0`, Equipment `87/0/0`, Inventory `56/0/0`, and shared-replay `990/0/0`, all exit `0`. The shared-replay raw output is under `F:\paralls-verification\thread-a\m13-facility-checkpoint-frozen-shared-replay-20261208-01\`.
- `git diff --cached --check` passed before the code commit.

## Status and limits

- Verified: Facility integrity and layered gate initialization and signed-impact reads consume saved checkpoints through the normal Pool projector path. Checkpoint and tail behavior is covered by the focused Pool tests.
- Static: the three production call sites were identified by `rg` and changed to the store-aware projector.
- Not run: the full backend, Harness all, complete M1-3/U7/U9, deployment, live Unreal, complete siege, automatic checkpoint scheduling, and production D6 budget.
- This unit does not establish Architecture v2, M1-3 overall completion, M2-2/U7, U9, or a merge decision.

## Publication

- Commit `e10de192` is the independently verifiable A code slice. Documentation and frozen-selection receipt are published in `e1d35c02`, which is the current pushed A tip.
- No integration, main, or B branch was modified.
