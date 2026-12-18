# Holdings to Inventory First Production Slice Proposal

Date: 2026-12-11
Status: proposal for owner decision, no shared-boundary change

## Recommended first command family

Start with atomic Holdings reservation lifecycle for an existing lot: `reserve` followed by `release` or `settle`. Exclude cross-tick in-transit and transport. This matches the approved first-batch scope and keeps quantity in Holdings while quality remains Pool-owned.

## Canonical contract

- Owner: `Inventory`
- Primitive: `Holdings` owns quantity and reservation mechanics; `Pool` owns quality changes
- FactType stream: the lot/container Holdings FactType selected by the Inventory Owner
- Quantity: Decimal text in the registered lot unit, strictly positive for reserve and bounded by available quantity
- Idempotency: preserve both `reservation_ref` (formal semantic key) and existing runtime `idempotency_key` until scope and legacy receipt compatibility are resolved
- Revisions: expected/read/pinned revisions refer to the selected canonical Holdings stream and any Pool quality source read by the command
- Visibility: existing Holdings `authority_only` event policy remains unchanged
- Atomicity: reserve/release/settle changes one Holdings stream in one transaction with receipt and zero writes on stale revision, duplicate semantic reservation, invalid amount, missing lot or unknown quality source

## Inventory boundary

`inventory_runtime.py` remains a common boundary. Its legacy Inventory reservations must be preserved for historical reads. A selected caller must be enumerated before switching new writes to Holdings, and legacy bootstrap/cutover source, command route, FactType ID, unit and container mapping must be approved. No dual writer or event reinterpretation is proposed here.

## Required owner input

Inventory owner must provide the first command route, canonical lot/container FactType and scope, quantity unit, legacy bootstrap/cutover source, and receipt migration rule. Pool owner must provide the quality FactType/source revision if quality is read during reserve or settlement. Until those fields are supplied, Holdings production construction remains unimplemented.
