# M5-5 H7 Economy `purchase_posted` ruling packet

Date: 2026-12-13  
Scope: `gameplay.economy.purchase_posted`.  
Classification: direct writer evidence with a formal semantic ruling required.

## Competing append paths

The event literal is emitted by two paths in `backend/app/gameplay/econ1_economy_runtime.py` under the same `actor_gameplay.econ1_economy_domain` principal and the buyer stream family `gameplay:economy:{buyer_ref}`.

- `EconomyAuthority.settle_purchase` validates a market quote and a `PurchasePosting`, then appends one project-visible event with quote and purchase fields and a `quote` pinned revision.
- `EconomyAuthority.settle_scheduled_procurement` validates an Organization-owned schedule, recipient privacy, work-order identity, schedule projection digest and source revision vector, then appends the same event literal with additional `organization_ref`, `recipient_ref`, `work_order_ref` and schedule provenance fields. Its event is also project-visible and carries an actor-scoped outbox receipt.
- The legacy `post_purchase` helper delegates to `settle_purchase` and does not establish a separate Pack or schema contract.

The shared event name therefore covers a general quote purchase and an Organization-scheduled procurement consequence. The two paths have different admission inputs, source principals, pinned/read revision sets and payload extensions. The current registry and Pack inventory contain no exact FactType or EventSchema declaration for this event, and `EconomyProjector` does not project the buyer-scoped event family into a dedicated purchase projection.

## Verification

The focused Economy purchase/sale, authority settlement, authored Bakery reclosure and domain-integration suite returned `21 passed, 2 warnings`. Raw output is `F:/paralls-verification/thread-a/h7-economy-purchase-posted-conflict-tests-20261213-01/pytest.log`.

## Ruling required

The owner must choose whether the two paths share one canonical fact with contract-specific receipt/provenance semantics, or whether scheduled procurement needs a distinct event identity and migration read. Until that ruling, the owner-input row remains without canonical FactType, primitive, EventSchema, visibility or producer-capability fields. No source, Pack or shared EventStore boundary was changed.
