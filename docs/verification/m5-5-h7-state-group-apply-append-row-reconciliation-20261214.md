# M5-5 H7 StateGroup apply append-row reconciliation

Date: 2026-12-14  
Scope: `StateGroupLifecycleAuthorityService.apply` in `backend/app/gameplay/state_group_lifecycle_authority.py`, its plan/event-selection path, current app callers, and H7 mapping evidence.  
Classification: current-source static append audit. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Direct batch evidence

`apply` validates authority and idempotency, obtains a `StateGroupLifecycleBatchPlan` from `plan`, serializes the plan's `event_specs`, and calls `GameplayEventStore.append_batch` directly. The event candidates are `gameplay.state_group.materialized`, `gameplay.state_group.enabled`, `gameplay.state_group.dormant`, and `gameplay.state_group.disabled`.

`_event_specs` selects `materialized` and `enabled` when enable initializes an absent or disabled group. Enabling an existing materialized or dormant group selects `enabled`. The dormant operation selects `dormant` for an enabled group. The disabled operation selects `disabled` for eligible materialized, enabled, or dormant groups. Empty plans, exact idempotency retries, invalid transitions, and failed append attempts do not create a committed domain batch.

The current `backend/app` tree constructs this service only as a planner in Patch Lifecycle and calls its planning methods. No app-tree call to `apply` was found. Direct `apply` use is covered by `backend/tests/test_state_group_lifecycle_authority.py`. The separate `main.py::_commit_configured_trusted_local_gameplay_mirror_live_probe` batch constructs `materialized` and `enabled` independently. Patch Lifecycle's StateGroup fragments are forwarded through its own batch. `plan_identity_rebind` and `plan_definition_migration` select `rebound` and `migrated` for the Patch batch, so those events are outside this `apply` row.

`RuntimeState` and world replay read the StateGroup lifecycle events. These references do not add writers.

## Registry and snapshot evidence

The current central Stormnight EventSchema registry has no version-1 registration for the four event names. The `GovernedAuthorityContractCatalog` contract and descriptor catalogs have no exact event matches. Exact Pack FactType searches also return no matches. The owner-input candidates remain `unmapped` with canonical mapping fields unset. Three candidates were already present from the Patch Lifecycle audit and now record this direct writer path. `gameplay.state_group.dormant` was added as a fourth candidate.

Append snapshot `20261214-61` carries forward 271 rows and updates only `gameplay/state_group_lifecycle_authority.py:195`. The paired owner-input snapshot has 419 unique event candidates, with 19 `canonical-evidence`, 176 `contract-only`, and 224 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-61/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-61/owner-input-template.csv`

## Verification and limits

- Direct source review and caller search confirmed the four selected `apply` events, the separate Patch planner events, and the absence of a current app-tree `apply` caller.
- A live Python probe of the current central schema and governed contract/descriptor catalogs returned no exact matches for the four events. Pack exact-name search returned no matches.
- Snapshot checks confirmed 271 append rows, one updated source row, 419 unique owner-input candidates, and the expected evidence-status counts.
- Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `2e1c01757bad45f18d06bc4fbf6c7dce`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
