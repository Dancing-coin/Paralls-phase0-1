# Information source-read ordering implementation plan

> Execute inline with superpowers:executing-plans and test-driven-development under the user's continuing thread A authorization.

## Goal and authority

Reduce the measured repeated receipt validation in `InformationAuthority.read_report_for_source`. The existing public result is the fully validated visible report with minimum `(known_time, report_ref)` for the exact source event, stream and revision. Recipient privacy, historical tick, expiry, revocation and transaction principal validation are acceptance requirements.

Spec and measurements are [known-time contract](m2-3-siege-known-time-contract-20261204.md), [scaling](m2-3-source-read-scaling-a-20261207.md) and [profile](m3-2-information-source-profile-a-20261207.md). Start HEAD is `725bfe6da1d4eeb540da6137c75f8901b6d75992`. Python 3.12.2 and the A backend import are required before each pytest stage. TEMP/TMP/TMPDIR and raw evidence use fresh owned F paths. External architecture documents are read-only.

## Design decision

Enumerate the existing exact-source canonical report candidates. Read each candidate's canonical first delivery and use its integer `known_at_world_tick` to order candidate validation by `(known_time, report_ref)`. Run the existing complete `read_report_for_recipient` validator in that order and return the first candidate which also passes exact report revision and source-time binding. Missing delivery or non-integer known time already fails the existing reader and cannot contribute a result.

Raw delivery metadata supplies an ordering key. Acceptance remains inside the complete validator. Report publication time cannot supply this key because the current reader does not require equality between publication time and actual delivery time. Every invocation rereads current persisted data, including receipts and revocations. The existing append-only first-delivery semantics makes the ordering key agree with the validated view within the existing store read consistency model.

This is a bounded algorithm change in A's previously authorized source API. It introduces local per-call candidate data and uses existing store read methods. Receipt/result caching, shared EventStore changes, schema/Owner/visibility changes and B reader edits are outside the implementation. Same-source fanout still requires linear event and delivery discovery plus candidate sorting. Worst-case invalid candidates still require complete validation.

## Architecture diagram

```mermaid
flowchart LR
  Caller[Existing source API caller] --> Find[Existing exact-source canonical filter]
  Store[Existing EventStore authority] --> Find
  Find --> Order[Implemented canonical delivery ordering]
  Store --> Order
  Order --> Validate[Existing complete recipient validator]
  Store --> Validate
  Validate --> Result[First valid minimum known_time and report_ref]
  Deferred[Deferred production D6 and B principal integration]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Source caller
  participant A as Information authority
  participant S as EventStore
  C->>A: Exact source and recipient at historical tick
  A->>S: Existing source and report discovery
  loop Matching canonical report
    A->>S: First canonical delivery for ordering
  end
  A->>A: Implemented known_time and report_ref sort
  loop Until complete validator succeeds
    A->>S: Existing report, delivery, receipts and revocations
    A->>A: Exact report revision and source-time binding
  end
  A-->>C: Valid minimum report or None
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Committed source and report events] --> Filter[Existing exact source binding]
  Filter --> Candidates[Per-call candidates]
  Delivery[Canonical first delivery known_time] --> Ordering[Implemented ordering keys]
  Candidates --> Ordering
  Ordering --> Validator[Existing authority and privacy validation boundary]
  Receipts[Current persisted receipts and revocations] --> Validator
  Validator --> View[Validated report view]
  Deferred[Deferred cache and new persistent indexes]
```

## Review focus

- Same-tick deliveries use lexical report_ref independent of append order.
- Earlier expired or revoked reports must allow a later valid report.
- Missing or damaged receipt authority must remain hidden, including after an earlier successful read at the same event head.
- New earlier delivery, query time changes and SQLite reopen must be observed on subsequent reads.
- A forged source candidate must retain canonical stream and exact report revision checks from `ef2ca8bd` and `a2e7c8c0`.

## Task 1 — regression and bounded implementation

Files are `backend/app/gameplay/information_runtime.py`, `backend/tests/test_information_source_report_read.py` and a new registered selection `docs/verification/selection/m3-2-information-source-ordering.json`.

- [x] Add real-writer fanout tests across memory, SQLite and reopen. Count actual `get_transaction` calls without substituting results. A successful fanout read should validate only the selected report/delivery receipt pair.
- [x] Add tie, expired/revoked earliest, new earlier delivery and same-head corrupted receipt coverage. Preserve existing adversarial source tests.
- [x] Run RED, with app/version/temp probe and raw stdout. Confirm the performance regression fails for repeated receipt work.
- [x] Run the existing reproducible benchmark on the parent implementation before editing runtime.
- [x] Implement per-call canonical delivery ordering and early return only after complete validation.
- [x] Run focused Information/source/recovery/read_as GREEN, register all added nodes and repeat the benchmark. Record p95 and workload identity.
- [x] Enumerate callers with rg/AST, review the scoped diff, scan P-1, inspect explicit cached paths and commit runtime/tests/selection only.

## Task 2 — exact source acceptance and delivery

- [x] At the fixed runtime commit run focused tests, all registered manifests and frozen five selections. Record each selected/problems/improvements and source identity.
- [x] Run full backend serially with B scheduling checked and Harness all with external evidence export. Keep failures and unexecuted profiles explicit.
- [x] Write exact evidence with U1–U11, benchmark limitations, rollback scope and cleanup outcomes. Update board/handoff/daily.
- [x] Define the explicit five-path documentation delivery and A-only destination `HEAD:refs/heads/thread-a/ownership-bond-followup-20261121`. Actual commit/push/remote verification is recorded after execution in the external exact-source run root delivery.json and the delivery report.

This unit needs no additional B factual input. B publication and delivery-aware principal propagation remain B actions. Full U7/U9, production configuration, Presence observation authority and complete siege retain their existing open scope. The source API benchmark cannot establish production D6 acceptance.

Exact acceptance and retained temporary paths are recorded in [evidence](m3-2-information-source-ordering-a-20261207.md). Full backend has six failures and Harness stops at docs. U9 remains blocked.
