# M1-5 Production terminal receipts through the domain Owner

## Intent

Production @2 run completion must rebuild as one valid Process lifecycle whether completion originates from the ordinary Production writer, a Frost settlement, or a Semantic production proposal. Existing single-event `run_finished` receipts must remain immutable and have an explicit, replayable repair path.

## Current findings

- Ordinary Production @2 finish uses `_append_run_batch` and atomically appends `run_finished`, `process_step_done`, and `process_completed` under the Production principal.
- Frost due-finish and both Semantic production-finish paths append only `run_finished` after a Production @2 run has started. Process rebuild rejects those transactions.
- The Process event schema already registers the three needed lifecycle types. The repair can reuse their existing payloads and event types.
- The prior failures were reproduced with in-memory EventStores. No production archive was available for inspection, so existing single-event @2 finishes are treated as potentially durable.

## Approaches

1. Relax Process replay so a Semantic-only `run_finished` transaction counts as a Production receipt. This weakens the persisted Owner boundary and is rejected.
2. Route new @2 terminal writes through the Production Owner, and provide an explicit additive reconciliation command for historical single-event finishes. This preserves @1 behavior, existing source events, and the Production principal on Process lifecycle receipts. This is the selected approach.

## Behavior

- Production, Frost, and Semantic finishes of an active @2 run commit the result and the Process terminal vector in one Production-owned atomic transaction.
- Semantic proposals retain their semantic source fields and scoped-projection outbox. Exact retries return the original receipt with zero writes.
- @1 run finishes continue to use their existing single-event receipt.
- `reconcile_legacy_production_finish` accepts only a committed one-event @2 `run_finished` with a matching started Process and no existing terminal vector. It appends the missing `process_step_done` and `process_completed` events under the Production principal, referencing the immutable source event. It is deterministic and idempotent.
- Rebuild validates a reconciled source/result pair across its two transactions. Unreconciled or malformed single-event @2 finishes continue to fail closed.
- Full replay and checkpoint-plus-tail replay produce the same completed projection after reconciliation.

## Diagrams

Current behavior

```mermaid
flowchart LR
  P[Production finish] -->|@2 adapter| A[Production Owner batch]
  A --> R[run_finished]
  A --> S[process_step_done]
  A --> C[process_completed]
  F[Frost / Semantic finish] -->|bypass| L[run_finished only]
  L --> X[Process rebuild rejects]
```

Target interaction

```mermaid
sequenceDiagram
  participant Caller as Frost or Semantic authority
  participant Owner as Production Owner
  participant Store as Event Store
  participant Replay as Process replay
  Caller->>Owner: validated @2 finish proposal
  Owner->>Store: atomic result plus step_done plus completed
  Store-->>Owner: committed receipt
  Owner-->>Caller: original result receipt
  Replay->>Store: read committed history or checkpoint plus tail
  Store-->>Replay: Production-owned lifecycle events
  Replay-->>Caller: completed Process projection
```

Historical reconciliation flow

```mermaid
flowchart LR
  Old[Immutable legacy run_finished] --> Check[Validate source transaction and @2 start]
  Check -->|explicit idempotent command| Repair[Production-owned lifecycle receipt]
  Repair --> Step[process_step_done references old result]
  Repair --> Done[process_completed references old result]
  Step --> Projection[Full or checkpoint plus tail projection]
  Done --> Projection
  Invalid[Invalid or unrelated source] -->|zero writes| Reject[Explicit rejection]
```

Deferred work includes domain schedulers, nonzero temporal Pool content, Status cadence/exit inputs, production Gate values, and complete M1-5 acceptance.

## Review focus

- Duplicate finish after stream revision advances must return the exact original receipt without writes.
- A Semantic proposal must not create Process events under `authority:semantic`.
- Existing @1 one-event results must remain readable and unchanged.
- Reconciliation must reject an uncommitted event, unrelated result, non-@2 run, or already completed process without writes.
- The existing outbox must still reference the result event and committed transaction.
