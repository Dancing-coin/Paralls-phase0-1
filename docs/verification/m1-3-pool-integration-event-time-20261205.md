# M1-3 Pool window integration event time

## Scope and status

Code/test/selection commit: `4659e28966bd2104ee0f5f79b94ed7295437d829`.

`PoolAuthorityService.integrate` now accepts an optional `event_time` and passes it to the existing `adjust` path. Existing callers remain valid. The existing adjustment path validates non-negative integer event times, includes the time in the idempotency digest, and persists it in the event envelope. No event type, schema, payload shape, Owner, FactType, or Pool rate was added or changed.

This closes only the event-time propagation sub-gap for window integration. It does not implement a production scheduler caller or select a production rate-bearing Owner/FactType.

## RED and focused verification

The new test initially failed on the old interface with `TypeError: PoolAuthorityService.integrate() got an unexpected keyword argument 'event_time'`, confirming the missing API. After implementation, the final focused test file returned `23 passed, 2 warnings`, exit code 0.

The new regression verifies invalid boolean time returns `pool_event_time_invalid` without writes, a valid tick is persisted, an exact retry returns `duplicate_replayed`, changing only the time under the same idempotency key returns `idempotency_key_reused`, and the persisted time and exact retry survive SQLite reopen.

## Environment and raw evidence

- Python `3.12.2`
- SQLite `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Final focused raw output: `F:\paralls-verification\thread-a\pool-integrate-event-time-final-20261205-01\focused.log`
- Environment: `F:\paralls-verification\thread-a\pool-integrate-event-time-final-20261205-01\environment.log`
- Expected RED output: `F:\paralls-verification\thread-a\pool-integrate-event-time-red-20261205-01\pytest.log`
- An intermediate GREEN run exposed a test-fixture omission: the reopened service needed the already-declared Pool definition to compute the integration amount. The fixture was corrected and the final focused run passed. That intermediate output is `F:\paralls-verification\thread-a\pool-integrate-event-time-green-20261205-01\focused.log`.

## Regression selections

The updated M1-3 registered selection returned `selected=51 problems=0 improvements=0`. The frozen Architecture v2 selections returned:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

The final M1-3 rerun output is `F:\paralls-verification\thread-a\pool-integrate-event-time-final-20261205-01\m1-3-pool.log`. The five frozen selection logs and batch outputs are under `F:\paralls-verification\thread-a\pool-integrate-event-time-selections-20261205-01\`.

## Full backend regression

The full command was:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\pool-integrate-event-time-full-backend-20261205-01\pytest-temp' backend/tests
```

The inherited `GIT_CONFIG_COUNT` was set to `0` in this test shell because inherited indexed Git configuration variables were present. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Full result: `18 failed, 11119 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1, in `1777.81s`. Raw output: `F:\paralls-verification\thread-a\pool-integrate-event-time-full-backend-20261205-01\pytest.log`.

Four failures remained outside Pool: the optional `tokenizers` module is missing; the Task45 and Task8 Godot probes cannot resolve project types; and Population `test_cold_ready` fails its resource-bound assertion. Fourteen failures were parameterizations of `test_nested_gameplay_evidence` whose nested temporary paths exceeded the usable path length under this long run directory. Re-running the complete `test_population_harness_evidence.py` file with a short F: temp root returned `40 passed, 2 warnings` in `13.11s`. This confirms those fourteen are path-dependent test harness failures, while the full backend result remains failed.

## U1–U11 status for this bounded change

| Criterion | Status |
|---|---|
| U1 Owner identity/classification | Not changed; the integration continues to use the configured Pool owner principal. |
| U2 FactType declaration | Not changed; no new FactType. |
| U3 EventSchema/P-3 | Existing `gameplay.pool.adjusted` event remains; no schema change. |
| U4 Shared mechanism | Existing `adjust`, `OwnerCommitBuilder`, and receipt path are reused. |
| U5 Replay | Verified exact retry, changed-time idempotency rejection, and durable reopen for this operation. Full Pool R1–R3 acceptance is not claimed. |
| U6 Readers | Static scan found the Pool projector consumes `gameplay.pool.adjusted`; event-time reading remains in the existing event envelope/store path. No reader code changed. |
| U7 Subject-facing reads | Not addressed. |
| U8 Rule package/Resolver | Not addressed; no rate content selected. |
| U9 Probe and regression | RED/GREEN focused test, M1-3 registered selection, and frozen five selections recorded. Full backend and Harness `all` were not run. |
| U10 Evidence | This file records changed files, commands, outcomes, and uncovered work. |
| U11 Registered selection | Added the regression to `docs/verification/selection/m1-3-pool.json`. |

## Files changed

- `backend/app/gameplay/pool_runtime.py`
- `backend/tests/test_pool_runtime.py`
- `docs/verification/selection/m1-3-pool.json`
- This evidence file and the A coordination records.

## Remaining M1-3/M1-5 work

Static call-graph evidence still finds no production caller of `PoolAuthorityService.integrate`. A production domain must provide a registered Owner/FactType and versioned rate. The scheduler contract still needs authoritative window identity/cadence and close-boundary rules for revisions, thresholds, pause, handoff, and version changes. Status temporal effects also lack a confirmed Pool target, amount, cadence, and exit condition. These are not inferred from Facility's instantaneous impact values.

Harness `all`, production deployment, live Unreal transport, and complete siege flow were not run. M1-3 and M1-5 remain incomplete.
