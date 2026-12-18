# M5-5 H7 Ability append-row reconciliation

Date: 2026-12-14  
Scope: resolve the dynamic batch mapping at `gameplay/ability_runtime.py:234` against current source and existing H7 evidence.  
Classification: static crosswalk reconciliation backed by focused Ability and Equipment regressions. No runtime or registry code changed.

## Source mapping

`AbilityAuthorityService._append` receives a dynamic `event_type` argument, builds one event in the batch payload, and forwards it to the store. Its only callers are `learn`, which passes `gameplay.ability.learned`, and `activate_grant`, which passes `gameplay.ability.grant_activated`. The `gameplay.ability.grant_revoked` literal belongs to a separate Equipment append path. `AbilityStateProjector` occurrences are read-side consumers.

The two helper event names already exist in the H7 owner-input CSV and remain `unmapped`. Current exact joins found zero governed-contract entries across the six catalog partitions, zero central EventSchema declarations, zero Stormnight factory registrations, and zero Pack FactType mappings. Canonical mapping fields remain blank. The prior Ability source trace records no app-tree callers for these two `AbilityAuthorityService` methods. Equipment production composition and its separate grant events are documented independently in `m5-5-h7-ability-writer-candidate-trace-20261213.md`.

## Reconciliation and verification

Created append snapshot `20261214-02` from `20261214-01`. It retains 271 unique source keys and updates only the `ability_runtime.py:234` row. The paired owner-input snapshot retains 290 unique events and is byte-equivalent in row data to its predecessor. No cumulative owner-input entries or mappings changed.

Focused Ability and Equipment command/replay tests returned `81 passed, 6 warnings` on Python 3.12.2. The number of append rows with a blank or generic helper/dynamic resolution is now 90, down from 91 in snapshot `20261214-01`.

This reconciliation does not establish production use of the two Ability API paths, canonical ownership or producer capability, shared append-boundary enforcement, remaining H7 append rows, full backend verification, Harness `all`, or M8.
