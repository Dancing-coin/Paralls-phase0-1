# Credential issuance inventory revision consistency

## Bounded plan

Source HEAD `0771c7ea89eeff9d6cfb69477439ee3defb20845`. This unit follows the approved Architecture v2 M3-2 captured-read contract and Credential evidence-only ownership boundary. Runtime scope is `credential_runtime.py` and its tests. Persisted schemas and protected storage files are outside this unit.

1. Reproduce the suspected inventory read-vector race using a real inventory commit after capture. Cover v1, v2 and Bond v3 with memory and SQLite stores.
2. If reproduced, derive the inventory revision from the same captured events used for presence validation, following the existing supersede implementation.
3. Verify rejection, exact persistent-state equality with pre-provisioned v2 authority fences, same-key retry, duplicate replay and durable reopen. Lazy fence provisioning is a separate existing behavior and is outside the zero-write claim.
4. Run focused and registered/frozen selections. Record exact source identities and all failed or unexecuted gates. Commit and push only A-owned paths and branch.

## Current investigation

Static callgraph shows production land-right already supplies captured events through `_verify_presentation_from_events`. Public `verify_right_holder_presentation` has test callers in the inspected repository. No new snapshot optimization is included in this correctness unit.

The race was reproduced at `issue_credential`, which validated inventory from captured events and then read a fresh inventory head. All six regression nodes failed because issuance committed after the real inventory append. The runtime now derives this revision from captured events, following supersede. Runtime diff changes one revision derivation and introduces no tuple cache, event type, version or payload field.

## Architecture diagram

```mermaid
flowchart LR
  Chain[Current CredentialReferenceChain] --> Credential[Current Credential authority]
  Credential --> Capture[Current event capture]
  Capture --> Projection[Current inventory projection]
  Capture --> Revision[Implemented captured revision pin]
  Revision --> CAS[Existing EventStore CAS]
  Credential --> CAS
  Inventory[Current Inventory authority] --> CAS
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Credential authority
  participant S as EventStore
  participant I as Inventory authority
  C->>S: Capture events at inventory revision N
  I->>S: Commit inventory revision N+1
  C->>S: Append pinned to captured revision N
  S-->>C: revision_conflict
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Authoritative captured events] --> Presence[Current item-presence validation]
  Events --> Revision[Implemented captured inventory revision]
  Presence --> Batch[Credential evidence batch]
  Revision --> Batch
  Batch --> Store[Authoritative append and revision validation]
  Store --> Outcome[Commit or revision_conflict]
```

## Verification status

Raw root `F:/paralls-verification/thread-a/m32-credential-issue-20261207-01/`. Python 3.12.2, SQLite 3.43.1 and A-worktree import verified in `red-environment.log`. TEMP/TMP/TMPDIR use existing short F path `F:/t/a-ci1207`.

RED command `python -m pytest backend/tests/test_credential_runtime.py -k test_issue_pins_inventory_head_from_the_event_snapshot -q --tb=short --basetemp=F:/t/a-ci1207/red` returned `6 failed, 14 deselected, 2 warnings in 0.45s`, exit 1. Every failure is the expected `assert not result.committed`.

GREEN command `python -m pytest backend/tests/test_credential_runtime.py -q --tb=short --basetemp=F:/t/a-ci1207/green` returned `20 passed, 2 warnings in 0.43s`, exit 0. All runs disable pytest cache and bytecode output. Exact-commit regression gates are pending.

Static rg output is retained in `readers-rg.log` and `schema-static.log`. Readers include Credential projector, reference chain, presentation and land-right. Existing historical events remain readable under the same versioned schema. Existing idempotency records are checked before projection and revision derivation. An unrecorded conflict can retry with the same key against fresh events. No baseline assertion or protected file changed.

## Scope and acceptance limits

The fixture explicitly provisions v2 link/holder authority streams before the injected conflict. Full snapshot equality covers the rejected issuance after the competing inventory commit under that prerequisite. First-use lazy authority-fence registration is untested by this unit. The SQLite test reopens after successful retry and duplicate replay, which verifies final-state recovery. A close/reopen between rejection and retry and API-specific checkpoint-tail recovery are untested.

U1/U3 are static. U2/U4/U5 have bounded focused verification. U6 has final durable reopen only. U7 is partial pending dependent selections. U8 is not performed. U9 exact-commit gates are pending. U10 evidence is recorded with actual revert/transplant untested. U11 registers six regression nodes in `selection/m3-2-credential-issue-snapshot.json`.

No additional input from B is required. Complete M3-2, U7/U9, H-A-552/H-A-558, production configuration, deployment, live Unreal and full siege remain open. A standalone revert of the runtime/test/selection commit is structurally scoped but unexecuted.
