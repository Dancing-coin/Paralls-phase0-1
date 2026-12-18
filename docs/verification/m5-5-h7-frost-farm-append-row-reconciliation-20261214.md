# M5-5 H7 Frost Farm append-row reconciliation

Date: 2026-12-14  
Scope: reconcile `gameplay/frost_farm_runtime.py:136` with the existing Frost Farm bound-command trace and current H7 candidate registry.  
Classification: current-source reconciliation and focused tests. No runtime or registry code changed.

## Source mapping

`FrostFarmAuthority.settle` places the fixed `farm.crop_frost_evaluated` event type in the supplied command envelope payload, converts it through `SettlementPlan.from_command_envelope(...).to_atomic_event_batch()`, and appends it. The package manifest's `farm.crop_frost_evaluated:v1` label does not declare a central EventSchema. No caller to `FrostFarmAuthority.settle` was found in the current `backend/app` tree. The projection helper and replay tests remain read-side evidence.

The event already exists in the H7 owner-input CSV as `unmapped`. Current probes found zero exact governed contracts across the six partitions, no central EventSchema declaration, no Stormnight registration, and no Pack FactType mapping. Canonical Owner, FactType, stream, visibility, and producer capability remain unset. The existing source trace is `m5-5-h7-frost-farm-bound-command-trace-20261213.md`.

## Reconciliation and verification

Append snapshot `20261214-03` retains 271 unique source keys and updates only the `frost_farm_runtime.py:136` row from `20261214-02`. The paired owner-input snapshot remains 290 rows with no data changes or new candidates. No cumulative owner-input fields changed.

Focused `test_frost_farm_settlement.py` and `test_frost_farm_replay_and_projection.py` returned `4 passed, 2 warnings` on Python 3.12.2. The blank or generic helper/dynamic resolution count is now 89, down from 90 in snapshot `20261214-02`.

This closes the source-row mapping only. It does not establish production use of the sample API, canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
