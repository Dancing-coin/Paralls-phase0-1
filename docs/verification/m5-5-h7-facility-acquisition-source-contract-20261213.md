# M5-5 H7 Facility acquisition source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_acquired`.  
Classification: direct source-contract evidence. The original `unmapped` join status is preserved.

## Direct writer evidence

`ConstructionProductionAuthority.settle_facility_acquisition` is the only direct append writer found. It uses the principal `actor_gameplay.construction_production_domain` and writes one event to `gameplay:construction_production:{facility_ref}`. The method validates the facility and plot binding, rejects non-positive condition and decommissioned lifecycle input, checks the owner idempotency record, and uses the current facility-stream head as the expected revision.

The project-visible payload carries the facility identity and kind, plot binding, plot owner and jurisdiction, facility revision, condition, optional definition and lifecycle fields, and the plot revision pin. Exact duplicate replay requires the same command, causation, correlation, stream, facility, plot and owner coordinates. The event schema registry declares version `1` with digest `sha256:construction:facility-acquired:v1`.

## Reader and replay evidence

`ConstructionProductionProjector` admits the event only when it is project-visible, uses the facility stream, has a unique facility identity and has the required plot and kind fields. It reconstructs the facility projection and records the acquisition event identity. `ConstructionProductionAuthority.projector(checkpoint_at=...)` provides checkpoint-plus-tail replay.

Downstream readers use the committed acquisition as a source pin. Economy public-project budget admission, Inventory production-output custody, Organization and Government facility readers, Bakery mirror presentation, Population Continuity holder mapping and the construction production runtime all require the project-visible event and validate its facility, plot or owner provenance. No reader writes the acquisition event.

## Classification boundary

The owner-input row uses `source-contract-evidence` while retaining `evidence_status=unmapped`. No exact Pack FactType, canonical primitive or authenticated L3 producer capability was found. The EventSchema declaration establishes schema identity only. No canonical FactType or additional authority mapping was inferred from the event literal, runtime principal or downstream readers.

Focused construction acquisition, lifecycle, event-schema and downstream source-pin tests returned `78 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-acquisition-source-contract-tests-20261213-01/pytest.log`.
