# C-A-003 shared append-boundary decision input

Date: 2026-12-18

Status: current-A static boundary audit with focused runtime verification. No shared runtime, model, schema registry, or test source was changed.

## Question

The registered C-A-003 claim asks whether the shared `GameplayEventStore.append_batch` boundary must fail closed when a direct caller submits an event without a registered producer principal or capability. The current claim does not authorize changing the shared storage core.

## Current implementation evidence

| Layer | Current behavior | Evidence |
|---|---|---|
| Event schema identity | `EventSchemaRegistration` stores only `event_type`, `schema_version`, and `schema_digest`. `EventSchemaRegistry.require()` checks only the event type/version key. | `backend/app/gameplay/event_schema_registry.py:17-20,226-228` |
| Batch envelope | `AtomicEventBatch` accepts an optional `owner_fragments` list. The batch validator checks event and outbox identity consistency, but does not require a fragment or bind a fragment to an event type. | `backend/app/gameplay/models.py:39-78,122-149` |
| Owner fragment | `OwnerAuthorizedFragment` validates its local revision, event-spec, visibility, and pin shapes. `owner_principal_ref` and `source_rule_ref` are retained as provenance fields. There is no registry lookup or principal-to-event authorization check in the model. | `backend/app/gameplay/models.py:39-78` |
| Fragment merge | The merge helper rejects overlapping write streams, conflicting read revisions, and conflicting pins. It computes the idempotency/result digest over fragment metadata and event specs, then stores the fragments in the batch. | `backend/app/gameplay/settlement_plan.py:407-470` |
| Append validation | `GameplayEventStore.append_batch()` validates the batch shape, rejects failed outbox projections, and calls the schema registry for event type/version registration. | `backend/app/gameplay/event_store.py:230-286` |
| Stream and epoch checks | The shared preparation step checks idempotency, exact authority-context coverage for registered authority streams, required expected revisions, read/write revision agreement, current stream heads, duplicate transaction/event/outbox IDs, and then assigns committed stream/global revisions. | `backend/app/gameplay/event_store.py:296-424` |
| Principal/capability gate | No append-boundary check currently compares `idempotency_record.principal_ref`, an event type, an owner fragment principal, and a durable producer-capability registration. | Same append path above, plus the absence of principal/capability fields in `EventSchemaRegistration` |

The existing owner-fragment test demonstrates the present boundary. Two fragments with explicit owner principal references are merged and accepted by a store with no authority context or producer-capability registration. The test asserts that the references are preserved as provenance and that one atomic batch is committed. It does not assert that the referenced principals are authorized to emit the event types.

Evidence: `backend/tests/test_owner_authorized_settlement_fragments.py:10-50`.

## Current append call surface

The repository contains many direct application calls to `append_batch`, including calls from `main.py`, `debt_runtime.py`, `contract_runtime.py`, `economy_runtime.py`, `econ1_economy_runtime.py`, `organization_government_runtime.py`, `population_continuity`, and service adapters. Some callers pass a typed `AtomicEventBatch`, some call `SettlementPlan`, and some construct a raw dictionary. This is a broad in-process append seam.

The current FastAPI application source has no general route accepting an arbitrary `AtomicEventBatch`. The two verifier routes that directly call the store are under `/internal/trusted-local-gameplay-mirror-live-probe-*`; their guard requires a loopback peer and the configured bootstrap secret. Their event batches are constructed server-side from configured actor data. This is evidence against a current arbitrary network-to-append route in the inspected application source. It does not establish deployment routing or prove that no external wrapper exists.

## Focused verification

Command, run from `backend`:

```text
python -m pytest -q tests/test_owner_authorized_settlement_fragments.py tests/test_gameplay_event_store_contract.py tests/test_gameplay_event_store_persistence.py
```

Result: `44 passed in 2.94s`.

This verifies the current schema, batch, idempotency, revision, persistence, and owner-fragment behavior. It does not verify a future producer-capability policy.

## Boundary distinction

The current implementation provides four separate properties.

1. Event schema registration prevents unregistered event type/version pairs.
2. Owner fragments preserve the claimed owner and source-rule provenance.
3. Stream CAS and read revisions prevent stale or conflicting writes.
4. Authority contexts prevent a caller from omitting or altering the registered epoch/writer context for protected streams.

None of these properties establishes that a caller is an authenticated producer for a particular event type or canonical Owner. Treating owner-fragment metadata as that authorization would make a caller-supplied string an authority grant.

## Decision treatments

### Treatment A: Gateway/catalog admission, unchanged EventStore contract

A command Gateway or domain catalog validates the command principal, canonical Owner, producer capability, event type/version, source-kind, and any owner-fragment bindings before constructing the batch. EventStore keeps its current schema, idempotency, revision, and authority-context checks.

Required evidence:

- durable catalog entries for event type/version to canonical Owner and producer capability;
- a Gateway admission test that rejects an unknown, revoked, or mismatched producer before append;
- a direct raw `append_batch` policy decision, because callers can still bypass Gateway unless the application boundary prevents that route;
- replay and zero-write tests for changed requests and unauthorized principals.

This treatment limits the shared-core change but does not provide fail-closed protection against the many in-process Owner/service call paths that can call EventStore directly. The current application exposes no general arbitrary-batch network route, but the raw method is not routed exclusively through a Gateway.

### Treatment B: Durable producer-capability gate in the shared append boundary

Extend the shared registration contract with the producer authorization fields required by the project owner. The append boundary validates every event against that contract and rejects missing, revoked, mismatched, or unregistered producer capability before any state mutation.

Required design decisions:

- exact registration fields and versioning;
- whether authorization binds `idempotency_record.principal_ref`, an explicit batch producer field, each owner fragment principal, or a combination;
- how multi-owner batches authorize each event and preserve cross-owner settlement;
- rejection error codes and failed-stage labels;
- snapshot/reopen compatibility for the new registry data;
- legacy event and legacy producer migration boundaries.

Required verification:

- unauthorized direct append returns a deterministic failure and writes zero events, transactions, idempotency rows, and outbox rows;
- authorized append succeeds for single-owner and multi-owner fragment batches;
- revoked and changed capabilities fail closed;
- exact duplicate replay returns the original receipt without re-evaluating mutable admission state;
- durable reopen preserves the registration and replay behavior;
- all existing event-store contract and persistence tests remain green.

### Recommended treatment

For the stated Architecture v2 objective of binding every persisted event to an authorized producer capability, Treatment B is the complete target. A Gateway/catalog contract alone cannot enforce that objective while registered Owner runtimes and service adapters continue to append directly. The current app source does not show an arbitrary network batch route, so the decision need not assume that an untrusted network caller presently reaches the store. It must still define the in-process trust boundary and make each persisted event's producer authorization verifiable at the shared append boundary, or establish an equivalent mandatory boundary that every direct caller traverses.

The producer catalog and migration matrix can be defined before implementation. Implementation remains blocked on shared-core ownership and the identity/event/multi-owner/replay decisions below. This recommendation does not assign the shared files to A or B and does not authorize an implementation.

## Open owner inputs

1. Is `GameplayEventStore.append_batch` an internal-only API, or can an external/deployed caller reach it directly?
2. Which identity is authoritative for producer admission, the command principal, an explicit producer field, owner fragment principals, or a composite?
3. Does a single batch permit multiple canonical Owners, and if so, must each event be individually capability-bound?
4. What legacy events and producer paths are in the migration set?
5. Which team owns the shared registry and append-core implementation?

Until these inputs are resolved, C-A-003 remains open and no shared-core implementation should be inferred from the current provenance fields.

