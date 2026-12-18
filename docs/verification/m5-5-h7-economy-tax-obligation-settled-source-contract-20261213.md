# M5-5 H7 Economy tax obligation settled source-contract evidence

Date: 2026-12-13
Scope: `gameplay.economy.tax_obligation_settled`.
Classification: current A-worktree source and focused-test evidence. No runtime, Pack, EventSchema, Owner declaration or shared append boundary was changed.

## Persisted writer paths

`EconomyAuthorityService.settle_government_tax_payment` emits `tax_obligation_settled` as the fourth event in an Economy-owned atomic batch on `gameplay:economy`. The batch also contains the payer debit, collector credit and `tax_payment_settled`. The event records the obligation, transition from `open` to `settled`, payment event ID and source tax-due event ID. All four events use `authority_only` visibility and are admitted through `inf:economy-government-tax-payment@1`.

The obligation lifecycle path uses `build_tax_obligation_settlement_fragment`, which creates the same event type as a standalone Economy fragment on `gameplay:economy`. `_tax_terminal_fragment` validates the open/due obligation against its committed opening, policy, owner and expected stream revision, and requires `inf:economy-tax-obligation@1`. It records prior/current state, policy revision, due tick and source tax-due event ID. Its event visibility is also `authority_only`.

Both catalog entries name `actor_gameplay.economy_domain`, the same stream and authority-only scope. The event payload and companion batch differ by path. The payment entry points to `EconomyAuthorityService.tax_payment_projection`; the lifecycle entry points to `ObligationSettlementCoordinator.replay`. The payment projection reduces `tax_payment_settled`, compensation and reopening events. The obligation coordinator recognizes `tax_obligation_settled` as the lifecycle terminal event. These separate readers and payload shapes document current responsibilities. They do not independently establish competing canonical identities or require an event split.

The H7 candidate row remains `contract-only`. This trace does not establish a canonical v2 Owner, Pack FactType, EventSchema, identity key or producer capability.

## Verification

`backend/tests/test_infra_economy_tax_obligation.py` and `backend/tests/test_infra_economy_tax_payment_owner_admission.py` returned `24 passed, 1 warning` on the current A worktree. The selected tests cover tax obligation opening, terminal lifecycle, payment admission and batch, projection/replay and rejection paths. This bounded result does not close the wider H7 mapping or shared append-boundary capability requirement.
