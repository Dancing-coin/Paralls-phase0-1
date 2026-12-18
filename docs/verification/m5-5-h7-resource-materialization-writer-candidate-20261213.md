# M5-5 H7 Resource Materialization writer candidate

Date: 2026-12-13  
Scope: trace the `ResourceMaterializationAuthorityService.materialize` append payload and reconcile the persisted event against current producer paths, catalog partitions, schema factory and Pack mappings.  
Classification: static source, app-caller, reader/replay and registry audit with focused regression tests. No runtime, schema, Pack or shared EventStore implementation changed.

## Writer classification

`ResourceMaterializationAuthorityService.materialize` constructs one or more `gameplay.resource.materialized` events in the actor resource stream `gameplay:resources:{actor}` and commits them through `GameplayEventStore.append_batch`. The event payload is assembled once per authored resource entry. The configured `PopulationActivationPresenceService` reaches the authority through `CharacterResourceMaterializationCaller` after presence activation commits.

Two other source paths append the same event name. `AdventureBasicScenario2.create` seeds a fixture resource through `_append_fixture_event`. `_commit_configured_trusted_local_gameplay_mirror_live_probe` in `main.py` writes a minimal resource record as part of the trusted local probe. The template authority records its template source, binding and world/timeline provenance. The fixture and live probe use smaller payloads. These remain separate writer paths under the existing event name. The source evidence does not determine whether canonical event identity should encode these provenance variants.

`SoulResourceSource` validates a durable template-consumer receipt and calls the authority with no registry to recover it. That path cannot establish a new template source or produce a new append, so it is recorded as receipt validation rather than an additional producer. `ResourceBodyRuntimeProjector.rebuild_resources`, `_resource_participant`, Population activation receipt validation and resource recovery read the event. They are consumers, not append sites.

## Canonical evidence checks

The exact event name has no matching entry in any of the six current `GovernedAuthorityContractCatalog` partitions: base contracts, Organization/Government/Social platform, Inventory platform, Ecology platform, Economy platform or closed-family contracts. `create_stormnight_event_schema_registry()` has no exact registration. Pack YAML, JSON and runtime registry searches found no exact event-level FactType mapping. The local resource projector and replay decoder recognize resource schema variants, which does not establish a canonical EventSchema factory or Pack FactType mapping.

The H7 owner-input CSV now contains this candidate as `unmapped`. Canonical Owner, FactType, stream identity, scope, visibility, producer capability and transaction-participant mappings remain blank. The matching direct-append syntax inventory row remains a batch-construction site. No read, replay, schema or payload-label occurrence was counted as a separate writer.

## Verification

- Exact six-partition catalog join returned no contract refs.
- Exact Stormnight factory lookup returned absent.
- Exact Pack event-name searches returned no mapping.
- The H7 CSV contains 200 unique event rows and 26 columns. Status counts are 8 `canonical-evidence`, 113 `contract-only` and 79 `unmapped`.
- Focused materialization, replay, Population activation and Adventure Basic suites returned `75 passed, 1 xfailed, 5 warnings`.
- A broader selection that also included all of `test_resource_body_runtime.py` returned `109 passed, 1 xfailed, 2 failed, 5 warnings`. Both failures are action-settlement duplicate-receipt assertions in `ResourceBodyActionSettlementService`, outside the materialization writer path. They are retained as an adjacent verification failure and are not attributed to this documentation-only audit.
- Harness `docs`, CSV/diff and post-ledger checks are recorded in H-A-1058 through H-A-1060 in `docs/v2-coordination/board.md`.

H7 still requires the remaining append-family classification, canonical mappings and the shared append-boundary ruling. The three source paths sharing this event name remain evidence for owner review of canonical identity and producer authority.
