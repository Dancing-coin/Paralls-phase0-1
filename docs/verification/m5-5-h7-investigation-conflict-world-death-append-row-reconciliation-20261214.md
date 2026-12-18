# M5-5 H7 InvestigationConflict world-death append-row reconciliation

Date: 2026-12-14  
Scope: `InvestigationConflictAuthority.confirm_world_death` at `investigation_conflict.py:399`, its conditional event selector, current callers and readers, EventSchema registrations, governed-contract catalogs, and Pack FactType mappings.  
Classification: current-source and registry trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append and caller mapping

`confirm_world_death` first validates the command boundary, source event, world-death consequence, and current source-stream revision. It then selects one fixed event from `intent.confirmed`: `gameplay.conflict.world_death_commit_confirmed` when true or `gameplay.conflict.world_death_commit_rejected` when false. The selected project-visible event is appended alone on the validated source event's stream. A duplicate request validates the prior event receipt and returns without another append.

The current `backend/app` tree has no caller to `confirm_world_death`. The call sites are test code. `LifeState` reads the confirmed event as source evidence before the later life-state transition. Its replay participant validates the same source chain. No external production reader was found for the rejected event. Those read paths and the authority method's duplicate validation are not additional writers.

## Registry and candidate evidence

The current Stormnight EventSchema factory registers both events at v1:

| Event | Digest |
|---|---|
| `gameplay.conflict.world_death_commit_confirmed` | `sha256:stormnight-conflict-world-death-confirmed-v1` |
| `gameplay.conflict.world_death_commit_rejected` | `sha256:stormnight-conflict-world-death-rejected-v1` |

Each of the six current governed-contract catalog partitions has zero exact event matches. Exact Pack FactType searches also found no mapping. Both candidates remain `unmapped`, with canonical Owner, FactType, primitive, stream identity, scope/visibility, and producer capability unset. The app-composed store is created without an EventSchema registry, so factory registration does not prove append-time enforcement.

## Snapshot reconciliation

Append snapshot `20261214-38` carries forward all 271 rows from `20261214-37` and updates only `gameplay/p5/investigation_conflict.py:399`. The paired owner-input snapshot grows from 368 to 370 unique event candidates and retains zero distinct-contract-count mismatches across six partitions. Status counts are 14 `canonical-evidence`, 175 `contract-only`, and 181 `unmapped`. Rows with blank `resolved_event_literals` decrease from 54 to 53.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-38/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-38/owner-input-template.csv`

## Verification and limits

The focused selection covered `test_action_consequence_boundaries.py`, `test_life_state_case_death_caller.py`, `test_life_state_replay_participant.py`, and `test_gameplay_event_schema_registry.py`. It returned `69 passed, 2 warnings` on Python 3.12.2. The repository `run_scope` cleaned the run, exit `0`, ID `c3a486e1053c430eb108a458121ab4a5`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `a05ef7e0a18e4a10ac22c76fdd9844a4`. `git diff --check` passed with existing CRLF notices and `.harness` remained free of run artifacts. This trace resolves one append row and two event candidates. It does not close the remaining append inventory, canonical Owner/FactType mapping, producer capability, shared append-boundary enforcement, full backend, Harness `all`, integration, deployment, or M8.
