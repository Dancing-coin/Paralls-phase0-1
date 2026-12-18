# M5-5 H7 LifeState machine append-row reconciliation

Date: 2026-12-14  
Scope: resolve the two `CanonicalLifeStateAuthority` append rows at `life_state_runtime.py:369` and `:498` where the typed batch passes through `_with_graph_projection_outbox`.  
Classification: current-source and production-call trace with focused tests.

## Source and caller mapping

Both call sites build a schema-version-2 `gameplay.machine.transitioned` event and wrap the `AtomicEventBatch` with `_with_graph_projection_outbox` before calling the store.

- `initialize_alive_from_presence` writes `unknown -> alive` on `gameplay:character:life:{actor_ref}` with activation and presence source evidence. The current production `PopulationActivationPresenceService` calls it for initial presence admission.
- `settle_case_death` writes the confirmed terminal transition on the same actor LifeState stream with source confirmation and terminal-event evidence. The current app tree contains no caller to `record_confirmed_case_death`.

The existing owner-input Machine candidate was updated with both source paths while retaining the Facility Gate conflict record and `semantic-ruling-required` status. LifeState and Facility Gate use different source authorities, streams, payload evidence, and Pack targets for the same event key. Their canonical mappings remain unresolved independently.

## Registry and reconciliation

The event uses Stormnight version 2 digest `sha256:machine:transitioned:v2-state-fields`; the `life_state@v2` Pack alias resolves it to the LifeState Machine FactType. The event name also has the separate Facility Gate schema-v2 writer path recorded in H-A-1130, where the same alias conflicts with Facility's historical v1 FactType mapping. Six contract partitions have zero exact event matches. No single canonical Owner/FactType/stream assignment was inferred from the shared event name.

Append snapshot `20261214-25` retains 271 unique rows and changes only the LifeState rows at `:369` and `:498` from `20261214-24`. The paired owner-input snapshot remains at 342 unique events across 26 columns and updates the existing Machine candidate evidence. Six-partition distinct-contract reconciliation has zero mismatches. Status counts remain 14 `canonical-evidence`, 157 `contract-only`, and 171 `unmapped`. Generic/helper append-resolution rows decrease from 34 to 32.

`test_life_state_case_death_caller.py`, `test_life_state_replay_participant.py`, `test_population_activation_presence_service.py`, and `test_population_presence_production.py` returned `56 passed, 1 xfailed, 6 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `c0a10b0fa34944c3901aba917a366071`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.
