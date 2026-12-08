# M6-5 versioned Facility gate content verification

Date: 2026-12-08

## Scope

This verifies the approved first version of the Gate content through the versioned production package loader at A source HEAD `aa45b88ba207ae2383b5f00bc450c1628a1e7c7a`. No runtime or pack source was changed in this evidence unit.

The resolved package chain in `test_versioned_facility_content_supplies_the_production_gate_profile` is `county_siege_facility@1.0.1` plus `county_siege_morale_presence@1.0.3`, composed as M6-5 package version `1.0.3`. The resolved profile for `gate-03` carries integrity range `0–100`, initial integrity `100`, breach entry below `40`, breach exit above `45`, and battering-ram impact `-20`.

## Verification

Command, from the A worktree root, with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`:

```powershell
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\gate-content-a-current-tip-20261208-01\pytest-temp' backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_m6_5_siege_runtime.py
```

- Result: `71 passed, 6 warnings`, exit `0`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` = `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- The exact profile assertion is in `backend/tests/test_m6_5_siege_runtime.py::test_versioned_facility_content_supplies_the_production_gate_profile`. Layered event behavior is exercised by `backend/tests/test_facility_gate_layered_runtime.py`.
- Raw output: `F:/paralls-verification/thread-a/gate-content-a-current-tip-20261208-01/pytest.log`.

## Limits

This verifies pack resolution and the configured production profile through the M6-5 loader, plus the focused layered runtime tests. It does not verify a deployed environment, live Unreal input, a complete siege run, full backend, Harness all, U7 or U9. U1–U10 were not reassessed as part of this content verification. The earlier statement that production Gate values were not configured is superseded for this A source revision. M1-3 Pool production scheduling remains a separate open item.
