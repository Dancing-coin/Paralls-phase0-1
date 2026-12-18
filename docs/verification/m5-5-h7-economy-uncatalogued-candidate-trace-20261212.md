# M5-5 H7 Economy uncatalogued candidate trace

Date: 2026-12-12  
Scope: the 12 Economy persisted-batch candidates without a `GovernedAuthorityContractCatalog` entry.  
Classification: static caller/reader trace plus bounded runtime tests. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Trace result

The absence of a governed contract entry has two different meanings in the current source.

- Eight candidates have direct implementation or reference call paths and test coverage. They are existing event paths whose contract metadata is incomplete.
- Four scheduled-transfer obligation events have no governed contract entry but are covered by `ObligationLifecycleContractRegistry` under `policy:economy_scheduled_account_transfer@1`. The registry supplies owner, stream, allowed events and `authority_only` lifecycle scope. The scheduled-transfer settlement path is called by `EconomyTemporalConsumer`.
- The cancellation and expiry fragment builders have test callers and replay/lifecycle declarations. No application caller for those two builders was found in the inspected `backend/app` tree.

The raw per-event trace is `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-uncatalogued-candidate-trace.csv`. It records producer, implementation principal, stream, governed-contract status, lifecycle registry, application caller evidence, reader evidence and test references.

## Candidate groups

| Candidate group | Events | Current evidence |
|---|---|---|
| Account and legacy Econ1 paths | `account_opened`, `business_period_closed`, `purchase_posted`, `sale_posted`, `wage_overdue` | Direct writers and application/reference callers exist. No governed contract entry was found. |
| Commerce obligation fragments | `commerce_obligation_recorded`, `delivery_obligation_updated` | Both are built by Economy fragments and consumed by the delivery-payment path. `delivery_obligation_updated` has no exact test hit in the searched tree. |
| Dynamic clearing | `clearing_revalidated` | Direct `DynamicCommerceAuthority.commit_candidate` batch path and focused test exist. No governed contract entry was found. |
| Scheduled-transfer lifecycle | `scheduled_transfer_obligation_opened`, `...settled`, `...cancelled`, `...expired` | Obligation lifecycle registry and replay metadata exist. Temporal consumer calls settlement. No application caller was found for the open, cancel or expiry helper methods outside tests and registry wiring. |

## Bounded runtime verification

The existing Econ1 settlement/period/purchase suites, Phase 4 clearing, organization-commerce commitment, scheduled-transfer obligation, temporal consumer/replay, policy-instance registration and payroll operating-window suites returned `106 passed, 5 warnings`, exit `0`. Raw output is `F:/paralls-verification/thread-a/economy-h7-uncatalogued-candidate-tests-20261212-01/pytest.log`.

This verifies the selected current implementation paths and their lifecycle/replay tests. It does not supply missing governed contracts, canonical v2 Owner declarations, FactType/EventSchema registration or common-boundary capability enforcement.

## Remaining boundary

The 12 events remain uncatalogued in the governed contract catalog. Scheduled-transfer lifecycle metadata reduces the gap for four events, but it is a separate registry and does not authorize the shared EventStore boundary. The remaining account, legacy Econ1, commerce-fragment and clearing paths require an explicit contract/Owner decision before they can be treated as one v2 Economy producer family.
