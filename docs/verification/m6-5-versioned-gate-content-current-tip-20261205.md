# M6-5 Versioned Facility Gate content current-tip revalidation

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `3cb4b0f0ea9e41fbbfb5faa69d1a1de82ba4d176`
- Python: `3.12.2`, interpreter `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- All temporary pytest output for this run was under F:.

## Approved content

The project owner approved `gate-03` as the first formal versioned Facility content. The package values are Pool bounds `0–100`, initial value `100`, breach enter/exit thresholds `40/45`, and `impact_kind:battering-ram@1` delta `-20`. They are loaded from `county_siege_facility@1.0.1` and the combined `county_siege_morale_presence@1.0.3` package. Existing package versions remain available.

## Verified

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe' -B -m pytest -q `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  backend/tests/test_information_production_wiring.py `
  backend/tests/test_owner_declaration_registry.py `
  backend/tests/test_rule_pack_validator.py `
  backend/tests/test_package_migration_runtime.py `
  -p no:cacheprovider `
  --basetemp='F:\paralls-verification\thread-a\gate-content-current-tip-3cb4b0f0-20261205-03\pytest-tmp'
```

Result: `265 passed, 6 warnings in 11.08s`, exit `0`.

Raw output:

- `F:\paralls-verification\thread-a\gate-content-current-tip-3cb4b0f0-20261205-03\environment.log`
- `F:\paralls-verification\thread-a\gate-content-current-tip-3cb4b0f0-20261205-03\focused.log`

## Static-only and unverified

- Static package inspection confirms the approved values and package pins are unchanged at this tip.
- This is A-branch content evidence. It does not prove the values are present on `integration` or in deployment.
- Full backend, Harness `all`, live Unreal transport, production deployment and a complete siege flow were not run in this revalidation.
- Architecture v2 and M6-5 are not complete. The full backend and broader process/scheduler work remain open.

Conclusion level: versioned Gate content on the A branch is verified by the focused suite. Integration/deployment remains unverified.
