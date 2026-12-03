# Production Process adapter

## Authority and status

The project owner selected persistence in the initiating domain Owner stream and approved an independent versioned contract plus family/descriptor wiring. Claim C-A-001 was committed as `2345bb04` before the authorized repair. The initial @1 allowance expansion caused an immutable-contract regression and has been removed. This design implements explicitly admitted `recipe_production@2`, with separate contract, capability, outcome and descriptor identities. Verification status is recorded in `../../verification/m1-5-production-process-adapter-20261202.md`.

Formal sources are the external Architecture v2 six-primitives specification, Process R1–R6, and primitive migration mapping. This is the first concrete Process family. M1-5 requires at least three families.

## Normal entry and persistent contract

Use `ConstructionProductionAuthority.settle_recipe_production_start`, `settle_recipe_production_finish` and `settle_recipe_production_failure`. Package admission and the existing Production authority continue to decide production outcomes. Explicit @2 package starts atomically persist the existing `run_started` fact followed by Production-owned `process_started@1` and `process_step_done@1`. The first completed step records that the start/reservations were committed. Finish atomically persists `run_finished`, step 1, and `process_completed@1`. Failure persists the existing failure outcome and `process_failed@1`, preserving step 0 and existing explicit failure policy behavior.

The event prefix is `gameplay.construction_production.process_`. Each lifecycle operation maps to the corresponding formal Process payload. New events use schema version 1, the existing facility stream, existing Production principal and `project` visibility. EventSchema registration and graph FactType discovery must precede production tests. Lifecycle facts describe execution progress, while the existing run events continue to carry output and failure facts.

Use a deterministic process identity scoped by facility and run. `process_def_ref` identifies the admitted recipe definition and immutable provenance. Initial revision declarations reference actual committed source stream positions and the run-start snapshot. A recipe's `duration_ticks` is a parameter, even though the legacy batch currently includes it under the pinned key `recipe`. It must never be copied into Process input revisions as a source revision. Keep package revision, descriptor revision and digests in their existing typed provenance representation.

Every `step_done.receipt_ref` identifies its atomic Owner transaction. Its `result_ref` identifies the existing run event committed in that transaction. On reconstruction, the adapter resolves both references through EventStore, verifies same Owner, stream, transaction and event membership, and invokes the shared receipt validator. This may refer to the transaction containing the lifecycle event itself because the append is atomic. The pure Process core remains a lifecycle reducer.

## Compatibility and consumers

Old run events retain their types, versions and payload meanings. Existing @1 starts remain legacy runs. A persisted @2 descriptor requires the complete lifecycle vector, including during retry and reconstruction. Finishing a legacy run must preserve its legacy path, without inventing historical lifecycle events. Direct low-level and semantic fragment producers remain separate migration candidates. A full replay of old saves has no inferred Process state.

New lifecycle batches change receipt cardinality and facility stream heads. Duplicate handling must distinguish complete legacy singleton vectors from complete new lifecycle vectors, validate the original transaction, and reject partial or mixed vectors. Existing original request comparisons remain enforceable after receipt validation. Checkpoint positions and source revisions must include the additional committed events. Current `ConstructionProductionProjector` skips unknown event types before updating its revision vector, so it must explicitly account for Production Process events without changing run result semantics.

Known exact-match consumers include `ConstructionProductionProjector`, `bakery_mirror_source.py`, `semantic_registry.py`, semantic fragment producers, output certification/evidence readers and Bakery. Source events remain resolvable by exact event id and actual revision. Tests and callers that assume `events[-1]` is the output or use hardcoded heads must move to the event-type/receipt contract for new batches. Before those changes, enumerate assertions and check the P-2 frozen failure list. Changes to a frozen failed-node contract require a claim before implementation. Do not alter unrelated Owner readers.

The immutable @1 contract/descriptor retain their original start/finish allowance. The separate @2 family allows start, finish, failure and the four lifecycle events authored here. Recipe content, predicate/effect semantics, source facts and project visibility reuse existing contracts. Package authors must publish a new revision with capability/outcome @2 and recomputed provenance digests, then explicitly install and activate it through the existing registry. Activation performs no historical data conversion. Ambiguous binding candidates retain the existing exactly-one rejection rule. A new Process start rejects any previously used facility/run identity. Reverting package activation also rejects reuse of a Process run identity, preserving replay across version changes. Pure @1 behavior is covered by its original unchanged tests.

The foundation verifier retains its 12 previously evidenced families and lists additional admitted contracts separately. The new version has its own admission, lifecycle and replay evidence in the Production unit selection.

## Architecture

```mermaid
flowchart LR
  subgraph Current
    Package[Explicitly admitted recipe production v2 package] --> Owner[Production authority]
    Owner --> Store[(Owner EventStore)]
    Store --> Runs[Run projection and evidence readers]
    Core[Shared Process reducer]
    Adapter[Production lifecycle batch and receipt adapter]
    Schemas[Production lifecycle EventSchemas]
    Progress[Process projection]
  end
  Owner --> Adapter --> Schemas --> Store
  Store --> Adapter --> Core --> Progress
  subgraph Deferred
    Other[Other family migrations]
    Scheduler[Temporal scheduler and Pool settlement]
  end
```

## Interaction

```mermaid
sequenceDiagram
  participant C as Package family caller
  participant O as Production Owner
  participant S as Owner EventStore
  participant A as Production Process adapter
  participant P as Existing shared Process reducer
  C->>O: Start or finish with source revisions
  O->>O: Validate package, facts, revisions and original receipt
  O->>A: Build matching lifecycle facts
  A-->>O: Run fact plus lifecycle event vector
  O->>S: Atomically append vector in facility stream
  S-->>O: Original durable receipt
  S->>A: Full replay or checkpoint tail
  A->>S: Resolve transaction receipt and result references
  A->>P: Validated Owner events
  P-->>A: Reconstructed progress
  O-->>C: Committed or rejected result
```

## Data flow

```mermaid
flowchart TD
  Command[Explicit v2 package command] --> Admission[Existing capability admission]
  Source[Committed facility, reservations and recipe provenance] --> Fence[Owner source revision checks]
  Admission --> Fence --> Batch[Implemented atomic run and lifecycle vector]
  Batch --> Store[(Existing durable EventStore)]
  Store --> Run[Existing production outcome]
  Store --> Receipt[Durable Owner receipt and transaction]
  Receipt --> Resolve[Implemented reference resolution]
  Store --> Resolve --> Process[Shared Process reducer]
  Process --> Projection[Recoverable progress and terminal result]
  Deferred[Deferred scheduler and Pool command] -.-> Command
```

## Acceptance and limits

- Normal package start/finish/failure produce consistent Process state from real committed events and exact receipt references.
- Duplicate commands return the original complete vector. Corrupted references or receipts reject with zero writes.
- Rejected revision/content/time commands append zero run or lifecycle events.
- Legacy full replay and old command retries retain their original outcomes.
- Durable reopen and full replay match checkpoint plus tail at start, finish and failure boundaries.
- Frozen five, all registered selections and full backend record actual outcomes. Harness all remains a separate broad integration gate.
- Three-family migration, interruption/resumption command authoring, temporal tick/exit/catch-up, Pool settlement, production Gate values and live transport remain further work.
