# M1-5 Process contract discovery

## Snapshot

- A branch: `thread-a/ownership-bond-followup-20261121`
- Reviewed A HEAD: `c98ff629ab6736dca193d86e22541e69b7340f2b`
- Evidence level: static source and formal-document review
- Raw search output: `F:/paralls-verification/thread-a/process-contract-discovery-20261202-01/`

The discovery snapshot preceded the first implementation slice recorded below.

## Formal requirements

The read-only Architecture v2 sources are `docs/architecture-v2/02-原语/02-六原语规格.md`, section 5, and `docs/architecture-v2/02-原语/03-承接映射.md`, section 6. The execution plan lists M1-5 as “view S-5, last, first consolidate three”.

The formal Process contract defines the following invariants:

| Rule | Requirement |
|---|---|
| R1 | Repeating a `step_index` returns the original result |
| R2 | Steps advance only. A rollback is a compensating event |
| R3 | Progress and open obligations survive recovery |
| R4 | Interruption preserves consumed resources and completed steps |
| R5 | Cancellation does not undo committed steps |
| R6 | Each step declares its input revisions |

It names `start`, `advance`, `interrupt`, `resume`, and `cancel`, with lifecycle events `process.started`, `process.step_done`, `process.interrupted`, `process.resumed`, `process.completed`, `process.failed`, and `process.cancelled`. The temporal subtype adds `tick_policy`, `next_tick`, and `exit_condition`; it uses `process_id + scheduled_world_tick` idempotency and requests settlement through the Pool Owner.

The migration mapping identifies eight existing modules: `construction_production_runtime.py`, `contract_runtime.py`, `economy_due_calendar.py`, `ecology_temporal_consumer.py`, `status_temporal_consumer.py`, `action_window_runtime.py`, `civilization_capability_runtime.py`, and `status_tags.py`. It explicitly calls out the status temporal consumer and status tags as one temporal-process implementation.

## Current-code findings

| Area | Static finding | Consequence |
|---|---|---|
| Rule-pack declarations | The current validator loads `temporal_effects` and checks registered Process and Pool FactTypes plus tick-policy and exit-condition references | This is declaration validation and does not create or replay process instances |
| Temporal consumers | Status and ecology consumers expose `advance` against their existing drivers; status tags have their own instance, expiry, and command/projection models | Existing callers retain separate temporal execution and persistence semantics |
| Stepwise candidates | Construction/production and contract code retain domain-specific process or fulfillment state; action windows and capability progression have separate time/revision rules | These cannot be mechanically merged without preserving each Owner's output events and input revisions |
| Generic runtime | No generic Process instance authority, scheduler, durable `next_tick` projection, or Pool settlement dispatcher was found in the A worktree | M1-5 runtime behavior remains absent |
| Ownership | The eight mapped domain modules and a new generic Process runtime are not listed as A-exclusive paths in `BOUNDARIES.md` | Before changing them, record A/B ownership and the exact migration slice through the coordination protocol |
| M1-3 dependency | Pool integration has no production temporal scheduler caller | Pool settlement needs a concrete request/receipt contract and a scheduler dispatch owner |

Raw `rg` results for the candidate modules and Process API searches are in the raw-output directory above. Formal source files were read from the separate documentation repository and were not modified.

## Recommended decomposition

1. Establish a common Process instance and replay contract without changing a domain's emitted outcome facts.
2. Implement and validate one stepwise candidate whose source Owner and event schema are assigned.
3. Implement the temporal Process path, including authoritative tick identity, durable `next_tick`, deterministic catch-up, exit evaluation, and Pool settlement receipts.
4. Migrate two additional process families one at a time, selected from the eight modules after the first unit proves the generic contract.

This order keeps temporal scheduling and domain migration independently reviewable. The phrase “first consolidate three” in the execution plan does not identify the three families or define whether it means three process kinds, modules, or use cases.

## Persistence decision (resolved)

The formal event names are generic `process.*`, while the registered gameplay Owner list has no Process Owner. The project owner selected the initiating domain Owner stream. The alternatives considered were:

| Option | Semantics | Assessment |
|---|---|---|
| Domain Owner stream (recommended) | Process is shared execution semantics. The initiating Owner persists its process lifecycle alongside its own domain facts and validates its own EventSchema | Preserves Owner write authority but requires a concrete mapping from the generic event vocabulary to each Owner's EventSchema |
| L4 platform control-plane stream | Process lifecycle is durable platform execution metadata, outside gameplay FactType/Owner projection. Domain Owners still persist all resulting world facts | Gives a generic lifecycle schema but requires explicit platform stream identity, schema registration, recovery ownership, and command boundary |

Earlier approval of `pack.migrated` as an L4 control-plane event only covers package migration events. This discovery does not extend that decision to Process events.

## Blocked implementation inputs

- Selected first three Process families and their order.
- Persistence authority is resolved as the initiating domain Owner stream.
- Authoritative world-tick namespace and scheduler/dispatch ownership.
- Tick catch-up and pause/handoff semantics, plus versioned exit-condition inputs.
- Durable process identity, revision, checkpoint/tail replay, and duplicate receipt contract.
- Pool settlement request schema, idempotency, and rejection behavior.
- File ownership registration for the generic runtime and any migrated domain modules.

## Gate configuration finding

The tracked `.env.example` contains a `gate-03` demo profile. The M5-3 migration evidence says production package and deployment inputs are caller/deployment controlled and actual production deployment remains unverified. Thus the precise status is: a sample Gate profile exists in source, while production Gate values and their deployment source are not verified. This discovery does not change either configuration.

## First implementation slice

The project owner selected persistence in the initiating domain Owner's stream. This slice implements only a pure replay projector in `backend/app/gameplay/process_runtime.py`.

`ProcessProjector.rebuild(events, event_types)` accepts the Owner's explicit mapping for `started`, `step_done`, `interrupted`, `resumed`, `completed`, `failed`, and `cancelled`. It validates schema version 1, process identity and stream continuity, contiguous step indices, required `receipt_ref`, interruption/resume position, terminal payloads, and post-terminal rejection. It returns immutable `ProcessProjection` values and performs no storage append or domain-fact write. The Owner receipt remains the authority for idempotency and the input revision vector referenced by `receipt_ref`.

The initial implementation run used Python 3.12.2, SQLite 3.43.1, and an A-worktree `app.__file__`. Its result predates the final schema correction and is retained as historical evidence only. `tests/test_process_runtime.py`, `tests/test_infra_ecology_process_lifecycle.py`, `tests/test_infra_ecology_drought_process.py`, `tests/test_status_temporal_consumer.py`, `tests/test_ecology_temporal_consumer.py`, and `tests/test_ecology_temporal_replay_participant.py` returned `38 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m1-5-process-core-20261202-b2e0b323/`.

This slice does not add an EventSchema registration, a domain writer, a durable process-instance store, temporal tick namespace, scheduler/dispatch, catch-up, exit-condition evaluation, Pool settlement, package migration, or the first three concrete domain adapters.

## Status

- **Verified**: formal Process invariants, commands, generic event names, temporal subtype fields, and the eight-module migration inventory by direct source review.
- **Static only**: absence of a generic production scheduler/Process runtime and Pool settlement dispatcher in the current A tree; module-level execution observations.
- **Verified**: the pure stepwise lifecycle projector and focused temporal consumer compatibility tests at the current worktree state.
- **Static only**: initiating-Owner EventSchema registration and domain writer integration remain an adapter responsibility; no production caller was added in this slice.
- **Not implemented or verified**: durable instance replay, scheduler dispatch, package migration, Pool settlement, selected first three families, production Gate values, deployment, full backend, Harness all, live Unreal transport, and complete siege.
- **Owner input still required**: authoritative tick namespace, scheduler/dispatch Owner, catch-up and pause/handoff semantics, versioned exit-condition inputs, Pool settlement request contract, and the first three migration families.

This document records discovery and a bounded implementation slice. M1-5 and Architecture v2 acceptance remain open.

## Final delivery verification

- Code base SHA is `c98ff629ab6736dca193d86e22541e69b7340f2b`; this record is committed with the implementation. The subsequent delivery record identifies the code commit SHA.
- Final environment is `D:/Temp/paralls-g0-py312/Scripts/python.exe`, Python `3.12.2`, SQLite `3.43.1`, pytest `9.1.1`. `app.__file__` is `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Exact command from A worktree root, after setting `PYTHONPATH` to its `backend`, `TEMP` and `TMP` to the F-drive run directory and `PYTHONDONTWRITEBYTECODE=1`:

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -m pytest -q backend/tests/test_process_runtime.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py backend/tests/test_status_temporal_consumer.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py -o cache_dir=F:/paralls-verification/thread-a/m1-5-process-delivery-20261202-87c2/cache --basetemp=F:/paralls-verification/thread-a/m1-5-process-delivery-20261202-87c2/temp
```

- **Verified** final output is `48 passed, 2 warnings in 1.56s`, exit `0`. Raw `environment.log` and `pytest.log` are under `F:/paralls-verification/thread-a/m1-5-process-delivery-20261202-87c2/`.
- **Verified** formal-payload regression reproduced `5 failed, 5 passed` before correcting `reason_code/output_refs/compensation_refs` to the formal `reason/outputs/compensations` fields. RED log is `F:/paralls-verification/thread-a/m1-5-process-schema-red-20261202-4a1e/pytest.log`. No production persisted Process events existed in the reviewed call graph. No compatibility aliases were added.
- **Verified** tests cover completion/failure outcomes and malformed terminal payloads, interruption/resume, ignored unmapped events, skipped steps, missing receipts, cancellation history, unsupported schema version, and post-terminal rejection.
- **Static only** this projector has no production caller or registered concrete lifecycle EventSchema. Domain adapters still own receipt resolution, revision authority, authorization and exact command retry.
- **Ruling** local first-slice acceptance describes full-stream replay only. Durable checkpoint plus tail remains an explicit later requirement. The prior local draft promised it without any checkpoint API. The formal external specification was not changed. The cost is that recovery acceptance remains open.
- Frozen five selections, all registered unit selections, full backend and Harness all were **not run** for this slice. G5 and full M1-5 acceptance are **not established**. Earlier branch full-backend results do not validate this new code.

### Unit DoD status

| Item | Status in this slice |
|---|---|
| U1 | Static domain-owned Process mapping, concrete domain registration not implemented |
| U2 | Pure lifecycle projector implemented and focused tested, production writer not implemented |
| U3 | Authorization and receipt resolution not implemented here, retained in domain adapter contract |
| U4 | Exact retry and revision enforcement not implemented here |
| U5 | Full-stream reconstruction focused tested, durable checkpoint plus tail not implemented |
| U6 | No concrete production EventSchema or graph subscription added |
| U7 | Subject-facing read_as not implemented |
| U8 | Production migration and old-save conversion not implemented |
| U9 | Focused regression only, frozen probes not run |
| U10 | Evidence and coordination recorded, complete migration gates pending |
| U11 | Domain migration selection not registered because no domain migration delivered |

### Review

An independent read-only review identified the formal payload-name mismatch and missing completion/failure tests. The correction was demonstrated RED then GREEN, and the missing cases now run in the 48-test suite. Checkpoint/tail and command authority remain deferred and explicitly disclosed.

### Code commit and push preparation

- Code commit `c7b1d69fca2b6fb0405cdd09a9f6390330fd9ae9`. It can be independently reverted with `git revert c7b1d69fca2b6fb0405cdd09a9f6390330fd9ae9` while no later adapters depend on this module.
- P-1 staged additions scan found `staged_pattern_hits=0` for private-key headers, GitHub tokens, AWS access keys, JWTs and assignment-shaped secrets. Raw report `F:/paralls-verification/thread-a/m1-5-process-delivery-20261202-87c2/p1-scan.log` contains the required public-base-status column. Zero matches require no public-value comparison.
