# M5-5 H7 Ecology Platform dynamic-record append-row reconciliation

Date 2026-12-14  
Scope `EcologyPlatformAuthority._record` at `ecology_platform_runtime.py:587`, its six bounded `kind` callers, event contracts, schema declarations, Pack mappings, and app-tree call sites.  
Classification current-source and registry trace.

## Source and caller mapping

`EcologyPlatformAuthority._record` constructs one event from the bounded `kind` supplied by `record_region`, `record_cell`, `record_environment`, `record_resource`, `record_crop`, or `record_species`. The resulting identifiers are respectively `gameplay.ecology.region.recorded@1`, `cell.recorded@1`, `environment.recorded@1`, `resource.recorded@1`, `crop.recorded@1`, and `species.recorded@1`. Each batch writes a kind-specific platform stream and pins that stream's expected revision in both the source read set and OwnerAuthorizedFragment.

The current `backend/app` scan found no caller to `EcologyPlatformAuthority` record methods. Tests exercise the authority. `EcologyPlatformProjector`, `_relevant_events`, projection, and replay consume these records.

## Registry and candidate evidence

The exact governed contracts are `inf:ecology-region-grid@1` for region and cell, `inf:ecology-environment-water@1`, `inf:ecology-soil-resource@1`, `inf:ecology-crop-habitat@1`, and `inf:ecology-species-food-web@1`. Each event has one exact contract with Owner `actor_gameplay.ecology_domain`, stream pattern `gameplay:ecology:platform:{subject_ref}`, and project scope. The runtime's OwnerAuthorizedFragment declares project visibility.

`register_general_ecology_platform_event_schemas` declares each event at v1 with a `sha256:general-ecology-platform` digest. The helper is called by tests and is absent from `create_stormnight_event_schema_registry`. The Stormnight factory has no exact registration, and Pack searches found no exact FactType mapping. Added six `contract-only` candidates, carrying direct Owner, stream, scope, visibility, and schema evidence. FactType, primitive, identity key, and producer-capability fields remain blank. These suffixed `@1` event identifiers remain separate from the existing unversioned `gameplay.ecology.*` candidates.

Append snapshot `20261214-29` retains 271 unique rows and changes only `gameplay/ecology_platform_runtime.py:587` from `20261214-28`. The paired owner-input snapshot retains 350 candidates and adds six, for 356 unique event names across 26 columns. Each new event has one exact contract, with zero distinct-contract-count mismatches across all six partitions. Status counts are 14 `canonical-evidence`, 169 `contract-only`, and 173 `unmapped`. Generic/helper append-resolution rows decrease from 29 to 28.

## Verification

The focused selection covered `test_ecology_platform_runtime.py`, `test_governed_contract_catalog_lookup.py`, and `test_gameplay_event_schema_registry.py` on Python 3.12.

Focused tests returned `39 passed, 2 warnings` on Python 3.12. Repository `run_scope` cleaned the run, exit `0`, run ID `3aaec257ac5c44a285b98d9dad19104f`. Harness `docs` passed all six checks and cleanup, exit `0`, run ID `847b5399214646cfbe432d42e80360d6`. Final `git diff --check` passed, and `.harness` remained clean.
