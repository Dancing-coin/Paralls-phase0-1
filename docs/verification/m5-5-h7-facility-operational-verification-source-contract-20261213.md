# M5-5 H7 Facility operational verification source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_operationally_verified`.  
Classification: direct source-contract evidence. The original `contract-only` join status is preserved.

## Direct writer evidence

`ConstructionProductionAuthority.verify_facility_operationally` is the direct writer under `actor_gameplay.construction_production_domain`. It reads a project-visible `run_finished` event and its matching project-visible `run_started` event on the facility stream `gameplay:construction_production:{facility_ref}`, then validates the completed run, facility identity and revision, non-decommissioned lifecycle, one-time verification state, current stream head and canonical idempotency key.

The append emits one project-visible event with `facility_ref` as the facility identity, `project_ref`, `run_ref`, `recipe_ref`, source event references, a source revision vector, facility revision, `operationally_verified` status, policy and descriptor references, and the governed contract reference. The governed catalog entry `inf:construction-facility-operational-verification@1` binds the same principal, stream pattern, event literal and project projection scope. The owner receipt is project-scoped and rejects other scopes.

## Reader and replay evidence

`ConstructionProductionProjector` rebuilds the `operational_verifications` projection and rejects invalid stream, scope, facility revision, verification status or duplicate-facility state. `ConstructionProductionAuthority.projector(checkpoint_at=...)` performs checkpoint-plus-tail replay. Facility public-use enablement and reinforced-mill public-use enablement consume the verification event and verify its source revision and run references. Contract runtime facility-commissioning review admission and fulfillment consume the event as a project-visible source and pin its revision. The focused tests cover committed event shape, projector replay, duplicate replay, changed-request rejection, stale-source rejection, corrupt receipt rejection, private-source rejection and governed-contract failure with zero writes.

## Classification boundary

The owner-input row uses `source-contract-evidence` while retaining `evidence_status=contract-only`. No exact Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability was found. No canonical FactType, primitive or schema identity was inferred from the governed contract, runtime event literal or readers.

Focused operational-verification and downstream commissioning-review tests returned `9 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-operational-verification-tests-20261213-01/pytest.log`.
