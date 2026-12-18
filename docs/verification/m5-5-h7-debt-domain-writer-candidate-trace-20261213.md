# M5-5 H7 Debt domain writer-candidate trace

Date: 2026-12-13  
Scope: trace exact `gameplay.debt.*` event literals from DebtAuthorityService through DebtSettlementPlan and append, then reconcile their candidate rows against current source contracts and readers.  
Classification: bounded static source/catalog audit with an existing focused writer/projector test selection. No runtime, schema, Pack, Owner declaration, or common EventStore code changed.

## Writer and append path

`DebtAuthorityService` constructs nine persisted events on `gameplay:debt`. `DebtSettlementPlan._EVENT_STREAMS` admits the same nine event types on that stream. `_append` converts event dictionaries into `DebtSettlementEventSpec`, builds a `DebtSettlementPlan`, converts it to an atomic batch, and calls the injected store's `append_batch`. The plan requires `inf:simple-debt-settlement@1` and validates owner fragments, stream revisions, and matching event-to-stream declarations. The command type `gameplay.debt.simple_settlement` is envelope metadata and is not a persisted event candidate.

| Persisted event | Writer paths in `DebtAuthorityService` | Reader/replay | Current catalog disposition |
| --- | --- | --- | --- |
| `gameplay.debt.claim_issued` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_overdue` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_defaulted` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.payment_applied` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.payment_corrected` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_satisfied` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_cancelled` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_reopened` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |
| `gameplay.debt.claim_cancellation_reversed` | Debt issue/payment/overdue/default/cancellation/reversal/correction API as applicable | `DebtProjector.rebuild` | One exact governed contract; no exact Pack FactType or Stormnight registration found |

The nine names are declared in the `inf:simple-debt-settlement@1` contract's `event_types` set in `backend/app/gameplay/governed_contract_catalog.py`. This yields `contract-only` under the current H7 triage rule. The catalog principal `actor_gameplay.debt_domain` is implementation metadata and does not establish a canonical v2 Owner or FactType. The candidate rows leave canonical Owner, FactType, primitive, EventSchema identity, stream pattern, projection scope, visibility and producer capability unset.

`Phase4CommerceRuntime` has production call paths that instantiate `DebtAuthorityService` for issue, payment and overdue/default outcomes. `AdventureBasicScenario1` also composes the service. `OwnershipContractDebtSample` is a separate sample path. These call paths establish source-level reachability, not authenticated L3 authority at the shared append boundary.

## Reconciliation and limits

Added the nine persisted event names to the external H7 owner-input CSV at `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. The file now has 168 unique rows and 26 columns, with 3 `canonical-evidence`, 107 `contract-only`, and 58 `unmapped`. Each new Debt row has one governed contract, no exact Pack FactType or Stormnight factory mapping, and blank canonical mapping fields.

This closes the Debt runtime's nine-name persisted-event candidate slice only. It does not close the 267-call writer family, authenticate the contract principal as L3 authority, resolve canonical Owner/FactType mappings, settle the shared EventStore boundary ruling, or satisfy full backend, Harness `all`, integration, deployment or M8 acceptance.


## Verification

The focused `backend/tests/test_debt_runtime.py` and `backend/tests/test_infra_debt_settlement_formal_spine.py` selection returned `32 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-debt-domain-tests-20261213-01.log`. The external H7 CSV was validated at 168 unique rows and 26 columns. All nine Debt rows retain `contract-only`, one governed-contract ref, blank canonical fields and exact status counts 3/107/58 across the full CSV. Harness `docs` passed all six checks and cleanup, exit `0`, run ID `b4d1b020efb14f17810216a1469d4804`. `git diff --check` passed and `.harness` is clean.
