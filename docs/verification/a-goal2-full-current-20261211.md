# Architecture v2 target-two current A-worktree full backend run

Date: 2026-12-11

## Source and worktree

- Branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Upstream: `origin/thread-a/ownership-bond-followup-20261121` at `8db04b050e647b19bd8dba01fd75ff3398ec6a21`.
- `origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- Expanded worktree status: 260 paths, zero staged paths. No source refs changed.
- The run used the mixed, uncommitted A worktree. It is not a clean-checkout, single-commit, branch-remote, or integration result.

## Environment

- Executable: `F:\codex-temp\thread-a-python312\Scripts\python.exe`, Python `3.12.2`.
- SQLite `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- `PYTHONPATH` pointed to the A worktree backend. `PYTHONDONTWRITEBYTECODE=1` and `TMPDIR`/`TEMP`/`TMP` pointed under `F:\pv`.
- Process tracebacks resolved parts of the interpreter standard library through `D:\python\Lib`. The calibration test also probes and reads its configured D-drive evidence envelope. No test output path was configured on D. The calibration test's D-drive access is disclosed separately because it is outside this Architecture v2 task.

## Test runs

Whole-repository collection command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -v
```

Result: collection stopped before tests with `ModuleNotFoundError: No module named 'jsonschema'` from `scripts/verification/tests/test_motion_profile_contract.py`, exit `2`. No dependency files or Python packages were changed. Raw output is `F:\paralls-verification\thread-a\a-goal2-full-current-20261211-01\pytest-full.log`.

Backend full command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -v backend/tests --basetemp=F:\pv\ta-g2-full-20261211-01\backend-pytest\pytest
```

Result: `3 failed, 11488 passed, 2 skipped, 2 xfailed, 245 warnings in 1659.79s`, exit `1`, 11,495 tests collected. Raw output is `F:\paralls-verification\thread-a\a-goal2-full-current-20261211-01\pytest-backend-full.log`.

The three failures were:

1. `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage`. Its code checks `D:/Users/User/Documents/paralls-evidence/october-calibration-repair-20261014/diagnostic-run-v2/run-envelope.json` and `D:/laya-probe-cache/laya-multilingual/tokenizer/tokenizer.json`. Both paths existed, so the test read the evidence envelope. It then failed importing the optional `tokenizers` package. No D-drive writes were configured or made by this test command. This test and its external evidence are outside the Architecture v2 scope and were not rerun.
2. `test_population_cold_ready_gate.py::test_cold_ready`. In the first full run the generated report lacked `resource_bounds` because its child fixture process inherited the malformed Git environment. The test was rerun after removing only `GIT_CONFIG_*` variables from the local pytest process. It then produced the report but still failed the existing payload-growth bound. History rows were 397 at 24 windows and 461 at 40. Payload grew from 278,834 to 342,197 bytes, ratio `1.2272427322349497` against tolerance `1.1`. The report and manifest are preserved as `cold-ready-report.json` and `cold-ready-manifest.json` in the external evidence directory. This performance gate is outside the Architecture v2 gameplay Owner lane.
3. `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle`. Its child Git command failed on inherited empty `GIT_CONFIG_VALUE_0`. Rerunning the two environment-sensitive nodes with `GIT_CONFIG_*` removed made this node pass.

The sanitized follow-up result was `1 failed, 1 passed, 2 warnings in 49.39s`, exit `1`. Raw output is `F:\paralls-verification\thread-a\a-goal2-full-current-20261211-01\pytest-env-sanitized-followup.log`. The exact Recovery node was also rerun alone and returned `1 passed, 2 warnings in 15.84s`, exit `0`, with output `pytest-recovery-git-env-fix.log` in the same directory.

## Information command ruling

The project lead selected canonical Pack commands `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset`, while retaining existing `reference_data.*` runtime input compatibility. This matches the current H-A-767 mixed-worktree implementation and its focused evidence (`294 passed, 5 warnings`; `siege_information 28/0/0`, `reference_data 16/0/0`, `information_owner_closure 4/0/0`). No code change was needed for this ruling.

The ruling does not provide a production trusted-ingress authentication contract or authorize the outstanding shared `backend/app/main.py` ReferenceData route. H-A-774 remains open. Dataset production Gateway/L5, dataset `GameplayReadAs`, deployed v2 manifest selection, Harness all, clean checkout, integration, and M8 remain unverified.

## Artifact handling

All command logs and the cold-ready report/manifest are under `F:\paralls-verification\thread-a\a-goal2-full-current-20261211-01`. Three pytest temporary roots created under `F:\pv` remain present. A recursive cleanup request for those exact roots was rejected by the command safety review, so they were left intact. Existing worktree artifacts were not cleaned or changed intentionally.

## Status

- Backend full suite: executed and failed as recorded above. No whole-suite pass claim.
- Current focused Information contract: previously verified at mixed A-worktree scope. The command-name ruling changes no code.
- Harness `all`, clean checkout, isolated commit verification, integration, deployment, and M8: not run or not verified by this record.
- No commit, push, merge, reset, or integration/main ref change.

## Post-record documentation check

After adding H-A-775 to the evidence, board, handoff, and daily log, the docs Harness profile returned `overall_docs_passed=True`, all six checks proved, `overall_harness_passed=True`, cleanup passed, exit `0`. Command: `F:\codex-temp\thread-a-python312\Scripts\python.exe scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\a-goal2-docs-after-full-20261211-01`. The run-scope and process temp variables were rooted under `F:\paralls-verification\thread-a\tmp-goal2-docs-full-20261211-01`. This is documentation consistency evidence only. Exported report: `F:\paralls-verification\thread-a\a-goal2-docs-after-full-20261211-01\harness-run-report.json`; command log: `F:\paralls-verification\thread-a\tmp-goal2-docs-full-20261211-01\harness-docs.log`.
