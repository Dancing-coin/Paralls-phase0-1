# M5-5 H7 Combat durable-settlement append-row reconciliation

Date 2026-12-14  
Scope `DurableEmbodiedCombatAdapter.record_committed_settlement` at `combat_durable_adapter.py:283`, the settlement event it persists, its production caller, and read/replay references.  
Classification current-source and application-call trace.

## Source and caller mapping

`record_committed_settlement` builds one event spec from `COMBAT_SETTLEMENT_EVENT` and the verified settlement payload, then appends it to `gameplay:combat:encounter:{encounter_ref}`. `settle_and_record` reaches this writer after the embodied owner commits and source-pin and receipt checks pass. Its recovery path also calls the writer when replaying a prior receipt.

The production `street_combat_attempt` WebSocket handler in `main.py` calls `settle_and_record` after active encounter admission, source checks, and verified contact receipt. `replay_settlements`, canonical combat projection, and the combat replay participant consume the event. Those are reader and replay evidence.

## Registry and candidate evidence

The persisted event is `gameplay.combat.embodied_settlement_recorded`. All six governed-contract partitions have zero exact event matches. The current Stormnight EventSchema registry returns `event_schema_unregistered` for version 1. Exact Pack FactType searches have no mapping. The existing candidate remains `unmapped`, with canonical Owner, FactType, stream, capability, and visibility fields unset. Its transaction participants and consumer references remain source-level evidence.

Append snapshot `20261214-27` retains 271 unique rows and changes only `gameplay/combat_durable_adapter.py:283` from `20261214-26`. The paired owner-input snapshot retains 344 candidates across 26 columns and updates the existing Combat candidate's source/caller notes. Six-partition distinct-contract reconciliation remains at zero mismatches. Status counts remain 14 `canonical-evidence`, 157 `contract-only`, and 173 `unmapped`. Generic/helper append-resolution rows decrease from 31 to 30.

## Verification

The focused selection covered `test_combat_durable_adapter.py`, `test_combat_replay_participant.py`, `test_world_replay_checkpoint_application.py`, `test_street_combat_transport.py`, and `test_street_combat_durable_owner.py`. It returned `70 passed, 6 warnings` on Python 3.12. The test run used the repository `run_scope`; cleanup passed with run ID `49eb72fdda69488bb0be39adb13a7184`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `db7ed8becf30430d8f7693d95f7d21d9`. Final `git diff --check` passed and `.harness` remained clean.
