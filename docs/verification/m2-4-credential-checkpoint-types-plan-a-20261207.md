# Credential checkpoint numeric-type validation correction

## Existing contract and scope

Baseline cf1717b33fce15ab52709366c7273d1670852777. This bounded correction enforces the already approved canonical checkpoint equality invariant in [the Credential checkpoint plan](m2-4-credential-checkpoint-plan-a-20261207.md). Existing valid snapshots, v1/v2/v3 event contracts, authority and error codes retain their contracts. Read-only reproduction at d7137b62 accepted issued_holder_inventory_revision as float 5.0 where committed history produces integer 5. Ordinary Python model equality equates these values. Persisted nested snapshot state is an actual trust boundary.

Reuse existing canonical JSON hashing to compare complete checkpoint metadata/state before restoration. Add six real-writer vectors for v1/v2/v3 on memory and SQLite. Verify valid restoration retains integer, corrupt persistence survives reopen, corruption is rejected with credential_checkpoint_source_conflict, and reads write zero state. Existing assertions remain authoritative. No storage-core, Owner, event-schema or B-owned changes are required.

## Architecture diagram

```mermaid
flowchart LR
  A[Existing Credential events] --> P[Existing canonical prefix rebuild]
  S[Existing persisted snapshot] --> V[Planned type-sensitive comparison]
  P --> V
  V --> R[Existing restore and tail fold]
  V --> E[Existing conflict error]
  D[Deferred bounded-source performance]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant R as Existing reader
  participant S as Existing EventStore
  participant P as Credential projector
  R->>S: Capture history and eligible checkpoint
  R->>P: Rebuild captured input
  P->>P: Planned compare canonical JSON digests
  alt Valid
    P-->>R: Existing immutable projection
  else Type-corrupted
    P-->>R: Existing source conflict
  end
```

## Data-flow diagram

```mermaid
flowchart LR
  E[Committed authoritative prefix] --> C[Canonical integer revision]
  K[Derived persisted state] --> H[Planned JSON type-sensitive digest]
  C --> H
  H --> O[Validated restoration or explicit conflict]
  T[Existing tail] --> O
```

## Execution and evidence

- [x] RED six normal-writer persisted corruption cases, all failed with DID NOT RAISE, 31 deselected and 2 warnings in 0.45s.
- [x] Minimal GREEN comparison correction and focused caller regression, 154 passed and 3 warnings in 7.00s. JUnit emits the existing record_property compatibility warning in addition to the two dependency warnings.
- [ ] Register six selection nodes, commit source explicitly, run exact-source registered and frozen comparisons.
- [ ] Full backend and Harness decision recorded separately from earlier source acceptance.
- [ ] Evidence, board, handoff and daily, scoped commit and A-only publication.

Before every pytest verify Python3.12.2, this checkout app import and all three TEMP/TMP/TMPDIR on F. Use forward-slash basetemp. Preserve raw outputs at F:/paralls-verification/thread-a/m24-credential-checkpoint-types-20261207-01/. Broad U9 failures remain recorded against their measured sources. Actual revert/transplant and complete U7 remain unperformed. No new B factual input is required.
