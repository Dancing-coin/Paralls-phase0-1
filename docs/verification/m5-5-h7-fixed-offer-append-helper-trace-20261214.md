# M5-5 H7 Fixed Offer append-helper trace

Date: 2026-12-14  
Scope: resolve `FixedOfferAuthorityService._append` at `fixed_offer_purchase.py:318` against `publish_offer` and `purchase` event batches and the current Adventure Basic call paths.  
Classification: current-source and app-call trace with six-partition contract reconciliation.

## Source and caller mapping

`FixedOfferAuthorityService._append` persists caller-built events with the supplied principal and stream revision map. `publish_offer` emits one `gameplay.commerce.fixed_offer_published` event. `purchase` emits these seven events in one multi-stream atomic transaction:

- `gameplay.economy.account_debited` and `gameplay.economy.account_credited`.
- `gameplay.inventory.item_transferred_out` and `gameplay.inventory.item_transferred_in`.
- `gameplay.ownership.right_transferred`.
- `gameplay.commerce.fixed_offer_consumed` and `gameplay.commerce.purchase_settled`.

The purchase path validates buyer and seller accounts, account currency and balance, seller title and item placement, buyer destination capacity, and accepted amount/currency before append. Its transaction writes Economy, seller and buyer Inventory, Ownership, and Commerce streams under `actor_gameplay.fixed_offer_purchase_domain`.

Current `backend/app` usage is through Adventure Basic offer seeding and purchase flows in scenarios 1 and 4. The Economy candidates already record this additional direct writer. The existing Ownership `right_transferred` candidate was updated with this writer path while preserving its status and canonical fields. No duplicate candidate rows were added for those three events.

## Registry evidence

The five remaining event types were added to owner-input. `gameplay.inventory.item_transferred_out` and `.item_transferred_in` each match two distinct governed contracts. `gameplay.commerce.fixed_offer_published`, `.fixed_offer_consumed`, and `.purchase_settled` have no exact match in the six catalog partitions. All five lack exact Stormnight registrations and Pack FactType mappings. No canonical Owner, FactType, stream, visibility, producer capability, or cross-owner transaction mapping was inferred.

## Reconciliation and verification

Append snapshot `20261214-21` retains 271 unique source rows and changes only `gameplay/fixed_offer_purchase.py:318` from `20261214-20`. The paired owner-input snapshot contains 331 unique candidates across 26 columns, adds five rows, and updates only the existing `gameplay.ownership.right_transferred` source note. Six-partition distinct-contract reconciliation has zero mismatches. Status counts are 14 `canonical-evidence`, 157 `contract-only`, and 160 `unmapped`. Generic/helper append-resolution rows decrease from 39 to 38.

`test_fixed_offer_purchase.py`, `test_adventure_basic_scenario1.py`, and `test_adventure_basic_scenario4.py` returned `19 passed, 2 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `62a90879dce54c5a8cd6821326a4a694`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
