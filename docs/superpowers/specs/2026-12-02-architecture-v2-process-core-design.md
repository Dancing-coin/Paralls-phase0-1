# Architecture v2 Process Core Design

**Status:** Approved for implementation by the project owner on 2026-12-02.

## Intent

M1-5 needs one replayable Process lifecycle mechanism that domain Owners can use without surrendering their write authority. This first unit supplies deterministic stepwise lifecycle reconstruction and transition validation. It leaves temporal scheduling and concrete domain migrations for later units.

## Goals

- Reconstruct process state from committed lifecycle events in the initiating Owner's event stream.
- Enforce the formal start, step, interrupt, resume, complete, fail, and cancel lifecycle.
- Keep completed steps and open obligations available after interruption and restart.
- Make repeated `step_index` execution an Owner receipt concern, with the original committed receipt returned by the Owner command path.
- Require each completed step to reference a committed Owner receipt. The receipt is responsible for the frozen input revision vector.

## Non-goals

- Adding a Process gameplay Owner or a platform control-plane event stream.
- Changing the event store, common models, `main.py`, or any existing domain writer.
- Migrating Status, Ecology, Production, Economy, Contract, Action Window, or Civilization Capability in this unit.
- Defining temporal tick namespace, catch-up, scheduler ownership, Pool settlement requests, or production Gate values.

## Authority and event contract

The initiating domain Owner persists Process lifecycle events to its own stream and validates them through its own EventSchema. The shared Process core consumes the owner's declared mapping from lifecycle operations to event types. Domain Owners remain responsible for command authorization, idempotency receipts, input revision validation, and all resulting world facts.

The core validates the formal lifecycle payload fields. A `step_done` event must include `receipt_ref`, which resolves to the Owner's committed command receipt. That receipt records the step's input revisions. This preserves the EventSchema field list while satisfying the cross-fact revision invariant.

## Lifecycle rules

- `started` creates one active process identity and freezes `process_def_ref` and initial `input_revisions`.
- `step_done` advances exactly the next contiguous zero-based `step_index`. A completed step is never removed by later lifecycle events.
- Repeated step commands are answered by the initiating Owner's durable idempotency receipt. Reusing the same command key with different input remains the Owner's rejection responsibility.
- `interrupted` records the current next step and open obligations without changing completed steps.
- `resumed.from_step` must equal the current next step.
- `completed`, `failed`, and `cancelled` are terminal. Cancellation records the completed steps and never compensates them implicitly.
- Unknown event types are ignored by the Process projection only when absent from the Owner's explicit event-type mapping. A mapped malformed event rejects projection with a stable Process error code.

## Approaches considered

1. Store generic Process events in an L4 platform stream. This gives one schema but introduces a new persistence authority and control-plane contract.
2. Store lifecycle events in the initiating domain Owner's stream. The project owner selected this approach because it preserves existing Owner write authority and avoids adding an unregistered Owner.
3. Keep all process-specific lifecycle logic in each domain. This preserves current code but does not deliver the generic mechanism required by M1-5.

## Architecture boundaries

```mermaid
flowchart LR
  subgraph Current[Current implementation]
    Owner[Domain Owner]
    Stream[(Owner event stream)]
    Owner --> Stream
  end
  subgraph Planned[This unit]
    Events[Owner-declared lifecycle events]
    Core[Shared Process projector and validator]
    Events --> Core
  end
  subgraph Deferred[Deferred M1-5 work]
    Scheduler[Temporal scheduler]
    Pool[Pool settlement Owner]
    Migrators[Domain adapters]
    Scheduler --> Pool
    Migrators --> Core
  end
  Owner --> Events
  Stream --> Events
```

## Principal interaction

```mermaid
sequenceDiagram
  participant Caller as Domain command caller
  participant Owner as Initiating Owner
  participant Store as Owner event stream
  participant Process as Shared Process core
  Caller->>Owner: start or advance with expected revisions
  Owner->>Owner: authorize and check durable receipt
  Owner->>Store: append Owner-scoped lifecycle event
  Store-->>Owner: committed receipt and revisions
  Store-->>Process: replay committed event
  Process->>Process: validate transition and rebuild projection
  Process-->>Owner: lifecycle state and next step
  Owner-->>Caller: original receipt or committed result
```

## Data flow

```mermaid
flowchart TD
  Input[Command plus expected input revisions] --> Auth[Domain Owner authorization]
  Auth --> Receipt[Owner idempotency and revision validation]
  Receipt --> Event[Owner EventSchema lifecycle event]
  Event --> Persist[Durable Owner stream]
  Persist --> Project[Shared Process projection]
  Receipt --> Revisions[Committed receipt carries input revision vector]
  Revisions --> Project
  Project --> State[Progress, status, open obligations]
  State --> OwnerResult[Domain Owner returns committed result]
  State -. future temporal extension .-> Scheduler[Deferred scheduler and Pool request]
```

## Acceptance

- Valid lifecycle history rebuilds deterministically from the full event stream.
- Invalid ordering, missing receipts, skipped step indices, mismatched resume position, and events after terminal state reject with stable error codes.
- Interrupt and cancellation preserve completed steps and open obligations.
- The projector does not append events or write domain facts.
- Focused Process tests pass under the required Python 3.12.2 environment with `app.__file__` resolved inside this A worktree.
- Checkpoint plus tail replay remains deferred until a durable Process instance and checkpoint contract exist.

## Remaining design work

Temporal Process requires a separate contract for authoritative timeline identity, scheduler dispatch, catch-up, exit condition inputs, and Pool settlement receipts before any temporal consumer migrates.

## Follow-up unit — recoverable lifecycle checkpoint

Selected under the project owner's continuous implementation authorization. The existing `ProjectionCheckpoint` envelope and EventStore checkpoint persistence carry a versioned Process cache. The cache contains the seven-operation mapping and JSON-serializable process projections, plus the source revision vector, applied event ids and global position. Its digest covers the envelope's replay state and position. It is a derived cache, with committed Owner events as the authority. A checksum detects corruption and provides no issuer authentication.

`ProcessProjector.create_checkpoint(events, event_types)` builds this cache from a valid history. `rebuild(tail, event_types, checkpoint=...)` validates projector identity, schema, digest, mapping and decoded lifecycle state before applying events strictly after the saved position. A tail event at or before that position, a repeated id, or a non-forward source revision rejects. Sparse global sequences and unrelated domain events are permitted. Callers supply an ordered committed tail and keep checkpoint plus source history in the same replay scope.

Acceptance adds full-history versus checkpoint-tail equivalence at every lifecycle boundary, SQLite checkpoint save/close/reopen, JSON round trip, mapping mismatch and corruption rejection, terminal-state rejection, cross-stream rejection, and preservation of the caller's checkpoint on failed replay. Concrete domain writer/schema adapters and temporal scheduling remain subsequent units.

### Checkpoint mechanism boundaries

```mermaid
flowchart LR
  subgraph Implemented[Implemented shared mechanism]
    Core[Process projector] --> Cache[ProjectionCheckpoint envelope]
    Cache --> Store[Existing EventStore checkpoint API]
    Store --> Decode[Cache validation and decode]
    Decode --> Core
  end
  subgraph Planned[Planned production assembly]
    Adapter[Initiating domain Owner adapter]
    Scheduler[Temporal scheduler]
  end
  Adapter -. committed events and tail .-> Core
  Scheduler -. Owner command .-> Adapter
```

### Checkpoint interaction exercised by tests

```mermaid
sequenceDiagram
  participant Test as Owner-stream test fixture
  participant Store as Durable EventStore
  participant Core as Process projector
  Test->>Store: append committed lifecycle events
  Test->>Core: create checkpoint from prefix
  Core-->>Test: versioned cache with digest and position
  Test->>Store: save checkpoint, close, reopen
  Store-->>Test: saved checkpoint and committed tail
  Test->>Core: rebuild tail with checkpoint
  Core->>Core: validate cache, ordering and lifecycle
  Core-->>Test: recovered progress and obligations
```

### Cache data and authority

```mermaid
flowchart TD
  Events[Authoritative committed Owner events] --> Prefix[Ordered prefix]
  Events --> Tail[Ordered tail]
  Prefix --> Core[Implemented Process reducer]
  Core --> Cache[Derived cache and replay position]
  Cache --> SQLite[Existing checkpoint persistence]
  SQLite --> Validate[Digest, mapping and state validation]
  Validate --> Continue[Implemented continuation reducer]
  Tail --> Continue
  Continue --> State[Progress, committed steps and open obligations]
  State -. planned production caller .-> Adapter[Domain adapter]
```
