# M5-5 H7 Economy six-helper append trace

Date: 2026-12-13  
Current-source caller mapping update: 2026-12-18  
Scope: resolve six previously generic Economy append-payload rows by tracing direct callers to event fragments and append batches.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append rows

| Source row | Caller-to-batch mapping | Persisted event candidates |
| --- | --- | --- |
| `economy_runtime.py:2275` `_append_commerce_delivery_payment` | `settle_commerce_delivery_payment` and `compensate_commerce_delivery_payment` each pass one fragment through the helper. Each atomic batch contains account debit, account credit, and its corresponding terminal payment event. | `account_debited`; `account_credited`; `commerce_delivery_payment_settled`; `commerce_delivery_payment_compensated` |
| `economy_runtime.py:2569` `_append_tax_payment` | Tax settlement, reversal-request, and compensation methods pass their event specs through the helper. Settlement and compensation are multi-event batches. | `account_debited`; `account_credited`; `tax_payment_settled`; `tax_obligation_settled`; `tax_payment_reversal_requested`; `tax_payment_compensated`; `tax_obligation_reopened` |
| `economy_runtime.py:2725` `_append_budget_event` | Five direct callers cover commitment, reservation, consumption, closure, and grain-intake acceptance. Each passes a fixed `event_type` in its request payload. | `public_project_budget_commitment_recorded`; `budget_reserved`; `public_project_budget_consumed`; `public_project_budget_closed`; `grain_intake_accepted@1` |
| `economy_runtime.py:4902` `settle_weather_front_quote_fanout` | One direct fan-out path builds two quote-specific event specs and appends them atomically. The event name is shared, while each persisted event identifies its quote. | `dynamic_quote_published` |
| `economy_runtime.py:5076` `_append_scheduled_transfer_policy_event` | Policy registration and revocation each pass a fixed event type into the shared helper. | `scheduled_transfer_policy_registered`; `scheduled_transfer_policy_revoked` |
| `economy_runtime.py:5168` `_append_account_settlement` | `open_account`, `transfer`, `reserve_budget`, and `open_scheduled_account_transfer_obligation` provide the helper's event specs. Transfer is an atomic debit-credit pair. | `account_opened`; `account_debited`; `account_credited`; `budget_reserved`; `scheduled_transfer_obligation_opened` |

The shared helpers are append implementations, not extra producer candidates. Account debit and credit entries remain participants in their transaction batches. Quote fan-out remains two records from one append site. The source scan, projections, replay readers, and same-name read occurrences were not counted as writers.

### `_append_budget_event` direct caller-to-event mapping

The five direct callers select one fixed persisted event each before forwarding through `_append_budget_event`. `record_public_project_budget_commitment()` and `settle_bounded_project_budget()` both call `_record_budget_commitment()`, which sets `gameplay.economy.public_project_budget_commitment_recorded`; `_record_budget_commitment()` then calls `_append_budget_event()`. `reserve_public_project_budget()` sets `gameplay.economy.budget_reserved` and forwards it to the helper. `consume_public_project_budget()` sets `gameplay.economy.public_project_budget_consumed`; `close_public_project_budget()` sets `gameplay.economy.public_project_budget_closed`; and `record_grain_intake_acceptance()` sets `gameplay.economy.grain_intake_accepted@1`. Each path supplies the selected `payload["event_type"]` to `_append_budget_event()`, which places it in `GameplayCommandEnvelope.payload.event_specs`, converts the command through `SettlementPlan.from_command_envelope(...).to_atomic_event_batch()`, and calls `GameplayEventStore.append_batch()`.

The separate `EconomyAuthorityService.reserve_budget()` path emits `gameplay.economy.budget_reserved` through `_append_account_settlement()`, not `_append_budget_event()`. The mapping here identifies source builder/caller paths only. It does not establish caller reachability from the deployed application, canonical Owner/FactType assignment, or producer capability.

Source references: `backend/app/gameplay/economy_runtime.py:2655-2725`, `2828-2945`, `3021-3115`, `3175-3288`, `3345-3442`, and `3512-3609`.

The 19 distinct event candidates across the six rows already appear in the 250-row H7 owner-input template. The versioned 271-row append-payload snapshot `20261213-04` updates only these six rows from `20261213-03`; all other source rows retain their previous values. Candidate status and canonical mapping fields were not changed.

## Verification and limits

Python 3.12.2 imported `backend/app` from this A worktree. The focused delivery-payment, tax-payment and obligation, four public-project-budget, bounded-budget, dynamic-quote, weather-quote-fanout, scheduled-transfer-policy, scheduled-transfer-obligation, and account-settlement suites returned `141 passed, 2 warnings`.

Static reconciliation confirmed 271 rows with 271 unique `(path, line, function)` keys, exactly six rows changed from snapshot `20261213-03`, and all 19 distinct candidates covered by the 250-row owner-input template. The comparison makes no change to that template.

The source trace resolves these append payloads only. Canonical Owner, FactType, EventSchema, stream identity, producer capability, the common append-boundary decision, remaining H7 sites, full backend, Harness `all`, and M8 remain open.
