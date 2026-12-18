# M5-5 H7 Public project step completion semantic ruling packet

Date: 2026-12-13  
Scope: `gameplay.construction_production.public_project_step_completed`.  
Status: ruling required. The owner-input row remains `contract-only` and unresolved.

## Shared event contract

Both direct writers run under `actor_gameplay.construction_production_domain`, target `gameplay:construction_production:{facility_ref}`, use project visibility and advance one facility revision. Both use the governed contract `inf:construction-public-project-step-completion@1`, project-scoped receipts and `ConstructionProductionProjector` replay. The shared event literal therefore has a stable runtime owner, stream family and projection boundary.

## Writer A: package-selected bounded project budget

`ConstructionProductionAuthority.settle_bounded_project_budget_project_step` consumes an Organization `work_order_fulfilled` event with organization-summary visibility, resolves exactly one active package binding for `capability:bounded-project-budget@1`, and emits the package-selected `source_project_step_ref`. Its payload carries `family_ref=bounded_project_budget@1`, source work-order, accepted/evidence/schedule references, package revision, content digest, declaration and binding identity. Economy budget commitment, reservation, consumption and close readers branch on this family and require this event as their source activity.

## Writer B: fixed public workshop step

`ConstructionProductionAuthority.record_public_project_step_completion` consumes the exact Organization work order `work-order:public-project:workshop-bench@1`, requires the fixed `project-step:public-project:workshop-bench@1`, and emits the same event literal without the bounded-budget family binding. Its source provenance is still organization work-order fulfillment, but its fixed step identity and downstream public-project execution path are distinct. Economy readers treat this event as the non-family activity branch where applicable.

## Ruling required

The current source and registry evidence does not establish whether the two writers are one canonical fact with contract/family-specific provenance, or two facts that require distinct event identities and migration reads. Selecting either option would change the owner-input canonical mapping and downstream Economy source predicates. The row therefore remains unresolved. No FactType, primitive, EventSchema, stream identity beyond the shared runtime stream, or producer capability was inferred.

Focused Construction and public-project budget integration tests returned `49 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-public-project-step-conflict-tests-20261213-01/pytest.log`.
