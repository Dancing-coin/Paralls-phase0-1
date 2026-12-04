# M1-3 Pool current A-tip and scheduler-boundary audit

## Snapshot

- A branch: `thread-a/ownership-bond-followup-20261121`
- A code tip: `a1111f3b63e0a5899ddbd640785966a601574456`
- `origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`
- Python: `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output: `F:\paralls-verification\thread-a\m1-5-current-a1111f3b-20261204-01\`

No runtime code or persistent event contract changed during this audit. `integration` and `main` were not modified.

## Verified

The focused Process/Production/Pool/Status/Ecology command ran against the exact A code tip:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\m1-5-current-a1111f3b-20261204-01\pytest-temp' backend/tests/test_process_runtime.py backend/tests/test_production_process_adapter.py backend/tests/test_pool_runtime.py backend/tests/test_status_temporal_consumer.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py
```

Result: `136 passed, 2 warnings`, exit 0. `PYTHONPATH`, `TEMP`, `TMP`, `TMPDIR` and pytest basetemp were directed to this A worktree or the F: run directory. The exact environment and raw output are `environment.log` and `focused.log` in the path above.

Registered selection results:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| M1-5 temporal Process | 15 | 0 | 0 |
| M1-5 Production Process adapter | 30 | 0 | 0 |
| M1-5 Production terminal Owner receipts | 7 | 0 | 0 |
| M1-3 Pool | 50 | 0 | 0 |
| M1-3 Pool domain Owner | 1 | 0 | 0 |

The frozen Architecture v2 selections returned `24/12/87/56/990`, each with zero problems and improvements. Commands and per-selection outputs are under the same F: run directory.

## Static call-graph evidence

`rg -n "\.integrate\(" backend/app backend/tests` found only `backend/tests/test_pool_runtime.py:391,393,395`. No production caller currently dispatches `PoolAuthorityService.integrate` from the authoritative world clock.

The current `SimulationClock` is caller-driven. The existing Status temporal consumer selects committed expiration work, and the Ecology consumer selects its own due obligations. Neither dispatches Pool integration. The package loader accepts provisional `temporal_effects` fields, while `rg -l "temporal_effects:" packs --glob '*.yaml'` has no production declarations.

## Remaining inputs and status

- **Verified:** current A-tip targeted and selection regression depths above.
- **Static only:** no production Pool integration caller, scheduler dispatch, or rate-bearing temporal Pool package declaration was found.
- **Needs domain/owner input:** first production rate-bearing Pool FactType, its Owner, rate and versioned inputs; world-window cadence and identity; close-window behavior at revision, threshold, pause, handoff and version boundaries; and whether rates may vary within one window. The M1-5 temporal Process contract supplies the needed scheduler/receipt boundary but does not supply these domain values.
- **Not run:** full backend, Harness `all`, live deployment, Unreal transport and complete siege.

No scheduler or Pool event behavior was inferred from the approved Facility Gate shock values. They define instantaneous adjustment and breach thresholds, not a rate over time.

M1-3 and M1-5 remain in progress. This audit does not claim either unit or Architecture v2 complete.
