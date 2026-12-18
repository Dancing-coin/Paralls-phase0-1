# M5-5 H7 Production output certification source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.production_output_certified@1`.  
Classification: direct source-contract evidence. The original `unmapped` join status is preserved.

## Direct writer evidence

`ConstructionProductionAuthority.settle_production_output_certification` is the only direct writer for this event literal. It uses `actor_gameplay.construction_production_domain` and appends to `gameplay:construction_production:{facility_ref}` with project visibility. The writer requires a project-visible completed run, matching run-start and run-finished provenance, current facility and stream revisions, an active package binding and exactly one `production_output_certification@1` closed-family binding.

The event payload records `facility_ref`, `project_ref`, `run_ref`, recipe and output identity, quantity, optional quality and failure-policy provenance, source run-finished event and revision, facility and stream revision vectors, package and declaration digests, descriptor pins, active patch-set revision, family identity and terminal policy. Exact duplicate replay uses the owner idempotency record and expected event family. The EventSchema registry declares version `1` with digest `sha256:construction:production-output-certified:v1`. The closed-family declaration supplies `capability:production-output-certification@1` and `inf:construction-production-output-certification@1`.

`mill_flour_output_certified@1` is a separate mill-specific event and is not another writer for this candidate.

## Reader and replay evidence

`ConstructionProductionProjector` validates the completed-run source, facility stream, project scope, source revision vector, quantity and one-certification-per-run rule. `ConstructionProductionAuthority.projector(checkpoint_at=...)` supports checkpoint-plus-tail replay. Inventory custody admission, Economy production-output market eligibility, Population Continuity projection assembly and world replay participants consume the committed certification as a read-only source and validate its event identity, scope and source pins.

## Classification boundary

The owner-input row uses `source-contract-evidence` while retaining `evidence_status=unmapped`. The closed generic family and capability binding establish the runtime source contract, but no exact Pack FactType mapping or canonical primitive was found in the H7 registry join. No additional canonical identity was inferred beyond the projector's one-certification-per-`run_ref` rule.

Focused production-output certification, EventSchema, Inventory custody, Economy eligibility and Population Continuity replay tests returned `57 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-production-output-certification-source-contract-tests-20261213-01/pytest.log`.
