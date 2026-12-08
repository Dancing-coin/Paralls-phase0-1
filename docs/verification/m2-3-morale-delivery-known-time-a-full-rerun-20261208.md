# Morale delivery-known-time A working-tree regression rerun

## Tested state

- Branch: `thread-a/ownership-bond-followup-20261121`.
- Git HEAD: `fb14e04da3bdc566cd8a0bc9d70b5d5626915fff`.
- The run used the existing uncommitted A working tree. Its tracked diff SHA-256 after verification was `b2ce442a13f19c9eef634cba733e1bb25d7353c04641da26a97c710dccaed376`.
- At test start, the tracked diff covered `backend/app/gameplay/read_as.py` and six related Morale/WebSocket/Presence test files. The evidence and coordination updates were written after testing. Existing untracked files and directories were left in place.
- Python reported `3.12.2`; SQLite reported `3.43.1`. `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- The F-drive virtual-environment entry point launched the run. The Python subprocess resolved to `D:\python\python.exe`, also Python `3.12.2`. `TEMP`, `TMP`, `PYTEST_DEBUG_TEMPROOT`, `PYTHONPYCACHEPREFIX`, pytest basetemp, and all run output were explicitly directed to the new F-drive run directory. Inherited `GIT_CONFIG_*` variables were recorded and removed for the test process, then `GIT_CONFIG_COUNT=0` was set.
- Environment and raw full pytest output are under `F:\paralls-verification\thread-a\full-backend-morale-delivery-20261208-01\`.

## Registered and frozen selections

`docs/verification/absorb-main-3bf3418e/compare_selection.py` completed 149 registered manifests with 1,101 selected-node executions, followed by the five frozen selections. All 154 comparisons exited `0` with `problems=0 improvements=0`. The frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections were `24`, `12`, `87`, `56`, and `990` nodes respectively.

Raw per-manifest summaries and logs are under `F:\paralls-verification\thread-a\m23-morale-delivery-selections-20261208-03\`. Its `environment.log` records the A import path and SQLite version. Selection counts can overlap and are reported as executions, not unique test IDs.

## M2-3 behavior represented by the current worktree

- `GameplayReadAs` checks Organization qualification at the requested historical tick before searching recipient-private reports for the source Morale event. Qualification expiration and revocation return no fact.
- The reader walks the committed Morale stream in reverse and accepts the first exact source event for which Information proves recipient delivery at `as_of_tick`. The exact Pool source revision is then projected, and both revision and `event_time` are checked against the source event. `known_time` and freshness come from the Information report view.
- The delivery-aware vectors cover an undelivered first revision, a later undelivered Morale update that must not replace the delivered revision, subsequent delivery of that revision, historical grant, expiration/revocation, SQLite reopen with checkpoint plus nonempty tail, and read-side zero writes. Updated WebSocket, production spawn/loopback TCP and siege reader fixtures publish a signed recipient-private report so their expected results match this contract.
- The source traversal follows the M2-3 contract to identify the newest eligible source revision that is actually delivered. It calls the already-existing `InformationAuthority.read_report_for_source` API and its report/receipt validation. Historical source-discovery scaling was separately measured in `docs/verification/m2-3-source-read-scaling-a-20261207.md`; this pass did not rerun that benchmark or make a D6 latency claim.
- This pass verifies the existing dirty implementation and tests through registered/frozen selections and the full backend. It does not establish a standalone commit checkout, production report issuer/recipient configuration, deployment, live Unreal or complete siege.

## Full backend

Command:

```powershell
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider `
  --basetemp F:\paralls-verification\thread-a\full-backend-morale-delivery-20261208-01\pytest-basetemp `
  backend/tests
```

Result: `2 failed, 11,404 passed, 2 skipped, 2 xfailed, 245 warnings in 1627.33s (0:27:07)`, exit code `1`.

The failures were:

| Node | Observed failure |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | `ModuleNotFoundError: No module named 'tokenizers'` while loading the optional tokenizer for the externally sealed calibration evidence. |
| `test_population_cold_ready_gate.py::test_cold_ready` | The generated Population report had `resource_bounds.passed == false`, so the assertion failed. |

Neither failed test file is part of this working diff. Prior A full-backend reports record both failure families. This run did not compare either failure against a clean checkout at `fb14e04d`, so it is not a direct-parent attribution or a passing full-suite gate. The two skipped SQLite WAL-checkpoint nodes remain environment-unverified with SQLite `3.43.1`.

## Scope and remaining verification

- The 149 registered manifests and five frozen selections are verified for this working-tree state.
- A fresh focused rerun of the six changed Morale/WebSocket/Presence test files plus `test_siege_information_runtime.py` returned `131 passed, 10 warnings` in `64.78s`, exit `0`. Raw output is `F:\paralls-verification\thread-a\morale-delivery-focused-final-20261208-01\focused.log`.
- Full backend is non-green. The raw report and exact failure details are in `pytest.log`; the process exit code is in `exit-code.txt`.
- `git diff --check` returned `0`; Git emitted only CRLF-to-LF normalization warnings for three test files.
- Harness `all`, U9, deployment, live Unreal, complete siege, and an integration transplant were not run.
- M6-5 Gate content is versioned and its focused current-tip tests are recorded in H-A-623. Deployment and a complete siege remain unverified.
- No integration, main, or B branch change was made during verification.
- The diff fingerprint above identifies the tested code/test diff. It predates and does not include the later evidence, board, handoff, or daily documentation edits.
- The tested implementation and evidence were committed as `659b94ef82f7918252aa14dd409964e5f5328ec7` and pushed to `origin/thread-a/ownership-bond-followup-20261121`. The remote ref was queried after push and matched that SHA. No protected branch or B ref was updated.
