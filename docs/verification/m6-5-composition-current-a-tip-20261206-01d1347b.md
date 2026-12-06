# M6-5 composition current A-tip verification

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `01d1347b7037e1fa839c1f5f3288f5c49984a732`
- Python: `3.12.2` from `D:\python\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Test and comparer temporary output was placed under the unique F-drive root `F:\paralls-verification\thread-a\m6-5-current-a-head-01d1347b-20261206-01\`.

## Focused tests

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
D:\python\python.exe -B -m pytest -q `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_siege_information_runtime.py `
  backend/tests/test_morale_refold_runtime.py `
  backend/tests/test_morale_read_as.py `
  backend/tests/test_population_presence_production.py `
  backend/tests/test_information_production_wiring.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_pool_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  --basetemp F:\paralls-verification\thread-a\m6-5-a-current-01d1347b-20261206-01\pytest-temp
```

Result: `138 passed, 6 warnings in 11.00s`, exit `0`.

Raw log: `F:\paralls-verification\thread-a\m6-5-a-current-01d1347b-20261206-01\focused.log`.

## Registered and frozen selections

Ran serially with `docs/verification/absorb-main-3bf3418e/compare_selection.py`, Python `3.12.2`, A-worktree `PYTHONPATH`, and unique per-selection output directories. Every command exited `0`.

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| M6-5 Facility integrity | 5 | 0 | 0 |
| M6-5 Gate profile contract | 19 | 0 | 0 |
| M6-5 layered Gate execution | 29 | 0 | 0 |
| M6-5 Information report source | 26 | 0 | 0 |
| M6-5 Organization roster | 3 | 0 | 0 |
| M6-5 Place output types | 3 | 0 | 0 |
| M6-5 Presence passability | 8 | 0 | 0 |
| M6-5 production wiring | 6 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 |
| Frozen shared-replay | 990 | 0 | 0 |

Raw comparer logs, summaries, environment, per-node results, and temporary files: `F:\paralls-verification\thread-a\m6-5-current-a-head-01d1347b-20261206-01\`.

## Coverage and limits

This verifies the listed focused A-side composition tests and current-A-tree selections. It does not establish the complete siege initialization-to-reader flow or B's combined production Morale reader acceptance. Full backend, Harness `all`, integration/deployment activation, live Unreal transport, and U9 were not verified. M6-5, M2-2/U7, and Architecture v2 remain incomplete.

The previously documented `D:\Temp\paralls-g0-py312\Scripts\python.exe` no longer exists on this machine. The existing Python `3.12.2` interpreter at `D:\python\python.exe` was used. All newly created run output is on F:.
