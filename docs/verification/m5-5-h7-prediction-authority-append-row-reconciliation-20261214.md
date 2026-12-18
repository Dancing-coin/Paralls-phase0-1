# M5-5 H7 Prediction Authority append-row reconciliation

Date: 2026-12-14  
Scope: `PredictionAuthority._append` at `backend/app/gameplay/prediction_authority.py:297`, the lifecycle APIs that select its event type, production ingress through `EquipmentPredictionService` and `main.py`, readers, replay, and current registry/catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

`open`, `confirm`, and `reject` pass fixed event literals to `_append`. `revoke` and `expire` pass their fixed event literals into the shared `_terminal` method, which calls `_append`. The complete event set is `gameplay.prediction.provisional_opened`, `gameplay.prediction.confirmed`, `gameplay.prediction.rejected`, `gameplay.prediction.revoked`, and `gameplay.prediction.expired`. Every accepted lifecycle transition appends one schema-version-1, `authority_only` event to `gameplay:prediction:{prediction_id}`.

Pre-append identity, pending-state, owner-receipt, event-reference, command/actor, and stream-revision checks can return rejected receipts or raise before a write. Exact retries read and return the existing receipt. `state`, `_state_from_events`, `replay`, `EquipmentPredictionService._opened`, `lookup`, and receipt validation are read paths, not extra producers. `EquipmentPredictionService.preview` reaches `open`; `confirm` can append the owner equipment event and then the prediction confirmation; authenticated `revoke` and `expire` reach their corresponding lifecycle methods. `backend/app/main.py` routes preview, confirm, revoke, and expire from `equipment_prediction`. `PredictionAuthority.reject` has no current `backend/app` caller, but remains a directly callable event-writing API covered by tests.

## Registry evidence and mapping boundary

The current Stormnight EventSchema factory raises `EventSchemaRegistryError` for v1 lookup of all five event types. Exact searches across all six `GovernedAuthorityContractCatalog` partitions returned no match for each event. Exact Pack searches also returned no matching FactType mapping. The owner-input candidates therefore remain `unmapped`; canonical Owner, FactType, primitive, schema identity, stream mapping, scope, visibility mapping, producer capability, and transaction participant fields are blank. `authority_only` and the stream pattern above are direct source observations, not inferred canonical mappings.

## Snapshot reconciliation

Append snapshot `20261214-49` carries forward all 271 source keys from `20261214-48` and updates only `gameplay/prediction_authority.py:297`. The paired owner-input snapshot grows from 398 to 403 unique event candidates, adding the five lifecycle events. Status counts are 19 `canonical-evidence`, 175 `contract-only`, and 209 `unmapped`. There are no duplicate event keys or six-partition governed-contract count mismatches.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-49/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-49/owner-input-template.csv`

## Verification and limits

The focused prediction, equipment prediction service, equipment command application, and stage-3 recovery tests returned `34 passed, 2 failed, 5 warnings`. Both failures are in `test_world_prediction.py` (`test_prediction_requires_real_owner_receipt_and_confirms` and `test_prediction_confirm_key_cannot_cross_prediction`). The test helper's equipment receipt digest is built over the event dump including `event_time`, while `PredictionAuthority.confirm` normalizes store-assigned revision/sequence fields and excludes `event_time` before comparing against the equipment owner digest. No code or test fixture was changed during this source audit. The failures leave the focused prediction verification unresolved.

Harness `docs` passed all six checks and cleanup. `git diff --check` passed with existing CRLF conversion notices, and `.harness` remained unchanged. The full backend suite, Harness `all`, shared append-boundary enforcement, canonical H7 identity closure, integration, deployment, and Architecture v2 acceptance remain open.
