# M5-5 H7 Inventory output custody evidence refinement

Date: 2026-12-12  
Scope: direct source evidence for `gameplay.inventory.production_output_received@1` in the H7 owner-input template.  
Classification: static source-contract evidence. No runtime, Pack, EventStore, common-boundary, ref, commit or push change was made.

## Direct source evidence

The closed generic family declaration identifies `production_output_custody@1` as an Inventory-owned family with owner principal `actor_gameplay.inventory_domain`, stream pattern `gameplay:inventory:{holder_ref}`, event type `gameplay.inventory.production_output_received@1`, project scope and capability `capability:production-output-custody@1`. Its adapter is `InventoryAuthorityService.settle_production_output_custody`.

`InventoryAuthorityService` uses the same principal and appends the event to the holder stream. The command payload pins the source certification revision and expected Inventory stream revision in one settlement plan. The persisted event includes the holder, container, item, quantity, facility, project, recipe and source certification identity.

`InventoryProjector.rebuild` validates the family marker and project visibility while rebuilding the Inventory projection. The custody receipt helper requires project scope. The custody view supports checkpoint and full replay. `population_continuity/inventory_owner_adapter.py` freezes the source read and submits the custody settlement through the same authority service.

The EventSchema declaration is direct and explicit at version `1` with digest `sha256:inventory:production-output-received:v1`. The declaration is still only in the opt-in Inventory output-custody bundle. The current Stormnight factory does not register it, and the current Pack inventory has no exact FactType row for this event.

## Template treatment

The external owner-input row now records the direct source-contract fields while preserving its original `unmapped` evidence status. Filled fields are:

- canonical owner principal `actor_gameplay.inventory_domain`
- stream pattern `gameplay:inventory:{holder_ref}` and identity key `holder_ref`
- projection scope `project` and visibility `project`
- producer capability `capability:production-output-custody@1`
- source certification and Inventory stream revision participants
- bounded Inventory projector, receipt and checkpoint/full-replay references

The row decision is `source-contract-evidence`. It is not `confirmed-source-mapping` because the 89-name join has no exact Pack FactType and the central factory has no registration. The canonical FactType, primitive, central registration path and cross-stream transaction ownership remain open.

Evidence artifact: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. CSV validation after the refinement reports 89 data rows and 26 columns per row.

The focused closed-family, output-custody and schema tests returned `52 passed, 1 warning` under Python `3.12.2`. Raw output is retained at `F:/paralls-verification/thread-a/h7-inventory-output-custody-tests-20261212-01/pytest.log`.

H7 remains open for the authoritative Inventory FactType declaration, central EventSchema compatibility, the source-certification to custody transaction ruling and shared-boundary capability enforcement.
