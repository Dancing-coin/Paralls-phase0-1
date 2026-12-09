# M2-2 Morale historical qualification over production TCP at current A tip

## Revision and scope

- Source tree: `2c72425408f01003a581007e0d3c4b90323b1766` plus this test-only uncommitted increment.
- A branch: `thread-a/ownership-bond-projection-20261209`.
- Changed behavior under test: the existing production Morale reader over actual loopback HTTP/WebSocket transport after durable cadence advances, across `granted`, `revoked`, `expired`, and `unknown` Organization qualification states.
- Runtime and persisted event schemas are unchanged. The test uses the existing Organization qualification, Pool/Morale, session binding, production clock, cadence and durable-store contracts.

## Environment and raw output

- Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\a-bond-graph-projection-20261209\backend`.
- `app.__file__` resolves to `F:\codex-temp\a-bond-graph-projection-20261209\backend\app\__init__.py`.
- All current-run temp and output paths are under `F:\paralls-verification\thread-a\morale-tcp-history-a-20261209-01\`.
- Environment evidence: `environment-final.log`.

Focused command:

```powershell
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-tcp-history-a-20261209-01\focused-final-temp backend/tests/test_morale_production_websocket.py --tb=short
```

Raw output: `F:\paralls-verification\thread-a\morale-tcp-history-a-20261209-01\focused-final.log`.

Result: `8 passed, 16 warnings in 52.21s`, exit `0`. The new historical matrix alone returned `4 passed, 4 deselected`, exit `0`.

## Historical TCP matrix

Each parameter case seeds the Morale Pool and Organization qualification at tick 0, advances the durable production cadence through ticks 86400 and 172800, then serves the actual production ASGI app through Uvicorn on an owned ephemeral loopback socket and a real spawned child. It uses the registered trusted-local enrollment route to bind the WebSocket actor.

| State | Tick 0 | Tick 86399 | Tick 86400 | Tick 172800 |
|---|---|---|---|---|
| granted | Allowed | Allowed | Allowed | Allowed |
| revoked | Allowed | Allowed | `morale_read_unavailable` | `morale_read_unavailable` |
| expired | Allowed | Allowed | `morale_read_unavailable` | `morale_read_unavailable` |
| unknown | Allowed | Allowed | `morale_read_unavailable` | `morale_read_unavailable` |

Every state also checks actor/role mismatch and future-tick rejection, then repeats after durable reopen through two distinct child lifespans. Morale and Organization streams must remain unchanged across service startup, and every seeded event must remain present and equal by event ID. Restored production clock time must continue past the expected cadence boundary. This covers historical qualification at the production TCP reader boundary. It does not establish remote deployment or live Unreal transport.

## Selection evidence

All `150` manifests in `docs/verification/selection/` were compared serially against source SHA `2c72425408f01003a581007e0d3c4b90323b1766`. The first run exposed one stale M2-3 manifest reference to the previous fixed-tick TCP node. That manifest was updated to the new `[granted]` historical TCP node and rerun. The corrected M2-3 selection returned `selected=8 problems=0 improvements=0`, exit `0`. The other `149` manifest results returned exit `0`; their combined selected-node execution count plus the corrected M2-3 rerun is `1,117`. The initial stale-reference error is retained in `registered/m2-3-morale-delivery-known-time/batch-0000.log`, and the corrected result is in `m2-3-morale-delivery-known-time-rerun/batch-0000/results.json`.

The current M2-2 read-as next-batch selection returned `selected=37 problems=0 improvements=0`, exit `0`. Raw results are under `m2-2-read-as-next-batch/`.

Frozen selections were run with `docs/verification/absorb-main-3bf3418e/compare_selection.py` and all returned zero problems and improvements:

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

Raw comparison output is under the corresponding directories in the same run root. The run transcript for all registered manifests is `registered-run.log`.

## Status and limits

- **Branch verified**: yes, the current A tree for the focused Morale production WebSocket file, 150 registered manifests, current M2-2 read-as selection and frozen five selections.
- **Entered integration and reverified**: no.
- **Accepted by the other thread on this baseline**: not verified.
- M2-2/U7 remains partial. Production Pool projection checkpoint consumption and the complete cross-domain visibility contract are not established by this increment.
- U9 broader gates, full backend, Harness all, deployment, live Unreal and complete siege were not run here.
- No runtime source, B workspace, integration or main was changed. No commit or push was made.
