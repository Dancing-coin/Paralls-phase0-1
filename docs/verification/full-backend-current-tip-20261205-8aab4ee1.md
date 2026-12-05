# A current-tip full backend run

## Baseline and environment

- Tested commit: `8aab4ee18bcafcec202498dd764e7011fa2742c5` on `thread-a/ownership-bond-followup-20261121`.
- Python: `3.12.2` from `D:\python\python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH` pointed to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Run and pytest temporary output were stored on F: under `F:\paralls-verification\thread-a\a-full-backend-8aab4ee1-20261205-01\`.

## Command and result

From the A worktree root, with `PYTHONPATH` set to its `backend` directory, the run executed the complete backend pytest suite serially with the existing F-drive pytest temporary root. Raw output is `pytest.log`; environment evidence is `environment.log`.

```text
4 failed, 11165 passed, 2 skipped, 2 xfailed, 226 warnings in 1780.45s (0:29:40)
pytest_exit=1
```

The failing nodes were:

| Node | Observed failure |
|---|---|
| `backend/tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | The test entered its external calibration fixture path and provider initialization failed because the optional local tokenizer dependency was unavailable. |
| `backend/tests/test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot could not resolve `CharacterMotor` while parsing the headless probe. |
| `backend/tests/test_population_cold_ready_gate.py::test_cold_ready` | The generated report had `resource_bounds.passed=false` for the cold-ready measurements. |
| `backend/tests/test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot could not resolve `CharacterEmbodimentAssetRegistry` while parsing the headless probe. |

These failures concern local calibration dependencies, Godot probes, and the Population resource-bound gate. This run does not establish that they are baseline failures because no parent comparison was run. It does not attribute them to Architecture v2 changes.

## Scope

- This is a full backend run of the merged A worktree at the stated commit, not evidence that any individual commit or slice passes independently.
- The full backend gate did not pass. The four failed nodes remain open for separate triage with the owning workstreams.
- This run did not execute the frozen ownership, modifier, equipment, inventory, or shared-replay selections. It did not run Harness `all`, deployment, live Unreal transport, or a complete siege.
- No `integration` or `main` ref was modified.
