# M5-5 H7 Facility transformation semantic ruling packet

Date: 2026-12-13  
Scope: `gameplay.construction_production.facility_transformed`.  
Status: ruling required. The owner-input row remains `contract-only` and unresolved.

## Shared event contract

The package-declared transform, identity-upgrade, mill-reinforcement and bakery-reinforcement paths run under `actor_gameplay.construction_production_domain`, target `gameplay:construction_production:{facility_ref}`, use project visibility, and advance one facility revision. `ConstructionProductionProjector` rebuilds all of them through the shared `facility_transformed` branch. The governed catalog binds the event literal to separate settlement contracts for package transform, bakery reinforcement and mill reinforcement.

## Writer variants

`transform_facility_from_package` admits the industrial-facilities v1 oven-to-kiln package and fixed descriptor. `settle_facility_identity_upgrade` resolves typed facility identity-upgrade content from an active package and supports multiple admitted target kinds through one adapter. `reinforce_mill_from_package` admits the industrial-facilities v2 mill-to-mill-reinforced package and descriptor. `reinforce_bakery_facility` emits bakery-to-bakery-reinforced using its own policy and source predicates. Each path carries distinct package revision, content/declaration digest, descriptor, capability or family metadata and target-kind constraints.

## Ruling required

The shared event literal has stable runtime owner, stream and projection boundaries, but its writers encode materially different transformation contracts and source identities. Current H7 evidence does not establish whether this is one canonical transformation fact with typed provenance or several facts requiring distinct event identities and migration reads. The row therefore remains unresolved. No canonical Pack FactType, primitive or producer capability was inferred from the shared EventSchema or governed contracts.

Focused package-transform, identity-upgrade, mill-reinforcement, bakery-reinforcement and governed-catalog tests returned `71 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-facility-transform-conflict-tests-20261213-14/pytest.log`.
