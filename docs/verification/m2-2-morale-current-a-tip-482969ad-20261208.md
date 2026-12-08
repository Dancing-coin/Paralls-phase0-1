# M2-2 Morale current A-tip composition verification

## Source and environment

- Source revision `482969adb1dbd97e5ba209b49f0edbd5f1194201` on `thread-a/ownership-bond-followup-20261121`.
- The tracked worktree was clean before this documentation update. The existing untracked files and directories were left untouched.
- Python `3.12.2`, SQLite `3.43.1`; `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- `PYTHONPATH` was set to the A worktree `backend`. `TEMP` and `TMP` were redirected to this run's F-drive directory before pytest.
- Raw output: `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`.

## Verification results

- Focused command: `python -m pytest -q backend/tests/test_morale_read_as.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_morale_production_websocket.py backend/tests/test_websocket_connection_context.py`.
- Focused result: `75 passed, 10 warnings in 39.49s`, exit code `0`. The files cover the current A Morale reader, delivery-known source revision, Pool checkpoint use, historical qualification, production WebSocket route/session/actor binding, and M6-5 dispatch.
- Registered `m2-2-read-as-next-batch.json`: `selected=34 problems=0 improvements=0`.
- Replayed the B-published nine-node manifest `m2-2-b-morale-read-as-first-slice.json` against the current A checkout's collected tests: `selected=9 problems=0 improvements=0`. This checks the same node names against A's current test definitions and runtime, not B's exact source tree.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections: `24/12/87/56/990`, each `problems=0 improvements=0`.
- Selection logs and batch outputs are in the raw output directory above. The run did not execute the full backend suite or Harness all.

## Reconciliation with B's Morale report

- The published B ref `origin/thread-b/morale-read-as-20261203` resolves to `8600f7f30b5cdaed94707ca2a6362a489633b5f0`. B reports its focused suite as `176 passed, 6 warnings`, its Morale selection as `9/0/0`, and frozen selections as `24/12/87/56/990` with no differences. Those exact B results were not rerun from the B checkout in this A-tip run.
- Reader commit `5d5f25660303ea785dae9bed4e3d20786180b07e` is not an ancestor of A HEAD. This A run verifies A's current implementation and tests, not the combined B reader commit tree.
- B's nine-node manifest is tied to a fixture that loads `county_siege_facility@1.0.0`. A's current `M6_5_PACK 1.0.3` chain uses `county_siege_facility@1.0.1`. H-A-626's nine `pack_parent_unknown` failures came from overlaying B's then-current test source on A's earlier source. Replaying the nine node IDs against current A test definitions now passes. The historical failure does not describe current A behavior.
- The B ref `8600f7f3` is reachable at `origin/thread-b/morale-read-as-20261203`. No additional Organization input is needed. This run does not transplant or certify B's exact commit tree, and does not require A to add an old Facility `1.0.0` compatibility branch.

## Coverage boundary

- Verified here: the focused A-tip Morale production composition, the current A read-as selection, and all five frozen selections.
- Not established here: the exact B reader commit composition, integration acceptance, U7/U9, full backend, Harness all, deployment, live Unreal, or the complete siege flow.
- No integration, main, or B ref was changed.
