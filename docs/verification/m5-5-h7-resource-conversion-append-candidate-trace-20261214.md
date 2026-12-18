# M5-5 H7 Resource conversion append-candidate trace

Date: 2026-12-14  
Scope: resolve `services/resource_conversion_service.py:200` against the conversion command, live revalidation, application caller, and current H7 candidate registry.  
Classification: current-source reconciliation and focused tests. No runtime, schema, or Pack code changed.

## Source mapping

`ResourceConversionService.submit` builds one fixed `gameplay.resource.converted` event for the actor's Resource stream. Its payload carries the input/output resource ids and rule-derived deltas, policy revision/digest, unit count, world/timeline scope, current projection revision, binding revision, and request command provenance. Before append, the service checks the current canonical Resource projection, available input, output capacity, stream revision, and live controller binding, capability, world/timeline scope, and policy again through the guarded store.

The application `resource_conversion` message handler builds the current Resource projection, constructs `ResourceConversionService`, and calls `submit` for the authenticated connection. `ResourceBodyRuntimeProjector` and the Resource replay participant consume/replay the event. Exact searches found no other writer path for this event name.

The H7 owner-input registry did not contain the event. Exact joins across the six governed-contract partitions returned no contract. The exact Stormnight v1 lookup returned `event_schema_unregistered`. Exact searches found no central EventSchema declaration or Pack FactType mapping. The new row remains `unmapped` / `writer-candidate`, with canonical Owner, FactType, stream, scope, visibility, and producer capability unset.

## Reconciliation and verification

Append snapshot `20261214-10` retains 271 unique source rows and resolves the submit and revalidating-wrapper rows at `services/resource_conversion_service.py:200` and `:65` from snapshot `20261214-09`. `ResourceConversionService.submit` selects and builds the fixed event. `_RevalidatingStore.append_batch` only revalidates the accepted conversion principal and forwards the supplied batch unchanged, so it is not a second event producer. The paired owner-input snapshot `20261214-10` remains at 302 unique candidates across 26 columns. `gameplay.resource.converted` was added in `20261214-09`, and the wrapper resolution adds no candidate or owner-field change. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 136 `unmapped`. The cumulative owner-input CSV and paired snapshot `20261214-10` are byte-identical.

Focused `test_resource_conversion_service.py` and `test_resource_conversion_application.py` returned `12 passed, 6 warnings` on Python 3.12.

This closes the H7 source-row mapping for `ResourceConversionService.submit`. It does not establish canonical ownership, authenticated producer capability beyond the existing scoped application command, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
