# A tip full backend regression at `bc5de554`

## Baseline and environment

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `bc5de554255d2e37324119b83bb503b5381dd92e`
- Python: `3.12.2` from `D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- Raw output: `F:\\paralls-verification\\thread-a\\full-backend-current-tip-20261202-bc5de554\\`

## Command and raw result

Before pytest, `PYTHONPATH` was set to the A worktree `backend` directory.

```text
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q backend/tests
5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings in 1243.47s (0:20:43)
exit_code=1
```

The environment probe recorded the expected interpreter, import path, and SQLite version in `environment.log`.

## Failure classification

- `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` failed because the environment lacks the optional `tokenizers` package.
- `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` failed because the local Godot parser could not resolve `CharacterMotor`.
- `test_population_cold_ready_gate.py::test_cold_ready` failed because the recovery report lacked `resource_bounds`.
- `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` failed because the child process inherited invalid `GIT_CONFIG_VALUE_0` configuration.
- `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` failed because the local Godot parser could not resolve `CharacterEmbodimentAssetRegistry`.

These failures match the previous A-tip full-run categories. No failure identifies the A-owned Bond, Owner, Organization qualification, Facility/Production input, or replay-audit changes as its cause.

## Scope and conclusion

This is merged-state evidence for the current A worktree. It does not prove any individual slice, M2-2/U7, M1-5, Harness all, production Gate values, deployment, live Unreal transport, complete siege, or Architecture v2 completion. The full backend run did not pass.

The pytest temporary directory was under `D:\\codex-temp\\user-temp\\pytest-of-User\\` and is shared with other runs. It was not removed or moved because ownership of its contents could not be established safely. The untracked `Godot/` and `backend/0` paths were preserved.
