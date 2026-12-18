# M5-5 H7 Ownership right append-row reconciliation

Date: 2026-12-14  
Scope: `OwnershipAuthorityService._append` at `ownership_runtime.py:1472`, its fixed-event callers, current app-tree call sites, and the existing Ownership right candidates.  
Classification: current-source, factory, catalog, and caller trace with focused tests. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append and caller mapping

`OwnershipAuthorityService._append` builds one `authority_only` event on `gameplay:ownership`, pins the current Ownership stream revision through `OwnerCommitBuilder`, and appends the batch. Four direct API callers select two fixed event types: `grant_initial_title` and `grant_right` select `gameplay.ownership.right_granted`; `transfer_title` and `transfer_right` select `gameplay.ownership.right_transferred`.

The current `backend/app` tree reaches `grant_initial_title` through AdventureBasicReference title-seeding paths. No caller to `grant_right`, `transfer_title`, or `transfer_right` was found. The current `right_transferred` candidate has separate writers in Fixed Offer, Gift, LandRight, and package exchange paths. Those producers are tracked separately and are not attributed to this helper. Projection and replay references remain consumers.

## Registry and candidate evidence

The Stormnight EventSchema factory calls `register_ownership_event_schemas`. It registers `right_granted` and `right_transferred` at v1 with digests `sha256:ownership:right-granted:v1` and `sha256:ownership:right-transferred:v1`.

Each event has one exact governed-contract match in the current catalog. `right_granted` appears in the municipal drought assessment certificate settlement contract. `right_transferred` appears in package-declared exchange settlement. Those event-type contract matches do not establish a single canonical transaction identity across all observed producers. Exact Pack FactType mappings remain absent. Both H7 candidates stay `contract-only`; canonical Owner, FactType, primitive, identity, scope/visibility, and producer capability remain unfilled.

The app-composed GameplayEventStore does not receive the Stormnight EventSchema registry. Factory registration is not evidence of append-time enforcement in that composition.

## Snapshot reconciliation

Append snapshot `20261214-36` carries forward all 271 rows from `20261214-35` and updates only `gameplay/ownership_runtime.py:1472`. Owner-input remains at 364 unique candidates and updates the two existing Ownership right rows with current source and registration evidence. Status counts remain 14 `canonical-evidence`, 175 `contract-only`, and 175 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-36/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-36/owner-input-template.csv`

## Verification and limits

`test_ownership_runtime.py`, `test_adventure_basic_reference.py`, and `test_gameplay_event_schema_registry.py` returned `31 passed, 1 warning` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `13948c4dec214b1e86d3318568c04764`.

The append row and its two event candidates are reconciled. Canonical Owner/FactType, producer capability, cross-owner transaction identity, app-composed EventSchema enforcement, full 267-call inventory, full backend, Harness `all`, integration, deployment, and M8 remain open.
