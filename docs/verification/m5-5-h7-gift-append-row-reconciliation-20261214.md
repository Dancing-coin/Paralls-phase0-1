# M5-5 H7 Gift append-row reconciliation

Date: 2026-12-14  
Scope: resolve `GiftAuthorityService.gift_asset` at `gift_runtime.py:154` against its fixed event batch and current Adventure Basic caller.  
Classification: current-source and app-caller trace with direct registry reconciliation.

## Source mapping

`GiftAuthorityService.gift_asset` validates title ownership, donor item placement, recipient destination, and capacity, then appends a fixed four-event atomic batch:

- `gameplay.inventory.item_transferred_out` and `gameplay.inventory.item_transferred_in`.
- `gameplay.ownership.right_transferred`.
- `gameplay.commerce.gift_settled`.

`AdventureBasicScenario5.gift_archive_relic` calls the writer. It transfers the item and title in one transaction across donor and recipient Inventory streams, Ownership, and Commerce. Fixed Offer source notes already present for the two Inventory events have been extended with the Gift writer path. The existing Ownership candidate was refreshed with current factory evidence and the Gift source path.

## Registry evidence

The two Inventory transfer events each have two distinct governed-contract matches, no exact Stormnight registration, and no Pack FactType mapping. `gameplay.ownership.right_transferred` has one exact contract and a current Stormnight v1 registration with digest `sha256:ownership:right-transferred:v1`; the exact Pack FactType lookup is empty. `gameplay.commerce.gift_settled` has zero exact contract matches, no Stormnight registration, and no Pack FactType mapping. Canonical Owner and cross-owner transaction mapping remain open.

The prior snapshot `20261214-21` contained incorrect zero runtime/test file-hit counts for the five new Fixed Offer candidates because the scan used the backend directory as its root. This snapshot corrects the two Inventory transfer rows using repository-root scans. No event status or contract count changed.

## Reconciliation and verification

Append snapshot `20261214-22` retains 271 unique source rows and changes only `gameplay/gift_runtime.py:154` from `20261214-21`. The paired owner-input snapshot contains 332 unique candidates, adds `gameplay.commerce.gift_settled`, and updates three existing writer-evidence rows. Six-partition distinct-contract reconciliation has zero mismatches. Status counts are 14 `canonical-evidence`, 157 `contract-only`, and 161 `unmapped`. Generic/helper append-resolution rows decrease from 38 to 37.

`test_gift_runtime.py` and `test_adventure_basic_scenario5.py` returned `7 passed, 2 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `f894078c437f421c9d2998a7ef4a3c08`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
