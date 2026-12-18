# M5-5 H7 Resource reservation append candidate trace

Date: 2026-12-14  
Scope: reconcile `gameplay/resource_body_runtime.py:321` with the Resource reservation writer, reader/replay references, and the current H7 candidate registry.  
Classification: current-source reconciliation and focused tests. No runtime or registry code changed.

## Source mapping

`ResourceReservationAuthorityService.apply` chooses the reservation event from `ResourceReservationCommand.operation`, whose values are `reserve`, `consume`, or `release`. A resource with v2 capacity adds a lock transition to the same append batch. The bounded event set is:

- `gameplay.resource.reservation_created`
- `gameplay.resource.lock_created`
- `gameplay.resource.reservation_consumed`
- `gameplay.resource.lock_consumed`
- `gameplay.resource.reservation_released`
- `gameplay.resource.lock_released`

The lock events are conditional on the resource using v2 capacity and a valid lock reference. Reservation events are emitted for both legacy and v2 resource state. Source tracing found no callers of `ResourceReservationAuthorityService` under `backend/app`. `soul_sources.py` validates reservation receipts and maps reservation event names to their lock counterparts while reading. `world_runtime.replay_participants` lists these names for replay. Those references are not writer paths.

The six event names were absent from the H7 owner-input registry. Exact joins against `contracts`, `organization_government_social_platform_contracts`, `inventory_platform_contracts`, `ecology_platform_contracts`, `economy_platform_contracts`, and `closed_family_contracts` found zero contracts for each. Searches found no exact central EventSchema, Stormnight factory registration, or Pack FactType mapping. The new owner-input rows remain `unmapped` / `writer-candidate`; canonical mapping fields remain blank.

## Reconciliation and verification

Versioned append snapshot `20261214-04` retains 271 unique append source rows and changes only `gameplay/resource_body_runtime.py:321` from snapshot `20261214-03`. Its resolution lists the six events bounded by the command operation and v2-lock predicate. The paired owner-input snapshot `20261214-04` contains 296 unique candidates across 26 columns, adding these six events. Exact contract-count reconciliation across all six partitions found zero mismatches. The new rows have zero governed contracts, no exact factory registration, and no exact Pack FactType mapping.

Focused `test_resource_v2_locks.py`, `test_resource_migration_control.py`, and `test_resource_body_runtime.py -k "reservation or lock"` returned `22 passed, 47 deselected, 2 warnings` on Python 3.12. Snapshot reconciliation confirmed the append source-key set is unchanged and only the target row changed. The current owner-input status counts are 11 `canonical-evidence`, 155 `contract-only`, and 130 `unmapped`.

This closes the H7 source-row mapping for `ResourceReservationAuthorityService.apply`. It does not establish production use of the service, canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
