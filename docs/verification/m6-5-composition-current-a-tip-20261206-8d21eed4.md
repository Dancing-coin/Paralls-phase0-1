# M6-5 composition current A-tip focused revalidation

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `8d21eed4ee3ccaf44d0e6815dcd487d1cf386386`
- `backend/` and `packs/` are unchanged relative to the previously verified Gate-content code tip `09eb8e783680a660c999115aaf9b3043e719542c`.
- Python: `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `PYTHONPATH`: this A worktree's `backend` directory.

## Command and result

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_siege_information_runtime.py `
  backend/tests/test_morale_refold_runtime.py `
  backend/tests/test_population_presence_production.py `
  backend/tests/test_information_production_wiring.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  --basetemp F:\paralls-verification\thread-a\m6-5-composition-a-head-8d21eed4-20261206-02\pytest-temp
```

Result: `120 passed, 6 warnings in 9.33s`, exit `0`.

Raw output is `F:/paralls-verification/thread-a/m6-5-composition-a-head-8d21eed4-20261206-02/focused.log`. Environment output is in the same directory as `environment.log`.

## Coverage and limits

The focused suite covers casualty-triggered Morale refold, duplicate dispatch idempotency, breach-to-Presence input behavior, signed Gate input to Facility, signed Presence assessment gateway, Information report publication/delivery, package loading, and durable recovery.

This run does not establish a complete siege from initialization through final reader output. B's positive Morale `GameplayReadAs` acceptance, full backend, Harness `all`, integration/deployment activation, and live Unreal transport were not run. M6-5 remains in progress and Architecture v2 is not complete.
