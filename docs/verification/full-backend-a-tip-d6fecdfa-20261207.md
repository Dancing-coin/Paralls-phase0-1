# A-tip full backend regression

## Baseline and environment

- A tip: `d6fecdfa89311b4b65eb00c67a0712cc903778c3`.
- Python: `D:\python\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH` pointed to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and `app.__file__` resolved inside that worktree.
- Raw output: `F:\paralls-verification\thread-a\full-backend-current-d6fecdfa-20261207-01\pytest.log`.

## Merged-state full result

Command:

```text
D:\python\python.exe -m pytest -q backend/tests
```

Result: `11396 passed, 3 failed, 2 skipped, 2 xfailed, 244 warnings`, exit code `1`, elapsed `1656.79s`.

The three failures were:

1. `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` because the external `tokenizers` package is unavailable.
2. `test_population_cold_ready_gate.py::test_cold_ready` because the generated report has no `resource_bounds` field.
3. `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` because inherited `GIT_CONFIG_VALUE_0` is empty and Git exits 128.

These are merged-state full-suite results. They are not evidence for any individual M5-5 slice. The first failure is character-agent/external-environment owned. The latter two remain Population/Harness ownership or environment gaps recorded under H-A-558.

## Coverage status

- **已验证**: the full command ran against A tip and produced the exact counts above.
- **仅静态**: attribution of the three failures to ownership boundaries is based on failure signatures and prior reproductions.
- **未核实**: Harness `all`, deployment, live Unreal, complete siege, integration transplant, and full U7/U9 acceptance.
- This file does not claim Architecture v2, M5-5, U7, U9, or the full migration is complete.
