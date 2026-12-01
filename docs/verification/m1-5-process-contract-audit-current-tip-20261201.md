# M1-5 Process contract audit at current tip

## Baseline

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD at audit: `699d17675ad0616cb218cded75351bccc49010db`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- Scope: static contract and call-graph audit. No runtime, event schema, Owner, scheduler, or package content was changed. No pytest was run for this increment.

## Formal requirements inspected

The Architecture v2 migration sources put Process in scope under S-5 and require the temporal process fields `tick_policy`, `next_tick`, and `exit_condition`. A process tick may request settlement from the Pool Owner and must not write Pool values directly. The idempotency key is `process_id + scheduled_world_tick`. The process event vocabulary is `process.started`, `process.step_done`, `process.interrupted`, `process.resumed`, `process.completed`, `process.failed`, and `process.cancelled`.

The formal rule-pack format names `temporal_effects/` and example entries, but does not provide the entry field contract, tick-policy namespace, exit-condition namespace, scheduler ownership, durable process-instance persistence, package migration behavior, or Pool settlement consumer contract.

Sources inspected:

- `D:\Users\User\Documents\Unreal Projects\Paralls-docs\docs\superpowers\specs\2026-11-22-architecture-v2-migration-spec.md`
- `D:\Users\User\Documents\Unreal Projects\Paralls-docs\docs\superpowers\plans\2026-11-22-architecture-v2-migration.md`
- `docs/verification/m5-5-temporal-effects-current-tip-20261129.md`
- `docs/verification/m1-3-pool-scheduler-boundary-audit-20261201.md`

## Current implementation evidence

`backend/app/gameplay/rule_pack_validator.py` currently validates a provisional `temporal_effects` shape with these references:

- `process_fact_type_ref`
- `pool_fact_type_ref`
- `tick_policy_ref`
- `exit_condition_ref`

The validator accepts `process_kind: temporal` and `process_kind: stepwise` only for the `process` primitive. This is declaration validation. It does not create a process instance, schedule a tick, persist `next_tick`, or dispatch a Pool settlement.

`backend/app/gameplay/pool_runtime.py` exposes `PoolAuthorityService.integrate` with explicit `ticks` and `window_ref`. An AST and repository search over `backend/` found no production call to `.integrate`. The only calls are `backend/tests/test_pool_runtime.py:391`, `393`, and `395`, all test-only primitive coverage.

`backend/app/world_runtime/population_driver.py` and `backend/app/world_runtime/simulation_clock.py` provide world-time state. `backend/app/gameplay/ecology_temporal_consumer.py`, `economy_temporal_consumer.py`, `status_temporal_consumer.py`, and `ownership_bond_temporal_consumer.py` consume their own domain contracts. None is registered as the v2 Process scheduler or temporal-effect Pool dispatcher. `backend/app/services/runtime_process.py` is an IPC/spawn lifecycle boundary and is not the v2 Process primitive.

## Missing contracts and required inputs

M1-5 cannot advance from this tree without formal inputs for all of the following:

1. tick-policy namespace, cadence, catch-up and pause behavior
2. exit-condition namespace, evaluation inputs, and terminal-state semantics
3. scheduler Owner, dispatch entry point, and authoritative clock binding
4. stable world-window identity and `process_id + scheduled_world_tick` persistence
5. revision, threshold, pause, handoff, and package-version boundaries
6. durable process-instance store, replay events, checkpoint restoration, and tail replay
7. process EventSchema factory and rejection/idempotency codes
8. temporal-effect package migration and version write boundary
9. Pool settlement consumer contract, including nonzero rate-bearing Pool declarations
10. whether a zero trajectory inside a window requires a persisted intermediate sample

The audit does not infer these values from `SimulationClock`, `PopulationDriver.current_tick`, existing domain temporal consumers, demo values, or tests. `pack.migrated` remains an L4 platform control-plane event and does not create a gameplay Owner.

## Status

- **已验证（静态）**: current HEAD, Python/SQLite/import path, formal field and event vocabulary inspection, provisional validator references, and the absence of a production Pool integration caller.
- **仅静态**: classification of existing clocks and domain temporal consumers as separate contracts, and the dependency list above.
- **未验证**: Process runtime, scheduler, durable replay, package migration, Pool settlement integration, production Gate values, deployment, live Unreal transport, complete siege, and full backend.
- **需要负责人或域负责人输入**: the ten missing contract items. Until they are assigned, M1-5 remains blocked and no runtime or Owner is added.

This evidence does not claim M1-5, M1-3, M2-2/U7, or Architecture v2 completion.
