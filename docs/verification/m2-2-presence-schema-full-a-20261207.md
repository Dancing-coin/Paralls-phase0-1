# M2-2 Presence schema coverage and full-backend evidence

## Scope and revision

A checkout `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3`, with backend, packs and registered manifests identical to test acceptance commit `4fe19acbfb3b3a44f13a5666dd4de5927b44a39d`. This unit executes existing tests and registry assertions. It introduces no runtime behavior, schema or persisted-event changes.

Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` is 3.12.2 and SQLite is 3.43.1. Each test command sets `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend` and verifies `app.__file__` under that worktree. TEMP, TMP and absolute pytest base temp were set to F. The inherited TMPDIR remained on D during these commands. The Harness temporary-root diagnosis and cleanup are recorded below. The inherited environment contains `GIT_CONFIG_COUNT` and an empty `GIT_CONFIG_VALUE_0`. Those values were recorded and retained for the full run.

## Executed registry coverage

For each declaration in `PLACE_EVENT_SCHEMAS`, `ORGANIZATION_QUALIFICATION_EVENT_SCHEMAS` and `SIEGE_PHYSICAL_INPUT_EVENT_SCHEMAS`, the audit asserts exact equality with `create_stormnight_event_schema_registry().get(event_type, schema_version)`, membership in `gameplay_schema_event_types()`, and a nonunknown `FACT_TYPE_REGISTRY` domain. It also executes `FACT_TYPE_REGISTRY.validate_event_type_coverage()`.

| Declared event | Schema version | Graph registry domain | Result |
|---|---|---|---|
| `gameplay.presence.place_passability_changed` | 1 | presence | 已验证 |
| `gameplay.presence.place_passability_confirmed` | 1 | presence | 已验证 |
| `gameplay.organization.membership_qualification_recorded@1` | 1 | organization | 已验证 |
| `gameplay.facility.gate_impact_input_received` | 1 | facility | 已验证 |
| `gameplay.facility.gate_impact_input_received@2` | 1 | facility | 已验证 |
| `gameplay.presence.assessment_input_received` | 1 | presence | 已验证 |
| `gameplay.presence.assessment_input_received@2` | 1 | presence | 已验证 |

Raw `F:/paralls-verification/thread-a/m22-presence-schema-audit-2fc0e3bf-20261207-01/environment-and-factory.log` contains environment, exact revision, schema digests and assertion completion. `schema-rg.log` gives declaration/factory line numbers. This verifies factory and graph registry registration. Actual graph-database projection of every event is still unverified by this audit.

## Focused regression

```powershell
& $python -m pytest `
  backend/tests/test_gameplay_event_schema_registry.py `
  backend/tests/test_place_passability_runtime.py `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_siege_physical_input_runtime.py `
  -q --tb=short -p no:cacheprovider `
  --basetemp=F:/pv-a-pschema-1207-01/pytest
```

Actual `95 passed, 2 warnings in 1.97s`, exit 0. Raw `pytest.log` and `pytest-exit.txt` are in the schema-audit root. Existing tests cover schema aliases and write gates, historical Presence sources, qualification and signed input. The focused result applies to these four files.

## Full backend

```powershell
& $python -m pytest backend/tests -q --tb=short -p no:cacheprovider `
  --basetemp=F:/pv-a-full-2fc0-1207-01/pytest
```

Actual `5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings in 1611.87s (0:26:51)`, exit 1. Raw root `F:/paralls-verification/thread-a/m22-full-current-2fc0e3bf-20261207-01/` contains `environment.log`, `full.log`, `full-exit.txt` and empty `source-diff-after.log`. Backend, packs and selection source identity was unchanged after execution.

| Failed node | Fresh observed cause | Attribution depth |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | `ModuleNotFoundError` for `tokenizers`, through `character_agent/gateway/laya_provider.py` | Failure reproduced in this full run. Module ownership is static attribution |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor` in the probe | Failure observed. Godot import state and exact-parent comparison unverified |
| `test_population_cold_ready_gate.py::test_cold_ready` | Fixture child fails at Git source identity with missing `GIT_CONFIG_VALUE_0`, then the test reads absent `resource_bounds` | Report, generation log and traceback inspected |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Git source-identity subprocess exits 128 for missing `GIT_CONFIG_VALUE_0` | Traceback inspected |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot cannot resolve `CharacterEmbodimentAssetRegistry` in the probe | Failure observed. Godot import state and exact-parent comparison unverified |

`cold-ready-generation-24.log` preserves the failed child traceback in the raw root. No exact-parent comparison was run for these five nodes. Current evidence establishes failures at this checkout. It does not establish regression attribution by comparison.

## Harness all

```powershell
& $python scripts/verification/harness.py --profile all `
  --python-exe $python --export-evidence "$root/export"
```

Executed serially after backend pytest, exit 1. The `docs` profile fails at `superpowers_specs_have_plans=missing`. All subsequent profiles were unexecuted. The complete list is `export/harness-run-report.json` under `F:/paralls-verification/thread-a/m22-harness-all-2fc0e3bf-20261207-01/`. Its revision is `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3+dirty:a30f014db02d7cf56fb6e4de5dfecd365e19a081e0096f3ab87421ef4c5cbedc`. The dirty tracked changes were the current board and evidence documentation. `overall_harness_passed=false` and `cleanup_status=passed`.

Static inspection found all six plans already present. `scripts/verification/check_docs.py::_specs_without_plans` accepts `-implementation-plan.md`, `-implementation.md` or explicit `SPEC_PLAN_COVERAGE` entries. These pairs have shorter plan filenames and lack explicit mappings.

| Existing spec filename | Existing plan filename |
|---|---|
| `2026-11-24-m6-5-impact-gate-layered-execution-design.md` | `2026-11-24-m6-5-impact-gate-layered-execution.md` |
| `2026-11-24-m6-5-information-report-source-design.md` | `2026-11-24-m6-5-information-report-source.md` |
| `2026-11-25-m5-3-package-migration-design.md` | `2026-11-25-m5-3-package-migration.md` |
| `2026-11-29-architecture-v2-morale-owner-declaration-design.md` | `2026-11-29-architecture-v2-morale-owner-declaration.md` |
| `2026-12-02-architecture-v2-process-core-design.md` | `2026-12-02-architecture-v2-process-core.md` |
| `2026-12-02-production-process-adapter-design.md` | `2026-12-02-production-process-adapter.md` |

The verification checker is an unassigned shared path. Per AUTONOMY section two, H-A-552 escalates this blocker for its maintainer to verify the pairs and register their existing coverage. No checker or plan filename was changed in this unit.

### Temporary-root diagnosis and retention

Harness temporarily used `D:/codex-temp/user-temp/paralls-harness-d74fbcee175749a585d2971f505b86b1` despite F TEMP/TMP because inherited `TMPDIR=D:/codex-temp/user-temp` has precedence in Python tempfile. Runner cleanup reported passed and an explicit path-existence check returned false. Evidence export is on F. A diagnostic with TMPDIR, TEMP and TMP all set to F confirmed `tempfile.gettempdir()` resolves to F. Future commands set all three. This temporary D allocation departed from the user's F-only requirement.

Prior automatic approval review rejected owned-temp cleanup before execution. The earlier malformed pytest directory and `F:/pv-a-presence-4fe19acb-20261207-02` therefore remain. This unit does not retry that rejected deletion. Full-run diagnostic fixtures on F remain available. Unrelated untracked directories were preserved.

## Selection provenance and remaining gates

At code-identical acceptance `4fe19acb`, 133 registered manifests covered 881 selected-node executions and frozen five covered 1,169, all zero problems/improvements. See `m2-2-presence-production-spawn-a-20261207.md`. They were not rerun for this documentation-only unit.

Full backend and Harness all were executed and failed as recorded above. Actual graph database projection for every listed event, TCP deployment, production child writer dispatch, advancing-world child history, live Unreal and complete siege remain unverified here. No further Morale input contract is requested from B. No new owner, Gate parameter or historical qualification source was assumed.

## Unit DoD

U1 ownership attribution static. U2 and U3 schema/factory/discovery registration verified within the seven-version inventory. U4/U5/U6 retain focused-test coverage. U7 historical and transport evidence remains partial. U8 package migration not performed. U9 full backend and Harness all failed. U10 records current raw results and limitations. U11 existing registered selections reused. M2-2 and Architecture v2 remain open.
