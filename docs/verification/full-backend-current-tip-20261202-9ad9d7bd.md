# Full backend regression at A tip

- Scope: merged-state regression on A branch tip, not evidence for any individual slice.
- HEAD: `9ad9d7bd2e1b0da618f6f1e04b8f60f0a7770e01`.
- Environment: Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests -v` with `PYTHONPATH` set to the A worktree `backend`.
- Raw output: `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-9ad9d7bd\pytest.log`.
- Environment output: `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-9ad9d7bd\environment.log`.

## Result

`5 failed, 10966 passed, 2 skipped, 2 xfailed, 227 warnings` in `1231.88s`, exit code `1`.

Failed nodes:

- `backend/tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage`
- `backend/tests/test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract`
- `backend/tests/test_population_cold_ready_gate.py::test_cold_ready`
- `backend/tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle`
- `backend/tests/test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`

The two prior `record_pending` failures are absent after commit `29fd5697`. This result is merged-state evidence and does not establish M3-3, M2-2/U7, Architecture v2 completion, or any individual slice passing.

## Unverified

Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified.
