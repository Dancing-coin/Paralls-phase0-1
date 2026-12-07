# M5-5 independent registry diagnostics implementation plan

> Use superpowers:executing-plans and test-driven-development for this single task.

## Contract and scope

Formal authority is the read-only documentation repository migration spec and plan dated 2026-11-22, M5-5, and architecture-v2/05-规则包/03-校验器规则.md sections 4.2 and 4.5. Baseline is e2e482f5f3c6e43e5e3c2ab7294f9cb4a6238389. Standing autonomous authorization covers this A-owned loader correction.

The parsed pack already has structurally validated declarations. load_pack currently skips FactTypeRegistry.compile when an independent event-schema, command or hash diagnostic exists. Collect registry diagnostics as well, then reject the whole pack through the existing RegistrationRejected path. Resolver handlers remain unevaluated during loading. Existing public interfaces and rejection codes apply.

Implementation choice by A is to invoke the existing registry compiler after parsed-source validation regardless of accumulated independent diagnostics. Existing rejection, parser and downstream dependency gates retain their roles. A second compiler, report format or exception type would add an interface without a consumer for this unit. The full structured-report, dependency suppression and 200-item truncation requirements remain separate M5-5 work.

## Architecture diagram

```mermaid
flowchart LR
  P[Existing parsed and shape-checked pack] --> L[A-owned loader]
  L --> E[Existing schema and hash checks]
  L --> R[Implemented independent registry compilation]
  E --> C[Existing diagnostic collector]
  R --> C
  C --> X[Existing atomic rejection]
  C --> V[Existing successful load when no violations]
  D[Deferred full structured report]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Pack caller
  participant L as A loader
  participant R as FactType registry
  C->>L: load_pack with registered handlers
  L->>L: Parse and validate source structure
  L->>L: Collect schema and hash diagnostics
  L->>R: Implemented independent compile
  R-->>L: Registry or registry violations
  L-->>C: Existing rejection with collected diagnostics
```

## Data-flow diagram

```mermaid
flowchart LR
  Y[External YAML files] --> P[Existing source validation boundary]
  H[Trusted handler references] --> R[Implemented registry compilation]
  P --> R
  P --> E[Existing reference and hash validation]
  R --> I[Existing immutable diagnostic records]
  E --> I
  I --> O[Existing caller-owned exception]
  N[Handler execution remains a separate evaluation operation]
```

## Review focus

- Invalid source structure must still fail before semantic compilation.
- Independent schema and hash failures must include identity and missing-handler diagnostics.
- Same-target and different-target errors must retain accurate source locations and deterministic ordering.
- Valid registry compilation in a rejected pack must keep handlers unevaluated.
- Accepted packs must retain their existing registry, evaluation and content hash behavior.

### Task 1 independent registry diagnostics

Files are backend/app/gameplay/rule_pack_validator.py, backend/app/gameplay/fact_type_registry.py, new backend/tests/test_rule_pack_independent_diagnostics.py, docs/verification/selection/m5-5-independent-diagnostics.json, this plan, adjacent evidence, board, handoff and daily. Public consumed and produced interface remains load_pack and RegistrationRejected. Scope is A-owned and changes no persistent event or test assertion.

- [x] Add four parametrized normal-load tests combining schema/hash errors with missing identity/handler diagnostics, plus a rejected valid-registry control and parser-boundary control.
- [x] Run new tests with Python 3.12.2 and checkout-specific app import, F-drive temp, and preserve expected RED output.
- [x] Remove the unrelated-issues gate around registry compilation using the existing exception collector.
- [x] Run new tests and existing registry/pack tests, register eight selection nodes, inspect all callers and exact diff, then commit explicit source paths.
- [x] Verify exact committed source with focused tests, all registered selections, frozen five selections, full backend and Harness all serially. Record failures and attribute any changed failures before publication.
- [x] Record U1-U11, remaining report work, commands, source SHA and evidence paths. Documentation/P-1/staged-path checks and A-only publication are recorded by the external delivery receipt.

## Execution ledger

Task 1 implementation and exact-source verification have completed. Pre-flight has no shared task interfaces. Source 0e2a1ca6 has focused 187 passed and 152 zero-difference comparisons. Full backend and Harness fail with bounded direct-parent attribution. Source rollback and reapplication restore exact trees and pass 179/187 focused nodes. Adjacent evidence records commands and U1-U11. Evidence publication remains tracked by the final external delivery receipt.

Ruling: compile independently after source shape validation, while preserving a previously reported EventSchema dependency rejection when registry index construction raises EventSchemaRegistryError. The original schema-only regression must remain RegistrationRejected. Unexpected schema exceptions without a prior schema diagnostic propagate. The initial unconditional-compile attempt produced 1 failed / 184 passed and is not a delivery. Corrected focused result is 185 passed / 2 warnings. No existing assertions changed.

Development raw logs live at F:/paralls-verification/thread-a/m55-independent-diagnostics-tdd-20261207-01/. Expected RED was 4 failed / 2 passed / 2 warnings.

Ruling: fresh review found list/dict event-schema references reached the constructor hash index before reference resolution. Two real-pack RED nodes reproduced TypeError. Resolve the existing reference before indexing, keeping the established EventSchemaRegistryError dependency path. The shared FactType registry is A-owned. Review fix GREEN is 187 passed / 2 warnings. Existing assertions remain unchanged. Fresh final static review reports no remaining important finding.

Documentation checks report 4 passed. Automatic approval rejected the current-unit cleanup command with blocked by policy before execution. All eight scoped temporary paths remain on F, with their existence recorded in cleanup.json. Publication result is recorded separately in external delivery.json.
