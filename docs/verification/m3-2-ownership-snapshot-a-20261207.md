# M3-2 Ownership StoreReadSnapshot Implementation Plan

> **For agentic workers** Use superpowers executing-plans for this bounded unit. The Architecture v2 branch remains ongoing.

**Goal** Reuse full event tuples at a stable store head within OwnershipAuthorityService using the existing shared StoreReadSnapshot.

**Architecture** Ownership retains its projector and validation on every operation. Its service owns a StoreReadSnapshot and supplies all_events() to each existing whole-store projection. The EventStore remains the authority and an appended global head invalidates the tuple.

**Tech Stack** Python 3.12.2, existing Pydantic runtime and memory/SQLite EventStores.

**Spec** Read-only formal `D:/Users/User/Documents/Unreal Projects/Paralls-docs/docs/superpowers/plans/2026-11-22-architecture-v2-migration.md`, M3-2, and migration spec U1–U11. Scope is an implementation of the approved head-keyed tuple reuse contract.

## Constraints and files

- Modify only `backend/app/gameplay/ownership_runtime.py` for runtime adoption.
- Add `backend/tests/test_ownership_read_snapshot.py` and a registered selection.
- Update this evidence, board, handoff and daily. Preserve persisted types/payloads and all historical readers.
- Store core, other owners, external docs and integration/main remain outside this unit.
- Each Python invocation verifies A/backend and uses existing F temp paths.

## Review focus

1. Another authority appends a transfer while this service retains a snapshot. Its next operation sees the new holder and revision.
2. This service commits a transfer, then rejects the prior holder and returns a new-holder fragment.
3. Duplicate retry returns the committed receipt and leaves the head unchanged.
4. Rejected commands leave persistent state equal and repeated stable-head calls reuse the event tuple.
5. SQLite close/reopen reconstructs the same authoritative holder. A fresh service cannot inherit another store's cache.

## Current measurement

Base `4ccccf5956755b8ed1fd3dd21967e50b700e6c88`. Normal grant_initial_title writes create histories of 1/64/256 events. At each size SQLite closes/reopens. Existing positive package exchange fragment and wrong-holder transfer rejection run three warmups and 25 samples each. Fragment equality, exact rejection, persistent snapshot equality and unchanged HEAD are asserted. All 12 cases exited 0.

At 256 events, fragment p95 memory 2.0983 ms / SQLite 2.8265 ms. Rejection p95 memory 2.1327 ms / SQLite 2.9348 ms. Raw script, environments, samples and profiles are under `F:/paralls-verification/thread-a/m32-ownership-snapshot-20261207-01/`. These helper measurements establish a baseline, with D6 session budgets and 4096-event workloads unmeasured.

## Architecture diagram

```mermaid
flowchart LR
  Caller[Existing Ownership callers] --> Service[OwnershipAuthorityService]
  Service --> Snapshot[Implemented StoreReadSnapshot adoption]
  Snapshot --> Store[Current authoritative EventStore]
  Service --> Projector[Current OwnershipProjector rebuilt each operation]
  Snapshot --> Projector
  Store --> Durable[Current memory or SQLite events]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Caller
  participant A as Ownership service
  participant S as Existing snapshot
  participant E as Authoritative EventStore
  C->>A: Build fragment or submit command
  A->>S: all_events()
  S->>E: Check global head
  alt First read or changed head
    S->>E: read_events()
    E-->>S: Authoritative event tuple
  end
  S-->>A: Current-head events
  A->>A: Rebuild and validate
  A-->>C: Fragment, rejection or committed receipt
```

## Data-flow diagram

```mermaid
flowchart TD
  Intent[Current validated command inputs] --> Projection[Ownership projection and invariants]
  Events[Persisted EventStore authority] --> Tuple[Implemented per-service head-keyed event tuple]
  Tuple --> Projection
  Projection --> Fragment[Existing authorized fragment]
  Projection --> Commit[Existing OwnerCommitBuilder and EventStore append]
  Commit --> Events
  Projection --> Reject[Existing explicit rejection, zero persistent writes]
```

## Single task

- [x] Inspect Ownership all-event readers and measure stable-head operations before changes.
- [x] Add real-store tests for both memory and SQLite covering the five review cases. Count actual read_events executions as a performance contract while asserting real domain results.
- [x] Run the new test and record the expected RED caused by repeated full reads.
- [x] Import and instantiate StoreReadSnapshot in OwnershipAuthorityService. Replace the 12 existing all-event reads with all_events, preserving projector logic.
- [x] Run focused tests and repeat the exact measurement script with fresh stores.
- [x] Register tests, commit the runtime unit, then run every registered manifest, frozen five, full backend and Harness all on the exact commit. Record failure attribution separately.
- [x] Record evidence U1–U11 and the scope of verification. Publication checks and remote identity are recorded in the external publication log.

## Verification status

Runtime commit `bc13e207e5dfabca61885d3fd67151d04a914b17` is implemented. Exact-commit focused tests, all registered selections and frozen five have completed. Harness all exited in its docs profile. Full backend returned 19 failed and 11201 passed. Controlled failure attribution is recorded below. M3-2, M2-2/U7 and U9 remain open.

## Precommit RED and GREEN

The new memory and SQLite tests first returned `2 failed, 2 warnings in 0.31s`, exit 1. Both failed at the stable-head contract, observing six full event reads across three repeated positive-fragment/rejection pairs. The runtime then adopted the existing shared snapshot in its constructor and all 12 whole-event reads. Four focused files returned `19 passed, 2 warnings in 0.86s`, exit 0. Existing warnings concern Starlette/httpx and anyio deprecations.

Post-change 256-event helper p95 was memory fragment 1.6657 ms / rejection 2.4414 ms, SQLite fragment 1.5394 ms / rejection 1.5933 ms. The memory rejection p95 worsened in this sample, despite median 2.0779 to 1.6549 ms. One-event fragment p95 also increased in both modes. These are local observations, with no universal latency claim. SQLite fragment p95 reduced about 45.5% in this run. cProfile before adoption attributes 0.0138592 of 0.0564631 cumulative seconds to read_events for ten SQLite fragments, about 24.5%. Profile and wall-time comparisons use different instrumentation and must be interpreted separately.

The tests exercise real store writes and fragments. Instrumentation wraps only read_events to count full scans. They assert external and own transfer invalidation, old revision/holder rejection, current-holder output, stable duplicate replay, persistent snapshot equality and durable reopen. Existing Bond lifecycle tests cover revocation/expiry/supersede on the same service.

## Unit DoD before exact-commit acceptance

| Criterion | Status | Evidence or limit |
|---|---|---|
| U1 domain boundary | 仅静态 | Ownership uses existing shared cache and existing projector |
| U2 normal submit | 已验证 | Focused real grant and transfers |
| U3 declarations and visibility | 仅静态 | Event types, versions, schemas and policies retain their existing contracts |
| U4 replay and idempotency | 已验证 | Existing lifecycle replay plus duplicate receipt and durable reopen tests |
| U5 rejection zero writes | 已验证 | Stable-head rejection snapshot equality and existing domain tests |
| U6 recovery | 已验证，范围有限 | SQLite reopen and existing Bond snapshot restore, broader acceptance pending |
| U7 consumer coverage | 部分已验证 | Package exchange fragment and existing focused title/Bond consumers, complete cross-domain matrix pending |
| U8 probes | 未做 | Unit evaluates an existing shared mechanism within Ownership |
| U9 regression | 部分已验证 | 19 focused passed, registered/frozen/full/Harness pending |
| U10 evidence and rollback | 已记录 | Raw F paths and this file, runtime SHA pending |
| U11 selection | 已登记，待执行 | m3-2-ownership-read-snapshot contains the two new cases |

## Exact-commit acceptance

Acceptance source is `bc13e207e5dfabca61885d3fd67151d04a914b17`, Python 3.12.2, SQLite 3.43.1. Each launch verified this worktree's `backend/app/__init__.py` and an existing F-drive temporary directory. Raw commands, environment, import checks, stdout, exits and aggregate summaries are retained under `F:/paralls-verification/thread-a/m32-ownership-committed-bc13e207-20261207-01/`.

- Seven focused files returned `38 passed, 2 warnings in 1.45s`, exit 0.
- All 136 registered manifests covered 919 selected-node executions, problems 0 and improvements 0.
- Frozen ownership/modifier/equipment/inventory/shared-replay covered `24/12/87/56/990`, problems 0 and improvements 0 for each selection. All 141 registered/frozen comparisons exited 0.
- Tracked runtime/tests/packs/selection source identity was `f0d50e98812ae489f7552a2d80ffdcdc5d5bda3020eaf63bf00da51a60f8f932` and stayed equal throughout acceptance. HEAD stayed at the runtime commit.

The first full invocation used the `backend` working directory and failed collection with 54 `ModuleNotFoundError` errors for `scripts`, exit 2 in 9.45 seconds. This is an invocation defect. Its raw output is retained in the acceptance root. A corrected invocation from the worktree root runs `python -m pytest backend/tests -v --tb=short`; its independent evidence is under `F:/paralls-verification/thread-a/m32-ownership-full-corrected-bc13e207-20261207-01/`.

Harness all exited 1 in the docs profile. The `superpowers_specs_have_plans` check reports six specs with missing recognized plan mappings, matching the unresolved scope recorded in H-A-552. Subsequent profiles were unexecuted. Harness cleanup reported passed. The exported report and manifest are under the acceptance root's `harness-export/`. Its recorded broader worktree identity is `bc13e207e5dfabca61885d3fd67151d04a914b17+dirty:dfc67e3eacbbc8000e0d3d2cf3832aa5c3163f8097881214e2483173150441f0`, which includes pre-existing unrelated untracked paths. Tracked runtime source retained the exact identity above.

The six reported specs concern layered impact Gate, Information report source, package migration, Morale Owner declaration, Process core, and production Process adapter. Checker ownership remains unresolved under H-A-552. No checker change was made in this unit.

Runtime rollback command is `git revert bc13e207e5dfabca61885d3fd67151d04a914b17`. Independent revert and transplantation have only been assessed statically and were not executed. Production session budgets, 4096-event performance, complete consumer coverage, deployment, live Unreal and full siege remain unverified.

## Full regression and controlled attribution

The corrected worktree-root command was `F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests -v --tb=short`. It returned `19 failed, 11201 passed, 2 skipped, 2 xfailed, 245 warnings in 1627.42s (0:27:07)`, exit 1. HEAD and tracked runtime source identity stayed fixed. Raw command, environment, import, output and summary are under `F:/paralls-verification/thread-a/m32-ownership-full-corrected-bc13e207-20261207-01/`. This full result remains failed.

The full runner used a long F-drive TEMP path. A controlled targeted comparison retained the same Python and selected 19 failed nodes while changing TEMP/TMP/TMPDIR to the existing short `F:/t/m32-1207-01`. Before each launch, Python 3.12.2 and app import within that checkout were asserted. Evidence is under `F:/paralls-verification/thread-a/m32-failure-attribution-bc13-20261207-01/`.

| Source and temporary directory | Raw result | Conclusion level |
|---|---|---|
| Current `bc13e207`, short F temp | `5 failed, 14 passed, 2 warnings in 26.76s`, exit 1 | 已验证 |
| Direct parent `4ccccf5956755b8ed1fd3dd21967e50b700e6c88`, short F temp, detached worktree | `5 failed, 14 passed, 2 warnings in 37.86s`, exit 1 | 已验证 |
| Current `bc13e207`, original long F temp, only the 14 nested evidence nodes | `14 failed, 2 warnings in 1.64s`, exit 1 | 已验证 |

All 14 `test_population_harness_evidence.py::test_nested_gameplay_evidence` parameter cases pass with short temp and fail again with long temp when writing the deep `*-report.json.tmp` path. The full runner's temp-path choice introduced these 14 failures. Future A launches use short F temp roots. The exact Windows filesystem length limit was not separately measured.

The remaining five node identities and failure signatures also occur in the immediate parent under the same environment.

| Node | Observed failure | Attribution |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Missing `tokenizers` import from character provider | Parent reproduced, environment/character lane |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor` | Parent reproduced, Godot lane |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError` for missing `resource_bounds` | Parent reproduced, Population gate |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Child Git exits 128, missing `GIT_CONFIG_VALUE_0` | Parent reproduced, H-A-558 |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot registry/class resolution | Parent reproduced, Godot lane |

The parent worktree had a fresh local Godot import state, which differs from the existing A checkout. Both reproduced the named failures. Root-cause repair of these five nodes was not performed in this Ownership unit. The temporary parent worktree was checked clean and removed using `git worktree remove` without force. Original unrelated worktrees and untracked paths were preserved.

## Unit DoD after acceptance

| Criterion | Status | Evidence or limit |
|---|---|---|
| U1 domain boundary | 仅静态 | Existing per-service event tuple reuse in Ownership, current projector remains authoritative |
| U2 normal submit | 已验证 | Real grant and own/external transfer tests |
| U3 declarations and visibility | 仅静态 | Runtime diff retains existing event/schema/policy contracts, registered selections show no new differences |
| U4 replay and idempotency | 已验证，范围有限 | Duplicate receipt, lifecycle tests and SQLite reopen |
| U5 rejection zero writes | 已验证，范围有限 | Persistent snapshot equality and stable-head rejection tests, complete R1/R2/R3 audit not repeated |
| U6 recovery | 已验证，范围有限 | SQLite reopen and existing Bond restore tests, API-specific checkpoint-tail not added |
| U7 consumer coverage | 部分已验证 | Existing focused Ownership/title/Bond/package consumers, complete cross-domain matrix remains open |
| U8 probes | 未做 | This unit adopts an existing shared mechanism |
| U9 regression | 阻塞 | Focused 38 passed, 136 registered and frozen five zero differences, full 19 failed, Harness docs failed |
| U10 evidence and rollback | 已记录，回退仅静态 | Exact runtime SHA and raw output retained, actual revert/transplant untested |
| U11 selection | 已验证 | New two-node selection registered and executed among 136 manifests |

No additional B factual input is required for this Ownership adoption. B delivery-aware reader composition remains a separate unit. H-A-552 docs-checker ownership and H-A-558 Population environment ownership require their recorded responsible parties. Production report configuration, Presence direct-observation authority, deployment and complete siege remain open.
