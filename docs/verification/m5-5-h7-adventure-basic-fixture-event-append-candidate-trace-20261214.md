# M5-5 H7 Adventure Basic fixture-event append-candidate trace

Date: 2026-12-14  
Scope: resolve the dynamic `_append_fixture_event` call at `gameplay/adventure_basic_reference.py:345` against its scenario callers and the current H7 candidate registry.  
Classification: current-source, caller, and registry trace with focused tests.

## Source mapping

`AdventureBasicScenario2.create` supplies the fixed `gameplay.resource.materialized` event for its stamina seed. This event already has an H7 candidate and the existing source notes include the Adventure Basic fixture path.

`AdventureBasicScenario2.apply_right_arm_injury` and `recover_right_arm` supply `gameplay.body.injury_applied` and `gameplay.body.injury_recovered` through the same helper. The methods append on the actor Body stream with authority-only visibility. `ResourceBodyRuntimeProjector.rebuild_body` consumes both event types. The current `backend/app` search found no caller to the two injury methods. Scenario composition reaches the Resource seed through `AdventureBasicMirrorRuntime`.

The two Body events are new H7 writer candidates. Exact six-partition joins returned zero contracts for each, the Stormnight v1 factory lookup is unregistered, and exact Pack FactType searches found no mapping. No EventSchema declaration was found for either event. Canonical Owner, FactType, primitive, stream identity, scope, visibility, and producer capability remain unset.

## Reconciliation and verification

Append snapshot `20261214-14` retains 271 unique source rows and changes only `gameplay/adventure_basic_reference.py:345` from `20261214-13`. The paired owner-input snapshot has 306 unique candidates across 26 columns, adding the two Body events. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 140 `unmapped`. The generic/helper append-resolution count fell from 47 to 46.

`test_adventure_basic_scenario2.py` returned `4 passed, 2 warnings` on Python 3.12.

The H7 row's fixed caller event set is resolved. Remaining source rows, canonical mappings, shared append-boundary enforcement, full backend verification, Harness `all`, and M8 remain outstanding.
