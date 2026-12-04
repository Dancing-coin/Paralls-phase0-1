# M6-5 Versioned Facility Gate Content

**Status:** Approved content values, implementation design selected under the thread's continuing authorization.

## Intent

Make the selected `gate-03` values the first formal, versioned Facility content while keeping previously published package identities and hashes readable. The values are integrity and layer durability bounds `0–100`, initial value `100`, integrity breach enter/exit thresholds `40/45`, and `impact_kind:battering-ram@1` delta `-20`.

## Scope

- Publish `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3`. Preserve Facility `1.0.0` and Morale/Presence `1.0.2` unchanged.
- Keep pool bounds, initial values, and hysteresis in the existing Pool declarations. Add a typed Facility Gate content declaration for the three pool references and impact deltas.
- Resolve the package archive before constructing the Facility integrity and layered authorities. Derive authority settings from the loaded package content.
- Keep `impact_profile` for pipeline routing. It does not carry numeric impact resolution.
- Remove `SIEGE_FACILITY_GATE_PROFILES_JSON` as a runtime source so deployment content is pinned by package identity and trusted content hash.

## Approaches

1. Keep numeric values in deployment environment JSON. This preserves current assembly but leaves scenario values outside the package identity and content hash.
2. Put numeric resolution in the existing `impact_profile`. This conflicts with its registered routing role.
3. Store numeric values in a versioned Facility package declaration and compose the profile from its gate declaration plus existing Pool definitions. This keeps authority under the Production/Facility Owner and lets the existing package archive pin the inputs. Use this approach.

## Constraints and acceptance

- The new declaration accepts only known gate fields, references existing same-gate Pool definitions, and requires finite negative impact deltas keyed by versioned impact-kind references.
- The formal `gate-03` values load from the new package version and produce the integrity and layered Facility authorities.
- Old package versions retain their identity and content hash. New combined content pins Facility `1.0.1`.
- Missing or invalid package content prevents production Gate authority construction. No implicit numeric fallback is introduced.
- Existing persisted events, fact types, and event schemas remain unchanged.
- Verify loader rejection paths, package inheritance and archive hashes, startup composition, Gate initialization, signed impact settlement, and focused regressions. Deployment to a target world, live Unreal transport, full siege, full backend and Harness `all` remain outside this unit.

## Architecture

```mermaid
flowchart LR
  subgraph Current[Current implementation before this change]
    E[Environment profile JSON] --> A[Facility authorities]
    P[Rule package archive] --> R[Morale and Presence runtime]
  end
  subgraph Planned[Planned implementation]
    V[Versioned Facility package] --> L[Package loader and archive hash pin]
    L --> C[Gate profile composition]
    C --> A2[Facility integrity and layered authorities]
  end
  D[Deferred: deployment target and Unreal transport] -.-> L
```

```mermaid
sequenceDiagram
  participant Boot as Runtime startup
  participant Archive as Package archive
  participant Pack as Loaded Morale/Presence pack
  participant Compose as Gate profile composer
  participant Facility as Facility authorities
  Boot->>Archive: load declared package directories and trusted hashes
  Archive->>Pack: resolve selected package with Facility 1.0.1 parent
  Boot->>Compose: read Pool bounds, initial values, hysteresis, impact deltas
  Compose-->>Boot: validated Gate profile
  Boot->>Facility: construct and initialize Gate authorities
```

```mermaid
flowchart TD
  Inputs[Package identity and trusted hash] --> Loader[Manifest and content validation]
  Pools[Gate Pool definitions] --> Composer[Gate profile composer]
  Gate[Facility Gate impact declaration] --> Composer
  Loader --> Composer
  Composer --> Profiles[Validated runtime Gate profile]
  Profiles --> Writer[Production/Facility Owner writes]
  Writer --> Events[Existing Pool events and revisions]
  Deferred[Deployment target verification] -. not part of this unit .-> Writer
```

## Decisions left to implementation

Use the existing package parent inheritance and `FacilityGateProfileSettings` value validation. Keep the config model as an internal typed value object while removing environment-based application assembly. Do not alter `main` or external documentation repositories beyond the A-worktree runtime wiring and coordination evidence.
