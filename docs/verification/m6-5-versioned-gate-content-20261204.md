# M6-5 Versioned Facility Gate Content

## Scope and status

Implementation commit: `9a97a7282d80e94099009fafa14315900f92d444`, pushed to `thread-a/ownership-bond-followup-20261121`.

This A-branch slice makes the approved `gate-03` values the first versioned Facility content. The selected values are Pool bounds `0–100`, initial value `100`, integrity breach enter/exit thresholds `40/45`, and `impact_kind:battering-ram@1` impact delta `-20`.

The implementation adds `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3`. Existing Facility `1.0.0` and Morale/Presence `1.0.2` remain available and unchanged. Runtime startup resolves the selected package before constructing Facility authorities. `SIEGE_FACILITY_GATE_PROFILES_JSON` is no longer a runtime setting. The ignored A-worktree `.env` was not edited.

This verifies the versioned content on A's branch. It does not establish deployment configuration on `integration` or another production target, a complete siege flow, or Architecture v2 completion.

Project-owner approval was reconfirmed on 2026-12-05. The approved values remain the values in this versioned package. A current-tip focused revalidation at `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4` returned `265 passed, 6 warnings` using Python 3.12.2 and SQLite 3.43.1. Raw output: `F:\paralls-verification\thread-a\gate-content-current-tip-b96e5f3e-20261205-01\focused.log`; environment: `environment.log` in the same directory. This revalidation did not run the full backend, registered selections, Harness `all`, deployment, or complete siege.

## Package pins

Hashes below are the effective `load_pack` content hashes. The new `1.0.3` combined package resolves the listed Facility and Morale/Presence revisions.

| Package | Effective SHA-256 |
|---|---|
| `county_siege_facility@1.0.0` | `2a269e7bbb28fead6d6b8fe4546e55a3c5a1129914e4d48c772e2c95f8cae401` |
| `county_siege_morale_presence@1.0.2` | `4e294533b2f45f43980a502c1d0350bca821f9541046f1620c1c7108b553674c` |
| `county_siege_facility@1.0.1` | `9fa0f03d5f50c1055a1e4f1611494297493557f89ae566004512e25c69074af9` |
| `county_siege_morale_presence@1.0.3` resolved package | `12166351e5bd90b015ffbc90b4642316bec73aa20fd68c20c0e40f3cb71e9595` |
| `county_siege_morale_presence@1.0.3` loaded package | `b1680b7cd0923ef0d04f6216c2b350bbf146d981185b5bbea9c7fc1e655021c2` |

The `1.0.2` hash matches the previously recorded pin in `docs/verification/m1-3-morale-rulepack-20261128.md` and H-A-204. The package archive startup probe validated the deployed `1.0.1` and `1.0.3` hash pins.

## Verified

Environment: `D:\Temp\paralls-g0-py312\Scripts\python.exe`, Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` at `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `PYTHONPATH` pointed to this worktree's `backend`. Pytest basetemp, `TEMP`, and `TMP` for the focused, full, recovery-isolation, and selection runs were under F:. The full and selection commands removed inherited `GIT_CONFIG_*` variables from their child environment; their variable names are recorded in the respective F: run directories.

| Check | Result | Raw output |
|---|---|---|
| Focused Facility, M6-5, Information publication, Owner declaration, package validator, and package migration suite | `265 passed, 6 warnings` | `F:\paralls-verification\thread-a\m6-5-gate-focused-20261204-10\focused.log` |
| Default main startup smoke | All three Gate Pools initialized at `100`; the script and exact output are retained | `F:\paralls-verification\thread-a\m6-5-gate-startup-20261204-14\startup_smoke.py`, `startup-smoke.log` |
| Package identity and backward compatibility hashes | Existing Facility `1.0.0` and combined `1.0.2` hashes match recorded pins; new Facility `1.0.1` and combined `1.0.3` resolve to the recorded hashes | `F:\paralls-verification\thread-a\m6-5-gate-startup-20261204-14\package_hashes.py`, `package-hashes.log` |
| Deployment archive bootstrap contract test | `test_m6_5_runtime_can_bootstrap_from_deployment_manifest` passed in the focused suite | `F:\paralls-verification\thread-a\m6-5-gate-focused-20261204-10\focused.log` |
| M6-5 registered selections | Eight groups selected `5/19/26/3/3/8/29/6`; every group returned `problems=0 improvements=0` | `F:\paralls-verification\thread-a\m6-5-gate-selections-20261204-15\` |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/Shared replay selected `24/12/87/56/990`; every group returned `problems=0 improvements=0` | `F:\paralls-verification\thread-a\m6-5-gate-selections-20261204-15\` |
| Backend full suite | `5 failed, 11131 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, 1382.40 seconds | `F:\paralls-verification\thread-a\m6-5-gate-full-backend-20261204-11\backend-tests.log` |
| Isolated recovery retry | The full suite's `goal_proposal` hard-kill recovery node returned `1 passed, 2 warnings` on isolated retry | `F:\paralls-verification\thread-a\m6-5-recovery-isolated-20261204-12\isolated.log` |

Four full-suite failures were `test_all_22_repaired_budgets_equal_fixed_official_usage` because the local Python environment lacks `tokenizers`; Godot Task45 and Task8 probes because Godot cannot resolve their project types; and `test_cold_ready` because the generated Population report lacks `resource_bounds`. The fifth was a Windows `PermissionError` while the `goal_proposal` recovery test read `completed.json`; its isolated retry passed. The full suite itself did not pass.

## Registered selections and unit status

All 130 registered selection manifests were executed serially with the specified interpreter. The first pass exposed one stale test ID in `m2-2-facility-presence-source-contract.json`: `test_settings_reject_duplicate_gate_content_profiles` had been removed when the environment-backed profile setting was retired. The resulting pytest collection error skipped its 40-node batch and reported 41 missing nodes. The same selection returned `112 selected, problems=0, improvements=0` on a clean detached worktree at parent `4849cb15`, confirming the manifest mismatch was introduced by this unit's test replacement. The selection now substitutes `test_versioned_facility_content_supplies_the_production_gate_profile`, which asserts the new package-driven contract. Its fresh rerun returned `112 selected, problems=0, improvements=0`.

After substituting that rerun result, the 130 registered selections cover 817 selected test-node executions and total `problems=0 improvements=0`. The final frozen five rerun returned Ownership/Modifier/Equipment/Inventory/Shared replay `24/12/87/56/990`, all zero differences. Original and corrected logs, per-selection JSON, and summaries are under `F:\paralls-verification\thread-a\m6-5-gate-all-selections-20261204-16\` and `F:\paralls-verification\thread-a\m6-5-gate-final-selections-20261204-18\`. The original stale-manifest failure remains preserved in its raw log and is not counted as a passing run.

| Architecture v2 unit criterion | Status for this M6-5 slice |
|---|---|
| U1 Owner identity and classification | Not changed by this slice. Existing Production/Facility ownership is consumed; no Owner was added or reclassified. |
| U2 Owner declaration and FactType ownership | Not changed by this slice. Existing Facility and Morale/Presence declarations remain the inputs. |
| U3 EventSchema and graph visibility | No persisted event type or EventSchema changed. The existing event-registration assertions remain in the corrected registered selection. |
| U4 Shared mechanism use | Verified package-loader inheritance, content validation, archive resolution and hash pinning in focused tests and package probes. |
| U5 Committed Owner writes | Verified signed Gate input, Facility Owner settlement, and package-driven startup in the focused suite. |
| U6 Replay and durable recovery | Verified exact retry and durable recovery cases in focused tests. Broader event deletion or migration was not part of this slice. |
| U7 `GameplayReadAs` | Not changed. Positive Morale/Presence reader acceptance remains outstanding under M2-2. |
| U8 Checkpoint plus tail replay | Not covered by this slice's new acceptance. Existing historical-input evidence does not establish M6-5 package migration checkpoint-tail acceptance. |
| U9 Verification | Focused suite, all 130 registered selections, frozen five, startup and package-hash probes ran. Full backend exited 1 and Harness `all` stopped at `docs`, as recorded above. |
| U10 Evidence | This file records environment, exact package hashes, raw logs, selection correction, full-suite failures and unverified items. |
| U11 Selection registration | Updated the existing Facility/Presence source-contract selection to assert package-driven Gate content; 112-node rerun returned zero differences. |

P-1 staged-additions scan covered five credential-pattern families and returned `credential-pattern-hits=0`. Final raw output: `F:\paralls-verification\thread-a\m6-5-gate-final-selections-20261204-18\p1-scan-staged-final.log`.

## Commands

All commands ran from the A worktree root. The focused and full commands were:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  backend/tests/test_information_production_wiring.py `
  backend/tests/test_owner_declaration_registry.py `
  backend/tests/test_rule_pack_validator.py `
  backend/tests/test_package_migration_runtime.py `
  --basetemp='F:\paralls-verification\thread-a\m6-5-gate-focused-20261204-10\pytest'
```

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q backend/tests `
  --basetemp='F:\paralls-verification\thread-a\m6-5-gate-full-backend-20261204-11\pytest'
```

For each selection JSON listed below, the comparison command was:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -B `
  docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo 'F:\codex-temp\paralls-v2-thread-a-bond-20261121' `
  --selection '<selection-root>/<selection>.json' `
  --output 'F:\paralls-verification\thread-a\m6-5-gate-selections-20261204-15\<selection>'
```

The eight registered selections were `m6-5-facility-integrity`, `m6-5-gate-profile-contract`, `m6-5-information-report-source`, `m6-5-organization-roster`, `m6-5-place-output-types`, `m6-5-presence-passability`, `m6-5-impact-gate-layered-execution`, and `m6-5-production-wiring`, rooted at `docs/verification/selection`. Frozen selections `ownership`, `modifier`, `equipment`, `inventory`, and `shared-replay` were rooted at `docs/verification/absorb-main-3bf3418e` and written under `F:\paralls-verification\thread-a\m6-5-gate-selections-20261204-15\`.

The default startup and package-hash smoke commands were `& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' '<F: run directory>\startup_smoke.py'` and `& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' '<F: run directory>\package_hashes.py'`. The exact scripts are preserved beside their logs.

The focused suite first exposed two defects in test setup after startup began initializing the versioned Gate: the Owner declaration test pinned Facility `1.0.0`, and the Information report helper attempted to initialize a stream already initialized by startup. The package test now pins `1.0.1`. The publication helper reads the startup event and retains a standalone initialization path for isolated rejection tests. The exact corrected focused run passed.

## Harness all

`& 'D:\python\python.exe' scripts/verification/harness.py --profile all --python-exe 'D:\python\python.exe' --export-evidence 'F:\paralls-verification\thread-a\m6-5-harness-all-20261204-10'` stopped at the first `docs` profile with exit `1`. The reported failed check was `superpowers_specs_have_plans=missing`. Later profiles did not run. Raw console output is `F:\paralls-verification\thread-a\m6-5-harness-all-20261204-10-temp\harness-console.log`.

After renaming the new plan to the docs checker convention, a direct call to `check_docs.evaluate_docs` confirmed this M6-5 spec is paired. The repository check still reports six other specs without plans: `2026-11-24-m6-5-impact-gate-layered-execution-design.md`, `2026-11-24-m6-5-information-report-source-design.md`, `2026-11-25-m5-3-package-migration-design.md`, `2026-11-29-architecture-v2-morale-owner-declaration-design.md`, `2026-12-02-architecture-v2-process-core-design.md`, and `2026-12-02-production-process-adapter-design.md`. The direct checker result is `F:\paralls-verification\thread-a\m6-5-gate-final-selections-20261204-18\docs-check-current.json`. The Harness runner was not rerun because its prior run created managed temporary state under D: despite F: `TEMP/TMP`.

The harness created its managed transient run under `D:\codex-temp\user-temp\paralls-harness-b5e9cbdb09b840f0bc3c686ba9ad7dc0` despite `TEMP` and `TMP` being set to F:. It reported `harness_cleanup=passed`; the exact run directory was absent when checked after exit. No further Harness invocation was made.

An earlier compare-selection invocation used the wrong output-directory setup and a second stopped when the frozen selection path was incorrectly formed. Neither result is counted. The successful final runs are the raw outputs listed above.

## Remaining validation

- Production deployment, target-world package pins, live Unreal transport, and a complete siege flow were not run.
- Harness profiles after `docs` did not run.
- Full Architecture v2 acceptance and M6-5's broader unit criteria remain open.
