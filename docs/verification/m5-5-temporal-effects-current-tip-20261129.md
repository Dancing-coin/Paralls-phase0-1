# M5-5 temporal effects current-tip contract audit

- Audit date: 2026-11-29
- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `c11f898db3a3a7ec79d936f5b9193e6ff9d0dfec`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- Scope: static audit only. No pytest run in this increment.
- `integration`, `main`, the B branch, the external documentation repository, and `Godot/` were not modified.

## Formal contract found

The Architecture v2 sources define a temporal process with `primitive: process` and `process_kind: temporal`. Its abstract fields are `tick_policy`, `next_tick`, and `exit_condition`. The process idempotency key is `process_id + scheduled_world_tick`.

A temporal tick may request settlement from the Pool Owner. The process must not write Pool values directly. The process event vocabulary includes `process.started`, `process.step_done`, `process.interrupted`, `process.resumed`, `process.completed`, `process.failed`, and `process.cancelled`.

The formal rule-pack format names the `temporal_effects/` directory and gives `bleeding` and `burning` as examples. It does not define the entry field schema, reference namespaces, scheduler ownership, persistence contract, package migration behavior, or Pool settlement consumer contract.

## Current A implementation

The current validator accepts the provisional `temporal_effects` metadata shape with these references:

- `process_fact_type_ref`
- `pool_fact_type_ref`
- `tick_policy_ref`
- `exit_condition_ref`

`process_kind` accepts `temporal` and `stepwise` for the `process` primitive. The current A tree contains no production scheduler, durable process-instance store, package migration implementation for temporal entries, or Pool settlement consumer contract. `next_tick` remains process-instance state without a defined persistence and dispatch owner.

## Decision and boundary

M5-5 remains in progress and blocked on formal inputs. The project must assign or specify the tick namespace, exit-condition namespace, scheduler ownership and dispatch contract, durable process-instance persistence, package-version migration behavior, and the Pool settlement consumer contract before A can safely extend the implementation. A will not infer these contracts from `SimulationClock`, `PopulationDriver.current_tick`, demo values, or test fixtures.

`pack.migrated` remains an L4 platform control-plane event. It does not create a gameplay Owner.

## Evidence level

- Verified by static source and external-spec inspection: formal temporal fields, idempotency key, event names, current provisional validator references, and missing runtime contracts.
- Static only: no runtime or pytest verification was performed for this increment.
- Unverified: production scheduler, durable process replay, package migration, Pool settlement integration, production Gate values, deployment target, live Unreal transport, complete siege execution, and full backend status.
