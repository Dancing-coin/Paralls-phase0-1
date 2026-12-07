# M5-5 diagnostic deduplication plan

## Authority and bounded scope

Baseline is cb47f33dfe573b327137e2da6de9470f5f4269bc. Formal authority is the read-only Architecture v2 validator specification, 05-规则包/03-校验器规则.md section 4.2. Standing thread A authorization covers the existing load_pack rejection collector. The observable contract requires at most one diagnostic for each (code, target), including diagnostics at different source locations. Distinct codes and distinct targets must survive.

A chooses the first diagnostic under the existing file/line/code/target ordering as the retained source. This gives callers a deterministic actionable location while preserving ordering for unaffected issues. FactTypeRegistry.compile already deduplicates by code/target. Its source-choice policy remains outside this loader unit. Phase-priority sorting, dependency folding, structured reports and the 200-item cap remain separate work.

## Architecture diagram

```mermaid
flowchart LR
  P[Existing external rule packs] --> L[Existing A-owned loader]
  L --> C[Existing diagnostic collection]
  C --> D[Planned code and target deduplication]
  D --> R[Existing RegistrationRejected interface]
  F[Deferred phase sorting and report format]
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant Caller
  participant Loader as Existing load_pack
  participant Collector as A rejection collector
  Caller->>Loader: Load actual pack and pinned parents
  Loader->>Collector: Independently collected violations
  Collector->>Collector: Planned existing-order sort and code/target dedup
  Collector-->>Caller: Existing rejection with retained source locations
```

## Data-flow diagram

```mermaid
flowchart LR
  Y[Untrusted YAML and parent declarations] --> V[Existing parser and semantic boundary]
  V --> I[Existing immutable Violation values]
  I --> O[Planned deterministic unique diagnostics]
  O --> E[Existing caller-owned exception]
  T[Trusted handlers remain unevaluated]
```

## Task 1

Owned paths are backend/app/gameplay/rule_pack_validator.py, new backend/tests/test_rule_pack_diagnostic_dedup.py, this plan, adjacent evidence, a unit selection manifest, board, handoff and daily. No existing assertion or persisted event contract needs alteration.

- [x] Add real-pack regressions for repeated forbidden YAML features and repeated authority overrides across two pinned parents. Add controls retaining distinct codes and targets. Repeated loads must retain the same diagnostics and accurate source.
- [x] Verify expected RED using Python 3.12.2, checkout app import and F-drive temporary paths before each pytest invocation.
- [x] Implement the existing rejection collector correction and run the focused validator/registry suite. Register the new selection nodes and inspect the caller inventory and exact diff.
- [x] Commit explicit source paths. Verify that exact source with all registered selections and frozen five, full backend and Harness all serially. Attribute failures with bounded parent comparisons where required.
- [x] Record source SHA, commands, raw outcomes, U1-U11, rollback evidence and remaining work. Run documentation/P-1/staged-path checks, then commit evidence and push only A.

## Execution ledger

Real-pack RED reproduced five duplicate diagnostic failures. The corrected six-file focused suite reports 192 passed, 2 warnings in 7.44s. Exact committed-source gates remain pending. Source retention policy is an A decision under standing authorization. B Morale acceptance remains separately reported evidence and is not rerun by this diagnostic unit.
