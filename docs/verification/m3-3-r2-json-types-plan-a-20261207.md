# Shared Owner R2 JSON type consistency

## Approved contract and reproduced defect

Baseline f252197269ce923ae11dbc2113841c2fea51cfc3. Formal migration spec success criterion 7 and U5 require committed event IDs, transaction consistency and event counts on replay. This correction implements that existing R2 contract within A-owned owner_runtime_base.py. A real Bond grant persisted term_expires_at as integer 10. Changing only its SQLite transaction copy to float 10.0, reopening and retrying returned duplicate_replayed while the event index still held integer 10. Raw reproduction is F:/paralls-verification/thread-a/m33-r2-json-types-20261207-01/reproduce.log. An initial probe import used the wrong store class name and failed before execution. The corrected probe used DurableGameplayEventStore.

Python model equality equates numeric payload values across JSON types. Compare complete event JSON with sorted object keys at the existing R2 check. Keep the existing transaction mismatch error and valid retry receipt. This changes rejection of inconsistent stored event copies. Persisted fields, schema versions and Owner contracts retain their definitions. Consumers are enumerated by rg and AST in the evidence. Existing test assertions remain authoritative.

## Architecture diagram

```mermaid
flowchart LR
  W[Existing domain writer] --> S[Existing EventStore]
  S --> T[Committed transaction event]
  S --> I[Indexed event]
  T --> R[Implemented shared R2 JSON comparison]
  I --> R
  R --> O[Existing duplicate receipt or mismatch error]
  D[Deferred storage-core repair]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Existing domain command
  participant R as Shared replay_duplicate
  participant S as Existing EventStore
  C->>R: Retry validated command digest
  R->>S: Read receipt, transaction and event IDs
  S-->>R: Persisted event copies
  R->>R: Canonical JSON comparison
  R-->>C: Existing duplicate receipt or transaction mismatch
```

## Data-flow diagram

```mermaid
flowchart LR
  A[Authoritative transaction JSON] --> V[Implemented type-sensitive consistency check]
  B[Indexed persisted JSON] --> V
  V --> P[Existing read-only replay result]
  V --> E[Existing explicit rejection]
  D[Deferred full migration acceptance]
```

## Execution plan

- [x] Add real memory/SQLite numeric-type corruption tests and observe RED. Cover both transaction and index copies, nested attributes, integer/float and boolean/integer differences, reopen and zero writes.
- [x] Apply minimal shared comparison change. Cover valid retries and object-key ordering compatibility. Register executable nodes and enumerate affected callers.
- [x] Commit the ordered R2 source pair cc3081c9 and a8d12a2e. Run exact-source focused tests, all registered selections, frozen five, full backend and Harness all serially. Record actual failures and ownership. The first source alone retains a Process missing-event regression.
- [x] Record U1-U11, changed-file verification levels, actual source-pair rollback/reapplication and remaining gaps. Update board, handoff and daily. A-only publication is recorded externally in delivery.json.

Every pytest uses Python 3.12.2, verified checkout app import and F-only TEMP/TMP/TMPDIR and basetemp. Raw outputs remain under the new F evidence directory. No new B factual input is needed for this bounded correction.

## Development verification

Final corrected RED reports 16 failed, 4 passed, 7 deselected and 2 warnings in 0.80s against the original comparison. GREEN reports 111 passed and 2 warnings in 2.94s across seven relevant test files. Raw logs are red-final.log and green-final.log under the reproduction directory. Initial red.log used invalid Bond attribute keys. red-corrected.log and green.log still shared in-memory event objects in the corruption fixture. The corrected helper replaces one detached model copy and asserts the two persisted payloads differ before retry. Those earlier fixture failures are retained as development diagnostics. The final RED is the regression evidence. All 20 new nodes are registered. Collection output uses the backend root-relative tests/ prefix. An initial manifest extraction expected backend/tests/ and stopped before writing any manifest. Caller inventory is static AST/rg evidence and does not establish dynamic or external completeness.

## First exact-source gate correction

Source cc3081c9 passed focused 111 nodes, then the tenth registered manifest reported selected=39 problems=1 improvements=0. The existing Process missing-event test returns None from get_event. The new serialization raised AttributeError before the previous domain mismatch rejection. Preserve that established None rejection before serializing and register the existing failing node as a dependency regression. No existing assertion is changed. Full backend, the remaining manifests, frozen five and Harness were unexecuted in this first attempt. Raw failed gate remains F:/paralls-verification/thread-a/m33-r2-json-types-committed-cc3081c9-20261207-01/.


## Final bounded acceptance

Corrected committed focused 147 passed and all 151 registered/frozen comparisons have zero problems/improvements. Full backend is 3 failed, 11375 passed, 2 skipped, 2 xfailed and 257 warnings in 1542.69s. Direct parent reproduces the same three nodes and primary errors. Current/parent Harness both have 13 profiles passed, harness-embodied-task failed and 66 unexecuted. Actual paired revert/reapply restores whole trees and yields 127/147 focused passed. U9 remains failed. Details and U1-U11 are in [verification evidence](m3-3-r2-json-types-a-20261207.md).
