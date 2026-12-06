# Information report fixture recheck (2026-12-06)

## Scope and baseline

- A worktree: `F:/codex-temp/a-morale-b-reader-compat-20261206`.
- Branch and code baseline: `thread-a/morale-b-reader-compat-20261206`, `1c78f9ab3a45e5677aeb0e3e86fb831896f3aed5`.
- The only pre-existing worktree modification was `backend/tests/test_information_production_wiring.py`.
- Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/a-morale-b-reader-compat-20261206/backend` and `app.__file__=F:/codex-temp/a-morale-b-reader-compat-20261206/backend/app/__init__.py`.

## Change and verification

The HTTP report-publication fixture now reuses the already committed Gate-03 integrity initialization event and its stream revision when the fixture runs after another test has initialized that stream. On a fresh stream it still initializes the pool before applying the breach. This prevents the fixture from assuming revision 1 when the shared test store already contains the initialization event.

Fresh focused verification command:

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-morale-b-reader-compat-20261206\backend'
& 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider '--basetemp=F:\paralls-verification\thread-a\a-current-morale-input-and-information-fixture-20261206-02\pytest-temp' backend/tests/test_information_production_wiring.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py
```

Result: `72 passed, 6 warnings`, exit code 0. Environment output is `F:/paralls-verification/thread-a/a-current-morale-input-and-information-fixture-20261206-02/environment.log`; test output is `.../focused-rerun.log`.

The frozen selections were rerun with `docs/verification/absorb-main-3bf3418e/compare_selection.py`:

| Selection | Result | Raw output |
|---|---:|---|
| `m6-5-gate-profile-contract` | `selected=19 problems=0 improvements=0` | `F:/paralls-verification/thread-a/a-current-morale-input-and-information-fixture-20261206-02/m6-5-gate-profile-contract.log` |
| `m6-5-impact-gate-layered-execution` | `selected=29 problems=0 improvements=0` | `F:/paralls-verification/thread-a/a-current-morale-input-and-information-fixture-20261206-02/m6-5-impact-gate-layered-execution.log` |
| `m6-5-production-wiring` | `selected=6 problems=0 improvements=0` | `F:/paralls-verification/thread-a/a-current-morale-input-and-information-fixture-20261206-02/m6-5-production-wiring.log` |
| `siege_information` | `selected=28 problems=0 improvements=0` | `F:/paralls-verification/thread-a/a-current-morale-input-and-information-fixture-20261206-02/siege_information.log` |

The initial current-run pytest invocation was rejected before test collection because PowerShell passed an empty `--basetemp` argument. The first selection invocation was rejected because its output directory had been pre-created. Neither attempt ran tests or produced comparison results. The corrected invocations above completed successfully.

## Existing full-backend result

The recorded full backend run at this A worktree returned `10,961 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1, in 26:33. Raw output: `F:/paralls-verification/thread-a/information-report-fixture-full-20261206-01/pytest.log`. The five failures were:

1. `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` — `tokenizers` dependency unavailable.
2. `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` — Godot could not resolve `CharacterMotor`.
3. `test_population_cold_ready_gate.py::test_cold_ready` — generated report omitted `resource_bounds`.
4. `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` — child process received empty `GIT_CONFIG_VALUE_0` and Git rejected the command configuration.
5. `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` — Godot could not resolve `CharacterEmbodimentAssetRegistry`.

This is a failed full-suite run and is recorded separately from the focused and frozen-selection results. It does not establish that the five failures are caused by this fixture change.

## B feedback on R-B-002 and R-B-003

The reported input contracts are implemented in A commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, already in this branch history. `PoolAuthorityService.initialize(event_time=...)` persists the optional event time and includes it in the idempotency digest when supplied. `OrganizationQualificationAuthority` accepts the registered hierarchical reference `organization:garrison:east@1`; malformed references remain rejected. The commit's focused tests returned `60 passed, 2 warnings`, with frozen selections `2/0/0` and `5/0/0`. Current-tip revalidation is recorded in `docs/verification/m2-2-rb002-rb003-b-reader-port-20261206.md`.

B's feedback therefore identifies a baseline integration gap. Its reader branch must include the bounded A input commit before positive Morale reader verification. A has not modified `integration` or `main`. B's positive `GameplayReadAs` reader, historical session behavior, cross-role/faction matrix, and checkpoint-tail acceptance remain outstanding. M2-2/U7 is incomplete.

## Coverage limits

- Verified here: the Information production wiring fixture with Pool and Organization qualification regressions, plus four frozen selections.
- Existing full backend: failed as listed above.
- Not verified: full backend after this focused rerun, Harness `all`, deployment environment loading, live Unreal transport, complete siege, and B's positive Morale reader acceptance.
