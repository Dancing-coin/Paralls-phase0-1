# M5-5 current A-worktree validator coverage and invariant cutover

## Scope and baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- Worktree HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
- Worktree contains uncommitted changes. Results below are mixed-worktree results, not commit or integration verification.
- Formal references: `docs/superpowers/plans/2026-11-22-architecture-v2-migration.md` M5-5; `docs/architecture-v2/05-规则包/03-校验器规则.md` §§2–4; `docs/architecture-v2/03-事实类型/04-FactType完整schema.md` §6.
- Python `3.12.2`; SQLite `3.43.1`; `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`; `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Raw evidence: `F:/paralls-verification/thread-a/m5-5-current-a-worktree-20261212-01/`.

## Current verification

The seven registered M5-5 selections were replayed serially with `docs/verification/absorb-main-3bf3418e/compare_selection.py` against the A worktree. They returned:

| Selection | Result |
|---|---:|
| `m5-5-facttype-refold.json` | `38/0/0` |
| `m5-5-independent-diagnostics.json` | `8/0/0` |
| `m5-5-diagnostic-dedup.json` | `5/0/0` |
| `m5-5-owner-declaration-rules.json` | `2/0/0` |
| `m5-5-principal-selector-registration.json` | `6/0/0` |
| `m5-5-process-kind.json` | `3/0/0` |
| `m5-5-temporal-effects.json` | `3/0/0` |

Total selected occurrences were 65, with zero problems and zero improvements. Original per-selection logs are in the corresponding subdirectories under the raw evidence root.

Current A-worktree replay/schema/Facility compensation focused tests returned `46 passed, 2 warnings`, exit `0`. The exact command was:

```text
F:/codex-temp/thread-a-python312/Scripts/python.exe -m pytest -q backend/tests/test_gameplay_event_replay.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_infra_construction_facility_repair.py
```

The raw log is `h11-h12-focused-pytest.log`. This covers the selected replay and compensation paths, not every event writer or repository-wide append path.

Current validator/Owner declaration/structured diagnostic tests returned `200 passed, 2 warnings`, exit `0`. The exact command was:

```text
F:/codex-temp/thread-a-python312/Scripts/python.exe -m pytest -q backend/tests/test_rule_pack_validator.py backend/tests/test_owner_declaration_registry.py backend/tests/test_rule_pack_structured_report.py backend/tests/test_rule_pack_independent_diagnostics.py backend/tests/test_rule_pack_diagnostic_order.py backend/tests/test_rule_pack_diagnostic_folding.py backend/tests/test_rule_pack_diagnostic_dedup.py
```

The raw log is `validator-focused-pytest.log`.

## Catalogue coverage matrix

| Formal rule | Current implementation evidence | Classification at this A worktree |
|---|---|---|
| H1 primitive count capped at six | Six code-registered primitive constant; package attempts to declare primitives are rejected by `_read_pack`; six-value registry test is in `test_rule_pack_validator.py` | Verified by registered tests and current selections |
| H2 FactType primitive required and recognized | `_read_pack` and `FactTypeRegistry.compile`; missing/unknown rejection tests and facttype selection | Verified by registered tests and current selections |
| H3 FactType visibility required | Registry rejects empty/missing visibility; selector syntax is checked separately | Verified by registered tests and current selections |
| H4 resolution order declared and valid | Registry builds the order graph and rejects missing/duplicate/gapped/cyclic or unknown edges; validator tests cover ordering | Verified by registered tests and current selections |
| H5 Resolver outputs declared | Resolver/model compilation checks write sets against registered FactTypes and declarations | Verified for registered package paths; external dynamic callers not enumerated here |
| H6 Resolver output Owner matches FactType Owner | `FactTypeRegistry.compile` compares registered model Owner and output FactType Owner; validator tests cover mismatch | Verified by registered tests |
| H7 only an L3 principal may submit a fact event | EventSchema, principal-bound ingress and route contracts exist at selected producers; no current evidence establishes that every persisted event append path enforces the principal invariant | Incomplete, requires append-boundary and producer-path closure |
| H8 Workflow/play pattern cannot declare writes | Workflow/play-pattern compiler rejects direct writes and validates referenced command structures; dedicated tests exist | Verified for registered pack loading |
| H9 packs cannot contain executable logic | YAML parser rejects executable keys and environment substitution; validator tests cover rejection | Verified for supported YAML pack-loading paths |
| H10 pipeline layers share the input revision vector | Pipeline compiler checks each layer's revision vector and scope constraints | Verified by registered pipeline tests |
| H11 replay uses event-carried schema versions | Replay uses event schema versions, registered upcasters, and rejects unsupported versions; current focused replay/schema suite passed | Verified for selected replay/schema-registry paths; not a complete domain-writer inventory |
| H12 compensation appends events and does not delete history | EventStore append/read APIs and Facility compensation path; current focused compensation and replay/schema suite passed | Verified for selected Facility compensation path; no repository-wide no-delete proof |
| FactType `invariant_refs` resolves and contains all built-ins | `FactType` model has no `invariant_refs`; loader/registry do not resolve the field; formal FactType schema requires all primitive invariants and rejects unknown/incomplete refs | Missing; cannot be enabled without a versioned compatibility plan |
| Resolver purity and determinism catalogue | Model shape requires declarations and deterministic ordering/seed fields, but no complete consumed capability attestation proves absence of runtime IO or side effects | Partial/static; declaration is not runtime purity proof |
| Impact-profile graph cycle rule | Current impact representation is a flat ordered layer list; resolver, FactType, Owner, host, and order checks exist, but the declared cycle case is not representable as a graph in this format | Not expressible in current representation |
| Structured diagnostics, default severity, and fail-closed load | The loader aggregates, folds, deduplicates and sorts violations, then rejects atomically; 200-entry behavior and report tests are recorded in prior M5-5 evidence | Previously verified; current seven selections do not independently cover the complete report contract |
| Full catalogue beyond H1–H12 | Rule-specific validation exists for impact, command, aggregation, binding, temporal effects, event schemas, visibility, owner declarations, package layering and migration references | Partial by catalogue; see prior audits. This run did not re-prove every catalogue code or every migration consumer |

### Complete formal rule-code status

This table follows each code in formal validator catalogue §2. Status describes current code. Current test evidence is limited to the listed selection sets and the two focused runs above; historical exact-tip evidence remains under its original source revision.

| Formal code | Current status | Evidence / limit |
|---|---|---|
| `primitive_count_exceeded` | Structurally prevented | Exactly six code-registered primitives; package primitive declarations rejected. |
| `primitive_unknown` | Implemented | FactType parser/registry rejects unknown values; current validator tests. |
| `primitive_missing` | Implemented | FactType registry rejects omission; current validator tests. |
| `facttype_visibility_missing` | Implemented | Missing or empty visibility rejected; current validator tests. |
| `facttype_resolution_order_missing` | Implemented | Each FactType must be covered by an ordering edge or explicit unrelated declaration; current tests. |
| `facttype_resolution_order_duplicate` | Implemented | Compiler emits unique order and regression coverage exists in FactType selection. |
| `facttype_resolution_order_gap` | Implemented | Compiler emits dense sequence and regression coverage exists in FactType selection. |
| `facttype_owner_unknown` | Implemented | Owner references are checked against registered Owner IDs; current validator tests. |
| `facttype_schema_unknown` | Implemented | EventSchema, Machine state set, and Pool definition references are resolved; current validator tests. |
| `facttype_refold_missing` | Implemented | Distribution FactTypes require a refold Resolver; current 38-node selection. |
| `facttype_naming_invalid` | Implemented | FactType ID segments, domains, names, and length are checked; current tests. |
| `facttype_scope_missing` | Implemented | Missing scope has its dedicated rejection code; current tests. |
| `resolver_writes_undeclared` | Implemented | Resolver outputs must refer to registered FactTypes and declared writes; current tests. |
| `resolver_owner_mismatch` | Implemented | Resolver Owner and target FactType Owner must match; current tests. |
| `resolver_input_undeclared` | Implemented | Restricted Resolver inputs reject undeclared reads; current tests. |
| `resolver_missing_determinism` | Implemented as declaration validation | Supported determinism fields and iteration order are required; this does not prove runtime purity. |
| `resolver_not_pure` | Not established | No complete code-capability or side-effect attestation is consumed by registration; package declarations alone cannot prove absence of IO or side effects. |
| `impact_layer_facttype_unknown` | Implemented | Impact layers resolve through the compiled FactType registry; historical impact tests. |
| `impact_layer_owner_mismatch` | Implemented | Layer Resolver Owner and writes are compared against FactType authority; historical impact tests. |
| `impact_profile_cycle` | Not representable | Current impact profile is a flat ordered layer list without recursive profile edges. |
| `impact_atomic_cross_host` | Implemented | Cross-host layers require obligation atomicity; historical impact tests. |
| `impact_layer_conflicts_order` | Implemented | Unique layer order must agree with FactType resolution order; historical impact tests. |
| `pipeline_revision_vector_mismatch` | Implemented | Compiler checks revision-vector consistency; registered M6-2 pipeline selection. |
| `pipeline_cross_scope_atomic` | Implemented | Atomic cross-scope batches are rejected; registered M6-2 pipeline selection. |
| `pattern_declares_writes` | Implemented | Play-pattern structure rejects direct writes; current validator and L5 selections. |
| `pattern_command_unknown` | Implemented | Pattern/workflow command references resolve through the command catalog; historical/current validator tests. |
| `pattern_workflow_cycle` | Implemented | Workflow graph compilation rejects cycles; historical/current workflow tests. |
| `pack_contains_logic` | Implemented | Executable keys and environment substitution are rejected while parsing; current validator and dedup selections. |
| `pack_invariant_executable` | Not representable | Pack format has no invariant expression section; no executable invariant parser can be applied to a nonexistent field. |
| `pack_overrides_visibility_requirement` | Implemented | Parent overlays must preserve or narrow inherited visibility; historical parent-pack tests. |
| `pack_defines_primitive` | Implemented | Primitive declarations in manifest or package contents are rejected; current validator tests. |
| `pack_cycle_in_parents` | Implemented | Repeated pinned identities in parent resolution are rejected; historical parent-pack tests. |
| `pack_content_hash_mismatch` | Implemented | Resolved archive hash must match the expected pin; current validator/diagnostic tests. |
| `owner_overlaps_owner` | Implemented in Owner registry | Registered Owner declarations reject intersecting write sets; current 200-test run includes Owner registry tests. |
| `owner_writes_denied` | Implemented in Owner registry | Registered Owner writes cannot intersect their deny set; current 200-test run includes Owner registry tests. |
| `owner_native_without_resolvers` | Implemented in Owner registry | Native Owner declarations require Resolver declarations; current Owner registry tests. |
| `owner_stewarded_with_resolvers` | Implemented in Owner registry | Stewarded Owner declarations reject Resolver declarations; current Owner registry tests. |
| `owner_no_invariants` | Implemented in Owner registry | Owner declaration validation requires invariant IDs unless a formal permitted exemption applies; current Owner registry tests. |

The remaining gaps that prevent closing M5-5 are `invariant_refs` on FactTypes and executable resolution against authoritative invariant registries, Resolver purity attestation, impact-cycle expressibility, H7 append-boundary enforcement, and the M5-5 migration/versioned-pack closure. A code being listed in this table does not imply every runtime producer or consumer has passed end-to-end validation.

Prior per-rule evidence remains available in `m5-5-rule-coverage-a-20261208.md`, `m5-5-h11-h12-current-a-20261208.md`, `m5-5-rule-catalog-coverage-20261126.md`, `m5-5-temporal-effects-current-tip-20261202-51a3831e.md`, and `m5-5-structured-report-a-20261207.md`. Those records retain their original source revisions and are not rewritten as evidence for the present worktree.

## Invariant registration cutover ruling needed

The formal FactType schema requires every FactType to reference the full built-in invariant set for its primitive. References may also name invariants owned by the same Owner. Unknown references must fail with `facttype_invariant_unknown`, and an incomplete built-in set must fail with `facttype_invariant_incomplete`.

Current code has neither a FactType `invariant_refs` field nor a machine-readable registry that maps primitive and Owner invariant IDs to their authoritative definitions. The field appears in 20 current pack FactType files, but `FactTypeRegistry` does not retain it and neither loader nor registry resolves or validates the values. A current Python probe loaded `ownership_bonds@1.0.0` and `reference_data@1.0.0` while the compiled FactType had no `invariant_refs` attribute. Their YAML values were `ownership_bond_lifecycle@1` and `reference_data_dataset_identity_valid` / `reference_data_revocation_terminal`; these were not proven to resolve.

The pack values also diverge from approved Owner declarations. Information has stable Owner invariant IDs `information.report_source_pinned@1`, `information.knowledge_after_delivery@1`, and `information.dataset_lifecycle@1`, while current FactType YAML uses different names. Bond's FactType YAML uses `ownership_bond_lifecycle@1`, while the registered Ownership declaration lists `inv_transfer_needs_authority` and `inv_distinct_rights_coexist`. A broader exploratory load of four packs terminated at `credential_reference` with `resolver_implementation_unknown`; it is recorded in `probe.log` and is not counted as a successful pack-load check. A corrected probe then successfully loaded only Ownership Bond and ReferenceData and confirmed that their compiled FactTypes discard the YAML references. The complete current `rg` inventory and both probe outputs are under `F:/paralls-verification/thread-a/m5-5-invariant-ref-static-probe-20261212-01/`.

Making these existing values active under `schema_version: 1` would change the behavior of pinned packages and could reject archives that currently load. Historical package hashes include the YAML values, but runtime FactType instances currently discard them. The migration must preserve that v1 interpretation and define canonical, validated references for a new schema version.

| Option | Behavior | Cost |
|---|---|---|
| A. Versioned schema cutover | Introduce pack schema v2 requiring complete primitive built-ins and applicable registered Owner invariants; preserve schema v1 behavior, including currently ignored YAML refs; migrate active package pins through explicit `pack.migrated` control-plane events | Requires canonical invariant IDs, a v2 invariant catalogue/compiler, and package-by-package migration evidence |
| B. Require the new field in schema v1 | All old packages without the field stop loading or need in-place edits | Changes the interpretation of historical packages and is incompatible with archive pinning |
| C. Keep the field optional in schema v1 | New packs may omit the invariant set and appear valid | Does not meet the formal completeness guarantee |

Recommendation: Option A. Keep the already approved stable Information Owner IDs and formal Ownership IDs as canonical where applicable. Preserve v1 YAML refs as inert package data under their existing pinned hashes. The next implementation needs a code-consumable catalogue for six primitives and Owner-owned invariant IDs, v2 FactType parsing, canonical migration of every active Pack, and tests for complete built-ins, incomplete refs, unknown refs, cross-Owner refs, legacy-v1 load behavior, archive hash stability, and explicit `pack.migrated` cutover. Existing event meanings and archived package hashes must remain intact.

## Conclusion level and remaining work

- **Verified:** 65 current-worktree M5-5 registered-selection nodes with zero problems/improvements; 200 focused validator/Owner/diagnostic tests passed; 46 focused replay/schema/Facility compensation tests passed.
- **Static:** current validator entry points and rule-family mapping; missing `invariant_refs` data model and resolution path; H7 append-path closure; Resolver purity; representability of impact cycles.
- **Needs project-lead ruling:** pack schema-v2 cutover for invariant references. Recommendation is Option A above.
- **Unverified:** clean checkout, isolated commit, integration, full M5-5 catalogue, full backend from this run, Harness `all`, deployment, live Unreal, and M8.

No source change, commit, push, merge, or ref movement was made for this audit.

## Documentation verification

The docs Harness passed all six checks after the evidence document was added: `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`. Run `82cac356750949389adde421380bb119`; the source identity was A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` plus dirty digest `d4daa2310a903fba624d3f2ac569ccefba147774ab1135af463dfb416672f094`. Export: `F:/paralls-verification/thread-a/h810-m55-docs-harness-20261212-01/`. A final run follows the ledger updates.

## 2026-12-12 cutover implementation update

The project lead adopted the recommendation to use schema v2 for canonical FactType invariant references while preserving schema-v1 behavior and pinned hashes. The first A-worktree implementation slice adds the versioned catalogue and validation path without migrating active Packs. It returned `249 passed, 2 warnings`; the seven M5-5 selections returned `71 selected, 0 problems, 0 improvements`. Details and raw evidence are in `m5-5-schema-v2-invariant-reference-support-20261212.md`.

The ruling unblocks implementation of schema-v2 support. Active Pack canonicalization, archive/hash verification, and explicit `pack.migrated` cutover remain open, as do Resolver purity, impact-cycle representation, H7, and complete M5-5 acceptance.

## 2026-12-12 Facility partial schema-v2 cutover — H-A-827

The M6-5 default now resolves `county_siege_facility@1.0.1` → `county_siege_facility@1.0.2` → `county_siege_morale_presence@1.0.5`. The 1.0.2 schema-v2 archive canonicalizes three Facility FactTypes; `gate_integrity` remains inherited under schema v1 because Production's threshold invariant is not registered. Focused tests returned `72 passed, 6 warnings`; ten M5-5 selections returned `75/0/0`. See `m5-5-facility-partial-schema-v2-cutover-20261212.md`. This does not establish durable cutover replay, external deployment pins, full backend, Harness `all`, integration or M8.

## 2026-12-15 catalogue status update through H-A-1387

The following rows supersede their corresponding statuses in the December 12 tables. See the [sole active milestone ledger](../v2-coordination/board.md#h-a-1389--m5-4-application-package-lifecycle-and-m5-5-catalogue--bounded-evidence-verified--2026-12-15). The formal references remain M5-5 in the migration plan, the validator catalogue, the complete FactType schema and the aggregation specification.

| Formal rule | Implementation and verified scope | Remaining acceptance |
|---|---|---|
| H3 visibility | Source-pack validation covers required class, channel and persistence enums, five prohibited combinations, delay and distortion references and learner lists on active channels. H-A-1350–1353 and H-A-1366. | Production enforcement for remaining restricted Information paths. |
| H4 order | The registry produces a unique dense order and load rejects unknown, duplicate and contradictory references, including duplicate before edges and unrelated declarations. H-A-1348 and H-A-1356. | Production settlement order across shared impact paths remains in M8 A1/B1. |
| H5 writes and H6 Owner | Registration requires explicit model write sets, including an explicit empty set where applicable. Owner validation applies to active Resolver layers. H-A-1373. | Determine H6 ownership context for superseded source layers. |
| H8 and H9 data-only declarations | Source packs reject prohibited Workflow and Play Pattern write fields, logic keys and environment placeholders. Mutation probes exercise Siege Play Pattern and Reaction loading. H-A-1270, H-A-1315, H-A-1330, H-A-1344 and H-A-1347. | H7 gates persisted writer admission. |
| H11 and H12 history | ReferenceData rejects unsupported replay versions. The tax compensation control appends the correction and preserves the prior history on SQLite. H-A-1332 and H-A-1333. | Per-domain producer and consumer evidence continues under M8. |
| FactType invariant references | Schema v2 retains and resolves declared primitive and same-Owner references. Unknown, incomplete and cross-Owner references are rejected. H-A-814. | Existing schema v1 interpretations and approved package cutover scope determine where v2 checks apply. The package has no executable invariant expression section. |
| Resolver purity | Registered code capability is checked against the review record and declared effects. Unsupported declarations are rejected. H-A-832. | The check establishes declared capability and review coverage. |
| Impact cycle | The loader derives dependencies from cross-layer reads and writes and rejects a cycle. H-A-832. | The production shared impact order remains in M8 A1/B1. |
| Distribution refold reference | The active FactType resolves a code Resolver after composition, including a valid parent registration. Unknown references report the active source file. H-A-1387. [U11 selection](selection/m5-5-distribution-refold-reference.json) | The formation conversion and historical member revision vector remain in M8 A6. |

H-A-1392 validates explicit aggregation values. H-A-1393 validates explicit cadence and host values, the cadence-to-primitive matrix, and the remote step constraint. H-A-1394 verifies the two named invariant registration gaps on current package paths. [Current evidence](../v2-coordination/board.md#h-a-1393--facttype-cadence-and-host-validation--focused-and-u11-verified--2026-12-15)

H7 still requires canonical EventSchema and FactType mappings and production append capability enforcement. The format retains an open decision on LF validation of existing archives. A7 still requires a trusted initial set and proof of segment-specific replay with original content hashes.

