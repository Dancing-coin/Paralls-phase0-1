# M3-3 Production finish output replay validation

## Scope

Validated `ConstructionProductionAuthority.settle_finish_run` duplicate behavior in `backend/app/gameplay/construction_production_runtime.py`. A committed `run_finished` event persists output quantity, output quality, and optional recipe provenance. Before this change, the duplicate branch validated the receipt and compared run/facility/recipe/tick identity, but did not compare those persisted output inputs.

The fix reconstructs the expected event payload from the retry request and requires exact payload equality after receipt validation. A changed output returns `idempotency_key_reused` with no event writes. An exact retry returns the committed receipt. Event types, payload schema, finish behavior, and storage APIs are unchanged.

The runtime is not assigned to A in `BOUNDARIES.md`. The narrowly scoped notice is `docs/v2-coordination/comms/2026-12-05-thread-a.md`. This work does not change file ownership.

## Environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Verification worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Python: `D:\Temp\paralls-g0-py312\Scripts\python.exe`, Python `3.12.2`
- SQLite `3.43.1`
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`

## RED and GREEN

- RED: the three new parameterized cases were copied into a detached `7675d6da` worktree without the runtime change. Changing `output_quantity`, `output_quality`, or `recipe_provenance` under the same idempotency key incorrectly returned `duplicate_replayed` in all three cases. Raw output: `F:\paralls-verification\thread-a\production-finish-replay-red-root-20261205-02\pytest.log`.
- GREEN focused command: `python -B -m pytest -q backend/tests/test_production_process_adapter.py backend/tests/test_recipe_production_construction.py backend/tests/test_recipe_production_finish_receipts.py backend/tests/test_m1_5_process_terminal_owner_receipts.py`. Result: `71 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\production-finish-replay-green-root-20261205-01\pytest.log`.
- The regression covers changed quantity, quality, and provenance, zero writes on rejection, and exact retry returning the existing receipt.
- `git diff --check` passed before documentation updates.

## Registered and frozen selections

- `m1-5-production-process-adapter.json`: `selected=33 problems=0 improvements=0`.
- All 130 registered Architecture v2 selections executed serially: 821 selected-node executions, `problems=0 improvements=0`.
- Frozen selections using `docs/verification/absorb-main-3bf3418e/compare_selection.py`: ownership `24`, modifier `12`, equipment `87`, inventory `56`, shared-replay `990`. Every group returned zero problems and zero improvements.
- Raw logs and per-selection outputs: `F:\paralls-verification\thread-a\production-finish-replay-selections-20261205-01\` and `F:\paralls-verification\thread-a\production-finish-replay-registered-20261205-01\`.

## Full backend

Command: `python -B -m pytest -p no:cacheprovider --basetemp F:/pv/ta/production-finish-replay-full-20261205-01/pytest-temp -q backend/tests`.

Result: `5 failed, 11135 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1, 1515.55 seconds. This is merged A-worktree evidence, not a per-commit result or a passing full suite. Python/SQLite/import details are in `F:\pv\ta\production-finish-replay-full-20261205-01\environment.log`; original output is `F:\pv\ta\production-finish-replay-full-20261205-01\pytest.log`.

Failed nodes:

| Node | Observed failure |
|---|---|
| `tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Optional `tokenizers` package is missing while the external tokenizer and evidence files are present. |
| `tests/test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot cannot resolve `CharacterMotor`, followed by inferred-type parse errors. |
| `tests/test_population_cold_ready_gate.py::test_cold_ready` | Recovery report has no `resource_bounds` field, causing `KeyError`. |
| `tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Child process inherited malformed `GIT_CONFIG_VALUE_0`; clean-environment isolated rerun returned `1 passed, 2 warnings`. |
| `tests/test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot cannot resolve `CharacterEmbodimentAssetRegistry` and related script types. |

The same five node names appear in the recorded M1-5 full run H-A-459. The recovery failure was independently isolated to inherited process environment in this run. The other four full-run failures were not rerun at a parent worktree in this increment.

## Status

- Verified: replay-input equality and exact retry behavior at the focused, registered, and frozen-selection depths above.
- Static: no claim is made about callers outside the inspected backend tests and Construction production adapter paths.
- Not verified: all full-suite failures resolved, Harness `all`, deployment, live Unreal transport, complete siege flow, M1-5 completion, or Architecture v2 completion.
