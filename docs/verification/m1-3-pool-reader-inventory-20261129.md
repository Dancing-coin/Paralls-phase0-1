# M1-3 Pool reader inventory

Date: 2026-11-29

## Scope

Static search covered `backend/app`, `backend/tests`, `scripts`, and `packs` at code tip `a39e07a2a4a210117365e6175b3ad7dd65dbdd94`. The inventory separates persisted Pool-event consumers from schema discovery, declaration parsing, and test-only fixtures. It does not establish whether an external Unreal or Godot client reads Pool events.

## Persisted-event readers and coverage

| Reader | Read behavior | Dedicated coverage |
|---|---|---|
| `PoolProjector.rebuild` in `backend/app/gameplay/pool_runtime.py` | Rebuilds the seven `gameplay.pool.*` event types and enforces stream revision and payload invariants. `PoolAuthorityService` uses it before writes and for projection reads. | `backend/tests/test_pool_runtime.py`, including durable rebuild, retries, rejection/no-write, aggregation, casualty refold, and event coverage. |
| `FacilityIntegrityAuthority` in `backend/app/gameplay/facility_integrity_runtime.py` | Uses `PoolAuthorityService` to write integrity facts and `PoolProjector` to reconstruct them. | `backend/tests/test_facility_integrity_runtime.py`. |
| `FacilityGateLayeredAuthority` in `backend/app/gameplay/facility_gate_layered_runtime.py` | Reconstructs durability, latch-durability, and integrity Pool streams; emits adjusted and threshold-crossing events. | `backend/tests/test_facility_gate_layered_runtime.py`. |
| `MoraleRefoldAuthority` in `backend/app/gameplay/morale_refold_runtime.py` | Rebuilds Morale Pool state and validates the committed adjustment produced by casualty refold. | `backend/tests/test_morale_refold_runtime.py`; production dispatch and recovery also run in `backend/tests/test_m6_5_siege_runtime.py`. |
| `rebuild_impact_gate_obligations` in `backend/app/gameplay/impact_gate_obligation.py` | Reads facility Pool adjustment and breach events to reconstruct the durable impact obligation; called by `M6_5SiegeRuntime`. | `backend/tests/test_facility_gate_layered_runtime.py` and `backend/tests/test_m6_5_siege_runtime.py`. |
| `PlacePassabilityAuthority._valid_breach` in `backend/app/gameplay/place_passability_runtime.py` | Accepts a Pool threshold-crossing event as breach evidence, but does not derive passability from it. | `backend/tests/test_place_passability_runtime.py`. |
| `SiegePhysicalInputAuthority` in `backend/app/gameplay/siege_physical_input_runtime.py` | Validates the referenced Pool threshold-crossing breach when receiving signed Presence evidence. | `backend/tests/test_siege_physical_input_runtime.py`. |
| L5 reaction dispatcher and `county_siege_morale_presence` reaction package | `gameplay.pool.threshold_crossed` is a registered reaction trigger that dispatches the Presence machine output. | `backend/tests/test_l5_dispatch_runtime.py`, `backend/tests/test_l5_reaction.py`, and `backend/tests/test_m6_5_siege_runtime.py`. |
| Gameplay graph projection subscription | `pool_event_schema.py` registers all seven event types; `gameplay_schema_event_types()` feeds `FACT_TYPE_REGISTRY`, which is used by the application graph subscription. This is generic visibility/projection, not a domain state reader. | `backend/tests/test_gameplay_event_schema_registry.py`, `backend/tests/test_authority_graph_projection.py`, and `backend/tests/test_pool_runtime.py`. |

`rule_pack_validator.py` imports `PoolDefinition` and `PoolThreshold` to validate package declarations. It is a declaration parser, not a persisted-event reader. `test_information_production_wiring.py`, `test_information_replay_checkpoint.py`, and `test_world_replay_checkpoint_application.py` construct Pool events as fixtures for other workflows; no independent production Pool reader was found for those paths. The package YAML files declare the threshold-crossing reaction trigger listed above. No additional Pool event consumer was found under `scripts`.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.

Focused command covered Pool, Facility, Morale, siege obligation, Place, signed physical-input, L5 dispatch, graph projection, event schema registry, and rule-pack validation tests. Result: `319 passed, 6 warnings in 11.60s`, exit 0.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP = 'F:\paralls-verification\thread-a\m1-3-reader-audit-20261129-01\temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\m1-3-reader-audit-20261129-01\pytest-temp' backend/tests/test_pool_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_l5_dispatch_runtime.py backend/tests/test_l5_reaction.py backend/tests/test_authority_graph_projection.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_rule_pack_validator.py
```

The three registered selections and five frozen selections were run serially with `docs/verification/absorb-main-3bf3418e/compare_selection.py`; each exact summary is retained in the raw output directory.

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| M1-3 Pool | 35 | 0 | 0 |
| M1-3 Pool domain owner | 1 | 0 | 0 |
| Morale replay | 1 | 0 | 0 |
| Frozen ownership | 24 | 0 | 0 |
| Frozen modifier | 12 | 0 | 0 |
| Frozen equipment | 87 | 0 | 0 |
| Frozen inventory | 56 | 0 | 0 |
| Frozen shared-replay | 990 | 0 | 0 |

Raw output: `F:/paralls-verification/thread-a/m1-3-reader-audit-20261129-01/`. The full backend suite was not run.

## U6 assessment

The A-repository Pool and Morale runtime readers, trusted downstream consumers, graph visibility path, declaration parser, and test fixtures are enumerated and their focused test modules passed. This closes the A-repository static inventory portion of U6. A read-only inspection at A HEAD `ffc4a534` found that the worktree's untracked `Godot/` directory contains only one `app_userdata` file and no application source; searches for Pool event, FactType, Morale, and garrison references returned no matches. This does not establish behavior in an external Godot client. Unreal consumers and deployment integrations were not inspected, so cross-repository completeness remains unverified. M1-3 U6 is therefore partial overall. U1, U5/R3 interpretation, U7, U9, production scheduling/content, and the full G5 gate remain open.
