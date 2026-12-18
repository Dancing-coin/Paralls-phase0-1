# Architecture v2 target-two current A-worktree full backend run

Date: 2026-12-11

## Source and environment

- A branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Scope: mixed, uncommitted A worktree.
- Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, imported `app` from the A worktree.
- The inherited launcher environment contained 21 `GIT_CONFIG_*` variables, including empty `GIT_CONFIG_VALUE_0`. Only the pytest child process had these variables removed. No Git configuration or persistent environment was changed.
- The full-run pytest temp root was `F:\paralls-verification\thread-a\a-target2-full-backend-current-20261211-02\pytest-temp\`.

## Full backend result

Command, run from the repository root:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-target2-full-backend-current-20261211-02\pytest-temp F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests
```

Result: **17 failed, 11,457 passed, 2 skipped, 2 xfailed, 245 warnings in 1306.14s**, exit `1`.

Failure groups from the original full-run log:

1. `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` failed because Python package `tokenizers` is unavailable. Environment probe confirmed `tokenizers_available=False`.
2. `test_population_cold_ready_gate.py::test_cold_ready` failed the resource bound: history row counts grew from 397 at 24 windows to 461 at 40, payload ratio was 1.22735 against 1.1, and sampled VM work was 5,900 versus 6,200. The standalone verifier report is retained under the pytest basetemp `test_cold_ready0\gate\report.json`.
3. Fourteen parameterized `test_population_harness_evidence.py::test_nested_gameplay_evidence` cases failed while writing nested reports with `FileNotFoundError` under the long F-drive temp path.
4. `test_population_process_outbox_recovery.py::test_original_owner_outbox_recovers_after_hard_kill[before_done]` failed reading `pending.json` after `PermissionError` writing it under the same long temp root.

The first invocation used `backend` as the working directory and stopped at collection with 54 `ModuleNotFoundError` errors for `scripts`/`backend`; it is retained separately at `a-target2-full-backend-current-20261211-01` and is not the full-suite result above. The corrected full invocation ran from the repository root.

The `test_cold_ready` test and verifier are unchanged in the A worktree and at HEAD. The test history includes a prior corrective change `80ce4b6051815001c07921866e509b90931063e6`, which restored the strict fixed-history resource thresholds after an earlier incorrect diagnosis and fixed an O(H) status-tag startup scan. The current report still fails the intended invariant: runtime query rows and serialized bytes grow from 24 to 40 histories. This path concerns character-agent session recovery, outside the Architecture v2 gameplay Owner/runtime lane. No change to the test threshold or this runtime was made.

## Follow-up of temp-path-sensitive failures

The 14 nested Harness cases and the outbox recovery case were rerun with a short F-drive temp root `F:\pv\tmp`. Together with `test_cold_ready`, the focused command returned `15 passed, 1 failed, 2 warnings in 56.94s`, exit `1`. All 14 Harness cases and the outbox recovery case passed with the short temp root. `test_cold_ready` reproduced its failure with the resource-bound report still showing 397/461 rows and payload ratio 1.22735. Raw output and report are under `F:\pv\a11-12\` and `F:\pv\tmp\base\test_cold_ready0\gate\report.json`.

This establishes that the 15 temp-path failures are environment/path-sensitive in this run. It does not convert the full backend run into a pass. The missing tokenizer and cold-ready resource bound remain unresolved.

## Status and limits

- Full backend: executed and failed as reported.
- All 157 registered selection manifests and frozen five: separate zero-difference evidence in `a-selection-refresh-current-a-20261211.md`; those selections do not override this full-suite result.
- Harness `all`, clean checkout, isolated commit, integration and M8: not verified.
- No code, Pack, ref, integration, or main change was made. No commit, push, merge, or cleanup was performed.
