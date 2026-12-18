# M5-5 H7 Equipment Authority append-candidate trace

Date: 2026-12-14  
Scope: resolve `EquipmentAuthorityService._append` at `equipment_runtime.py:713` against the event batches constructed by equip, unequip, and swap, and reconcile the H7 owner-input registry.  
Classification: current-source and application-call trace with direct registry probes and focused tests.

## Source and caller mapping

`EquipmentAuthorityService._append` persists the event dictionaries supplied by the three command methods. The batch can contain eight unique event types:

- `gameplay.inventory.item_equipped` and `gameplay.inventory.item_unequipped`.
- `gameplay.equipment.activation_started` and `gameplay.equipment.activation_ended`.
- `gameplay.modifier.source_activated` and `gameplay.modifier.source_deactivated`.
- `gameplay.ability.grant_activated` and `gameplay.ability.grant_revoked`.

Modifier and Ability events depend on the registered equipment profile. Swap combines release events for the outgoing activation with equip/activation events for the incoming profile. The shared helper pins Inventory, Equipment, Ability, Modifier, and Body revisions. Its event writes use actor-scoped Inventory, Equipment, Ability, and Modifier streams; Body contributes a read revision.

Adventure Basic references exercise equip and unequip. Production `equipment_command` messages in `main.py` route through `EquipmentCommandService.submit`, which calls `EquipmentAuthorityService.equip` or `.unequip`. No current `backend/app` caller to `.swap` was found. The two Ability events already had H7 candidates whose source evidence includes Equipment. Those records were retained unchanged. Projection and replay references remain consumer evidence.

## Registry evidence and candidate handling

The six Inventory, Equipment, and Modifier event names and the two existing Ability event names each have zero exact matches in the six governed-contract partitions. None has an exact registration in the current Stormnight factory or an exact Pack FactType mapping. No canonical Owner, FactType, stream, scope, visibility, producer capability, or transaction mapping was inferred from runtime-local principals and stream identifiers.

The paired owner-input snapshot adds the six missing Inventory, Equipment, and Modifier candidates as unmapped. Existing Ability candidates were not duplicated or altered. Same-name producers in other append sites remain separate evidence.

## Reconciliation and verification

Append snapshot `20261214-18` retains 271 unique source rows and changes only `gameplay/equipment_runtime.py:713` from `20261214-17`. The paired owner-input snapshot contains 323 unique event candidates across 26 columns, with six new rows and no changes to the prior 317. All six governed-contract distinct counts reconcile with zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 157 `unmapped`. Generic/helper append-resolution rows decrease from 42 to 41.

`test_equipment_runtime.py`, `test_equipment_command_service.py`, `test_equipment_command_application.py`, and Adventure Basic scenario 1 and 3 tests returned `55 passed, 6 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `63689b088ba44a2992f6eb2457415acf`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
