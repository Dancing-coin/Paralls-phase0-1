# A tip full backend regression

Date: 2026-12-02

Branch: `thread-a/ownership-bond-followup-20261121`

Tested HEAD: `4ff7772339b3b3f08718114e25534a9326e6ebed`

## Environment

- Python: `3.12.2` (`D:\Temp\paralls-g0-py312\Scripts\python.exe`)
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Full-suite temporary files: `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-4ff77723\pytest-temp`

## Full backend result

The run completed in `1427.64s` with exit code 1:

```text
5 failed, 10969 passed, 2 skipped, 2 xfailed, 227 warnings
```

The exact failing nodes were:

```text
backend/tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage
backend/tests/test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract
backend/tests/test_population_cold_ready_gate.py::test_cold_ready
backend/tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle
backend/tests/test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration
```

Failure classification from the full raw log:

- `test_calibration_repair_contracts.py` fails because the configured environment lacks the `tokenizers` module (`ModuleNotFoundError`).
- The task45 Godot probe cannot resolve `CharacterMotor`, followed by dependent GDScript type inference errors.
- The task8 Godot probe cannot resolve `CharacterEmbodimentAssetRegistry`, followed by dependent GDScript type inference errors.
- `test_population_recovery_measurement.py` failed because the child process inherited invalid `GIT_CONFIG_*` settings and Git reported `missing config value GIT_CONFIG_VALUE_0`. A focused rerun with the inherited `GIT_CONFIG_*` variables removed passed this test.
- `test_cold_ready` initially failed with `KeyError: 'resource_bounds'`. A focused rerun with the Git environment cleaned still failed the test assertion because the generated report had `resource_bounds.passed == false`. The available report values included 394/458 SQL rows and 277858/341221 SQL payload bytes at history lengths 24/40. This is a real Population resource-bound gate failure in that runner. The A thread did not modify the Population runner/runtime as part of this verification.

The focused recovery rerun command was:

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
Remove-Item Env:GIT_CONFIG_COUNT -ErrorAction SilentlyContinue
Get-ChildItem Env:GIT_CONFIG_KEY_* | Remove-Item -ErrorAction SilentlyContinue
Get-ChildItem Env:GIT_CONFIG_VALUE_* | Remove-Item -ErrorAction SilentlyContinue
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q backend/tests/test_population_cold_ready_gate.py backend/tests/test_population_recovery_measurement.py --basetemp F:\paralls-verification\thread-a\full-failure-triage-20261202-4ff77723\pytest-temp-clean-git -p no:cacheprovider
```

Result:

```text
1 failed, 1 passed, 2 warnings
```

The passing node was `test_recovery_owner_probe_measures_original_startup_before_full_oracle`. The cold-ready resource-bound assertion remained failing. Raw full and focused outputs are retained at:

- `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-4ff77723\full.log`
- `F:\paralls-verification\thread-a\full-failure-triage-20261202-4ff77723\focused.log`
- `F:\paralls-verification\thread-a\full-failure-triage-20261202-4ff77723\focused-clean-git.log`

## Scope and status

This is a merged A-tip backend suite result. It does not establish any single commit or slice as the cause of the failures. The two Godot probe failures and the calibration dependency are outside the Architecture v2 A domain changes reviewed here. The recovery failure was environment contamination and passed under the cleaned Git configuration. The cold-ready probe still fails its real resource-bound assertion and remains unresolved.

No production Gate values were configured or verified in this run. The test above is the Population cold-ready resource-bound probe and does not provide production Gate evidence. `integration` and `main` were not modified.

The full frozen five-selection comparison, Harness all, deployment, live Unreal transport, complete siege, and full Architecture v2 acceptance remain unverified.
