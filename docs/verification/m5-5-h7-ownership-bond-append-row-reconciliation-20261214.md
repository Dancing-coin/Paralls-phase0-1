# M5-5 H7 Ownership Bond append-row reconciliation

Date: 2026-12-14  
Scope: `OwnershipAuthorityService._append_bond_events` at `ownership_runtime.py:1238`, its direct Bond API callers, the append event union, and existing H7 Bond candidates.  
Classification: current-source, factory, caller, and candidate trace with focused tests. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append and caller mapping

`_append_bond_events` converts each caller-supplied `(event_type, payload)` pair to an event with `authority_only` visibility, pins the scoped Bond FactType stream revision, builds an `OwnerCommitBuilder` batch, and appends it. The direct callers `grant_bond`, `revoke_bond`, `transfer_bond`, `supersede_bond`, and `expire_bond` select from five event types: `bond_granted`, `bond_revoked`, `bond_transferred`, `bond_expired`, and `bond_superseded`.

Grant, transfer, and supersede can include `bond_expired` entries for matching bonds whose expiry tick has elapsed. Transfer and supersede then append their transition event and replacement `bond_granted`. The application `OwnershipBondTemporalConsumer` calls `expire_bond`, so its production path reaches this helper with a single `bond_expired`. No current `backend/app` caller was found for the grant, revoke, transfer, or supersede APIs. `build_land_right_bond_transfer_fragment` is a separate cross-stream fragment path and does not call `_append_bond_events`.

## Registry and candidate evidence

The current `create_stormnight_event_schema_registry` factory calls `register_ownership_event_schemas`. It registers all five Bond events at version 1 with their exact `sha256:ownership:bond-{granted|revoked|transferred|expired|superseded}:v1` digests. The existing five H7 candidates remain `unmapped` because no exact governed contract or exact Pack FactType mapping was found. Their candidate status and canonical Owner, FactType, primitive, identity, scope, and producer-capability fields remain unchanged.

The app-composed GameplayEventStore does not receive the Stormnight EventSchema registry. Factory registration is source evidence and does not prove append-time enforcement in that composition.

## Snapshot reconciliation

Append snapshot `20261214-35` carries forward all 271 rows from `20261214-34` and updates only `gameplay/ownership_runtime.py:1238`. The paired owner-input snapshot retains 364 unique rows and updates the five existing Bond candidates with current factory-registration evidence and source references. Status counts remain 14 `canonical-evidence`, 175 `contract-only`, and 175 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-35/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-35/owner-input-template.csv`

## Verification and limits

`test_ownership_bond_lifecycle.py`, `test_ownership_bond_temporal_consumer.py`, `test_ownership_bond_fact_type_stream.py`, and `test_gameplay_event_schema_registry.py` returned `63 passed, 5 warnings` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `c2c3b42bdd5c482aa39d21d269cf888f`.

The helper row and five existing candidates are reconciled. Canonical v2 Owner/FactType mappings, authenticated producer capability, app-composed append-time schema enforcement, the full 267-call inventory, full backend, Harness `all`, integration, deployment, and M8 remain open.
