# M5-5 Resolver purity and impact-cycle audit

Date: 2026-12-12  
A branch: `thread-a/ownership-bond-followup-20261121`  
A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: static audit of the mixed A worktree. No runtime or tests changed in this audit.

## Resolver purity

The formal Resolver contract says evaluation is a pure function of frozen revision inputs and versioned parameters. It forbids external state, event-store access, Owner calls, and side effects. The formal validator catalog defines `resolver_not_pure` for declared IO, clock access, or unseeded randomness. The contract also requires a registration rejection when a Resolver accesses system time.

The current model compiler accepts a `handlers: Mapping[str, Callable]`. `FactTypeRegistry.Model.handler` is an arbitrary callable with signature `Callable[[RestrictedInputs, Mapping[str, Any]], Any]`. The compiler resolves a handler from that mapping and stores the callable. The callable receives restricted inputs and parameters, but the registry does not retain or enforce a capability declaration for the implementation. A callable can still use imported functions, module globals, or a closure.

Static source locations:

- `backend/app/gameplay/fact_type_registry.py:339-349` defines `Model` and its callable handler.
- `backend/app/gameplay/fact_type_registry.py:416` accepts the handler mapping.
- `backend/app/gameplay/fact_type_registry.py:674-694` resolves and stores the handler after determinism-field checks.
- `backend/app/gameplay/rule_pack_validator.py:672-683` validates the model declaration's input/output schemas, deterministic policy, reads, writes, and layers.
- `rg -n "resolver_not_pure" backend/app backend/tests` returned no matches.
- Formal contracts are `docs/architecture-v2/06-模型与结算/01-Resolver合同.md` §§1, 6, 8, 9 and `docs/architecture-v2/05-规则包/03-校验器规则.md` §2. These documents are read-only in the external documentation repository.

The registry checks declared determinism fields. That check does not establish that the registered Python implementation avoids time, IO, ambient mutable state, or unseeded randomness.

### Decision required

| Option | Contract | Cost and limit |
|---|---|---|
| A. Code-owned capability registry | Register Resolver implementations through a code-owned type that records the allowed input capabilities and purity review. Reject package declarations of side effects with `resolver_not_pure`. Verify the implementation against fixed vectors and a source audit. | Uses the existing trusted-code Resolver model. Registration metadata and code review form the trust boundary. This is not an OS sandbox. |
| B. Package-declared effects only | Add a data field for declared side effects and reject nonempty declarations. | Directly implements the catalog's “declared side effects” rule, but does not establish that a Python handler has no undeclared side effects. It does not meet the pure-function contract by itself. |
| C. Isolated execution | Run code Resolvers behind a restricted process or equivalent capability sandbox and reject unavailable effects. | Strongest runtime boundary. Adds deployment/runtime and serialization work, with performance and operations costs. |

Recommendation: Option A for the current trusted-code registration architecture. Keep the limitation explicit. Option B alone is insufficient to establish Resolver purity. Option C is a larger runtime change and is not required by the present code boundary unless the project wants runtime isolation as the enforcement mechanism.

## Impact-profile cycle

The formal catalog defines `impact_profile_cycle` as a cycle in layer order. The active `impact_profiles` format has a flat ordered list whose layer keys are exactly `order`, `fact_type`, and `resolver`. It contains no dependency edges or nested profile references. `_impact_violations` checks that layer orders and FactType resolution orders are strictly ascending. It has no graph traversal and `rg -n "impact_profile_cycle" backend/app backend/tests` returned no matches.

The manifest separately has `resolve_order.before` edges. `FactTypeRegistry.compile` performs a topological sort and reports `facttype_resolution_order_cycle`. This is a different registration rule and does not produce `impact_profile_cycle` for an impact profile.

Static source locations:

- `backend/app/gameplay/rule_pack_validator.py:185-246` validates the flat impact layer sequence and order consistency.
- `backend/app/gameplay/rule_pack_validator.py:672-683` accepts model `reads` and `writes_fact_types` as declared lists.
- `backend/app/gameplay/fact_type_registry.py:667-670` checks FactType `resolve_order` graph cycles with `facttype_resolution_order_cycle`.
- Formal catalog is `docs/architecture-v2/05-规则包/03-校验器规则.md` §2.

### Decision required

| Option | Cycle graph | Cost and limit |
|---|---|---|
| A. Derive edges from Resolver declarations | Within one profile, a layer that reads another layer's output depends on that output layer. Build the graph from `Model.reads` and `writes_fact_types`, then reject cycles with `impact_profile_cycle`. | Reuses existing declarations and avoids adding Pack fields. Exact-pattern matching and self-read behavior must be defined in tests. |
| B. Add explicit dependencies | Add `depends_on` layer references to each impact-profile layer, validate references and detect cycles. | Makes the graph explicit. Requires a versioned package-schema change and package migration while preserving v1 list semantics. |
| C. Keep the ordered list only | Treat `impact_profile_cycle` as inapplicable to the current format and rely on sorted unique orders plus the separate FactType DAG check. | Avoids new semantics but leaves the formal catalog code without a corresponding testable case. |

Recommendation: Option A. Resolver `reads` and `writes_fact_types` already declare the relevant relationships. The implementation should count only cross-layer dependencies, so a resolver reading its own current FactType does not create a profile cycle. Preserve `facttype_resolution_order_cycle` for the independent manifest graph.

## Status

- **Static verified:** current handler registration and impact-layer validation points, formal rule wording, and the distinct FactType graph-cycle error path.
- **Not implemented or tested:** `resolver_not_pure`, `impact_profile_cycle`, and any new capability or dependency contract.
- **Project-lead input pending:** choose Resolver purity enforcement and impact-profile dependency semantics from the options above. No tests were run for this static audit.
- **No code, tests, package hashes, external documentation, refs, commits, pushes, or merges changed.**

## Ruling and implementation follow-up

The project lead adopted both recommendations in this audit. A implemented the code-owned Resolver capability registry and derives impact-profile dependencies from Resolver read patterns and layer FactType outputs.

- `ResolverCapabilityRegistration` records the reviewed status and the only allowed inputs, `restricted_inputs` and `versioned_params`. The default registry contains the seven current production Resolver refs used by Credential, Facility impact, Presence, Morale, and Information. Trusted code callers may provide an explicit registry when compiling an additional Resolver. A Pack cannot add registry entries.
- Model declarations may include an optional `effects` list. Any declared effect, an unreviewed implementation ref, or a registry entry with different capabilities returns `resolver_not_pure`. The capability registry is an auditable trust boundary for registered Python code, not an OS sandbox. The registered handlers still require code review for ambient IO, clock access, mutable globals, and randomness.
- Impact profile validation creates dependency edges where one layer's Resolver reads a FactType pattern overlapping another layer's output. It rejects graph cycles as `impact_profile_cycle`; a layer reading its own FactType does not create an edge. The independent `resolve_order` graph retains `facttype_resolution_order_cycle`.
- Three regression tests were observed failing before implementation and passing afterward. The RulePack validator file returned `166 passed, 2 warnings`. The final focused combination returned `269 passed, 6 warnings` across RulePack, M6-5, package migration, Credential reference chain, Owner declaration, and Bond read/session/WebSocket coverage. The M5-5 FactType frozen selection returned `selected=44 problems=0 improvements=0`.
- Raw output: `F:/paralls-verification/thread-a/m55-purity-cycle-red-20261212-02/pytest.log`, `F:/paralls-verification/thread-a/m55-purity-cycle-green-20261212-01/pytest.log`, `F:/paralls-verification/thread-a/m55-purity-cycle-combined-final-20261212-01/pytest.log`, and `F:/paralls-verification/thread-a/m55-purity-cycle-selection-rerun-20261212-01/`.
- After the updated evidence and H-A-832 records, Harness `docs` passed all six checks with cleanup passed and exit `0`; run ID `150d8fca939b452d96ed57792aac8355`. Export: `F:/paralls-verification/thread-a/m55-purity-docs-final-20261212-01/`; CLI log: `F:/paralls-verification/thread-a/m55-purity-docs-final-20261212-01-cli.log`.
- Harness `all` run `7083259c042f453bb5a873d1b03478f3` passed docs, boundaries, drift, backend-contract, and godot-project. It stopped at `character-agent-execution` with `blocked/environment` because no Godot executable was configured or found; all subsequent profiles were not executed. Cleanup passed. Raw report and CLI log: `F:/paralls-verification/thread-a/m55-purity-harness-all-20261212-01/harness-run-report.json` and `F:/paralls-verification/thread-a/m55-purity-harness-all-20261212-01-cli.log`. No Godot installation was found in PATH, `GODOT_EXE`, or standard Program Files locations.
- The first broad focused command exposed two stale test parent-pack fixtures that supplied Facility 1.0.1 while the active Morale/Presence package pins Facility 1.0.2. The tests now supply both parent versions. The corrected focused combination passed. This was a fixture-resolution issue, not a runtime failure.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` under the A worktree, and pytest temporary/output paths under F. Verification is for the mixed A worktree only. Full backend, Harness `all`, clean checkout, integration, production deployment, and M8 remain unverified.

The separate A-owned Bond WebSocket route required no additional code. Fresh verification in the same focused combination covers its private subject/target read, outsider denial, session binding, historical reads, and durable reopen. `backend/app/main.py` is A-owned under the current unified-thread rule.
