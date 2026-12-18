# M5-5 H7 Land Right transfer append-row reconciliation

Date: 2026-12-14  
Scope: resolve the two append rows at `land_right_runtime.py:247` and `:270` against right-backed and bond-backed transfer branches.  
Classification: current-source, caller, schema, and Pack-alias trace with focused tests.

## Source mapping

`LandRightTransferAuthority.transfer` selects its persisted path by reference kind:

- The right-backed path builds one `gameplay.ownership.right_transferred` event with Credential and inventory revision evidence pinned to the transaction.
- The bond-backed path delegates to `OwnershipAuthorityService.build_land_right_bond_transfer_fragment`. The fragment emits `gameplay.ownership.bond_transferred` and `gameplay.ownership.bond_granted` for the replacement Bond, plus conditional `gameplay.ownership.bond_expired` events for eligible expired key bonds. The fragment writes the Ownership bond FactType stream with a multi-stream atomic batch carrying credential and Inventory read pins.

Adventure Basic scenario 4 calls the right-backed transfer path. No current app-tree caller to the bond-backed LandRight transfer branch was found. Ownership bond projection/checkpoint and replay consumers remain reader evidence.

## Registry evidence and candidate handling

All four event names already existed in owner-input. Their evidence status and governed-contract counts were preserved. Exact Stormnight version 1/digest evidence is recorded for all four. The bond events resolve through Pack alias `ownership.bond@1` to the Ownership bond native subdomain. The right transfer has one contract, while bond events have zero contract matches. No exact Pack FactType mapping exists for `right_transferred`. Canonical cross-domain transfer transaction mapping and formal reader closure remain open.

## Reconciliation and verification

Append snapshot `20261214-24` retains 271 unique source rows and changes only the two LandRight rows at `:247` and `:270` from `20261214-23`. The paired owner-input snapshot remains at 342 unique candidates across 26 columns and updates four existing writer-evidence rows. Six-partition distinct-contract reconciliation has zero mismatches. Status counts remain 14 `canonical-evidence`, 157 `contract-only`, and 171 `unmapped`. Generic/helper append-resolution rows decrease from 36 to 34.

`test_adventure_basic_scenario4.py`, `test_ownership_bond_lifecycle.py`, and `test_credential_v2_land_right_revision_vector.py` returned `41 passed, 2 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `b329d7333ef547ff897da5ad4ba658a7`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
