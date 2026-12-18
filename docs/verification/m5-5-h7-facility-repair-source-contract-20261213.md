# M5-5 H7 Facility repair source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_repaired` and `gameplay.construction_production.facility_repair_compensated`.  
Classification: direct source-contract evidence. Both original `contract-only` join statuses are preserved.

## Direct writer evidence

`ConstructionProductionAuthority.settle_facility_repair` writes `facility_repaired` under `actor_gameplay.construction_production_domain` on `gameplay:construction_production:{facility_ref}`. It requires project privacy, a known facility, a positive bounded repair amount, the expected stream revision and the governed contract `inf:construction-facility-repair@1`. The payload records `repair_ref`, prior and next condition, repair amount and facility revision.

`ConstructionProductionAuthority.compensate_facility_repair` writes `facility_repair_compensated` under the same principal and stream. It requires a project-visible repair source, current projected condition equal to the repair result, the expected stream revision and the same governed repair contract. The payload records the repair event identity, prior and restored condition, reason reference and facility revision. Compensation is a separate terminal append that reverses the referenced repair state.

## Reader and replay evidence

`ConstructionProductionProjector` validates stream identity, project visibility, condition transition, facility revision and repair-source binding for both event types. `ConstructionProductionAuthority.projector(checkpoint_at=...)` provides checkpoint-plus-tail replay. Owner receipts are project-scoped. Focused tests cover event shape, exact duplicate replay, changed duplicate rejection, corrupt receipt rejection, privacy and revision rejection, stream/privacy/condition tamper rejection, compensation restoration and full versus checkpoint-tail equivalence.

## Classification boundary

The two owner-input rows use `source-contract-evidence` while retaining `evidence_status=contract-only`. No exact Pack FactType, central EventSchema registry mapping beyond the existing schema declarations, or authenticated L3 producer capability was found. No canonical FactType or primitive was inferred.

Focused repair and event-schema tests returned `24 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-repair-tests-20261213-11/pytest.log`.
