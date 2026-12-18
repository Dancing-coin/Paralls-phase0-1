# M5-5 H7 Construction maintenance source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.maintenance_obligation_created`, `gameplay.construction_production.maintenance_state_applied`, and `gameplay.construction_production.maintenance_state_obligation_opened`.  
Classification: direct source-contract evidence. The original `contract-only` join statuses are preserved.

## Direct writer evidence

`ConstructionProductionAuthority.settle_maintenance_obligation` writes `maintenance_obligation_created` under `actor_gameplay.construction_production_domain` on `gameplay:construction_production:{facility_ref}`. It binds a completed production run to an obligation reference and records facility/project identity, facility revision, maintenance policy and current stream revision with project visibility.

`ConstructionProductionAuthority.apply_maintenance_state` writes `maintenance_state_applied` under the same principal and facility stream. It requires the closed semantic state-owner contract for `effect:maintenance_required` and `state:maintenance_due`, the exact semantic revision, current facility projection and lifecycle evaluator acceptance. The event records facility/state/effect identity, effective magnitude, stacks, resistance revision and semantic snapshot digest.

`ConstructionProductionAuthority.open_maintenance_state_obligation` writes `maintenance_state_obligation_opened` from a project-visible `maintenance_state_applied` source. It validates the state/effect identity, semantic snapshot digest, stream, due tick and exact idempotency binding, then creates the project-scoped scheduled obligation under `policy:construction_maintenance_state_expiry@1`.

## Reader and replay evidence

`ConstructionProductionProjector` rebuilds maintenance obligations and state. The maintenance-state obligation registration binds the Construction principal, facility stream, opened event and expiry lifecycle. `ConstructionProductionAuthority.projector(checkpoint_at=...)` and the obligation lifecycle coordinator provide checkpoint/tail and open/settled replay. Ecology consumer adapters read `maintenance_obligation_created` through explicit weather-front and process lifecycle contracts. Focused tests cover owner admission, semantic registry closure, exact duplicate and corrupt receipt rejection, source privacy and revision checks, active-obligation guards, lifecycle settlement, project outbox visibility and replay.

## Classification boundary

All three owner-input rows use `source-contract-evidence` while retaining `evidence_status=contract-only`. No exact Pack FactType, canonical registry mapping or authenticated L3 producer capability was found. No canonical FactType or primitive was inferred from the EventSchema, lifecycle registration or Ecology consumer contracts.

Focused maintenance owner, obligation lifecycle and Ecology consumer tests returned `72 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-maintenance-source-contract-tests-20261213-17/pytest.log`.
