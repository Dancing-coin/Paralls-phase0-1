# M5-5 H7 Economy package exchange and wage source-contract evidence

Date: 2026-12-13
Scope: `gameplay.economy.package_declared_negotiated_exchange_settled` and `gameplay.economy.wage_accrued`.
Classification: current A-worktree source and focused-test evidence. No runtime, Pack, EventSchema, Owner declaration or shared append boundary was changed.

## Package-declared negotiated exchange

`EconomyAuthorityService.settle_package_declared_negotiated_exchange` in `backend/app/gameplay/economy_runtime.py` validates the package definition, amount, proposal-scoped idempotency key, participant consent, accounts and source evidence. It requires the `inf:package-declared-negotiated-exchange@1` settlement contract for `actor_gameplay.economy_domain`, `gameplay:economy`, the three-event account debit/account credit/exchange batch and `authority_only` projection scope. It creates one Economy fragment whose exchange event records package, price, parties, accounts, consent/privacy policy and source evidence.

The same service method is called by the reinforced-mill output purchase path. `settle_declared_exchange` and `settle_fixed_service_exchange` use `_settle_family_exchange`, which creates the same event literal in an atomic three-event batch on `gameplay:economy` under the Economy principal. The family-specific `family_ref`, source evidence and package provenance are carried in the event payload. The two governed catalog entries for declared and fixed-service exchange describe these family paths. These observations establish multiple inputs to the same writer family and do not establish conflicting canonical identities.

`package_declared_negotiated_exchange_projection` filters the Economy stream by this event type and supports full and checkpoint/tail projection. The contract catalog identifies `GameplayEventStore.append_batch` as receipt reader and the Economy projection as replay reader. The H7 candidate row remains `contract-only`. The exact Pack FactType, EventSchema registration, canonical identity and producer capability remain unestablished by this audit.

## Wage accrual

The current source contains several append-producing paths for `gameplay.economy.wage_accrued`:

- `build_wage_obligation_settlement_fragment` emits it together with `wage_obligation_settled` on the worker wage stream. The fragment uses `actor_gameplay.econ1_economy_domain` and project visibility. `ObligationSettlementCoordinator` assembles and commits the owner consequence.
- `build_commerce_wage_accrual_fragment` emits one project-visible wage event on the worker wage stream as part of a multi-owner commerce commitment batch. `PhaseFourCommerceRuntime` supplies the fragment when a labor contract is present.
- `settle_production_evidence_wage_accrual` validates the frozen production-evidence projection, source revision vector and wage plan, then appends a one-event settlement batch on the worker wage stream with actor-scoped visibility and an actor-scoped outbox receipt.
- `accrue_wage` emits the legacy `WageAccrual` payload as a project-visible event through `_settle`. The Bakery reference runtime calls this entry point.

The wage-obligation and branch-work governed contracts both declare `actor_gameplay.econ1_economy_domain`, the worker wage stream pattern and project scope. Their replay references identify different workflow entry points. The production-evidence path has actor-scoped event visibility in its command payload. The paths share the event literal and stream family while carrying different source provenance and, in the production-evidence path, different visibility. That is source-contract evidence only. It does not decide the canonical visibility policy, identity key, FactType or whether any event split is required.

The H7 row remains `contract-only`. Exact Pack FactType, EventSchema registration, canonical identity and producer capability remain unestablished by this audit. No same-name read was counted as a producer.

## Verification

Focused package-exchange, reinforced-mill purchase, wage-obligation, payroll-window, production-evidence wage and branch-work wage tests returned `118 passed, 1 warning` on the current A worktree. The tests exercised batch acceptance, source validation, idempotency, receipt/projection behavior and wage admission/settlement paths. This result does not close the broader H7 mapping.
