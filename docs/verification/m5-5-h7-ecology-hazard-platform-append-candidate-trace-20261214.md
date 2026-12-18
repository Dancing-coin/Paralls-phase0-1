# M5-5 H7 Ecology Hazard Platform append-candidate trace

Date 2026-12-14  
Scope `EcologyHazardPlatformAuthority._append_hazard_event` at `ecology_hazard_platform.py:581`, its six event-selecting callers, catalog contract, schema bundle, Pack mapping, and app-tree call sites.  
Classification current-source and registry trace.

## Source and caller mapping

The shared helper appends one event selected by its caller. `admit_hazard` emits `gameplay.ecology_hazard.hazard_admitted@1`; `activate_hazard` emits `hazard_activated@1`; `decay_hazard` emits `hazard_decayed@1`; `recover_hazard` emits `hazard_recovered@1`; `terminate_hazard` emits `hazard_terminal@1`; and `admit_neighbor_propagation` emits `hazard_propagated@1`. The six methods construct or validate payloads and stream revision pins before calling the helper.

The current `backend/app` scan found no caller to `EcologyHazardPlatformAuthority`. Tests exercise its lifecycle. `EcologyHazardProjector`, `project`, `replay`, and `_hazard_or_failure` are read-side references.

## Registry and candidate evidence

Each event has one exact governed-contract match in `inf:ecology-hazard-lifecycle@1`, for six event-to-contract matches across the six event names. The contract declares `owner_ref` as `authority:ecology_hazard`, stream pattern `gameplay:ecology_hazard:{subject_ref}`, project scope, and the hazard-lifecycle replay reader. The authority reference does not identify a canonical domain Owner or FactType. The runtime supplies project visibility and an OwnerAuthorizedFragment. The contract does not declare a producer capability.

`register_general_ecology_platform_event_schemas` declares each event at v1 with the `sha256:general-ecology-platform` digest pattern. The helper is only called by tests and is absent from `create_stormnight_event_schema_registry`, whose exact lookup fails for all six. Pack searches found no exact FactType mapping. Added the six names as `contract-only` candidates, preserving blank canonical Owner, FactType, identity, and producer-capability fields while recording the contract stream pattern, project scope, visibility, and EventSchema evidence.

Append snapshot `20261214-28` retains 271 unique rows and changes only `gameplay/ecology_hazard_platform.py:581` from `20261214-27`. The paired owner-input snapshot retains 344 candidates and adds six, for 350 unique event names across 26 columns. Each new event has one exact contract in the six-partition join. Status counts are 14 `canonical-evidence`, 163 `contract-only`, and 173 `unmapped`. Generic/helper append-resolution rows decrease from 30 to 29.

## Verification

The focused selection covered `test_ecology_hazard_platform.py`, `test_ecology_platform_runtime.py`, `test_governed_contract_catalog_lookup.py`, and `test_gameplay_event_schema_registry.py`. It returned `43 passed, 2 warnings` on Python 3.12. The repository `run_scope` cleaned the test run, exit `0`, run ID `65cb333960ad4b73986d9b84f1ed6496`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `753e0cce6f834dd783835fbaa17452f7`. Final `git diff --check` passed and `.harness` remained clean.
