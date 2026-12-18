# Organization qualification outbox worktree full-backend run

Date: 2026-12-11

## Scope

This run covers the mixed, uncommitted A worktree. It is evidence for that working-tree composition only. It does not verify an individual commit, a clean branch checkout, or `integration`.

The run used Python `3.12.2`, SQLite `3.43.1`, and imported `app` from `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `PYTHONPATH` pointed to the A worktree backend. The configured Python executable `D:\Temp\paralls-g0-py312\Scripts\python.exe` was unavailable in this environment, so the run used `D:\python\python.exe`.

## Result

Backend full suite: `3 failed, 11471 passed, 2 skipped, 2 xfailed, 244 warnings in 1271.03s`, exit code `1`.

| Test | Observed failure |
|---|---|
| `backend/tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Python could not import `tokenizers`. |
| `backend/tests/test_population_cold_ready_gate.py::test_cold_ready` | The generated report lacked the `resource_bounds` key expected by the test. |
| `backend/tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | The spawned process inherited empty `GIT_CONFIG_VALUE_0`; Git rejected the config and fixture generation failed. |

These failures are outside the Organization qualification path. This run does not attribute them to the Organization change. The Organization focused suite and six-file combination remain separately recorded in H-A-699/H-A-700 and their own logs.

## Raw evidence

- Pytest output: `F:/paralls-verification/thread-a/a-organization-qualification-outbox-full-20261211-01/pytest.log`
- Exit code: `F:/paralls-verification/thread-a/a-organization-qualification-outbox-full-20261211-01/exit-code.txt` (`1`)
- Environment: `F:/paralls-verification/thread-a/a-organization-qualification-outbox-full-20261211-01/environment.log`
- Pytest temporary root: `F:/paralls-verification/thread-a/a-organization-qualification-outbox-full-20261211-01/pytest-temp/`

The run directory did not preserve the original launcher command string. The exact pytest summary and failure traces are preserved in `pytest.log`.

## Status

- Mixed A worktree backend full run: executed, failed as reported above.
- Organization qualification source/test and selection: separate A-worktree evidence, see H-A-699 and H-A-700.
- Harness all, clean checkout, submitted commit, and integration: not run.
- No commit, push, merge, cleanup, or ref movement was performed for this run.
