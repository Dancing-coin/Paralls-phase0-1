# Ownership domain checkpoint implementation plan

## Authority and contract

Execute the approved Architecture v2 migration M2-4 and R3 under the standing thread A authorization. Baseline b31be1b501a025b3dafeca577377df6d1d6e9de2. Use executing-plans and test-driven-development inline. Existing Ownership events, schemas and authority remain the source of truth.

Add OwnershipProjector.create_checkpoint(events), rebuild_from_store(store, events=None), and an optional checkpoint argument to rebuild. Preserve checkpoint_at and the legacy full-rebuild path. Reject combining both checkpoint arguments. A persisted snapshot contains rights, compatibility and typed indexes, Bonds, source revisions, event IDs, position and digest. Its identity is gameplay.ownership, version 1, schema 1.

Validate complete snapshot equality against canonical prefix regeneration. Relevant source positions must be strictly increasing and per-stream revisions contiguous from one. Reject conflicts as ownership_checkpoint_source_conflict before returning a projection. Prefixes may end between a Bond lifecycle event and its replacement grant. Validate related Bond links only after the complete tail is folded. An incomplete final history retains the existing lifecycle-link error.

The store adapter chooses the latest eligible snapshot within the captured history. Restore immutable domain values, then apply the tail. Read paths perform zero writes. Snapshot deletion must preserve the final projection and digest. Prefix regeneration still reads the complete source, so performance optimization and automatic scheduling remain separate work.

Wire A-owned Ownership authority, Credential authority/presentation, reference-chain and land-right readers using their existing captured event tuple. Adventure closure and reference samples retain full-rebuild oracles. fixed_offer_purchase and gift readers remain outside this edit set and are recorded as uncovered consumers.

## Architecture diagram

```mermaid
flowchart LR
  R[Existing A-owned readers] --> P[Planned Ownership checkpoint adapter]
  S[Existing authoritative EventStore] --> P
  P --> V[Planned canonical prefix validation]
  V --> F[Planned state restore and existing tail reducer]
  F --> O[Existing immutable Ownership projection]
  D[Deferred bounded-source optimization and scheduling]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant R as Existing reader
  participant S as Existing EventStore
  participant P as Planned domain adapter
  R->>S: Capture committed events once
  R->>P: Rebuild from captured history
  P->>S: List eligible domain checkpoints
  P->>P: Regenerate prefix and compare complete snapshot
  P->>P: Restore rights, indexes, Bonds and revisions
  P->>P: Fold tail and validate final links
  P-->>R: Immutable projection or explicit conflict
```

## Data-flow diagram

```mermaid
flowchart LR
  E[Existing committed Ownership history] --> C[Planned canonical prefix]
  K[Persisted derived checkpoint] --> V[Planned equality validation]
  C --> V
  V --> I[Planned restored state]
  E --> T[Planned contiguous tail]
  T --> F[Existing reducer and final link validation]
  I --> F
  F --> R[Existing authority and policy readers]
  V --> X[Planned conflict without projection installation]
```

## Execution and ledger

- [x] RED normal-writer memory/SQLite lifecycle vectors including mid-transfer and mid-supersede cuts, historical captured reads, reopen and snapshot deletion.
- [x] RED corruption, discontinuity, zero-write and actual-consumer tests.
- [x] GREEN projector and localized consumer wiring. Preserve existing assertions and snapshot capture.
- [x] Focused tests, registered selection, rg/AST readers and final bounded review.
- [x] Explicit source commit, then exact-source registered selections, frozen five, full backend and Harness all. Keep each failure and attribution distinct.
- [x] Evidence, board, H-A-577 and daily finalized. Documentation tests report 4 passed in 0.24s. Publication receipt and remote equality are recorded externally after the A-only push.

Pre-flight shared interface is the captured event sequence used by authority validation and commit revision fencing. The adapter must consume that same sequence. Storage core and other-owner files remain outside scope.

Ruling on execution ledger location. Use this plan and external F verification logs as the ledger for this bounded unit, matching the existing A evidence layout and excluding raw artifacts from source commits.

## Acceptance and limits

Before every pytest set PYTHONPATH to this checkout/backend, verify Python 3.12.2 and app.__file__, and use owned F temporary paths. Expected RED is missing checkpoint API. Expected focused GREEN is zero failures. Registered and frozen comparisons require problems=0 and improvements=0. Full backend and Harness outcomes must be recorded literally. Earlier U9 failures remain open until independently resolved by their owners. No new B factual input is required for this unit.


## Precommit execution results

Initial API RED was 34 failed. After projector implementation, one consumer test remained red with 33 passed. Actual consumer RED was 5 failed and 33 passed. Localized wiring then reported 146 passed and 2 warnings. These are working-tree outcomes.

The single bounded independent review found a type-sensitive validation defect. Ordinary model equality accepted integer versus boolean/float changes. Two persisted-checkpoint regressions reproduced it with 2 failed and 38 deselected. Canonical JSON content hashing now compares all metadata and state with those JSON types distinguished. Focused GREEN after this fix is 148 passed and 2 warnings in 7.78s. The reviewer also noted that the immutability check inspected a full-rebuild value. It now inspects the checkpoint-restored value. No further independent review has been performed.

The registered unit selection contains 40 nodes. The first collection parsing command assumed a backend/tests prefix and stopped before writing a manifest. Retained collection output showed tests/ node names and was used to create the manifest, without another collection run. Two subsequent type-corruption vectors were appended explicitly. Exact-source verification completed with 148 focused passed, all 144 registered and five frozen comparisons reporting problems=0 and improvements=0.

Static consumer audit scans 620 app Python files and identifies 42 candidate calls by name. This does not establish aliased, dynamic or external completeness. ownership_bond_temporal_consumer.py retains full rebuilds at its temporal-read boundaries, while its expire command reaches the now-checkpoint-aware authority. Adventure closure/reference and contract/debt samples retain full-rebuild oracles. fixed_offer_purchase and gift are outside the current edit boundary. These consumers have no new direct checkpoint-consumption verification in this unit.

No new event types or persisted payload changes are introduced. Complete fresh P-3 registry enumeration is unperformed. Full backend completed with 3 failed and 11349 passed. Harness all failed at profile 14 after 13 passes, leaving 66 unexecuted. See adjacent acceptance evidence for literal outcomes and attribution limits. Actual revert/transplant remain unperformed. Evidence and coordination finalization completed. Publication identity is recorded in external delivery.json.
