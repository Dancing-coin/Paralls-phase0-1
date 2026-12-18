# M0-1 H7 Economy semantic-ruling current join

- Date: 2026-12-18
- Scope: `market_order_recorded@1` and `purchase_posted`
- Classification: current-A source, stream, visibility, admission and reader/replay join. No runtime, schema, Pack or Owner contract changed.

## market_order_recorded@1

`EconomyMarketAuthority.record_order` writes one fixed `market_order_recorded@1` event under `actor_gameplay.economy_domain` to `gameplay:economy:market:order:{order_ref}`. The owner fragment records project visibility and the same expected stream revision. `EconomyMarketProjector.rebuild` consumes the order, and `record_clearing` reads quote/order projection state and pins the source revision vector before writing a clearing event.

The current six-partition catalog has no exact contract for the order event. The sibling `inf:economy-quote-order@1` contract covers `market_quote_recorded@1` only. The general Economy schema helper declares the order event at v1, while the Stormnight factory and current Pack FactType inventory do not register it. No backend application caller of `record_order` was found. Focused market tests cover append order, duplicate/revision behavior and checkpoint-tail projection.

The ruling is whether to add the order event to `inf:economy-quote-order@1`, or create a separate exact contract and FactType. Both choices need canonical Owner, producer capability, stream and visibility fields.

## purchase_posted

Two current writers share `actor_gameplay.econ1_economy_domain`, the buyer stream family `gameplay:economy:{buyer_ref}`, project visibility and the same event literal.

- `EconomyAuthority.settle_purchase` validates a quote and purchase posting, pins quote validity, and writes the general purchase payload.
- `EconomyAuthority.settle_scheduled_procurement` validates an Organization schedule, recipient privacy, work-order identity, schedule projection digest and source revision vector. It writes additional Organization provenance and an actor-scoped delivery outbox.

The legacy `post_purchase` helper delegates to `settle_purchase`. No exact EventSchema or Pack FactType exists for the event, and `EconomyProjector` has no dedicated buyer-scoped purchase projection.

The ruling is whether both paths share one canonical fact with contract-specific provenance and receipt semantics, or whether scheduled procurement needs a distinct event identity and migration read. The latter requires a new event/schema/FactType and migration handling for existing buyer-stream records.

## Verification

The current focused market and purchase suites returned `21 passed` in `1.94s`. Existing ruling packets recorded 28 market tests and 21 purchase/procurement tests on earlier A tips. No source or test file changed during this audit.

## Decision boundary

These joins are evidence for owner review. They do not select either semantic treatment, assign a canonical FactType, or close C-A-003 shared append capability enforcement.
