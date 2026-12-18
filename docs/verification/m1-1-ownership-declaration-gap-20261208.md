# M1-1 Ownership declaration and FactType gap

## 2026-12-08 update at `794a83a0`

- Ownership's existing v1 event types are now registered in the production EventSchema factory. The exact commit passed the schema-registry tests (`17 passed, 1 warning`), the frozen Ownership selection (`24/0/0`), and frozen shared-replay (`990/0/0`). Evidence is in `m1-1-ownership-event-schema-factory-20261208.md`.
- The event types resolve to the `ownership` graph domain. Actual graph projection delivery remains unverified, and this change does not create the missing Owner declaration, Bond FactType, or production Ownership rule pack.
- The formal Owner document keeps Ownership classified as stewarded and allows native subdomains. The next declaration step will preserve that top-level classification and make the resolver-bearing subdomain explicit. Bond identity/scope and consumer visibility still require evidence from the actual command and read paths.

## Scope and source state

This is a static contract comparison for M1-1 at A code commit `5b0b54cfbeaa06557aecdb2803a71e7bc87caed0`. It does not change the read-only Architecture v2 documentation repository.

## Formal contract

- `04-Owner/01-Owner定义.md:17-20,50,61-77` classifies `Ownership / Property` as `stewarded`. The same document defines stewarded Owners as having a FactType declaration and rule pack with no Owner runtime. It allows a stewarded Owner to grow a Resolver-bearing native subdomain.
- `02-原语/02-六原语规格.md:197-210,238-254` defines the Bond primitive, five Bond types, immutable attributes, and lifecycle operations. `04-Owner/02-跨事实不变式.md:193-200` assigns transfer authorization and distinct-right coexistence to Ownership.
- `03-事实类型/04-FactType完整schema.md:16-20,56-83` requires every fact to have a stable `fact:<domain>:<scope>:<name>` identity, an Owner, and a Bond `bond_types` declaration.

## Current implementation evidence

- `backend/app/gameplay/ownership_runtime.py:431-433` defines `OwnershipAuthorityService` with the principal `actor_gameplay.ownership_domain`.
- `ownership_runtime.py:598,707,755,939` implements grant, revoke, transfer, and supersede operations. Their events use the Owner stream `gameplay:ownership` (`:1156-1167`).
- The same runtime has additional municipal-certificate admission and transfer rules (`:449,465,499,554,1202-1328,1363-1381`). This is a domain-specific resolver-shaped subdomain within the current service.
- `REGISTERED_OWNER_DECLARATIONS` in `backend/app/gameplay/fact_type_registry.py:66-83` registers Morale only. The current `packs/credential_reference/fact_types/credential_link.yaml:1-4` declares a Credential-owned fact under Ownership, but it does not declare an Ownership Bond FactType, Bond scope identity, Bond types, or Ownership rule pack.
- `credential_reference/models/credential_command.yaml:6` consumes the runtime projection references `ownership.rights@1` and `ownership.bonds@1`. These are resolver inputs, not registered FactType IDs in `REGISTERED_OWNER_DECLARATIONS` or the package fact registry.

## Unresolved contract decision

The code currently combines generic Bond lifecycle mechanics and a municipal-certificate-specific subdomain under one Ownership runtime principal. The formal document classifies Ownership as stewarded while permitting native subdomains, but the current `OwnerDeclaration` representation contains one classification per Owner. No source in the read-only spec/plan tree or A coordination records declares which current implementation shape is accepted as the formal deviation.

Two coherent treatments are available for closing U1/U2/U8:

1. Keep Ownership stewarded for general Bond facts and represent the municipal-certificate resolver as a native subdomain. This best matches the formal Owner definition, but needs a registered way to express a native subdomain under an existing Owner and a FactType stream/scope contract for Bond facts.
2. Classify the registered Ownership implementation as native because its current certificate rules are code resolvers, then document the classification and ensure the registered write set, denies, invariants, commands, resolvers, reads, scope, and host match the shipped code. This changes the formal table's current stewarded classification for the Owner implementation.

Do not create a Bond FactType spec by guessing its scope identity from the global `gameplay:ownership` event stream. Do not use the Credential FactType as the missing Bond declaration. Until one treatment is recorded, U1/U2/U8 remain open. A runtime/test-only workaround cannot close these declaration requirements.

## Verification level

All paths and line references above are static. No tests ran for this audit. The related dynamic lifecycle, replay and shared-builder evidence is in `docs/verification/m1-1-bond-current-tip-u5-20261208.md`.
