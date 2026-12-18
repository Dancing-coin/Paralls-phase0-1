# M0-1 H7 Economy `wage_overdue` reachability and consumer attribution

- Date: 2026-12-18
- Scope: current-A source recheck of the Econ1 `mark_overdue` path, its append sink, application callers, and known projection/replay consumers.
- Classification: bounded static source and test-reference audit. No runtime, test, schema, Pack, Owner, or shared append-boundary source changed.

## Writer path

`Econ1EconomyAuthority.mark_overdue` copies a `WageAccrual` with `status="overdue"` and passes the fixed event type `gameplay.economy.wage_overdue` to `_settle`. The stream is `gameplay:economy:wage:{payee_actor_ref}`. `_settle` wraps the selected type in a `GameplayCommandEnvelope`, converts it through `SettlementPlan.from_command_envelope(...).to_atomic_event_batch()`, and calls `GameplayEventStore.append_batch`.

The event is emitted with `visibility_policy="project"`. The `_settle` helper also creates an `economy.wage.scoped_projection` outbox entry for the payee actor. That outbox entry is publication metadata created alongside the event. It does not establish a consuming reader.

## Current caller and consumer boundary

The current `backend/app` source search finds no call to `Econ1EconomyAuthority.mark_overdue`. The method is invoked by focused tests, including payroll-operating-window and P2DR reclosure coverage. Therefore the code supports a persistent writer operation, but the inspected application tree does not establish a current production caller for this event path.

`EconomyProjector.rebuild` handles selected Economy account, tax, budget, dynamic quote/order, and random event families. It has no `wage_overdue` branch. The registered Economy Random replay participant filters to `gameplay.economy.random_*` events and therefore does not project the actor-scoped wage stream. The current source search found no separate application replay or state projection consumer for `wage_overdue`, and no consumer of the `economy.wage.scoped_projection` topic. Test assertions and the outbox construction remain test/publication evidence, not a durable event-reader path.

## M0-1 disposition

Keep `wage_overdue` in the persisted-event candidate inventory because the Owner method constructs and appends it. Record its application reachability as unproven and its current projection/replay reader as absent in the inspected `backend/app` tree. Do not infer an active deployed producer from the method or its tests. This source audit does not decide canonical Owner, FactType, EventSchema, Pack activation, or producer capability.

## Source pointers

- `backend/app/gameplay/econ1_economy_runtime.py:948-950` — fixed `mark_overdue` event selection and wage stream.
- `backend/app/gameplay/econ1_economy_runtime.py:1158-1198` — envelope-to-batch conversion, `append_batch`, and scoped outbox construction.
- `backend/app/gameplay/economy_runtime.py:222-336` — current `EconomyProjector` event cases.
- `backend/app/world_runtime/replay_participants.py:266-298` — Economy Random replay participant event filter and reconstruction through `EconomyProjector.rebuild`.
- `backend/tests/test_infra_payroll_operating_window_closure.py:295-310, 1000-1015` and `backend/tests/test_p2dr_authored_bakery_authority_reclosure.py:530-552` — test-only call evidence in the current source search.

## Verification limits

This is static current-source attribution, not runtime verification. Existing focused Econ1 and payroll tests in H-A-1097 and H-A-1363 provide historical behavior evidence; they were not rerun for this documentation-only audit. The current application reachability, canonical mapping and replay/reader gaps remain open.
