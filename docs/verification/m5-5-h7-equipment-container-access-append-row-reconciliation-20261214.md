# M5-5 H7 Equipment Container Access append-row reconciliation

Date: 2026-12-14  
Scope: resolve `EquipmentContainerAccessAuthority.move` at `equipment_runtime.py:829` against its constructed event and current Adventure Basic call path.  
Classification: current-source trace with direct registry verification and focused tests.

## Source mapping

`EquipmentContainerAccessAuthority.move` validates the active equipment activation, container binding, item location, destination, and capacity. It constructs one fixed `gameplay.inventory.item_moved` event on the actor Inventory stream and pins both Inventory and Equipment revisions. `AdventureBasicReference._move_with_storage_ring` calls this method for `move_to_storage_ring` and `move_from_storage_ring` in scenario 3. The production `equipment_command` route invokes Equipment Authority equip/unequip and does not call this container helper.

The event name is also used by Inventory Authority paths. Those writers remain distinct source paths. Inventory projection and replay references are consumers.

## Registry evidence

The current Stormnight factory directly registers `gameplay.inventory.item_moved` at version 1 with digest `sha256:stormnight-inventory-move-v1`. All six governed-contract partitions have zero exact matches. The exact Pack FactType lookup has no match. Existing owner-input classification and canonical fields were preserved.

## Reconciliation and verification

Append snapshot `20261214-19` retains 271 unique rows and changes only `gameplay/equipment_runtime.py:829` from `20261214-18`. The paired owner-input snapshot retains 323 unique candidates and updates only the existing `gameplay.inventory.item_moved` source notes. Six-partition distinct-contract reconciliation has zero mismatches. Status counts remain 11 `canonical-evidence`, 155 `contract-only`, and 157 `unmapped`. Generic/helper append-resolution rows decrease from 41 to 40.

`test_equipment_runtime.py`, `test_adventure_basic_scenario3.py`, and `test_inventory_runtime.py` returned `37 passed, 2 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `210cf8085772472b8bff67e07f090a84`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
