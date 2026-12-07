# Credential domain checkpoint implementation plan

> Execute inline with superpowers:executing-plans and test-driven-development under the continuing thread A authorization.

## Goal and authority

Baseline ead2c4fd5647c3177f3243b05c2b99caaeecc2ab. Apply the approved migration M2-4 and U5/U6 replay requirements to Credential domain readers. H-A-575 separately established generic checkpoint recovery. This unit implements domain snapshot restoration and tail folding using existing ProjectionCheckpoint storage APIs.

## Contract and scope

CredentialProjector.create_checkpoint(events) produces a canonical snapshot of Credential links, internal item holders and source revisions. Its identity is gameplay.credential, version 1 and projection schema 1. Event types and payloads retain their existing v1/v2/v3 contracts. Snapshot data are derived and disposable. The authoritative input remains the captured committed event sequence.

CredentialProjector.rebuild(events, checkpoint=None) preserves the existing no-checkpoint API. A supplied checkpoint must equal a canonical rebuild of its source prefix, including state, source revisions, event IDs, position and digest. Relevant events must have strictly increasing global positions and contiguous per-stream revisions from one. Invalid snapshots or source ranges raise credential_checkpoint_source_conflict before returning a projection. A valid snapshot restores links and holders before applying the nonempty or empty tail.

CredentialProjector.rebuild_from_store(store, events=None) selects the latest eligible Credential checkpoint within the captured history and delegates to rebuild. Future checkpoints are excluded from older captured histories. Reads create no checkpoints and write no state. Existing callers still capture their cross-domain event snapshot once. Wire Credential issue/revoke/supersede, presentation, reference-chain freeze and land-right readers. Adventure closure retains its explicit full-rebuild comparison oracle.

Canonical prefix regeneration is required by the existing Process/Pool trust model. This unit makes no performance acceptance claim. Automatic snapshot scheduling, bounded trusted-prefix reads, first-use fence provisioning, B delivery-aware principal propagation and Presence direct-observation authority remain separate work.

## Architecture diagram

```mermaid
flowchart LR
  Existing[Existing Credential and land-right readers] --> Planned[Planned domain checkpoint adapter]
  Authority[Existing authoritative EventStore] --> Planned
  Planned --> Check[Planned canonical prefix validation]
  Check --> Resume[Planned link and holder restoration plus tail fold]
  Resume --> Projection[Existing immutable Credential projection]
  Deferred[Deferred trusted bounded-source optimization]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant R as Existing reader
  participant S as EventStore authority
  participant P as Planned Credential adapter
  R->>S: Capture committed events once
  R->>P: Rebuild with captured events
  P->>S: List domain checkpoints
  P->>P: Select eligible checkpoint and validate prefix
  P->>P: Restore links and internal holders
  P->>P: Fold tail or raise source conflict
  P-->>R: Immutable projection
```

## Data-flow diagram

```mermaid
flowchart LR
  History[Existing authoritative Credential history] --> Prefix[Planned canonical prefix]
  Persisted[Existing persisted checkpoint boundary] --> Match[Planned complete equality check]
  Prefix --> Match
  Match --> State[Planned restored link and holder state]
  History --> Tail[Planned contiguous tail]
  State --> Fold[Existing event semantics]
  Tail --> Fold
  Fold --> Read[Existing policy and presentation consumers]
  Failure[Planned source conflict] --> NoInstall[No projection returned]
  Match --> Failure
```

## Execution

- [x] Add failing normal-writer tests for v1/v2/v3, memory/SQLite, checkpoint before issuance, between link issuance and claim, and after claim. Verify supersede/revoke, durable reopen, historical captured reads and zero-write behavior.
- [x] Add corruption/range tests with unchanged existing assertions. Verify missing revisions, false state/vector/hash/IDs and incompatible metadata fail closed.
- [x] Implement the projector and wire only A-owned readers. Enumerate rg/AST callers and preserve one-snapshot commit semantics.
- [x] Run focused tests and register the new nodes. Commit explicit source/test/selection/plan paths after staged scope and P-1 checks.
- [x] On the exact source commit run focused, all registered selections, frozen five, full backend and Harness all. Record failures with their source and scope. Three full failures reproduced on the direct parent. The process-generation failure passed isolated on parent and current source and its full-run cause remains unresolved. U9 failed.
- [x] Record evidence, U1-U11, board, handoff and daily. Documentation checks report four passed. External delivery.json records A-only publication after remote verification. Automatic approval review rejected owned cleanup before execution. Current-unit temporary paths remain on F with no retry.

## Files and review focus

Runtime paths are credential_runtime.py, credential_reference_chain.py and land_right_runtime.py. Test path is backend/tests/test_credential_checkpoint.py. Register docs/verification/selection/m2-4-credential-checkpoint.json. Coordination and evidence use the existing A paths. Storage core, Inventory, Economy, B-owned readers and production main are outside the edit set.

Review multi-stream holder continuity, checkpoint boundaries within a transaction, captured histories older than a stored checkpoint, durable state equality and failure before a projection can escape. Python3.12.2/current-worktree app import are required before each pytest. All new output and temporary files use F. Shared replay behavior requires full backend acceptance. U9 remains open until its actual gates succeed.
