# M5-5 H7 Economy forwarded append-batch mapping

Date: 2026-12-18
Scope: continue the H7 Economy writer inventory by resolving append sites whose first argument is a supplied batch, fragment-derived batch, event-spec tuple, or dynamic event list.
Classification: static AST and bounded in-repository caller evidence. No runtime, schema, Pack, Owner, EventStore, or test source changed.

## Source identity

| Source | SHA-256 |
| --- | --- |
| `backend/app/gameplay/economy_runtime.py` | `b3b5f7166296d65febe715921f9be64092a0fb5a80889fd337cddfd86a5d1a18` |
| `backend/app/gameplay/econ1_economy_runtime.py` | `4e913b2c978ddc805493df6ddb359fe0a56a1650b7e6b5325f03f9f063c7a315` |
| `backend/app/gameplay/phase4_commerce.py` | `13f24903a953b7dc25921a738b587f65f01aeb47c3f7dce38114f135668fd961` |

## Forwarding map

| Append method | Input crossing the method boundary | Event identity evidence | Producer classification |
| --- | --- | --- | --- |
| `EconomyAuthorityService.commit_obligation_batch` | `AtomicEventBatch batch` | Validates Economy owner fragments, stream scope, and fragment event specs before append. The method does not select event names. | Owner-fragment commit sink. Caller or plan owns event selection. |
| `EconomyAuthorityService._append_commerce_delivery_payment` | `OwnerAuthorizedFragment fragment` | Copies `fragment.event_specs["gameplay:economy"]` into a command batch and appends. Its `terminal_event_type` is command payload metadata. | Economy delivery-payment fragment sink. Event producer is the fragment builder and its caller. |
| `EconomyAuthorityService._append_tax_payment` | `OwnerAuthorizedFragment fragment` | Copies fragment specs into a tax-payment command batch. The helper adds authority-only visibility and outbox projection. | Economy tax-payment fragment sink. Event producer is the fragment builder and tax-payment caller. |
| `EconomyAuthorityService._append_budget_event` | `payload` mapping containing `event_type` | Converts the caller-selected `payload["event_type"]` into one event spec. Public project budget callers select commitment, consumption, closure, reservation, and grain-intake identities before invoking this helper. | Budget lifecycle forwarding sink. The helper is not an independent event identity. |
| `EconomyAuthorityService._append_account_settlement` | `event_specs` tuple | Uses the caller-provided event-type/payload pairs. Current callers include account settlement and the `reserve_budget` path. | Account settlement forwarding sink. Event identity is caller supplied. |
| `EconomyAuthorityService._append` | `events` list | Wraps a prebuilt list in the legacy event-store envelope. Current non-definition callers construct `dynamic_order_submitted` and `tax_due_recorded`. | Legacy dynamic-order/tax-due sink. Those two methods are the current fixed producers. |
| `Econ1EconomyAuthority.commit_obligation_batch` | `AtomicEventBatch batch` | Validates wage stream and owner fragment equality, then appends the supplied batch. | Wage-owner fragment commit sink. Plan/caller selects events. |
| `Econ1EconomyAuthority._settle` | `event_type` and `payload` parameters | Builds a command batch from the supplied event type. Current callers select `wage_accrued`, `wage_overdue`, `wage_paid`, `wage_obligation_retry_scheduled`, `wage_obligation_cancelled`, `wage_obligation_expired`, and `wage_accrual_compensated` as applicable. | Generic Econ1 wage settlement sink. `wage_` filtering is an outbox/read condition, not a second producer. |
| `CommerceAuthority._commit_fragments` | `fragments` tuple | Builds the event mapping from every fragment's `event_specs`, then appends one multi-stream batch. `accept_commitment` and `record_delivery` supply Economy plus Organization/Inventory fragments. | Cross-domain fragment coordinator. Economy events originate in fragment builders. |
| `CommerceAuthority._commit_fragments` second definition | `fragments` tuple | Same fragment-to-event mapping pattern for permit, inspection, tax assessment and related Phase 4 commerce paths. | Cross-domain fragment coordinator. It contributes no fixed Economy event name. |
| `DynamicCommerceAuthority.commit_candidate` | Candidate-derived batch | Performs clearing revalidation and appends a candidate-derived batch containing `clearing_revalidated`. | Fixed Economy producer at the caller, despite batch construction before the append call. |

## Resolved dynamic forms

The only current dynamic event list that bypasses `SettlementPlan` is `EconomyAuthorityService._append`. Its two repository callers are `submit_dynamic_order`, which constructs `gameplay.economy.dynamic_order_submitted`, and `record_tax_due`, which constructs `gameplay.economy.tax_due_recorded`. The `settle_` interpolation in family exchange is command metadata. The `wage_` prefix in Econ1 is a filter applied after a caller-selected event type.

Fragment and batch forwarding paths preserve owner principal, source-rule, expected revision, pin, visibility, and event-spec data from the upstream builder or plan. The shared append boundary currently validates the resulting batch shape and idempotency, but this static pass found no durable event-type-to-producer-capability binding.

## Limits

This mapping covers the three Economy source files and their visible `backend/app` callers. It does not prove deployment reachability, external callers, canonical Owner or FactType decisions, Pack activation, or the C-A-003 shared-boundary ruling. It does not promote a caller-supplied event type to a canonical contract.
