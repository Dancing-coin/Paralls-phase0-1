# M5-5 H7 Facility public-use enablement source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_public_use_enabled`.  
Classification: direct source-contract evidence. The original `contract-only` join status is preserved.

## Direct writer evidence

`ConstructionProductionAuthority.enable_facility_public_use` and `enable_mill_reinforced_public_use` directly emit the same event literal under `actor_gameplay.construction_production_domain` on `gameplay:construction_production:{facility_ref}`. Both require a project-visible operational-verification source, the expected verification and facility revisions, current stream head, an eligible facility and the canonical idempotency key. The oven path admits only an operationally verified oven. The reinforced-mill path additionally requires the exact mill-to-mill-reinforced transformation and records its reinforcement reference.

Both paths emit project-visible state transition data keyed by `facility_ref` and `project_ref`, with prior and next public-use status, verification source identity and revision, source run references, facility revision transition and policy/descriptor metadata. The governed catalog contains separate lifecycle contracts `inf:construction-facility-public-use-enable@1` and `inf:construction-facility-mill-reinforced-public-use@1`, both binding the same principal, facility stream pattern, event literal and project projection scope. The two paths therefore share the event-level owner and stream contract while retaining variant admission and provenance fields.

## Reader and replay evidence

`ConstructionProductionProjector` rebuilds public-use state and validates facility kind, project, prior and next status, source verification, revision transition and variant-specific reinforcement data. `ConstructionProductionAuthority.projector(checkpoint_at=...)` performs checkpoint-plus-tail replay. Contract runtime public-workshop and public-milling admission read the event and pin its stream revision, facility/project identity and variant fields. Public-milling and public-workshop fulfillment also consume it as their source event. The focused tests cover oven and reinforced-mill event shape, projector replay, duplicate replay, changed-request rejection, stale-source rejection, corrupt receipt rejection and wrong-kind zero-write behavior.

## Classification boundary

The owner-input row uses `source-contract-evidence` while retaining `evidence_status=contract-only`. No exact Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability was found. No canonical FactType, primitive or schema identity was inferred from the two governed lifecycle contracts or their shared event literal.

Focused facility public-use and reinforced-mill public-use tests returned `8 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-public-use-tests-20261213-01/pytest.log`.
