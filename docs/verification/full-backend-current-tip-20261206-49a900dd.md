# A current-tip full backend run

## Baseline and environment

- Tested A commit: `49a900dd506fc4857161ba6ecc2d17ea9c6cdf58` on `thread-a/ownership-bond-followup-20261121`.
- The commit updates coordination documentation only relative to `8aab4ee18bcafcec202498dd764e7011fa2742c5`; `backend/` and `packs/` have no changes in that range.
- Python: `3.12.2`; SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- The F-drive venv launcher delegates to `D:\python\python.exe` (also Python `3.12.2`). Test logs, pytest basetemp, and all new evidence were written under F:.
- Full-run output: `F:\paralls-verification\thread-a\full-backend-current-49a900dd-20261206-01\`. Environment: `environment.log`. Raw pytest output: `pytest.log`. Exit code: `exit-code.txt`.

## Full backend result

Command launched from the A worktree root with `PYTHONPATH` set to its `backend` directory:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\full-backend-current-49a900dd-20261206-01\pytest backend/tests
```

Raw result:

```text
5 failed, 11164 passed, 2 skipped, 2 xfailed, 227 warnings in 1599.49s (0:26:39)
exit=1
```

Failed nodes and observed errors:

| Node | Observed error | Evidence / attribution |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | `ModuleNotFoundError: No module named 'tokenizers'` while initializing the optional tokenizer provider. | Same optional dependency failure is documented at `docs/verification/full-backend-current-tip-20261205-8aab4ee1.md`. The calibration fixture is external to this A change. |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor`, followed by dependent GDScript type-inference errors. | Same node and parser failure documented at the prior A full run and parent probes in H-A-073. |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError: 'resource_bounds'` in the generated report. | This Population gate is outside the A code diff and has prior failures recorded in `handoff.md` H-A-098 and subsequent full-run records. |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Child Git process reports `missing config value GIT_CONFIG_VALUE_0`. | A clean-environment targeted rerun after removing inherited `GIT_CONFIG_*` variables returned `1 passed, 2 warnings in 15.80s`, exit `0`. Raw output: `F:\paralls-verification\thread-a\full-current-49a900dd-recovery-clean-env-20261206-01\pytest.log`. |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot 4.6.3 cannot resolve `CharacterEmbodimentAssetRegistry`, followed by dependent type-inference errors. | Same node and parser failure documented at the prior A full run. |

The full backend gate failed. The recovery measurement failure was reproduced as an inherited environment issue and passed when the malformed Git environment was removed. The other four match previously documented local calibration, Godot, and Population failures. This run does not establish a full-suite pass or any individual slice pass.

## Scope

- This is combined A-worktree full-suite evidence for the exact commit above.
- The focused recovery rerun is separate diagnostic evidence and does not change the full-run exit code.
- No code was changed to address the failures because the A code tree is unchanged from the previous full run and the failures are outside this documentation-only increment.
- Harness `all`, deployment activation, live Unreal transport, complete siege, and B's complete M2-2/U7 acceptance remain unverified. `integration` and `main` were not modified.
