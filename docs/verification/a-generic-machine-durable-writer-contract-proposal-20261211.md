# Generic Machine Durable Writer Contract Proposal

Date: 2026-12-11
Status: proposal for owner/domain decision, no runtime change

## Scope

The generic writer handles only Machine v2 events. Facility `gameplay.machine.transitioned@1` with `{from,to}` remains a Facility historical reader contract. Generic Machine never upcasts or rewrites that event.

## Required caller contract

A domain adapter supplies:

- `fact_type_ref` and the registered Owner stream ID
- trusted `principal_ref` and event visibility policy
- `expected_revision` for the Owner stream
- authoritative `world_tick`
- current state and authoritative initial-state source revision
- condition reference and condition result (`true`, `false`, or `unknown`)
- condition/input revision vector, including the source stream revisions used for this evaluation
- evidence references
- idempotency identity `fact_type_ref + world_tick + folded_input_revision_digest`

The adapter must reject missing or unknown authority inputs before constructing the batch. The generic layer does not infer a domain Owner, initial state, stream, rate or visibility.

## Evaluation and write semantics

For a given `(fact_type_ref, world_tick)`, the domain adapter folds all input changes observed at that tick into one final revision vector before evaluating. A changed input revision at a later tick creates a new idempotency identity and a new evaluation. `true` emits `machine.transitioned@2`; `unknown` emits `machine.pending@1`; a non-reentrant terminal state emits `machine.locked@1`; `false` emits no event and returns an explicit no-op result. Every event carries the formal fields `fact_type`, `from/to` or `target/state`, `condition_ref`, `condition_revision`, and evidence where applicable.

The append uses `OwnerCommitBuilder`/atomic batch with the caller's principal, expected revision, read-set revisions, pinned source revisions, receipt digest and outbox policy. Rejected CAS, stale source revision, duplicate digest and invalid transition produce zero durable writes.

## Replay and checkpoint

A Machine projector receives the authoritative initial state and machine definition from the domain adapter. It folds only v2 transitioned plus pending/locked events, validates stream revisions and state chains, and refuses Facility v1 transitioned events. Checkpoints persist the projector identity/version, initial-state source revision, Machine stream revision, condition/input source revision vector, last global sequence, applied IDs and projection digest. Tail replay requires contiguous global and stream revisions and unchanged initial-state source revision.

## Decisions required before implementation

1. Which domain FactType is the first generic Machine production writer.
2. Its authoritative initial-state source and source revision field.
3. Its Owner stream/principal/visibility registration.
4. The same-tick input-folding rule and scheduler owner.
5. The checkpoint projector identity/version and invalid-checkpoint behavior.

Until these are supplied, only the evaluator, pure replay and schema compatibility can be verified.

## 2026-12-11 checkpoint/tail decision after H-A-771

The durable writer and Facility v2 migration are implemented at mixed A-worktree scope (H-A-771). The remaining M1-6 gap is Machine-specific projection checkpoint consumption and deletion/rebuild equivalence.

### Existing contracts

- `ProjectionCheckpoint` already carries projector identity/version, projection schema version, source revision vector, last global sequence, JSON state, applied event IDs, hash, registry revision, and world-config revision.
- `GameplayProjectionReplay` validates those generic fields and tail stream revision continuity, but its state reducer stores generic last-event data. It does not fold `gameplay.machine.transitioned@2` into per-FactType states.
- `replay_machine_events()` folds Machine events from caller-supplied machine definitions and initial states. It rejects Facility's historical transitioned v1 payload and does not consume checkpoints.
- `commit_machine_transition()` accepts caller-supplied stream, current state, source revision vector, principal, and visibility. A generic replay reader must not infer these domain values from event names.

### Candidate approaches

1. **Generic Machine state projector (recommended).** Add Machine-only checkpoint helpers in `machine_runtime.py` using the existing `ProjectionCheckpoint` model and no changes to `models.py`, `replay.py`, or EventStore. Each invocation supplies the machine definitions, authoritative initial states, and exact stream scope. The checkpoint state records per-FactType states plus deterministic digests of definitions, initial states, and stream scope. Generic transitioned v2 updates state; pending/locked v1 records are replayed without changing it. Non-Machine events in a selected source stream advance stream/global positions but do not mutate Machine state. Checkpoint selection validates identity, schema, digest, applied IDs, source revision vector, and prefix boundary. Tail replay starts strictly after `last_global_sequence`, validates event IDs and stream revisions, and returns failure without writes on corruption. Full replay remains an explicit caller choice. Candidate projector identity `machine-state@1` is not registered.
2. **Domain adapters first.** Implement a checkpoint reader only after each Owner supplies its authoritative FactType-to-stream and initial-state mapping. This avoids a generic projector contract now, but leaves M1-6 primitive checkpoint acceptance open until multiple adapters exist.
3. **Facility-only checkpoint.** Extend the Facility latch projector with checkpoint/tail support for its v1 `{from,to}` history and v2 events. This provides useful Gate replay evidence but does not satisfy generic Machine checkpoint acceptance.

### Remaining semantic boundary

Approach 1 is the smallest reusable implementation consistent with the current caller-input writer and existing checkpoint metadata. Its input contract makes authority explicit and does not declare any concrete domain mapping. The generic projector must reject unsupported Facility v1 events in its selected stream scope; Facility's existing domain projector remains responsible for v1/v2 dual-read. Invalid checkpoints return a failed replay result with no writes. A caller can separately request full-history replay, with no silent fallback.

Decision requested before implementation: approve Approach 1 and the explicit input/fail-closed contract, choose Approach 2/3, or defer pending formal Machine Owner input. No code or schema changes were made for this proposal.

- Post-H-A-773 docs Harness profile: `overall_docs_passed=True`, all six checks proved, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/a-machine-contract-docs-20261211-05/`. This is documentation consistency evidence only; no Machine checkpoint code was exercised.
