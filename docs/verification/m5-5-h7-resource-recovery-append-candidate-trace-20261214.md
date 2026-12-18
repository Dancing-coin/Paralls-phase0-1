# M5-5 H7 Resource recovery append-candidate trace

Date: 2026-12-14  
Scope: reconcile `gameplay/resource_recovery.py:318` with the recovery batch, its confirmed-time caller, and current H7 candidates.  
Classification: current-source reconciliation and focused tests. No runtime, schema, or Pack code changed.

## Source mapping

`ResourceRecoveryAuthorityService.recover` emits the fixed `gameplay.resource.recovered` event once for each materialized resource with at least one complete recovery period. Each payload records the derived recovery delta, period count, confirmed temporal boundary, source cadence, current capacity/debt, effective modifier boundaries, caller read pins, and request digest. When no resource has a complete period, it raises `resource_recovery_no_complete_period` before append instead of writing a zero-value domain event.

The configured Population runtime callback calls `PopulationResourceRecoveryCaller.recover` after a confirmed cadence boundary. The service verifies cadence admission, temporal authorization, delivery, revocation state, and resource revisions before constructing the batch. Resource history reads support delta calculation and modifier timing validation. `ResourceBodyRuntimeProjector` and the Resource replay participant consume/replay recovered events.

The H7 owner-input registry did not contain `gameplay.resource.recovered`. Exact joins against all six governed-contract partitions found zero contracts. The exact Stormnight registry lookup returned `event_schema_unregistered` for v1. Exact source searches found no central EventSchema declaration or Pack FactType mapping. The added row remains `unmapped` / `writer-candidate`, and canonical Owner, FactType, stream, scope, visibility, and producer capability remain unset.

## Reconciliation and verification

Append snapshot `20261214-08` retains 271 unique source rows and changes only `gameplay/resource_recovery.py:318` from `20261214-07`. Its resolution records one fixed `gameplay.resource.recovered` event per eligible materialized resource and the no-complete-period pre-append rejection. The paired owner-input snapshot adds the one event to reach 301 unique candidates across 26 columns. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 135 `unmapped`. The cumulative owner-input CSV and paired snapshot `20261214-08` are byte-identical.

Focused `test_resource_recovery.py`, `test_task6_fault_matrix.py`, and `test_resource_modifier_admission.py` returned `38 passed, 2 warnings`. The application composition and durable restart test `test_resource_recovery_application.py::test_resource_recovery_application_population_callback_and_durable_restart` returned `1 passed, 6 warnings` on Python 3.12.

This closes the H7 source-row mapping for `ResourceRecoveryAuthorityService.recover`. It does not establish canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
