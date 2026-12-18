# M5-5 H7 InvestigationConflict action-window append-row reconciliation

Date: 2026-12-14  
Scope: `InvestigationConflictAuthority.resolve_action_window` at `investigation_conflict.py:275`, its fixed event batch, current callers, EventSchema registrations, governed-contract catalogs, and Pack FactType mappings.  
Classification: current-source and registry trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append and caller mapping

After validating temporal binding, owner, role, action window, write revision, registered event schemas, source revisions, and the current encounter revision, `resolve_action_window` constructs one `AtomicEventBatch` with the fixed `_ACTION_WINDOW_EVENTS` tuple. Each accepted action-window write therefore appends these four event types atomically to the encounter stream:

- `gameplay.conflict.encounter_started`
- `gameplay.conflict.action_window_resolved`
- `gameplay.conflict.control_changed`
- `gameplay.conflict.encounter_closed`

The current `backend/app` tree reaches the writer through `StormnightRealtimeSessionService._action` and the player action route in `main.py`. `StormnightScenarioRunner` calls the same method, but current app-tree references to that runner were absent and its current callers are tests. The duplicate-replay path validates the prior four-event receipt and does not create another write. `confirm_world_death` and `resolve` are separate append rows in the same authority module. P5 retry/replay paths validate the full event tuple. `ScriptedMysteryCaseAuthority` reads `gameplay.conflict.action_window_resolved`. No event-specific business reader was found for the other three tuple members. The action graph declares allowed event types and is not a persisted-event reader.

## Registry and candidate evidence

The current Stormnight EventSchema factory registers all four events at v1 with these digests:

| Event | Digest |
|---|---|
| `gameplay.conflict.encounter_started` | `sha256:stormnight-conflict-started-v1` |
| `gameplay.conflict.action_window_resolved` | `sha256:stormnight-conflict-window-v1` |
| `gameplay.conflict.control_changed` | `sha256:stormnight-conflict-control-v1` |
| `gameplay.conflict.encounter_closed` | `sha256:stormnight-conflict-closed-v1` |

Each of the six current governed-contract catalog partitions has zero exact event matches for all four candidates. Exact Pack FactType searches also found no mapping. The candidates remain `unmapped`, with canonical Owner, FactType, primitive, stream identity, scope/visibility, and producer capability unset. The app-composed store is created without an EventSchema registry, so factory registration does not prove append-time enforcement.

The `conflict` family label follows the event namespace. It does not assign a canonical Owner or classify these P5 investigation/action-window events as the separate `gameplay.combat.*` family.

## Snapshot reconciliation

Append snapshot `20261214-37` carries forward all 271 rows from `20261214-36` and updates only `gameplay/p5/investigation_conflict.py:275`. The paired owner-input snapshot grows from 364 to 368 unique event candidates and retains zero distinct-contract-count mismatches across six partitions. Status counts are 14 `canonical-evidence`, 175 `contract-only`, and 179 `unmapped`. Rows with blank `resolved_event_literals` decrease from 55 to 54.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-37/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-37/owner-input-template.csv`

## Verification and limits

The focused selection covered `test_action_conflict_window.py`, `test_action_window_temporal_owner.py`, `test_stormnight_action_loop.py`, `test_3d_scripted_mystery_action_replay.py`, and `test_gameplay_event_schema_registry.py`. It returned `52 passed, 2 warnings` on Python 3.12.2. The repository `run_scope` cleaned the run, exit `0`, ID `9d489b78fdb9435187c430737ac4516e`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `a05ef7e0a18e4a10ac22c76fdd9844a4`. `git diff --check` passed with existing CRLF notices and `.harness` remained free of run artifacts.

This trace resolves one append row and four event candidates. It does not close the remaining append inventory, canonical Owner/FactType mapping, producer capability, shared append-boundary enforcement, full backend, Harness `all`, integration, deployment, or M8.
