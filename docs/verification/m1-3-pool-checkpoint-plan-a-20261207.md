# Pool checkpoint consumption implementation plan

> Execute inline with superpowers:executing-plans and test-driven-development under continuing thread A authorization.

## Goal and authority

Implement explicit Pool checkpoint creation and checkpoint-backed Pool/Morale projection reads. Formal migration specification 2026-11-22 section V U5 requires R3 rebuild equivalence. M1-3 and M2-4 provide the primitive and replay scope. Parent is abe9d3aec04b4de1ab7e592e5dafd9400ee7544e. Preserve existing event schema, stream, Owner and receipt contracts.

## Design and constraints

Use existing ProjectionCheckpoint and EventStore save/list APIs. PoolProjector.create_checkpoint(events, definitions=...) produces a stream-specific derived snapshot. PoolProjector.rebuild(events, definitions=..., checkpoint=None) accepts the complete authoritative source and, when supplied a checkpoint, compares it to a canonical rebuild of its prefix before restoring checkpoint state and applying the tail. This follows the Process source-conflict validation precedent. Carry previous_adjusted_value across the boundary so a checkpoint between adjustment and threshold crossing preserves hysteresis validation.

PoolProjector.rebuild_from_store(store, fact_type, definitions=..., events=None) selects the latest stream-specific checkpoint no later than the supplied eligible history. Historical Morale reads pass their existing time/revision-filtered, receipt-validated history. Other Pool reads use the same adapter. Reads never create or save checkpoints. An eligible conflicting checkpoint raises pool_checkpoint_source_conflict. Morale historical reads retain their existing None result on PoolError. Future checkpoints are ineligible for older queries.

This first implementation still reads the full source and folds the prefix for validation. It establishes explicit snapshot consumption and tail equivalence. Avoiding prefix reconstruction requires a separately justified trust and invalidation design. Performance improvement and complete U7/U9 remain unverified.

Storage core, shared forbidden files and B-owned reader implementation are outside the edit set. Python must be 3.12.2, import app must resolve to this worktree. All temporary output uses F. Existing tests and assertions remain intact.

## Architecture diagram

```mermaid
flowchart LR
  Reader[Existing Pool and Morale readers] --> Adapter[Implemented Pool checkpoint adapter]
  Store[Existing authoritative EventStore] --> Adapter
  Adapter --> Verify[Implemented canonical prefix comparison]
  Verify --> Restore[Implemented snapshot restore and tail fold]
  Restore --> View[Existing projection value]
  Deferred[Deferred trusted bounded-source optimization]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant R as Pool or Morale reader
  participant P as PoolProjector
  participant S as EventStore
  R->>S: Existing source and receipt reads
  R->>P: Eligible canonical history
  P->>S: List stream-specific snapshots
  P->>P: Implemented canonical prefix equality check
  P->>P: Implemented checkpoint state restoration
  P->>P: Existing fold over tail
  P-->>R: Projection or source conflict
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Existing committed Pool history] --> Prefix[Implemented canonical prefix projection]
  Snapshot[Existing checkpoint storage boundary] --> Compare[Implemented complete checkpoint equality]
  Prefix --> Compare
  Compare --> Seed[Implemented validated checkpoint state]
  Tail[Eligible tail events] --> Fold[Existing Pool invariants]
  Seed --> Fold
  Fold --> Result[Projection and source revision]
  Deferred[Deferred prefix-validation removal]
```

## Review focus

- Every possible split, including adjustment then threshold event, agrees with continuous projection.
- Reservations, consumed values, integration windows, bounds and hysteresis survive restore.
- Changed checkpoint state, source events, versions and identifiers are rejected against canonical prefix.
- Historical query ignores snapshots from its future and preserves unknown, expired and revoked qualification behavior.
- SQLite reopen and checkpoint deletion preserve results, receipts and zero-write reads.

## Task 1 — checkpoint primitive and consumer wiring

Files are backend/app/gameplay/pool_runtime.py, backend/app/gameplay/morale_refold_runtime.py, backend/tests/test_pool_checkpoint.py, backend/tests/test_morale_read_as.py and docs/verification/selection/m1-3-pool-checkpoint.json.

- [x] Add real-writer tests for every event split, source conflict and SQLite reopen with read-only snapshots.
- [x] Run RED and retain exact logs and import probe.
- [x] Add checkpoint production/restoration and shared store adapter. Wire existing Pool/Morale projection calls.
- [x] Add historical Morale checkpoint consumption, future-checkpoint exclusion and tampered-checkpoint tests. Preserve existing generic checkpoint tests.
- [x] Run GREEN with existing Pool, Morale, Process and read_as tests. Register all new nodes.
- [x] Review scoped source diff, P-1 patterns and cached paths. Commit source/tests/selection only.

## Task 2 — fixed-source acceptance and delivery

- [x] Run focused tests, all registered selections and frozen five at the source commit.
- [x] Run full backend serially after checking B scheduling, and Harness all. Attribute new failures without modifying unrelated domains.
- [x] Record exact results, U1–U11, limitations, source/caller evidence and cleanup in a companion evidence file.
- [x] Update board, handoff and daily. Stage explicit delivery docs for A-only publication, with result recorded externally.

## Execution ledger

Task 1 source is e6702a1424ac4926f039c3be178fb9215f5f0d6c. Final precommit focused result154 passed2warnings. Fresh review identified consumed-value Decimal inversion, reproduced in two required-interpreter cases, then resolved by capturing the exact intermediate value from the fold. Exact-source focused acceptance154 passed2warnings. All141 registered manifests /974 executions and frozen five24/12/87/56/990 returned zero problems/improvements across146 comparisons. Full backend5 failed11270 passed2 skipped2 xfailed245warnings, exit1. Harness all exit1 at docs under H-A-552, later profiles unexecuted. Direct-parent failure attribution unperformed. Owned-temp deletion was rejected before execution by automatic approval review. Companion evidence and H-A-571 retain the limits. Documentation is prepared for A-only publication. The external delivery.json records its actual result.
