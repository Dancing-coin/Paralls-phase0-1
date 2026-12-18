# M5-5 H7 Debt cross-stream append-row reconciliation

Date: 2026-12-14  
Scope: `DebtAuthorityService._append` at `debt_runtime.py:899`, its settlement-plan conversion, the bounded event set supplied by Debt APIs, and the H7 candidates for all persisted event types.  
Classification: current-source, caller, and governed-catalog trace with focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append-boundary code changed.

## Append and caller mapping

`DebtAuthorityService._append` validates each event dictionary into a `DebtSettlementEventSpec`, constructs `DebtSettlementPlan`, converts it into an `AtomicEventBatch`, and calls `GameplayEventStore.append_batch`. The union of event types supplied across issue, payment, cancellation, overdue/default, cancellation-reversal, and payment-correction methods contains 21 persisted types across four pinned streams:

- Economy: `gameplay.economy.account_debited`, `gameplay.economy.account_credited`.
- Contract: `gameplay.contract.simple_debt_created`, `simple_debt_fulfilled`, `simple_debt_cancelled`, `simple_debt_reopened`, `simple_debt_cancellation_reversed`.
- Debt: `gameplay.debt.claim_issued`, `claim_overdue`, `claim_defaulted`, `payment_applied`, `payment_corrected`, `claim_satisfied`, `claim_cancelled`, `claim_reopened`, `claim_cancellation_reversed`.
- Commerce: `gameplay.commerce.debt_issued_settled`, `debt_payment_settled`, `debt_cancelled_settled`, `debt_payment_corrected_settled`, `debt_cancellation_reversed`.

These are a bounded union across callers, not one batch containing all 21. Full payment conditionally adds claim satisfaction and Contract fulfillment. Payment correction conditionally adds Contract/claim reopen events when the claim had been satisfied. `gameplay.debt.simple_settlement` is command-envelope metadata and is excluded from persisted candidates. Every persisted event is assigned authority-only visibility in the plan.

`Phase4CommerceRuntime` constructs `DebtAuthorityService` for issue and payment flows and reaches the overdue/default flow through the same service. `DebtProjector` consumes Debt and Commerce event records, while Economy and Contract read paths consume their own stream facts. Replay and projection matches do not add producer paths.

## Contract and H7 candidate evidence

`DebtSettlementPlan.to_atomic_event_batch` enforces the event-to-stream allowlist and requires `inf:simple-debt-settlement@1` with the four settlement streams and the selected event types. The nine Debt events, five Contract events, and two Economy account events already have H7 candidate rows. Added the five Commerce event candidates, each with one exact governed-contract match.

Current searches found no exact EventSchema declaration, Stormnight factory registration, or Pack FactType mapping for those five Commerce events. Their H7 status is `contract-only` based on the exact contract evidence. Canonical Owner, FactType, primitive, identity, scope/visibility policy, and authenticated producer capability remain unfilled. The contract's implementation principal does not establish the canonical Owner or producer capability.

## Snapshot reconciliation

Append snapshot `20261214-33` carries forward the 271 rows from `20261214-32` and updates only `gameplay/debt_runtime.py:899`. Owner-input carries forward 358 candidates and adds five, reaching 363 unique event rows across 26 columns. Status counts are 14 `canonical-evidence`, 174 `contract-only`, and 175 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-33/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-33/owner-input-template.csv`

## Verification and limits

`test_debt_runtime.py`, `test_infra_debt_settlement_formal_spine.py`, and `test_governed_contract_catalog_lookup.py` returned `44 passed, 1 warning` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `b9ec6a39c1ee4d47863f5a251b349d0b`.

`git diff --check` passed and `.harness` remained clean. This resolves one append-classification row and five H7 candidates. It does not establish canonical v2 Owner/FactType mappings, authenticated L3 authority, shared EventStore capability enforcement, full 267-call inventory closure, full backend, Harness `all`, integration, deployment, or M8.
