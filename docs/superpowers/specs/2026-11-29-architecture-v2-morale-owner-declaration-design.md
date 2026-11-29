# Architecture v2 Morale Owner Declaration Design

Date: 2026-11-29
Status: Approved for execution by the thread's standing full-authorization instruction.

## Intent

Implement the formal L3 Owner declaration contract for the Morale subdomain so the existing Morale Resolver, FactType, and command are checked as one authority declaration. The formal Owner definition classifies Morale / Formation as stewarded, then allows a subdomain with its own Resolver to become native. Morale therefore registers as a native subdomain while Formation remains outside this increment.

## Goals

- Compile immutable Owner declarations with the existing FactType and Resolver registry.
- Declare the required fields `owner_id`, `kind`, `domain`, `writes`, `denies`, `invariants`, `commands`, `resolvers`, `reads`, `default_scope`, and `host`.
- Validate the Morale declaration against the loaded rule pack's facts, code Resolver, and command catalog.
- Reject overlapping declared Owner write patterns and mismatches between declared authority and package content.
- Preserve existing package behavior for Owner IDs that do not yet have an L3 declaration.

## Boundaries

- No persisted event names, payloads, FactType identities, visibility values, Resolver behavior, command behavior, or storage APIs change.
- `Credential` remains a legacy package identifier in the existing ID allowlist and receives no inferred Owner declaration.
- Invariant values remain opaque stable references. This design uses the existing `MORALE_D8_NARROW@1` reference and creates no invariant-expression grammar.
- Morale `reads` record the current logical roster and LifeState FactType patterns. Their source event streams remain owned by their existing domains.
- Other Owner declarations and completion of M1-3 U1-U11 remain outside this increment.

## Approaches

1. **Code-side Owner registry compiled with rule packs.** Store native Owner declarations next to the registered Owner IDs. Pass the declarations through `FactTypeRegistry.compile` and validate each declared Owner against the package content. This matches Morale's existing code Resolver and preserves incremental migration.
2. **Package-only declaration files.** Add Owner declarations to YAML packages. This places a native Owner's authority metadata in the managed-data surface and makes overlap checks dependent on which packages happen to load together.
3. **Keep the current allowlist.** Continue checking only Owner IDs and record Morale's fields in evidence. This leaves the formal L3 declaration unverifiable.

Approach 1 is selected. It gives native authority metadata one code registration point and uses the existing package compiler to check concrete FactTypes, models, and commands. Undeclared legacy Owners remain compatible until their own migration.

## Declaration Values

The first declaration is the native Morale D8 subdomain of the broader Morale / Formation stewarded Owner. The formal Owner definition allows a stewarded Owner's Resolver-bearing subdomain to become native, so this declaration does not reclassify Formation. It has `kind: native`, `domain: morale`, `writes: [fact:unit:*:morale]`, explicit neighboring-domain `denies`, invariant reference `MORALE_D8_NARROW@1`, command `morale.refold`, Resolver `morale_refold@1`, reads `fact:organization:*:roster` and `fact:character:*:lifestate`, default scope `garrison`, and host `paralls`.

FactType patterns use four colon-delimited segments. A `*` matches one complete segment. Native declarations require at least one Resolver. Each declared fact and model write must agree with the declaration. Every command handled by a declared Owner in the loaded package must be listed and must resolve back to that Owner. Declared write patterns cannot overlap another declared Owner's write patterns or match a FactType owned by another Owner.

## Architecture Diagram

```mermaid
flowchart LR
  subgraph Current[Current implementation]
    IDs[Registered Owner ID allowlist]
    Pack[Rule pack facts, models, commands]
    Compiler[FactTypeRegistry compiler]
    IDs --> Compiler
    Pack --> Compiler
  end
  subgraph Planned[This increment]
    Declaration[Morale native Owner declaration]
    Validator[Owner declaration validation]
    Declaration --> Validator
    Pack --> Validator
    Validator --> Compiler
  end
  subgraph Deferred[Deferred]
    OtherOwners[Declarations for other Owners]
    GlobalOwners[Full migration of all Owner IDs]
  end
```

## Sequence Diagram

```mermaid
sequenceDiagram
  participant Loader as RulePack loader
  participant Registry as Owner declaration registry
  participant Compiler as FactTypeRegistry compiler
  participant Pack as Loaded Morale package
  Loader->>Registry: resolve registered Morale declaration
  Loader->>Compiler: compile facts, models, commands, declarations
  Compiler->>Compiler: validate fields, writes, Resolver, commands, overlaps
  Compiler-->>Loader: compiled registry or deterministic violations
  Loader-->>Pack: publish package only after successful compilation
```

## Data Flow Diagram

```mermaid
flowchart TD
  Owner[Morale declaration] --> Normalize[Immutable declaration value]
  Facts[Package FactTypes] --> Validate[Owner contract validation]
  Models[Code Resolver model] --> Validate
  Commands[Command catalog] --> Validate
  Patterns[reads and writes FactType patterns] --> Validate
  Validate -->|valid| Registry[Compiled Owner, FactType, and Resolver registry]
  Validate -->|invalid| Reject[RegistrationRejected, no package publication]
  Registry --> Runtime[Existing Morale runtime consumes the registered contract]
  Deferred[Other Owner declarations and runtime migration] -. future .-> Registry
```

## Acceptance

- The Morale declaration exposes all formal L3 fields as immutable data.
- Loading the current Morale package compiles the declaration and verifies its FactType write set, Resolver ownership/write set, command ownership, and explicit authority patterns.
- Invalid native/stewarded Resolver combinations, malformed fields, mismatched writes or commands, and overlapping declared write patterns are rejected deterministically.
- Existing packages without declarations continue to load under current compatibility rules.
- The Morale selection and frozen five selections report no new differences.
- Evidence distinguishes this Owner contract increment from full M1-3 completion.
