# M3-1 failure attribution at A tip 2026-12-06

## Source and environment

- A full-run source `5fbc60411155b5bad02e1e3ec101065b75fe8b71`, parent `fead5d835619f6ab4a40f9110f7fd61e72156b42`.
- Python `3.12.2`, SQLite `3.43.1`, `app.__file__` under the A worktree.
- Original full-run evidence `F:/paralls-verification/thread-a/m31-full-current-5fbc6041-20261206-01/full-backend.log`.
- Parent recheck raw output `F:/paralls-verification/thread-a/m31-parent-failures-20261206-02/`.
- Recovery recheck raw output `F:/paralls-verification/thread-a/m31-current-hardkill-recheck-20261206-01/`.

## Failure attribution

| Node | Current tip | Exact-parent recheck | Attribution | Status |
|---|---|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | failed with `ModuleNotFoundError: tokenizers` | failed with the same missing package | external optional tokenizer dependency, outside A ownership | 未通过，未修 |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | failed because Godot cannot resolve `CharacterMotor` | failed with the same parse error | existing Godot project/type registration issue, outside A ownership | 未通过，未修 |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | failed because Godot cannot resolve `CharacterEmbodimentAssetRegistry` | failed with the same parse errors | existing Godot project/type registration issue, outside A ownership | 未通过，未修 |
| `test_population_cold_ready_gate.py::test_cold_ready` | failed with missing `report[resource_bounds]` | setup failed when the caller-owned raw output parent did not exist | original run exposes a report-contract failure, exact-parent rerun was setup-invalid | 未通过，未修 |
| `test_population_process_cognition_recovery.py::test_original_owner_provider_pending_survives_hard_kill_without_reingest[character]` | failed waiting for `stable.json` | passed, `1 passed, 2 warnings` | prior failure was transient/shared-run interference | 已二分通过 |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | failed with empty inherited `GIT_CONFIG_VALUE_0` | same failure when child inherited the invalid config | runner environment/configuration issue, outside A ownership | 未通过，未修 |

The exact-parent command used the same Python and source revision. The hard-kill recheck used a fresh raw directory and the A worktree with the empty `GIT_CONFIG_*` variables removed from the invoking process. The measurement test itself launches a child with the invalid configuration inherited from the test environment, so it remains an environment failure rather than an A runtime regression.

## Gate conclusion

The focused M3-1 suite and dedicated selection passed. The combined full backend remains `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings` at the recorded current tip, and M3-1 remains `待门禁`. The five stable failures require their owning calibration, Godot, or harness/environment lanes. A made no changes to those lanes. No integration or main ref changed.

## Verification grade

- 已验证：exact-parent reproduction for tokenizer and Godot failures, fresh hard-kill recovery pass, Python/SQLite/import identity.
- 仅静态：cold-ready failure ownership because the exact-parent retry had an invalid output-parent setup before reaching the assertion.
- 未验证：full backend after external dependencies are repaired, Harness `all`, deployment, live Unreal, and Architecture v2 completion.
