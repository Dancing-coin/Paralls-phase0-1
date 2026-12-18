# M5-5 H7 combat durable settlement writer-candidate trace

Date: 2026-12-13  
Scope: trace the `CombatDurableAdapter` append site at `combat_durable_adapter.py` through its production street-combat caller, persisted event, and replay paths.  
Classification: bounded static source/catalog audit. No runtime, schema, Pack, Owner declaration, or common EventStore code changed.

## Persisted writer path

`DurableEmbodiedCombatAdapter.settle_and_record` persists one `COMBAT_SETTLEMENT_EVENT`, whose exact value is `gameplay.combat.embodied_settlement_recorded`. It does so only after the embodied authority returns a committed result and the source pins, owner receipt, and retry/idempotency path pass validation. The event is written to `gameplay:combat:encounter:{encounter_ref}` with principal `authority:embodied:street-combat-settlement`.

`main.py` composes this adapter with the application `gameplay_event_store`. The production street-combat WebSocket path calls `settle_and_record` after admission of the active encounter and a verified contact receipt. Replay paths include `DurableEmbodiedCombatAdapter.replay_settlements`, the canonical combat projection and the combat participant principal table in `world_runtime/replay_participants.py`. These read/replay paths are distinct from the append producer.

The H7 catalog search found no exact governed-contract registration, Pack FactType, EventSchema registration or Stormnight registration for this event. It is therefore added as `unmapped` with zero governed contracts. The replay principal table and source checks provide bounded receipt evidence. They do not establish canonical Owner, FactType, or trusted L3 append authority.

## Reconciliation and verification

Added the candidate to the external H7 owner-input CSV at `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. The CSV now has 169 unique rows and 26 columns with 3 `canonical-evidence`, 107 `contract-only`, and 59 `unmapped`. Its canonical mapping fields remain blank for this candidate.

The focused `test_combat_durable_adapter.py`, `test_combat_replay_participant.py`, and `test_world_replay_checkpoint_application.py` selection returned `50 passed, 5 warnings`. Raw output: `F:/paralls-verification/thread-a/h7-combat-durable-tests-20261213-01.log`. Harness `docs` passed all six checks and cleanup, exit `0`, run ID `8bcd2116f5bb4ac998b47b15e4d50a22`. The CSV was validated at 169 unique rows and 26 columns, with 3 `canonical-evidence`, 107 `contract-only`, and 59 `unmapped`. `git diff --check` passed and `.harness` is clean. This trace covers one adapter family only. The broader 267-call writer inventory, common EventStore capability ruling, full backend, Harness `all`, integration, deployment and M8 remain open.
