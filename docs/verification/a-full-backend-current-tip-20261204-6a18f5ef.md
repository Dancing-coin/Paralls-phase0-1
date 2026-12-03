# Thread A full backend at current tip

## Baseline and environment

- Branch `thread-a/ownership-bond-followup-20261121`, source HEAD `6a18f5ef982a92299cbdab52966d766c48611df5`.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved inside this A worktree.
- Raw output: `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-20261203-01/`.
- The execution shell inherited Codex `GIT_CONFIG_*` variables, including an empty `GIT_CONFIG_VALUE_0`. The run command and exact environment are retained in `environment.log` and `full-backend.log`.

## Full backend result

Command:

```powershell
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests -o cache_dir=F:\paralls-verification\thread-a\a-full-current-6a18f5ef-20261203-01\cache --basetemp F:\paralls-verification\thread-a\a-full-current-6a18f5ef-20261203-01\pytest
```

Result: exit `1`, `5 failed, 11096 passed, 2 skipped, 2 xfailed, 227 warnings` in `1366.48s`.

| Failed node | Observed reason | Follow-up |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Optional `tokenizers` package is unavailable in this Python environment. | Environment-dependent; not changed. |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot headless parser cannot resolve `CharacterMotor`, then reports dependent inferred-type errors. | Existing Godot probe failure; not changed. |
| `test_population_cold_ready_gate.py::test_cold_ready` | The generated report has no `resource_bounds` key, producing `KeyError`. | Existing Population cold-ready failure; not changed. |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Its child Git command fails with `missing config value GIT_CONFIG_VALUE_0`. | Rerun alone with inherited `GIT_CONFIG_*` variables removed returned `1 passed, 2 warnings`; raw output is `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-recovery-env-check-20261204-01/`. |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot headless parser cannot resolve `CharacterEmbodimentAssetRegistry`. | Existing Godot probe failure; not changed. |

The recovery measurement failure is confirmed as an inherited process environment defect by the isolated clean-environment rerun. The full-suite result remains failed. The other four nodes were not modified or rerun individually in this evidence pass.

P-1 scanned five credential-pattern families across the staged additions and returned `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-20261203-01/p1-doc-additions.log`.

## Scope

The run exercised the entire backend test tree at the pushed A tip, including the Morale initialization timestamp propagation in `7a191ebd`. It does not establish a passing full regression gate. Harness all, production Gate values, deployment, live Unreal transport, complete siege, and the missing Status Process content policy remain unverified or pending. No changes were made to `integration` or `main`.
