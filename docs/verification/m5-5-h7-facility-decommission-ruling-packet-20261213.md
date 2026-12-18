# M5-5 H7 Facility decommission semantic ruling packet

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_decommissioned`.  
Status: ruling required. The owner-input row remains `contract-only` and unresolved.

## Shared event contract

Both direct writers run under `actor_gameplay.construction_production_domain`, target `gameplay:construction_production:{facility_ref}`, use project visibility and advance the facility lifecycle to `decommissioned`. Both are replayed by `ConstructionProductionProjector` and covered by the existing `facility_decommissioned` EventSchema declaration.

## Writer A: generic facility lifecycle transition

`ConstructionProductionAuthority.settle_facility_lifecycle_transition` resolves one active Pack binding for `facility_lifecycle_transition@1` from the facility kind. It validates the project-visible acquisition source, package binding, current lifecycle and facility revision, absence of active runs, and emits the generic family payload with package revision, content digest, declaration and descriptor identity. Its governed catalog row is `inf:construction-facility-lifecycle-transition@1`.

## Writer B: reinforced-mill decommission

`ConstructionProductionAuthority.decommission_reinforced_mill` admits the fixed industrial-facilities v3 package, descriptor, capability, declaration digest and mill-reinforcement provenance. It requires project-visible acquisition and mill-to-mill-reinforced transformation events, the reinforced-mill facility state, no active run, current revisions and the dedicated governed contract `inf:construction-facility-mill-decommission@1`. Its payload uses the specialized decommission package and reinforcement pins.

## Ruling required

The runtime shares an event literal, owner, stream family, projection boundary and terminal lifecycle outcome, but the two writers have different package/family contracts, admission predicates and source provenance. Current H7 registry evidence does not establish whether this is one canonical lifecycle fact with contract-specific provenance or two facts requiring distinct event identities and migration reads. The row therefore remains unresolved. No canonical Pack FactType, primitive or producer capability was inferred from the schema and contract evidence.

Focused facility lifecycle, reinforced-mill decommission and governed-descriptor tests returned `49 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-decommission-conflict-tests-20261213-08/pytest.log`.
