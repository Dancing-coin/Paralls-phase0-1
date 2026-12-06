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
  Service --> Snapshot[Planned existing StoreReadSnapshot adoption]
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
  Events[Persisted EventStore authority] --> Tuple[Planned per-service head-keyed event tuple]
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
- [ ] Register tests, commit the runtime unit, then run every registered manifest, frozen five, full backend and Harness all on the exact commit. Record any inherited failures separately.
- [ ] Record evidence U1–U11, P1 and diff checks. Commit documentation and push only A. Verify remote SHA.

## Verification status

Implementation and acceptance are pending. Current evidence is the pre-change measurement only. Full backend and Harness have not been run for this unit. M3-2, M2-2/U7 and U9 remain open.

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

Exact-commit registered/frozen selections, full backend and Harness all are pending. This unit remains in progress.
