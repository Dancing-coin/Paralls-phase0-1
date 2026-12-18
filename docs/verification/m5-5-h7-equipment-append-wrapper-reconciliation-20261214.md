# M5-5 H7 Equipment append-wrapper reconciliation

Date: 2026-12-14  
Scope: Equipment command admission and prediction confirmation store wrappers at three `append_batch` forwarding sites.  
Classification: current-source append-boundary trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Wrapper behavior and upstream event selection

`_AdmissionStoreView.append_batch` has two append calls. For non-Equipment principals, line 108 revalidates the command context and forwards the supplied batch unchanged. For `actor_gameplay.equipment_domain`, line 118 copies the batch mapping, adds the frozen source read-set and metadata pins after revalidation, preserves the submitted events, then forwards the candidate. `EquipmentCommandService.submit` supplies this wrapper to `EquipmentAuthorityService`; the application `equipment_command` route reaches the owner's equip/unequip operations.

`_PreviewReadStore.append_batch` at `equipment_prediction_service.py:49` wraps the store during prediction confirmation. For the Equipment principal, it revalidates the pending prediction and adds preview `read_stream_revisions`, preserving event contents. For other principals, including PredictionAuthority lifecycle writes, it forwards the submitted candidate unchanged. The app `equipment_prediction` confirm route reaches the Equipment owner through this nested wrapper.

These three wrapper sites add validation and concurrency metadata. They do not select event types. Equipment owner events remain inventoried at `equipment_runtime.py:713`, and PredictionAuthority lifecycle events remain owned by that authority's own append sites. No candidate status or canonical mapping is changed here.

## Snapshot evidence

Append snapshot `20261214-75` carries forward all 271 source rows and resolves the three wrapper rows with no event literals. The paired owner-input snapshot is byte-identical to snapshot `20261214-74`, retaining 444 unique events with 19 `canonical-evidence`, 176 `contract-only`, and 249 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-75/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-75/owner-input-template.csv`

## Verification and limits

- Source review confirmed both principal branches of the Equipment admission wrapper and the Equipment-principal branch of the prediction wrapper preserve event lists while injecting read-set metadata.
- App route review traced direct equipment commands and prediction confirmation to the owner through the wrappers.
- Snapshot reconciliation retained 271 unique append source keys, updated three wrapper rows, and added no event candidates.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `76e080bed52644dfbbbd47be255ffda7`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves three append rows as forwarding/admission boundaries. Equipment and PredictionAuthority event producers remain classified at their own writer sites. Broader H7 inventory, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
