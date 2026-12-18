# M5-5 H7 Resource modifier bridge append-candidate trace

Date: 2026-12-14  
Scope: resolve `gameplay/resource_modifier_admission.py:184` against its source transaction, generated Resource events, and current H7 candidates.  
Classification: current-source reconciliation and focused tests. No runtime, schema, or Pack code changed.

## Source mapping

`ResourceModifierBridgeOwner._apply_source` appends exactly one Resource-stream event for each accepted Equipment modifier source transition. A persisted `gameplay.modifier.source_activated` event produces `gameplay.resource.modifier_attached`; a persisted `gameplay.modifier.source_deactivated` event produces `gameplay.resource.modifier_detached`. `EquipmentAuthorityService.equip` and `unequip` call `sync_equipment_transaction` only after their canonical Equipment transaction commits. The bridge validates the Equipment receipt and source events, activation linkage, mapping/template pins, and the current Resource projection before constructing the batch. The Resource projector then validates the candidate batch before append.

The Equipment activation/deactivation events are the causal inputs and remain distinct from the Resource ledger events written at this site. Resource projector/recovery and replay-participant occurrences are consumers. The two Resource event names were absent from H7 owner-input. Exact joins across `contracts`, `organization_government_social_platform_contracts`, `inventory_platform_contracts`, `ecology_platform_contracts`, `economy_platform_contracts`, and `closed_family_contracts` found zero contracts for each. The current Stormnight EventSchema registry returns `event_schema_unregistered` for v1 of both names. Exact searches found no Pack FactType mapping. Both rows are recorded as unmapped writer candidates, with canonical ownership and producer capability unresolved.

## Reconciliation and verification

Versioned append snapshot `20261214-07` retains 271 unique source rows and changes only `gameplay/resource_modifier_admission.py:184` from `20261214-06`. The paired owner-input snapshot contains 300 unique candidates across 26 columns, adding `gameplay.resource.modifier_attached` and `gameplay.resource.modifier_detached`. Six-partition contract-count reconciliation found zero mismatches. Both new rows have zero contracts, no exact Stormnight registration, and no exact Pack FactType mapping. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 134 `unmapped`.

The cumulative owner-input CSV differed from paired snapshot `20261214-06` only in the already-audited `gameplay.resource.materialized` row's decision reference and notes. This continuation synchronized that cumulative row to snapshot `20261214-06` before adding the two modifier candidates, then verified the cumulative CSV and snapshot `20261214-07` are byte-identical.

Focused `test_resource_modifier_admission.py`, `test_equipment_runtime.py`, and `test_equipment_command_service.py` returned `51 passed, 2 warnings` on Python 3.12. Snapshot reconciliation confirmed the append source-key set is unchanged and only the target source row changed.

This closes the H7 source-row mapping for the modifier bridge append site. It does not establish canonical ownership, authenticated cross-owner producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
