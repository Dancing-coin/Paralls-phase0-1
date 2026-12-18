# M5-5 H7 Patch Lifecycle append-row reconciliation

Date: 2026-12-14  
Scope: `GameplayPatchLifecycleAuthorityService._append` at `backend/app/gameplay/patch_lifecycle_authority.py:359`, the active-set planners that supply its event arrays, delegated StateGroup and Resource migration fragments, and current registry evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append batch and event selection

`install_candidate` supplies one fixed `gameplay.patch.candidate_installed` event. `apply_active_set` selects six operation-dependent event types: enable appends `gameplay.patch.active_set_activated` then one `gameplay.patch.enabled` for each changed revision; disable appends one `gameplay.patch.disabled` per removed revision then `active_set_activated`; upgrade and rollback select `upgrade_activated` or `rollback_activated`, followed by `active_set_activated`.

The same batch can carry planned owner-domain fragments. StateGroup enable/disable planning selects `gameplay.state_group.materialized`, `enabled`, or `disabled`. Compatible identity rebind selects `state_group.rebound`. The supported resource-bounds migration selects `state_group.migrated` and includes one `gameplay.resource.bounds_migrated` event per actor. The StateGroup and Resource events are planned by their owning services then forwarded into the Patch transaction. They are distinct candidate producers from the six Patch control events. `gameplay.resource.bounds_migrated` already exists in the H7 owner-input registry, so it was updated with this additional batch path rather than duplicated.

The event set for this append row is therefore six Patch control events, five StateGroup lifecycle events, and the existing Resource migration event. All three streams are authority-only: Patch uses `gameplay:patch_lifecycle`, StateGroup uses `gameplay:state_groups:{actor_ref}`, and Resource uses `gameplay:resources:{actor_ref}`. Every event is schema version 1. These are observed source coordinates, while the canonical registry fields remain unmapped. The current app tree has no caller to `GameplayPatchLifecycleAuthorityService.install_candidate` or `apply_active_set`. Tests exercise its install, enable/disable, upgrade/rollback, identity-rebind, and resource-migration paths. Separately, `backend/app/main.py::_commit_configured_trusted_local_gameplay_mirror_live_probe` directly constructs `state_group.materialized` and `state_group.enabled`; that is a distinct append producer and remains independently represented in the H7 append inventory.

## Read and registry evidence

Patch lifecycle replay reconstructs the Patch projection. `RuntimeState` consumes StateGroup events, while the resource projector and historical resource replay consume `resource.bounds_migrated`. These consumer paths do not add event producers.

A direct current `create_stormnight_event_schema_registry()` probe found no v1 registration for any of the 12 event names. A six-partition join across the current `contracts()`, `organization_government_social_platform_contracts()`, `inventory_platform_contracts()`, `ecology_platform_contracts()`, `economy_platform_contracts()`, and `closed_family_contracts()` catalogs returned zero exact contract refs for all 12. Exact Pack FactType YAML lookup returned no matches. The 11 newly added candidates remain `unmapped`, with canonical Owner, FactType, primitive, schema identity, stream, visibility, and producer capability unset. Existing `resource.bounds_migrated` remains unmapped.

## Snapshot reconciliation

Append snapshot `20261214-46` retains 271 source rows and changes only `patch_lifecycle_authority.py:359` from snapshot `20261214-45`. The paired owner-input snapshot adds 11 unique candidates and updates the existing Resource migration evidence. It contains 393 unique events across 26 columns, with status counts 14 canonical-evidence, 175 contract-only, and 204 unmapped.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-46/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-46/owner-input-template.csv`

## Verification and limits

Patch Lifecycle, StateGroup Lifecycle, resource-v2 manifest, and RuntimeState tests returned `41 passed, 1 warning`. Harness `docs` passed all six checks and cleanup, exit `0`, run ID `c291b25f92cd4da296218809be02de10`. `git diff --check` passed with existing CRLF conversion notices. `.harness` remained free of run artifacts.

This resolves one append row and adds 11 unmapped candidates. It does not close the remaining H7 append inventory, canonical Owner or FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, integration, deployment, or M8.
