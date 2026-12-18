# M5-5 H7 Resource materialization append-row reconciliation

Date: 2026-12-14  
Scope: reconcile `gameplay/resource_materialization.py:166` with current materialization callers, same-name producer paths, and the H7 candidate registry.  
Classification: current-source reconciliation and focused tests. No runtime or registry code changed.

## Source mapping

`ResourceMaterializationAuthorityService.materialize` creates one fixed `gameplay.resource.materialized` event per resource entry in the admitted `ResourceTemplateSource`. It appends those events together to `gameplay:resources:{actor}` with template, binding, world, timeline, and receipt provenance. `PopulationActivationPresenceService` invokes it through `CharacterResourceMaterializationCaller` after activation and presence commit, passing the accepted temporal and read-set pins. In the configured application composition, `backend/app/main.py` constructs the service from the character profile registry and supplies the caller to Population Activation.

`SoulResourceSource` can invoke the authority only to validate and recover an existing original receipt. With no profile registry and an existing idempotency record, that call does not produce a new append. `AdventureBasicScenario2.create` seeds the same event name through a fixture helper, and the trusted-local live probe in `main.py` emits a minimal resource record. Their payload provenance differs from the admitted template batch, so they remain separately recorded source paths under the existing event name. `ResourceBodyRuntimeProjector` and the Resource replay participant consume the event.

The existing owner-input candidate remains `unmapped` and `writer-candidate`. Exact joins against the six governed-contract partitions found zero contracts. Exact searches found no central EventSchema registration, Stormnight factory registration, or Pack FactType mapping. Canonical Owner, FactType, stream, scope, visibility, and producer capability remain unresolved.

## Reconciliation and verification

Versioned append snapshot `20261214-06` retains 271 unique source rows and changes only `gameplay/resource_materialization.py:166` from `20261214-05`. Its resolution records one fixed `gameplay.resource.materialized` event for every admitted resource entry and the configured Population Activation caller. The paired owner-input snapshot retains 298 unique event candidates across 26 columns and updates only the existing materialization row's source and caller evidence. Six-partition contract-count reconciliation found zero mismatches. Status counts remain 11 `canonical-evidence`, 155 `contract-only`, and 132 `unmapped`.

Focused `test_resource_materialization.py`, `test_resource_replay_participant.py`, `test_population_activation_presence_service.py`, and `test_adventure_basic_scenario2.py` returned `72 passed, 1 xfailed, 6 warnings` on Python 3.12. Snapshot reconciliation confirmed the append source-key set is unchanged and only the target source row changed.

This closes the H7 source-row mapping for `ResourceMaterializationAuthorityService.materialize`. It does not resolve the shared event's distinct fixture and trusted-local probe provenance, canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
