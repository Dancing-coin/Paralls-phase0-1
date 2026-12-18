# M5-5 H7 Ability writer-candidate trace

Date: 2026-12-13  
Scope: add three Ability event literals missing from the H7 owner-input CSV and correct the durable Equipment receipt digest reconstruction found during focused verification.  
Classification: static source trace with focused current-worktree tests. No canonical Owner, FactType, EventSchema, stream identity, scope, visibility contract, or producer capability was selected.

## Candidate source paths

| Event | Writer evidence | Read/replay evidence | CSV source/test file hits |
| --- | --- | --- | ---: |
| `gameplay.ability.learned` | `AbilityAuthorityService.learn` builds the event and delegates to `_append` on `gameplay:abilities:{actor_ref}`. No caller of `learn` was found under `backend/app`. | `AbilityStateProjector` consumes the event. | 1 / 1 |
| `gameplay.ability.grant_activated` | `AbilityAuthorityService.activate_grant` exposes a writer API. `EquipmentAuthorityService` also emits it in equip and swap batches. The production `EquipmentCommandService` composes Equipment authority for equip commands. | `AbilityStateProjector` consumes it. | 2 / 1 |
| `gameplay.ability.grant_revoked` | `EquipmentAuthorityService` emits it in unequip and swap batches. The production `EquipmentCommandService` composes Equipment authority for unequip commands. | `AbilityStateProjector` consumes it. | 2 / 0 |

The CSV hit counts are distinct files containing each exact literal under `backend/app` and `backend/tests`. They are source-presence counts, not writer-call counts. In particular, the `AbilityAuthorityService` APIs do not by themselves establish production callers.

Bounded exact-name probes found no central EventSchema declaration, exact Stormnight factory registration, governed contract, or Pack FactType mapping for these three names. Their rows remain `unmapped`, with zero governed contracts and blank canonical mapping fields. Implementation principal strings and read/replay references were not treated as canonical Owner evidence.

The owner-input CSV now has 131 unique rows and 26 columns, with 3 `canonical-evidence`, 75 `contract-only`, and 53 `unmapped` rows.

## Equipment receipt digest correction

The durable Equipment reopen regression exposed that both `PredictionAuthority.confirm` and the production `EquipmentCommandService` receipt verifier reconstructed the source digest from persisted `GameplayEvent.model_dump()` values. In the installed Pydantic version, the dump includes `event_time: None`, while the original Equipment event dictionaries omit that field. This caused valid receipts to be rejected as `prediction_owner_receipt_invalid` or `equipment_admission_receipt_invalid`.

Both verifiers now exclude `event_time` while normalizing store-assigned stream revisions and global sequences. This reproduces the persisted digest contract and retains validation of the event, transaction, receipt, sequence, revision, and payload data. The affected regression coverage includes durable reopen, owner response replay, duplicate confirmation, and tampered receipt rejection.

## Verification and limits

The focused Ability and Equipment command/replay selection returned `81 passed, 5 warnings`:

`backend/tests/test_ability_runtime.py`, `test_equipment_stage3_recovery.py`, `test_equipment_runtime.py`, `test_equipment_replay_participant.py`, `test_equipment_prediction_service.py`, `test_equipment_command_service.py`, and `test_equipment_command_application.py`.

Raw output: `F:/paralls-verification/thread-a/h7-ability-equipment-receipt-tests-20261213-01/pytest.log`.

This closes the exercised digest mismatch and adds three candidate rows only. The 267-call append-family classification, canonical mappings, common EventStore capability enforcement, integration, deployment, full backend, Harness `all`, and M8 remain open.
