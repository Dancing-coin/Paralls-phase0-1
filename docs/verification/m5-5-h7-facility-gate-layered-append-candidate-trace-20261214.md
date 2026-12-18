# M5-5 H7 Facility Gate layered append-candidate trace

Date: 2026-12-14  
Scope: resolve `FacilityGateLayeredAuthority.apply_signed_impact` at `facility_gate_layered_runtime.py:363` against its event-spec builder, current siege application route, and exact registry evidence.  
Classification: current-source and app-call trace. One event identity requires a formal semantic ruling.

## Source and caller mapping

`FacilityGateLayeredAuthority.apply_signed_impact` builds a multi-stream atomic batch from the gate layers affected by a signed v2 impact:

- Each changed Pool layer emits `gameplay.pool.adjusted`.
- A layer emits `gameplay.pool.threshold_crossed` when its registered threshold enters or exits.
- A latch state change emits `gameplay.machine.transitioned` at schema version 2.

The production `/api/v2/siege/gate-impact-input-v2` endpoint calls `M6_5SiegeRuntime.record_gate_impact_v2`, which invokes this Facility writer. Pool events have exact Stormnight v1 registrations and resolve through the `gameplay.pool@1` Pack alias to multiple Pool FactTypes. Their canonical Owner/FactType/stream mapping remains unset in the candidate crosswalk.

The machine event has Stormnight version 2 digest `sha256:machine:transitioned:v2-state-fields`. The Pack alias `life_state@v2` resolves that key to `fact:character:*:lifestate`. The Facility gate latch FactType declares `gameplay.machine.transitioned@1`. Current dirty source changes the Facility writer from v1 `{from,to}` to generic v2 `{from_state,to_state,evidence_refs}`. The v2 writer's Pack resolution therefore points to LifeState while its actual stream is the Facility gate latch stream.

This conflicts with the recorded target-two decision in `docs/verification/architecture-v2-target2-decision-matrix-20261211.md`, which preserves Facility `gameplay.machine.transitioned@1` as its historical contract and requires a separately approved versioned migration and dual-read strategy before reusing generic Machine v2. The Facility partial package cutover report also says persisted event meanings remain unchanged. The H7 row and event candidate are marked `semantic-ruling-required`. No source code or historical event interpretation was changed in this increment.

## Ruling packet

Two bounded directions need the responsible Owner's decision:

1. Preserve the recorded direction. Keep Facility Gate writes on v1 and keep generic Machine v2 scoped to its approved event migration, then continue only after the current dirty-source change is reconciled with that decision.
2. Approve a Facility migration to Machine v2. Define the Facility schema/Pack identity, historical v1 plus v2 replay and checkpoint behavior, package cutover, and the relationship between `life_state@v2` and Facility before accepting v2 writes.

Both pool events and the machine event have zero exact matches in all six governed-contract partitions. All three have exact Stormnight registrations and Pack alias evidence. No canonical Owner, FactType, stream migration, or contract mapping was inferred. The paired owner-input snapshot adds all three rows as `canonical-evidence`; the machine row carries `semantic-ruling-required` and blank canonical mapping fields.

## Reconciliation and verification

Append snapshot `20261214-20` retains 271 unique source rows and changes only `gameplay/facility_gate_layered_runtime.py:363` from `20261214-19`. The paired owner-input snapshot contains 326 unique candidates across 26 columns and adds three rows. Six-partition distinct-contract reconciliation has zero mismatches. Status counts are 14 `canonical-evidence`, 155 `contract-only`, and 157 `unmapped`. Generic/helper append-resolution rows decrease from 40 to 39.

`test_facility_gate_layered_runtime.py`, `test_siege_physical_input_runtime.py`, and `test_m6_5_siege_runtime.py` returned `92 passed, 6 warnings` on Python 3.12. These tests verify current dirty-worktree behavior. They do not resolve the recorded schema/migration ruling conflict.

Harness `docs` passed all six checks and cleanup with run ID `e7a3f50337f740018fbf2fe208ae1b71`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
