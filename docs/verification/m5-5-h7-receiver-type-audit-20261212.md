# M5-5 H7 append receiver-type audit

Date: 2026-12-12
A worktree HEAD observed: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
Scope: static AST inventory and bounded manual review of receiver expressions in `backend/app`.

## Scan results

The scanner found 267 direct `.append_batch(...)` call expressions in 92 Python files and reported zero parse errors. Its inference is limited to explicit parameter annotations, constructor annotations copied to `self` attributes, simple module-level constructor assignments, and direct `super()` bases. It does not follow arbitrary factory return values, aliases, inheritance beyond direct declarations, dynamic dispatch, or the event contents of batches.

| Inferred receiver expression/type | Calls |
|---|---:|
| `GameplayEventStore` by annotation/constructor inference | 241 |
| `GameplayEventStore | None` | 4 |
| direct subclass `super<GameplayEventStore>` | 1 |
| unannotated `store` | 9 |
| unannotated `_store` | 3 |
| unannotated `_source` | 3 |
| unresolved | 6 |

The scanner left 21 expressions without a concrete inferred type. Follow-up tracing resolves all 21 receiver paths: five calls use adapter paths across `_AdmissionStoreView`, `_PreviewReadStore`, and `_RevalidatingStore`; two target in-memory replay stores; two `main.py` paths close over the application-composed `GameplayEventStore` or `DurableGameplayEventStore`; the other twelve resolve through constructor annotations, typed application composition, or typed runtime objects. The four optional-store expressions have control-flow guards that prevent the append call when the receiver is `None`. All 267 calls still require event-family classification.

| Path and line | Static disposition |
|---|---|
| `character_agent/skills/learning_authority.py:243` | `store: GameplayEventStore` constructor annotation flows to `self._store` |
| `gameplay/adventure_basic_reference.py:345` | `AdventureBasicScenario1.create` accepts `GameplayEventStore | None` and constructs a store when omitted; Scenario 2 retains that store |
| `gameplay/p5/bakery_theft_slice.py:191` | Prefix snapshot store rebuilt from the current event-log snapshot for checkpoint-tail replay |
| `gameplay/p5/scripted_mystery_case_runtime.py:289` | Dataclass field `store: GameplayEventStore` |
| `gameplay/p5/scripted_mystery_owner_handoff.py:172` | Dataclass field `store: GameplayEventStore` |
| `gameplay/p5/stormnight_realtime_session.py:417` | Dataclass field `store: GameplayEventStore` |
| `gameplay/p5/stormnight_scenario.py:205` | Constructor accepts `GameplayEventStore | None` and creates a store if omitted |
| `gameplay/resource_modifier_admission.py:184` | Constructor annotation `store: GameplayEventStore` |
| `gameplay/soul_effect_runtime.py:391` | Locally-created in-memory replay store |
| `main.py:3310` | Trusted-local probe route closes over the application-composed store (`DurableGameplayEventStore` or `GameplayEventStore` at lines 1964–1968) |
| `main.py:3497` | Trusted-local probe helper closes over the application-composed store (`DurableGameplayEventStore` or `GameplayEventStore` at lines 1964–1968) |
| `population_continuity/runtime_publication.py:158,730` | Publisher receives typed `WorldContinuityRuntime`, whose constructor receives `GameplayEventStore` |
| `services/economy_random_command_service.py:87` | A-owned `main.py` composition passes `gameplay_event_store` at line 4977 |
| `services/equipment_command_service.py:108,118` | `_AdmissionStoreView` forwarding adapter to `_source` |
| `services/equipment_prediction_service.py:49` | `_PreviewReadStore` forwarding adapter to `_store` |
| `services/resource_conversion_service.py:65` | `_RevalidatingStore` forwarding adapter to `_source` |
| `services/resource_conversion_service.py:200` | Local `_RevalidatingStore` delegates to the service store, passed from A-owned `main.py:5006` |
| `world_runtime/embodied_spatial_source.py:234` | Constructor annotation `store: GameplayEventStore` |
| `world_runtime/temporal_migration.py:40` | `main.py` creates a `PopulationCadenceDriver` with `WorldContinuityRuntime`; the latter stores a typed `GameplayEventStore` |

The 241 inferred `GameplayEventStore` receivers are annotation-based candidates, not runtime type checks. Source control-flow guards prevent all four optional receivers from reaching append when `None`. Receiver types still do not identify whether a batch is an L3 FactType event, a platform/control-plane event, migration data, fixture data, or an unrelated legacy write.

## H7 implication

Receiver provenance is now statically traced for all 267 direct append expressions, including non-null guards on optional receivers. This does not produce the required writer-family closure. The next pass must classify each persisted batch by canonical Owner, FactType, EventSchema, stream, and reader/replay participants. Batch-building helpers must be followed to their persisted event specifications.

No runtime or test code changed. No `event_store.py` boundary change is made while the staged capability migration and common-boundary ruling remain unresolved. H7 and M5-5 are incomplete. This evidence applies to the mixed A worktree, not a commit, clean checkout, integration, deployment, or M8 acceptance.

## Evidence

- Scanner: `F:/paralls-verification/thread-a/m55-h7-receiver-type-audit-20261212-01/audit_receiver_types.py`
- Raw summary: `F:/paralls-verification/thread-a/m55-h7-receiver-type-audit-20261212-01/summary.txt`
- Receiver inventory: `F:/paralls-verification/thread-a/m55-h7-receiver-type-audit-20261212-01/receiver-types.csv`
- Prior call-site inventory: `m5-5-h7-append-site-receiver-inventory-20261212.md`
- Boundary decision and options: `m5-5-h7-principal-boundary-decision-20261212.md`
- Current source ref: A mixed worktree `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; no single-commit validation exists.
## Receiver provenance follow-up

Source tracing for the 21 scanner-unresolved expressions established the following paths:

| Call sites | Receiver source established by static code |
|---|---|
| `character_agent/skills/learning_authority.py:243` | `RegisteredLearningAuthority.__init__` annotates `store: GameplayEventStore`, then assigns it to `_store` at lines 89–90 |
| `gameplay/adventure_basic_reference.py:345` | `AdventureBasicScenario1.create` accepts `GameplayEventStore | None`, creates `GameplayEventStore()` when omitted, and passes that instance through `AdventureBasicScenario2` |
| `gameplay/p5/scripted_mystery_case_runtime.py:289` | `ScriptedMysteryCaseAuthority.store` is annotated `GameplayEventStore` |
| `gameplay/p5/scripted_mystery_owner_handoff.py:172` | `StormnightOwnerHandoffService.store` is annotated `GameplayEventStore` |
| `gameplay/p5/stormnight_realtime_session.py:417` | `StormnightRealtimeSessionService.store` is annotated `GameplayEventStore` |
| `gameplay/p5/stormnight_scenario.py:205` | The optional `store` is annotated `GameplayEventStore | None`, and the default path creates a `GameplayEventStore` |
| `gameplay/resource_modifier_admission.py:184` | `ResourceModifierBridgeOwner.__init__` annotates `store: GameplayEventStore` |
| `population_continuity/runtime_publication.py:158,730` | `RuntimeCadencePublisher` receives `WorldContinuityRuntime`; that runtime constructor annotates `store: GameplayEventStore` and assigns it to `self.store` |
| `services/economy_random_command_service.py:87` | `main.py` passes the application-composed Gameplay store at line 4977. The service checks it is identical to its caller's store |
| `services/equipment_command_service.py:108,118`; `services/equipment_prediction_service.py:49` | Admission and preview views forward through the application-composed store. `main.py` constructs `EquipmentCommandService` with that store at line 971 |
| `services/resource_conversion_service.py:65,200` | The service call at line 200 uses `_RevalidatingStore`; its source is `ResourceConversionService.store`, supplied from the application-composed store at `main.py:5006` |
| `world_runtime/embodied_spatial_source.py:234` | `EmbodiedSpatialSource.__init__` annotates `store: GameplayEventStore` |
| `world_runtime/temporal_migration.py:40` | Production migration uses the `PopulationCadenceDriver` built in `main.py:849`; it holds a `WorldContinuityRuntime`, whose store is typed `GameplayEventStore` |

The four optional receivers are guarded at their append paths: `DailyRhythmRuntime._publish` appends only inside `if self._store is not None`; street settlement switches to its volatile branch when `_street_store is None`; both ESM append paths reject or return before append when `_object_store is None`.

The two `main.py` closures resolve to the application composition at `main.py:1964–1968`. This A-owned file was directly traced. This evidence establishes static receiver provenance only. It does not establish event-family classification or runtime identity for external/dynamic callers.

## Append argument-shape scan

A second static AST scan covered the same 267 call expressions in 92 files with zero parse errors. It extracted direct literal event names at 53 call sites. At the other 214 sites, the batch came through a helper, a plan, a variable, a fragment adapter, or an expression the scanner did not resolve. These are unresolved literal extractions, not proof that the event type itself is unknown.

| Direct argument shape | Calls |
|---|---:|
| `SettlementPlan.to_atomic_event_batch()` | 69 |
| `build_atomic_event_batch(...)` | 60 |
| Inline event dictionaries without extracted literal type | 32 |
| `build_multi_stream_atomic_event_batch_from_fragments(...)` | 32 |
| `build_multi_stream_atomic_event_batch(...)` | 19 |
| Local `batch` variable | 8 |
| `self._batch(...)` | 6 |
| `OwnerCommitBuilder.build(...)` | 6 |
| `batch.model_copy(...)` | 5 |
| `self._build_batch(...)` | 4 |
| Other wrappers and expressions | 26 |

The 53 extracted event names are a source-syntax inventory only. This scan does not follow event constants through registries, builder helpers, `SettlementPlan` implementations, fragments, or caller-selected values. It does not establish Owner/FactType ownership or reader/replay closure. The next step must resolve those shared batch construction paths and map actual persisted event types to schema registrations and consumers.

- Scanner and raw summary/CSV: `F:/paralls-verification/thread-a/m55-h7-event-family-inventory-20261212-01/`
- Prior receiver provenance and call-site evidence: `m5-5-h7-receiver-type-audit-20261212.md` and `m5-5-h7-append-site-receiver-inventory-20261212.md`

## Direct-syntax follow-up and interpretation correction

A fresh AST scan over the current mixed A worktree again found 267 direct `append_batch` calls in 92 files, with zero parse errors. The first-argument syntax contains a direct `to_atomic_event_batch()` expression at 13 sites. That is a syntax count only. Other calls pass a local batch variable or helper result, so it is not a count of every batch derived from a settlement plan.

The earlier argument-shape scan's `69 SettlementPlan.to_atomic_event_batch` bucket used a function-wide name-to-assignment map whose assignments were collected by AST traversal order rather than source/control-flow order. That bucket is retained as a heuristic candidate inventory only. It does not prove 69 correctly resolved producer chains or event families. The same applies to the other inferred argument-shape buckets. The earlier 53 direct event-name extraction was syntax evidence and did not establish schema, Owner, FactType, stream, authorization, or replay closure.

An additional source-ordered, function-local alias pass resolved the 267 append sites without syntax errors. It found literal event values at 82 sites, covering 78 distinct names. The pass resolved 71 sites through a literal `GameplayCommandEnvelope.payload`, 31 through literal `event_specs` passed to an atomic builder, and 55 through dynamic `event_specs`. These categories describe resolution paths and are not additive writer totals. The pass does not model branch-sensitive assignment or dynamic helper behavior, so its output remains candidate evidence. Exact callsite results and the event-name inventory are in the raw CSV and `event-name-counts.txt`.

For the 13 direct settlement-plan conversions, 12 call sites expose literal event names in their `GameplayCommandEnvelope.payload`; the remaining `FrostFarmAuthority.settle` path receives a bound command and needs its caller traced. The literal sites include Construction Production, Contract, Government, and Ownership events. `SettlementPlan.to_atomic_event_batch()` copies `stream_ref`, `event_type`, and optional `event_specs` from the envelope payload into the persisted batch. This generic conversion does not assign an Owner or FactType. The event set still requires crosswalk to EventSchema, canonical Owner/FactType, streams, and production/replay readers.

`backend/app/main.py` is A-owned under the unified-thread boundary. The two append receivers there resolve to the application-composed store as recorded above. No `main.py` code change is required by this audit increment.

Fresh syntax-scan evidence, source hashes, resolved callsites, and event-name inventory: `F:/paralls-verification/thread-a/m55-h7-direct-syntax-audit-20261212-01/`. The trace remains static and applies to the mixed A worktree. H7 writer-family closure, common append-boundary enforcement, clean-checkout validation, integration validation, and M8 remain open.

The documentation update passed the Harness `docs` profile with all six checks, `overall_docs_passed=True`, cleanup passed, and exit `0`. Run ID `ed2b818d20d349e59650520bda778e5c`. Python `3.12.2`, A-worktree import identity, and `F:\t` runtime temp were verified. Export and raw CLI log: `F:/paralls-verification/thread-a/h7-argument-shape-correction-final-20261212-01/export/` and `F:/paralls-verification/thread-a/h7-argument-shape-correction-final-20261212-01/harness-cli.log`. This checks documentation consistency only.

## EventSchema and application-store crosswalk

A bounded exact-name crosswalk searched the 78 literal event-name candidates across 2,411 Python, YAML, JSON and verification files, and extracted 33 Pack FactType YAML records. Exact-name hits occur in schema/registry files for 31 candidate names, in runtime files for all 78, in tests for 71, and in no Pack YAML. Exact FactType `event_schema_ref` matches are also zero because Pack schema refs name schema families such as `gameplay.pool@1`, `place@v1`, and `ownership.bond@1`, not each event type. These string counts do not establish a missing or complete registration. Exact paths are in `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/event-crosswalk.csv`; Pack Owner/schema references are in `facttype-schema-index.csv`.

Importing `create_stormnight_event_schema_registry()` produced 74 registrations, of which four exactly match the 78 candidate event names. This is the Pack-validator/Stormnight-specific registry factory, not the A application store's live registry. The actual A application composition at `backend/app/main.py:1964-1967` creates `DurableGameplayEventStore(path)` or `GameplayEventStore()` without passing an EventSchema registry. The constructors default that argument to `None` (`backend/app/gameplay/event_store.py:180,987`), and `_normalize_batch` applies event-type/version registration only when a registry is present (`event_store.py:281-286`). Thus this application composition does not enforce EventSchema membership at append time.

H7 still requires a common append-boundary capability contract. The lead has been asked to choose the staged enforcement proposal, immediate global enforcement, or no generic capability gate. `event_store.py` remains unchanged while the shared-boundary decision and producer migration plan are unresolved. Crosswalk source, registry-construction output, and caveats are recorded in the external evidence directory above. This remains static/runtime-construction evidence on the mixed A worktree, not an application runtime probe or full producer closure.

## Crosswalk documentation verification

The crosswalk report, target-two matrix, and A ledger received a fresh Harness `docs` profile on the mixed A worktree. All six checks passed, `overall_docs_passed=True`, cleanup passed, and the command exited `0`. Python `3.12.2`, the imported A-worktree `app` path, and F-rooted temp `F:\t` were recorded. Run ID `470bc7fe5b6445c2b1bb99c8f57a69ec`; raw CLI output is `F:/paralls-verification/thread-a/h7-event-crosswalk-docs-20261212-01/harness-cli.log`, with exported evidence under `F:/paralls-verification/thread-a/h7-event-crosswalk-docs-20261212-01/export/`. This checks documentation consistency only and does not expand the static/runtime-construction scope above.

### Post-ledger docs recheck

After H-A-855 was added to the A board, handoff, and audit report, a fresh Harness `docs` profile again passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`. Python `3.12.2` and A-worktree `app.__file__` were verified. Run ID `0568aa8854864d6590069bd0afa1d35a`; raw CLI log and exported evidence are under `F:/paralls-verification/thread-a/h7-event-crosswalk-docs-post-ledger-20261212-01/`. This remains documentation consistency evidence only.

## Candidate family grouping and Owner-declaration closure

A derived grouping of the 78 literal candidates was made from the event-type prefix in `event-crosswalk.csv`. The counts below describe candidate names, not writer sites or FactType ownership. Runtime and test columns indicate at least one exact text hit in that broad file category. The Stormnight column indicates exact membership in `runtime-registry-membership.txt` only.

| Event-name family | Candidate names | Schema/registry exact hits | Runtime text hits | Test text hits | Stormnight exact registrations |
|---|---:|---:|---:|---:|---:|
| `construction_production` | 16 | 12 | 16 | 16 | 0 |
| `organization` | 19 | 4 | 19 | 17 | 1 |
| `government` | 11 | 4 | 11 | 10 | 0 |
| `economy` | 7 | 1 | 7 | 7 | 0 |
| `social` | 5 | 5 | 5 | 5 | 0 |
| `branch_preview` | 4 | 0 | 4 | 2 | 0 |
| `contract` | 3 | 0 | 3 | 3 | 0 |
| `ecology` | 1 | 1 | 1 | 1 | 0 |
| `inventory` | 1 | 1 | 1 | 1 | 0 |
| `ownership` | 1 | 1 | 1 | 1 | 1 |
| `pack` | 1 | 1 | 1 | 1 | 1 |
| `population` | 5 | 0 | 5 | 5 | 0 |
| `semantic` | 1 | 0 | 1 | 0 | 0 |
| `survival` | 2 | 0 | 2 | 1 | 0 |
| `world` | 1 | 1 | 1 | 1 | 1 |

The CSV-based derivation is reproducible by grouping the prefix before the first `.` and counting nonzero exact-hit columns. These are name-level observations only. A runtime hit may be a writer, reader, validator, or test fixture. A schema-file hit does not prove registration in a specific factory, and a Pack schema-family reference is not an event-name mapping.

Direct source review narrows one material Owner gap. `REGISTERED_OWNER_DECLARATIONS` currently defines Ownership, Morale, LifeState, and Information. Production has only an `OwnerNativeSubdomain` for `facility_impact`, with writes restricted to `fact:facility:gate-03:*`; it does not have a general Production declaration for the broader construction/maintenance/process candidate family. The extracted 33 FactType YAML rows include versioned Gate Production facts, but no exact event-name-to-FactType link can be inferred from their generic schema refs. This is insufficient to bind every candidate schema to a canonical Owner capability.

Before producing a write-capability mapping for these families, the domain owner must identify which candidate events create or update canonical v2 facts, and provide the FactType reference, canonical identity/stream, scope/visibility, allowed principal/source, and any cross-owner transaction boundary. Historic platform/control-plane and legacy events must be explicitly distinguished from current L3 FactType writes. The accepted staged H7 plan can proceed with this classification; append-boundary code remains unchanged until its common-boundary ruling is settled.

Evidence is the A mixed-worktree static crosswalk. No runtime or tests changed in this follow-up.

## Construction/Production candidate family — bounded source trace

A family-specific read of the existing crosswalk and source files gives a stronger result than the name-level family count:

| Candidate event group | Exact candidates | Schema declaration in source | Exact test hit | Exact membership in `create_stormnight_event_schema_registry()` |
|---|---:|---|---|---:|
| Construction jobs (`construction_job_started/completed/failed@1`) | 3 | All three have `CONSTRUCTION_JOB_EVENT_SCHEMAS` entries in `event_schema_registry.py:124-140`, and an opt-in registration helper | Yes | 0 of 3 |
| Facility lifecycle and repair (`facility_acquired`, `facility_transformed`, `facility_decommissioned`, `facility_repaired`, `facility_repair_compensated`) | 5 | All five have declarations in lifecycle/maintenance tuples around `event_schema_registry.py:168-190` | Yes | 0 of 5 |
| Maintenance (`maintenance_obligation_created`, `maintenance_state_applied`, `maintenance_state_obligation_opened`) | 3 | All three have declarations around `event_schema_registry.py:142-160,185-186` | Yes | 0 of 3 |
| Output certification (`production_output_certified@1`) | 1 | Declared in `CONSTRUCTION_OUTPUT_CERTIFICATION_EVENT_SCHEMAS` | Yes | 0 of 1 |
| Operational verification, public use, public project step, work completion evidence | 4 | No exact schema/registry-file hit for these four names in the bounded crosswalk | Yes | 0 of 4 |

`register_construction_production_event_schemas()` exists at `event_schema_registry.py:793-807` and registers the opt-in Construction/Production bundle. `create_stormnight_event_schema_registry()` does not invoke this helper. This is registry-factory wiring evidence, not a claim that every repository registry excludes these types. The application gameplay store at `main.py:1964-1967` separately has no EventSchema registry supplied, so it does not enforce membership at append time in that composition.

`ConstructionProductionProjector.rebuild()` at `construction_production_runtime.py:765-845` branches on job, facility, maintenance, output-certification, and run event types; its body consumes the associated candidates through line 1985. The scan also found direct readers in Contract, Economy, Inventory, Ecology, Government/Organization and replay assembly code. Exact callsite paths for all candidate literals remain in the external CSV `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/event-crosswalk.csv`; text hits alone do not distinguish production writers from read/validation sites. The primary Construction Production writer class uses caller-provided `actor_gameplay.construction_production_domain` as its idempotency principal (`construction_production_runtime.py:2141-2143`), which is not proof of an authenticated L3 capability.

The current Pack index contains Gate-specific Production FactTypes with generic `gameplay.pool@1` or Machine schema-family refs. It does not map the 16 event candidates individually. `REGISTERED_OWNER_DECLARATIONS` has no general Production declaration; the only Production subdomain declaration is `facility_impact`, writing `fact:facility:gate-03:*`. Consequently no safe complete event-to-capability mapping can be derived from these sources. The remaining inputs are a Production-domain mapping of event to FactType/identity/stream/scope/visibility and authorized producer, explicit schemas for the four unmatched candidate events if they remain persistent FactType events, and identification of cross-owner transactions/legacy/control-plane events.

This is static source tracing in the mixed A worktree. No payload schema, Owner assignment, or EventSchema digest was invented. No code or tests changed.

## Organization/Government/Social candidate family — bounded source trace

The source has two distinct Organization event groups that must not be collapsed. The historical qualification writer uses `gameplay.organization.membership_qualification_recorded@1`; the current collection-stream writer uses `gameplay.organization.membership_qualification_recorded@2` plus `gameplay.organization.membership_qualification_cutover@1`. `register_organization_qualification_event_schemas()` registers these three versioned schemas, and `create_stormnight_event_schema_registry()` calls that helper. `organization_qualification_runtime.py` writes and replays the group, including legacy/cutover/new-stream dual-read. This is a bounded Organization authority path, but `REGISTERED_OWNER_DECLARATIONS` has no Organization declaration and the Pack inventory has no Organization qualification FactType mapping. The existing `fact:organization:*:roster` reference in Morale is a declared read pattern, not proof that the qualification event is itself the canonical roster FactType.

The separate OGS platform bundle declares 13 schema registrations at `event_schema_registry.py:442-457`. Its helper `register_organization_government_social_platform_event_schemas()` is defined at lines 476-490, but `create_stormnight_event_schema_registry()` does not call it. The factory separately registers only `_ORGANIZATION_MEMBERSHIP_SCHEMA`, the legacy `gameplay.organization.membership_delegation_recorded@1`; this does not register the other OGS bundle events. The application-composed store at `main.py:1964-1967` also receives no EventSchema registry, so this factory omission does not describe append-time behavior for that store.

`organization_government_social_platform_runtime.py` defines `_EVENT_MODELS` and `OrganizationGovernmentSocialProjector.rebuild()` for the OGS event group. `organization_government_runtime.py` contains admitted writers for the versioned Organization operating-period and Government policy-lifecycle events, while older organization membership/role events and many unversioned Government/Organization events remain separate paths. `p5/social_knowledge.py` has its own Social knowledge, relationship and revocation writers/readers. These sources establish candidate producers and replay/read participants, not a single canonical Owner/FactType mapping. `REGISTERED_OWNER_DECLARATIONS` contains no Organization, Government or Social top-level declaration. Social delivery facts and Information recipient-private knowledge are also distinct fact families and cannot be inferred from the `gameplay.social.*` prefix.

| Candidate group | Schema source | Active Stormnight factory | Source writer/reader evidence | Canonical Owner/FactType binding |
|---|---|---:|---|---|
| Organization qualification v1/v2/cutover | Dedicated schema module and registration helper | 3 of 3 registered | `organization_qualification_runtime.py` writes, dual-reads, projects and rebuilds qualification history | Organization declaration and Pack FactType absent |
| OGS platform bundle | 13 names in `_ORGANIZATION_GOVERNMENT_SOCIAL_PLATFORM_EVENTS`; dedicated helper | 1 of 13, the separate legacy membership-delegation schema | OGS projector consumes the admitted versioned events; Organization/Government runtimes contain matching admitted writers | Organization/Government/Social declarations and per-event FactType mapping absent |
| Legacy Organization membership/role events | Separate unversioned literals in `organization_government_runtime.py` | Not established by the OGS bundle | Writer/rebuild paths exist in the runtime | Historical-to-canonical mapping and version policy unresolved |
| Social knowledge/relationship/revocation | Separate literals in `p5/social_knowledge.py` and `information_runtime.py` | Only `gameplay.social.knowledge_observed` is explicitly registered in the Stormnight factory | Social knowledge has writer and recipient projection/read paths; Information consumes revocation | Social vs Information ownership and canonical FactType need per-event source mapping |

This trace is static against the mixed A worktree. It did not execute writers or projector rebuilds. Do not infer payload contracts, authorization, visibility, scope, canonical stream identity, or cross-owner transaction boundaries from prefixes or schema helper membership. Required domain inputs are an event-by-event mapping of persistent fact vs legacy/control-plane event, Owner, FactType, EventSchema/digest, canonical stream/identity, scope/visibility, authenticated producer, and transaction participants. For Organization qualification, the accepted collection-stream/cutover contract is implemented in the current mixed worktree, but the Organization declaration and Pack FactType are still missing. `main.py` is A-owned and may be changed for its route/composition work; `event_store.py` remains the common boundary pending its separate ruling.

## Information candidate family — bounded writer/read/replay closure

Information is the first candidate family with an end-to-end source mapping for its report and recipient-knowledge facts:

| FactType | Owner / producer | Persisted event and schema | Stream and visibility | Reader/replay evidence |
|---|---|---|---|---|
| `fact:information:siege:report` | Information; `InformationAuthority.publish_siege_report`, principal `authority:information:report-publisher` | `gameplay.information.siege_report_published@1`, schema digest `sha256:information:siege-report-published:v1` | `gameplay:information:report:{recipient_ref}:{report_ref}`; persisted visibility `actor:{recipient_ref}` | `GameplayReadAs` selector maps this FactType to report events and `report_ref`; A-owned `main.py` production route invokes it. Source pin, delivery, history and private-recipient paths have dedicated tests. |
| `fact:information:siege:report_knowledge` | Information; `InformationAuthority.update_from_delivery`, principal `authority:information` | `gameplay.information.knowledge_updated@1`, schema digest `sha256:information:knowledge-updated:v1` | `gameplay:information:knowledge:{recipient_ref}:{report_event_id}`; persisted visibility `actor:{recipient_ref}` | `GameplayReadAs` maps to knowledge events and `report_event_id`; the production route invokes it. Writer pins the committed delivery and report revisions. Durable checkpoint plus tail replay is covered by a dedicated test. |
| `fact:information:*:dataset_status` | Owner declaration is Information; producer class is `ReferenceDataAuthority`, principal `authority:reference_data`, with signed authority receipt | `gameplay.reference_data.dataset_registered`, `.dataset_corrected`, `.dataset_revoked`, each v1 through schema ref `reference_data_dataset_status_v1` | `gameplay:reference_data:{dataset_ref}`; `authority_only` event visibility and `role:information_authority` Pack selector | `ReferenceDataAuthority.view_for` is authority-only and exposes full/checkpoint-tail replay. This FactType is absent from `_INFORMATION_READS` and has no Information `GameplayReadAs` WebSocket mapping. |

`REGISTERED_OWNER_DECLARATIONS["Information"]` lists all three writes. `county_siege_information@2.1.0` declares the report and report-knowledge FactTypes with `machine` primitive, `private` visibility and `recipient_of(subject)` selector. `packs/reference_data/fact_types/dataset_status.yaml` declares dataset status under Information with `machine` primitive and `role:information_authority`. The Stormnight registry factory calls both Information and ReferenceData schema registration helpers. The application-composed gameplay store in `main.py` still has no EventSchema registry supplied, so active-factory registration does not establish append-time enforcement in that composition.

The exact source joins are `information_event_schema.py:10-28`, `reference_data_event_schema.py:5-20`, `event_schema_registry.py:534-565`, `fact_type_registry.py:156-184`, `information_runtime.py:24-30,137-157,257-289,579-740`, `reference_data_runtime.py:97-101,159-238`, `read_as.py:28-30,79-150`, and `main.py:5583-5678`. Replay/read tests include `test_information_replay_checkpoint.py::test_information_checkpoint_tail_replay_matches_durable_full_replay`, the Information `read_as`/recipient isolation cases in `test_siege_information_runtime.py`, and ReferenceData admission/replay tests in `test_infra_reference_data_license_admission.py`. A focused current-worktree run of those six files returned `78 passed, 5 warnings`, exit `0`; raw output and F-rooted pytest temp are under `F:/paralls-verification/thread-a/h7-information-crosswalk-20261212-01/`.

This closes only the source mapping and bounded tested behavior for the two recipient-private Information FactTypes and the authority-only ReferenceData lifecycle. It does not establish a trusted L3 append capability at the common boundary. Dataset status lacks a `GameplayReadAs` read implementation. The application store's missing EventSchema registry, the broad 78-name event inventory, clean-checkout/integration evidence, full backend, Harness `all`, and M8 remain open.

## Current candidate-count correction

The earlier 78-name crosswalk under `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/` predates the current Information/ReferenceData writers and is incomplete for the current A source. A preserved that original evidence and generated a separate 83-name crosswalk by adding the two persisted Information events and three ReferenceData lifecycle events confirmed in the present writer/schema source. The refreshed crosswalk scanned the same 2,411 source files and 33 Pack FactType records. Its aggregate exact-hit counts are 36 candidates with schema-file hits, 80 with runtime-file hits, 76 with test hits, 2 with Pack literal hits, and 2 with exact FactType schema-ref matches.

The candidate-level rows show both Information events map exactly to Pack FactTypes and schema refs. The three ReferenceData events resolve through the Pack alias `reference_data_dataset_status_v1`, so exact event-name-to-schema-ref comparison does not show them as exact Pack matches. They have zero literal runtime hits because `ReferenceDataAuthority._append()` constructs the persisted event type from `_EVENT_PREFIX` plus a constrained operation value; this writer mapping was confirmed from the current source. This 83-name input remains a candidate superset, not a complete append inventory: generated values, wrappers, and dynamic event specs outside the added writers remain unresolved.

Refreshed raw source and candidate artifacts: `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261212-02/`. The previous 78-name crosswalk and hashes remain unchanged. This correction is static evidence only and does not alter the 267-call AST result or prove H7 enforcement.

## Current A refresh: Bond route and 89-name candidate crosswalk — 2026-12-12

The A-owned `main.py` Bond WebSocket route was rechecked without changing the file. Two focused production/read/session tests passed (`2 passed, 5 warnings`, exit `0`), including private subject/target access, outsider denial, historical tick, session binding and durable reopen. Python 3.12.2 and A-worktree import identity were verified. Raw output: `F:/paralls-verification/thread-a/bond-main-exclusive-route-20261212-01/pytest.log`.

The interrupted 89-name crosswalk generation was completed. It scanned 2,411 source files and 33 FactType YAML records. Aggregate exact-hit counts are in `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261212-04/summary.txt`. This candidate scan does not close H7 append authorization or event-family completeness.

## Contract/Debt family follow-up — H-A-871

Current-A source tracing found seven additional persisted event names omitted by the 89-name candidate crosswalk: `record_terminated`, five `simple_debt_*` lifecycle events and `ogs_social_conflict_eligibility_accepted@1`. Contract and Debt writer/projector/read paths and exact registry results are recorded in `docs/verification/m5-5-h7-contract-debt-family-20261212.md`. The generic Contract/Debt events have no exact EventSchema or FactType mapping in the current registry probe; no Owner mapping was inferred. OGS eligibility has a schema/domain declaration but is not registered by the Stormnight factory, and its production reader/replay closure remains open.

The focused A-worktree Contract/Debt suite passed `34 passed, 1 warning`, exit `0`. Raw pytest, F-rooted temp, registry probe and rg output are under `F:/paralls-verification/thread-a/contract-h7-current-20261212-01/`. This advances candidate/source mapping only. H7 authorization and complete writer closure remain open.

## Economy candidate-family follow-up — H-A-873

The 89-name candidate crosswalk contains seven Economy events. A bounded source/registry trace found multiple current and legacy writers, cross-domain readers and temporal replay coverage. In the current registry probe, only `account_credited` has an explicit P-3 domain mapping and `production_output_market_eligible@1` has a schema-derived domain; the eligibility schema is not registered by the Stormnight factory. The other five are unmapped in the current FactType registry and have no exact EventSchema declaration. These results do not establish canonical Owners. Further dynamic Economy writers remain outside this seven-event slice.

The seven-file focused test suite returned `79 passed, 1 warning`, exit `0`. Evidence and raw outputs are in `docs/verification/m5-5-h7-economy-family-20261212.md` and `F:/paralls-verification/thread-a/economy-h7-current-20261212-01/`. This is mixed-worktree, bounded evidence. H7 capability enforcement and complete Economy event-family closure remain open.

### H-A-875 | Economy dynamic-source literal inventory | Static only

The four Economy source files contain 268 occurrences of 92 distinct `gameplay.economy.*` strings. This includes command names, persisted event names, schemas and dynamic prefixes, so it is not a writer count. Current registry joins show 21 schema-declared literals, 22 FactType-domain mappings, and zero exact registrations in the specific Stormnight factory. Raw AST/registry CSV and summaries are under `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/`. Continue identifying actual persisted batch producers and classifying only those against Owner/FactType/EventSchema and readers. This does not close H7.
