# M3-1 OwnerCommitBuilder current A-tip verification

## Scope and environment

- A branch: `thread-a/ownership-bond-followup-20261121`.
- Tested HEAD: `5fbc60411155b5bad02e1e3ec101065b75fe8b71`.
- Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Full-backend raw output: `F:\paralls-verification\thread-a\m31-full-current-5fbc6041-20261206-01\`.
- Focused raw output: `F:\paralls-verification\thread-a\m31-current-5fbc6041-20261206-02\`.
- M3-1 selection raw output: `F:\paralls-verification\thread-a\m31-current-5fbc6041-20261206-03\`.

## Verification

- Full backend command: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\m31-full-current-5fbc6041-20261206-01\pytest-tmp F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests`.
- Result: `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings in 1378.04s`, exit `1`.
- Failures: `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` (missing Python `tokenizers` package); `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` (Godot cannot resolve `CharacterMotor` and dependent inferred types); `test_population_cold_ready_gate.py::test_cold_ready`; two population recovery measurement/owner tests; and `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`.
- These failures are outside the M3-1 OwnerCommitBuilder selection and focused test scope. No baseline comparison was run for the failures in this verification, so this attribution is scope-based and not a complete per-failure bisection.
- Focused OwnerCommitBuilder and migrated-consumer tests returned `202 passed, 2 warnings in 3.57s`, exit `0`.
- `docs/verification/selection/m3-1-owner-commit-builder.json` returned `selected=7 problems=0 improvements=0`, exit `0`.
- The full-backend run is not a passing gate. The current A-tip M3-1 work remains `待门禁`.

## Coverage limits

- Registered and frozen selections were last run against the equivalent code tree `04ad9e7235992e2283ed292b4f83e42d8984a65e`; the current tip adds a WebSocket test change. They were not rerun here.
- Harness `all`, integration application, deployment, live Unreal, complete siege, B's combined Morale reader acceptance, and full U1-U10 gate review were not run.
- No `integration` or `main` ref changed. Existing untracked worktree items were left untouched.
