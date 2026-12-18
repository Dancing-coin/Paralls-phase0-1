# M5-5 H7 Siege Physical Input append-row reconciliation

Date: 2026-12-14  
Scope: `SiegePhysicalInputAuthority._record` at `backend/app/gameplay/siege_physical_input_runtime.py:314`, all four API-selected event types, the M6-5 Siege production routes, and current EventSchema, governed-contract, and Pack evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

`record_gate_impact`, `record_gate_impact_v2`, and `record_presence_assessment` select one of four fixed event types before calling `_record`: `gameplay.facility.gate_impact_input_received`, `gameplay.facility.gate_impact_input_received@2`, `gameplay.presence.assessment_input_received`, and `gameplay.presence.assessment_input_received@2`. Each accepted call appends exactly one event on a receipt-specific `gameplay:combat:gate-impact:{receipt_id}` or `gameplay:combat:gate-presence:{receipt_id}` stream with `authority_only` visibility. The `@2` suffix is part of the event type. All four EventSchema registrations use schema version 1.

The production routes `/api/v2/siege/gate-impact-input`, `/api/v2/siege/gate-impact-input-v2`, and `/api/v2/siege/presence-assessment-input` call the corresponding `M6_5SiegeRuntime` method, which persists the signed input before downstream Facility or Place handling. Invalid signatures, invalid source evidence, invalid event time, and rejected or conflicting idempotency receipts return without append. Event lookup, receipt validation, replay, and startup obligation recovery consume the stored events. They do not create extra event candidates at this source row.

## Registry evidence and mapping boundary

The current Stormnight factory registers all four exact event names at schema version 1 with digests `sha256:paralls-siege-gate-impact-input-v1`, `sha256:paralls-siege-gate-impact-input-v2`, `sha256:paralls-siege-presence-assessment-input-v1`, and `sha256:paralls-siege-presence-assessment-input-v2`. Exact joins against all six `GovernedAuthorityContractCatalog` partitions returned no matches. Exact Pack searches returned no FactType mapping. The candidates are recorded as `unmapped` with `schema-only-evidence`; canonical Owner, FactType, primitive, stream identity, projection scope, visibility mapping, producer capability, and transaction participant fields remain blank. The observed principal, stream patterns, and `authority_only` visibility are source facts and do not establish canonical mappings.

## Snapshot reconciliation

Append snapshot `20261214-51` carries forward all 271 source keys from `20261214-50` and updates only `siege_physical_input_runtime.py:314`. The paired owner-input snapshot grows from 403 to 407 unique event candidates, adding the four signed-input types. Status counts are 19 `canonical-evidence`, 175 `contract-only`, and 213 `unmapped`. No duplicate event keys were found.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-51/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-51/owner-input-template.csv`

## Verification and limits

`test_siege_physical_input_runtime.py`, `test_facility_gate_layered_runtime.py`, `test_m6_5_siege_runtime.py`, and `test_gameplay_event_schema_registry.py` returned `115 passed, 5 warnings`. Harness `docs` and final diff checks are recorded in the A board. Full backend, Harness `all`, shared append-boundary enforcement, canonical H7 identity closure, integration, deployment, and Architecture v2 acceptance remain open.
