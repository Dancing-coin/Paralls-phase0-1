# M5-5 H7 Econ1 Economy append candidate trace

Date: 2026-12-13  
Scope: resolve three Econ1 Economy append rows through fixed callers, owner fragments, and batch commit behavior.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append rows

| Source row | Caller-to-batch mapping | Persisted event candidates |
| --- | --- | --- |
| `econ1_economy_runtime.py:142` `commit_obligation_batch` | This method forwards a validated `AtomicEventBatch` and checks each fragment against the Economy wage owner contract. Settlement, retry, cancellation, expiry, and compensation fragment builders supply the event specs. Current `backend/app` search found no caller to this commit method. The focused test paths call it with coordinator-planned batches. | `wage_accrued`; `wage_obligation_settled`; `wage_obligation_retry_scheduled`; `wage_obligation_cancelled`; `wage_obligation_expired`; `wage_accrual_compensated`; `wage_obligation_compensated` |
| `econ1_economy_runtime.py:280` `open_wage_obligation` | Constructs a one-event envelope and batch for the admitted wage obligation. `SemanticSettlementAuthority` and the production `EconomyWageBatchAdapter` route requests through this method. | `wage_obligation_opened` |
| `econ1_economy_runtime.py:1201` `_settle` | The fixed callers are `accrue_wage`, `mark_overdue`, `settle_purchase`, `settle_sale`, and `settle_period_close`. Each supplies one event type. `mark_overdue` has no `backend/app` caller in the current source audit. | `wage_accrued`; `wage_overdue`; `purchase_posted`; `sale_posted`; `business_period_closed` |

The `commit_obligation_batch` row forwards a planned owner batch. It does not define an independent event source. Its seven candidates come from the wage lifecycle fragment builders and the associated coordinator tests. Current source evidence does not establish an app caller for this commit route. The `wage_accrued` and `purchase_posted` event names also occur at other append sites, which remain separate source rows in the inventory. Projectors, replay metadata, and lifecycle registrations were not counted as writer paths by themselves.

All 12 distinct event candidates across these three rows already appear in the 250-row H7 owner-input template. The versioned 271-row snapshot `20261213-05` updates only these three rows from `20261213-04`. Owner-input statuses and canonical mapping fields remain unchanged.

## Verification and limits

Python 3.12.2 imported `backend/app` from this A worktree. The wage-obligation opening, wage terminal lifecycle, semantic wage-obligation, Econ1 authority settlement, purchase/sale, period-close, and period-obligation-guard suites returned `49 passed, 2 warnings`.

Static reconciliation confirmed 271 rows with 271 unique `(path, line, function)` keys, exactly three rows changed from snapshot `20261213-04`, no other row changes, and coverage of all 12 distinct event candidates by the owner-input template.

This resolves the source rows only. It does not assert production use of the uncalled append paths or establish canonical Owner, FactType, EventSchema, stream identity, producer capability, common append-boundary enforcement, remaining H7 sites, full backend, Harness `all`, or M8.
