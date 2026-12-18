# M5-5 H7 Civilization Capability append-candidate trace

Date: 2026-12-14  
Scope: resolve `gameplay/civilization_capability_runtime.py:244` and reconcile the lifecycle events with the current H7 candidate registry.  
Classification: current-source, app-caller, and registry trace with focused tests.

## Source mapping

`CivilizationCapabilityAuthority._append` selects one event suffix from the fixed `Literal` operation set. `activate` and `correct` route through `_write_record`, while `revoke` reaches `_append` through its own validated path. Each operation creates one lifecycle event on the jurisdiction capability stream. The batch also carries a scoped-projection outbox entry. Source constants and `canonical_contract()` declare the implementation principal, stream pattern, and event family.

The current `backend/app` tree constructs the authority for `view_for` reads through `population_continuity.capability_input`. No application caller to `activate`, `correct`, or `revoke` was found. `view_for`, `_project_authority`, and `replay` consume the lifecycle events.

Three H7 candidates were added for `gameplay.civilization_capability.activated`, `.corrected`, and `.revoked`. Exact joins across the six current governed-contract partitions returned zero contracts for each. The Stormnight v1 factory has no registration, and exact searches found no EventSchema or Pack FactType mapping. Canonical Owner, FactType, primitive, schema identity, stream identity, projection scope, visibility mapping, and producer capability remain unresolved.

## Reconciliation and verification

Append snapshot `20261214-15` retains 271 unique source rows and changes only `gameplay/civilization_capability_runtime.py:244` from `20261214-14`. The paired owner-input snapshot has 309 unique candidates across 26 columns, adding three lifecycle events. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 143 `unmapped`. The generic/helper append-resolution count fell from 46 to 45.

`test_infra_civilization_capability_read.py` and `test_infra_civilization_capability_consumer.py` returned `40 passed, 2 warnings` on Python 3.12.

The H7 source-row mapping is complete. Application writer wiring, canonical mappings, shared append-boundary enforcement, other source rows, full backend verification, Harness `all`, and M8 remain outstanding.
