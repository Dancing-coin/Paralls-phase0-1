# M5-5 H7 Resource Migration writer candidates

Date: 2026-12-13  
Scope: resolve two direct append sites in `ResourceMigrationControlAuthority` and `ResourceMigrationOwner`, then reconcile their event candidates with the Social Delivery additions against the H7 owner-input CSV.  
Classification: static source, app-caller, registry, contract-catalog, Pack, reader and replay audit with focused tests. No runtime, schema, Pack, or common EventStore implementation changed.

## Writer-family classification

`ResourceMigrationControlAuthority.pause` constructs `gameplay.resource_migration.paused` and sends it to `GameplayEventStore.append_batch`. The event records the paused control state. A caller search found no use of this API under `backend/app`.

`ResourceMigrationOwner.apply` uses `ResourceBoundsMigrationAuthorityService.plan` to construct one or more `gameplay.resource.bounds_migrated` events, then appends them with `gameplay.resource_migration.completed` in one multi-stream batch. A caller search found no use of this API under `backend/app`.

`GameplayPatchLifecycleAuthorityService` also consumes the pure migration plan and can include `gameplay.resource.bounds_migrated` in its append batch. Its service likewise has no caller under `backend/app`. The direct append inventory row for this service remains a helper-built batch, so this event has been traced as a candidate rather than relabeled as a literal at that site.

`ResourceBodyRuntimeProjector` consumes `bounds_migrated`. `_historical_resource_definitions` validates its transaction provenance against the paired `resource_migration.completed` event. The control owner reads `paused` and `completed` for retry and admission checks.

None of the three event names has an exact Stormnight EventSchema factory registration, governed-contract entry or Pack FactType mapping. Canonical Owner, FactType, stream identity, scope, visibility and producer capability remain unset. They remain `unmapped` in the H7 owner-input CSV.

## H7 owner-input reconciliation

Added the three Resource Migration candidates and the two Social Delivery candidates from H-A-1043 to `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`.

The resulting CSV contains 192 unique rows across 26 columns. Status counts are 5 `canonical-evidence`, 111 `contract-only` and 76 `unmapped`. The Social Delivery rows are `canonical-evidence` because both events have exact Stormnight factory registrations. Each still has zero exact governed contracts and no Pack FactType mapping. The three Resource Migration rows remain `unmapped` with zero exact governed contracts, factory registrations and Pack mappings.

## Verification

- `test_resource_migration_control.py`, `test_resource_replay_participant.py`, and `test_gameplay_patch_lifecycle_authority.py` returned `70 passed, 5 warnings`.
- Exact probes confirmed no governed-contract, Stormnight factory or Pack FactType mappings for the three Resource Migration event names.
- CSV validation confirmed 192 unique rows, 26 columns and status counts 5/111/76. The five additions have zero exact governed-contract references, and the Social Delivery rows carry the exact schema version and digest.
- Harness `docs` passed all six checks and cleanup after H-A-1046 was recorded, exit `0`, run ID `a30a7943793a43b58127632be018b190`. `git diff --check` passed and `.harness` remained clean.
- H7 still requires the remaining append-family classification, canonical mappings and the common append-boundary ruling.
