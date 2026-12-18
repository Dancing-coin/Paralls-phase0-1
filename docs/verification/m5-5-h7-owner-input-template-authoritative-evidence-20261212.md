# M5-5 H7 owner-input template evidence refinement

Date: 2026-12-12  
Scope: direct registry and Pack evidence for the Information and Ownership rows in the 89-name H7 candidate template.  
Classification: static evidence refinement. No runtime, Pack, common-boundary, ref, commit or push change was made.

## Information rows

The template now records directly supported fields for:

- `gameplay.information.siege_report_published@1` mapped to `Information`, `fact:information:siege:report`, primitive `machine`, identity `entity_ref`, recipient-private visibility through `recipient_of(subject)`, stream pattern `gameplay:information:report:{recipient_ref}:{report_ref}`, schema version `1`, and digest `sha256:information:siege-report-published:v1`.
- `gameplay.information.knowledge_updated@1` mapped to `Information`, `fact:information:siege:report_knowledge`, primitive `machine`, identity `collection_ref`, recipient-private visibility through `recipient_of(subject)`, stream pattern `gameplay:information:knowledge:{recipient_ref}:{report_event_id}`, schema version `1`, and digest `sha256:information:knowledge-updated:v1`.

The reader and replay references are limited to the existing `GameplayReadAs`, Information runtime and checkpoint-plus-tail evidence. The current 89-row registry join still reports no exact factory membership for these rows, so append-time EventSchema enforcement remains open.

## Ownership rows

The seven Ownership candidates now record only the direct EventSchema registration and digest evidence from `backend/app/gameplay/ownership_event_schema.py`.

- Bond events remain `unmapped` in the source evidence status and are marked `schema-only-evidence` in the decision fields.
- `right_granted` and `right_transferred` retain `contract-only` source status and are also marked `schema-only-evidence` because their EventSchema registration is explicit while the candidate join has no exact Pack FactType mapping.
- No canonical Owner, Bond FactType, stream, scope, visibility, producer capability or reader contract was inferred. The existing Ownership Bond Pack declaration and runtime projection do not by themselves close the event-level canonical mapping or formal subject-facing read contract.

The edited artifact is `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. This refinement initially validated the 89-name slice at 89 data rows and 26 columns. H-A-1012 later expanded the same owner-input CSV to 127 unique candidates. H-A-1017 reconciles all 127 rows against the current governed-contract catalog partitions while retaining the 89-name slice counts separately.

H7 remains open for authoritative event classification, missing Owner/FactType mappings, multi-contract transaction semantics and the staged shared EventStore capability decision.

## Frost Farm sample event

`farm.crop_frost_evaluated` was added to the owner-input CSV after tracing the 267-call append inventory. `FrostFarmAuthority.settle` constructs the event through `SettlementPlan` and appends it. Its package manifest is explicitly `sample` and names `farm.crop_frost_evaluated:v1`, but the event has no central EventSchema registration, catalog contract, exact Pack FactType mapping, or app-tree caller found. The row remains `unmapped`; canonical mapping fields are blank. Evidence: `docs/verification/m5-5-h7-frost-farm-bound-command-trace-20261213.md`.

## ReferenceData rows

The three dynamically constructed ReferenceData events now record the direct alias evidence for `fact:information:*:dataset_status`.

- Owner is `Information`, primitive is `machine`, identity is `collection_ref`, stream pattern is `gameplay:reference_data:{dataset_ref}`, projection scope is `authority_only`, and visibility is private to `role:information_authority`.
- The Pack schema alias is `reference_data_dataset_status_v1`. Each event has version `1` and its explicit digest from `reference_data_event_schema.py`.
- The producer and lifecycle path is `ReferenceDataAuthority` under `authority:reference_data`. `ReferenceDataAuthority.view_for`, `ReferenceDataAuthority.replay`, and the branch-preview consumer are recorded as bounded reader/replay evidence.

The rows remain `unmapped` in the original 89-name evidence status because the current join compares exact event names to Pack schema refs and does not resolve this alias as an exact event-level match. No `GameplayReadAs` dataset reader or common-boundary capability enforcement was inferred.

## Stormnight factory row

The `world.stormnight.spatial_snapshot_committed` row records the direct factory registration, schema version `1`, and digest `sha256:stormnight-spatial-source-v1`. The candidate join contains no direct Pack FactType, canonical Owner, stream, scope, visibility, producer capability or reader/replay contract for this event, so its decision remains `schema-only-evidence`.

## Additional schema-bundle rows

The template also records direct version/digest evidence for 15 candidates declared in current schema bundles. They cover construction jobs and lifecycle/maintenance/output events, Economy production-output market eligibility, Inventory production-output custody, and `pack.migrated`.

These rows retain their original `unmapped` or `contract-only` evidence status. The schema declarations establish schema identity only. They do not establish canonical Owner, Pack FactType, stream, scope, visibility, producer capability or reader/replay closure.

The same direct schema-only treatment initially covered 15 Ecology and Organization/Government/Social platform candidates. Their OGS or general-Ecology bundle registrations provide version `1` and explicit digests. H-A-1017 subsequently changed the governed-catalog status of five matching candidates to `contract-only`; schema evidence still does not establish canonical Owner, FactType or runtime authority mapping.

## Inventory output custody row

The `gameplay.inventory.production_output_received@1` row now records direct source-contract evidence from the closed generic family and `InventoryAuthorityService`. The evidence identifies the Inventory principal, holder stream pattern, holder identity, project scope and visibility, production-output-custody capability, source certification and Inventory revision participants, and bounded projector/receipt/checkpoint replay references.

The row is `contract-only` in the reconciled 127-row catalog join and uses `source-contract-evidence` as its decision status. The current source has no exact Pack FactType row and the Stormnight factory does not register the opt-in Inventory output-custody schema. No canonical FactType, primitive, central registration path or cross-stream transaction ownership was inferred.

Evidence: `docs/verification/m5-5-h7-inventory-output-custody-evidence-20261212.md`; template: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`.

## Package migration row

The `pack.migrated` row now records direct platform control-plane evidence. `PackageMigrationAuthority` emits the version `1` event on `platform:rule-packs:{world_ref}` with authority-only visibility. `resolve_package_set_at` validates the migration chain and reconstructs the active package set at a sequence. The row is classified as `migration-only` and remains `unmapped` in the gameplay candidate join. No gameplay Owner, FactType primitive or L3 capability mapping was inferred.

Evidence: `docs/verification/m5-5-h7-pack-migration-event-evidence-20261212.md`; template: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`.

## Ecology regional period close row

The `gameplay.ecology.region_period_closed@1` row now records direct source-contract evidence from `EcologyPlatformAuthority`, `EcologyPlatformProjector` and the governed regional-period-close descriptor. The evidence identifies the Ecology principal, close stream, `close_ref` identity, project scope/visibility, capability, source revision-vector participants and bounded replay references.

The row is `contract-only` in the reconciled 127-row catalog join and uses `source-contract-evidence`. No Pack FactType, primitive, central factory registration or authenticated L3 capability binding was inferred.

Evidence: `docs/verification/m5-5-h7-ecology-region-close-evidence-20261212.md`; template: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`.

## Population cadence rows

The two Population cadence rows now contain direct control-plane/source-contract evidence. `population.cadence.admitted` is emitted by `RuntimeCadencePublisher.__call__` under `world_runtime.cadence` on `population-cadence:{world_ref}` and is rebuilt by the checkpoint/tail recovery path. `population.cadence.revoked` is emitted by `RuntimeCadencePublisher.revoke_cadence` under `world_admin` on `population-cadence-revocation:{world_ref}` under `world-admin:population-cadence-revocation@1`; Economy and Inventory readers pin and reject revoked cadence inputs.

The rows record project scope/visibility, `cadence_id` identity, transaction participants and bounded reader/replay references. They remain `unmapped` in the original join and use `source-contract-evidence`. No canonical gameplay Owner, FactType, EventSchema declaration or L3 producer capability was inferred. Evidence: `docs/verification/m5-5-h7-population-cadence-evidence-20261213.md`.

## Population activation rows

The three Population activation rows now contain direct control-plane/source-contract evidence. `population.activation.committed` is emitted by `ProfileActivationAuthority.commit` on `population:{world_ref}` and is validated by `ActivationSourceReader`, Presence admission and downstream lifecycle readers. Production composition binds the source producer to the configured `population:siming` default. `population.activation.pending_recorded` and `population.activation.released` are emitted by `ProfileActivationAuthority` under `world_runtime.activation_authority` and are rebuilt by the lock, pending and exact lifecycle replay paths.

The rows record project scope/visibility, profile or change identity, activation and lock participants, and bounded reader/replay references. They remain `unmapped` in the original join and use `source-contract-evidence`. The test-only activation schema registration does not establish a production central EventSchema mapping. No canonical gameplay Owner, FactType, primitive, production EventSchema declaration or L3 producer capability was inferred. Evidence: `docs/verification/m5-5-h7-population-activation-evidence-20261213.md`.

## Survival need and consumption rows

The two Survival rows now contain direct source-contract evidence. `SurvivalAuthority.settle_tick` and `build_due_tick_fragment` emit `gameplay.survival.need_tick`, while `SurvivalAuthority.settle_consumption` emits `gameplay.survival.consumption_accepted`. Both use the `actor_gameplay.survival_domain` principal, the `gameplay:survival:{actor_ref}` stream, current stream-head concurrency, project visibility and exact idempotency replay checks. `SurvivalProjector` rebuilds need state and stream revisions, and the checkpoint/tail entry point is `SurvivalAuthority.projector(checkpoint_at=...)`.

The rows remain `unmapped` in the original join and use `source-contract-evidence`. No Survival Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability is present, so no canonical FactType, primitive or schema identity was inferred. The bakery mirror is recorded only as a read-only `need_tick` consumer. Evidence: `docs/verification/m5-5-h7-survival-need-consumption-evidence-20261213.md`; focused raw test output: `F:/paralls-verification/thread-a/h7-survival-need-consumption-tests-20261213-01/pytest.log`.

## Economy purchase-posted ruling packet

`gameplay.economy.purchase_posted` has two direct writers under the same Economy principal and buyer stream family. General quote settlement and Organization-scheduled procurement differ in admission contract, source/read revision set, payload provenance and receipt audience. The current Pack and EventSchema registry do not resolve the event, and `EconomyProjector` has no dedicated buyer-scoped purchase projection. The row remains unresolved pending an owner ruling on shared canonical identity versus a distinct scheduled-procurement event. Evidence: `docs/verification/m5-5-h7-economy-purchase-posted-ruling-packet-20261213.md`; raw tests: `F:/paralls-verification/thread-a/h7-economy-purchase-posted-conflict-tests-20261213-01/pytest.log`.
## Production completion evidence row

The `gameplay.construction_production.work_completion_evidence_recorded` row now records direct source-contract evidence from `ConstructionProductionAuthority.record_completed_work_evidence`. The evidence identifies the Production principal, facility stream, `evidence_ref` identity, project scope, actor-scoped visibility, completed-run and contribution source participants, owner/actor readers, Population Continuity and Bakery consumers, and checkpoint/tail replay references.

The row remains `unmapped` in the original join and uses `source-contract-evidence`. No Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability is present. Evidence: `docs/verification/m5-5-h7-production-completion-evidence-source-contract-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-production-completion-evidence-tests-20261213-01/pytest.log`.

## Facility operational verification row

The `gameplay.construction_production.facility_operationally_verified` row now records direct source-contract evidence from `ConstructionProductionAuthority.verify_facility_operationally`, the governed operational-verification contract and downstream facility/public-use and commissioning-review readers. The evidence identifies the Construction/Production principal, facility stream, `facility_ref` identity, project scope and visibility, run/facility/source revision participants, owner receipt, projector checkpoint/tail replay and downstream source pins.

The row remains `contract-only` in the original join and uses `source-contract-evidence`. No Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability is present. Evidence: `docs/verification/m5-5-h7-facility-operational-verification-source-contract-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-facility-operational-verification-tests-20261213-01/pytest.log`.

## Facility public-use enablement row

The `gameplay.construction_production.facility_public_use_enabled` row now records direct source-contract evidence from the oven and reinforced-mill writer paths. Both use `actor_gameplay.construction_production_domain`, `gameplay:construction_production:{facility_ref}`, `facility_ref` identity, project scope/visibility and current-head/source revision checks. The evidence records the two governed lifecycle contracts, variant-specific facility admission and reinforcement provenance, Construction projector replay and public-workshop/public-milling readers.

The row remains `contract-only` in the original join and uses `source-contract-evidence`. No Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability is present. Evidence: `docs/verification/m5-5-h7-facility-public-use-source-contract-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-facility-public-use-tests-20261213-01/pytest.log`.

## Public project step completion ruling packet

`gameplay.construction_production.public_project_step_completed` has two direct writers under the same Construction/Production principal, facility stream family, project visibility and governed lifecycle contract. The package-selected bounded-project-budget path emits `family_ref=bounded_project_budget@1` with package binding and source-work-order provenance. The fixed workshop-bench path emits `project-step:public-project:workshop-bench@1` from the exact work order. Economy budget readers branch on the family and source activity, so the canonical question is whether both paths share one fact with contract-specific provenance or require distinct event identities and migration reads.

The row remains unresolved. No canonical Owner, FactType, primitive or EventSchema mapping was inferred. Evidence: `docs/verification/m5-5-h7-public-project-step-completion-ruling-packet-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-public-project-step-conflict-tests-20261213-01/pytest.log`.

## Facility decommission ruling packet

`gameplay.construction_production.facility_decommissioned` has two direct writers under the same Construction/Production principal, facility stream family, project visibility and terminal lifecycle outcome. The generic `facility_lifecycle_transition@1` path resolves an active Pack binding for the facility kind. The reinforced-mill path uses the fixed industrial-facilities v3 package, descriptor, capability and reinforcement provenance. Both are covered by the EventSchema and projector, but their package/family contracts and source predicates differ.

The row remains unresolved pending a ruling on shared canonical lifecycle identity versus distinct event identities with migration reads. Evidence: `docs/verification/m5-5-h7-facility-decommission-ruling-packet-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-facility-decommission-conflict-tests-20261213-08/pytest.log`.

## Facility repair rows

The `gameplay.construction_production.facility_repaired` and `gameplay.construction_production.facility_repair_compensated` rows now record direct source-contract evidence from `ConstructionProductionAuthority.settle_facility_repair` and `compensate_facility_repair`. Both use `actor_gameplay.construction_production_domain`, `gameplay:construction_production:{facility_ref}`, `facility_ref` identity, project scope/visibility and the governed `inf:construction-facility-repair@1` contract. The evidence records repair and compensation source participants, projector validation, project receipts and checkpoint/tail replay.

Both rows remain `contract-only` in the original join and use `source-contract-evidence`. No Pack FactType, central EventSchema registry mapping beyond the existing schema declarations or authenticated L3 producer capability was inferred. Evidence: `docs/verification/m5-5-h7-facility-repair-source-contract-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-facility-repair-tests-20261213-11/pytest.log`.

## Construction maintenance rows

The three Construction maintenance rows now record direct source-contract evidence. `settle_maintenance_obligation` writes `maintenance_obligation_created`, `apply_maintenance_state` writes `maintenance_state_applied` through the closed semantic state-owner contract, and `open_maintenance_state_obligation` writes `maintenance_state_obligation_opened` from the applied-state source under the expiry policy. All use `actor_gameplay.construction_production_domain`, `gameplay:construction_production:{facility_ref}`, project scope/visibility and Construction projector/lifecycle replay. Ecology consumer contracts for the obligation-created event are recorded as readers.

All three rows remain `contract-only` in the original join and use `source-contract-evidence`. No Pack FactType, canonical registry mapping or authenticated L3 producer capability was inferred. Evidence: `docs/verification/m5-5-h7-maintenance-source-contract-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-maintenance-source-contract-tests-20261213-17/pytest.log`.

## Facility transformation ruling packet

`gameplay.construction_production.facility_transformed` has package-declared transform, identity-upgrade, mill-reinforcement and bakery-reinforcement writers under the same Construction/Production principal, facility stream family, project visibility and projector branch. The paths differ in target kind, package binding, descriptor and declaration digests, capability or family metadata and source predicates.

The row remains unresolved pending a ruling on one canonical transformation fact with typed provenance versus distinct event identities and migration reads. Evidence: `docs/verification/m5-5-h7-facility-transform-ruling-packet-20261213.md`; focused raw tests: `F:/paralls-verification/thread-a/h7-facility-transform-conflict-tests-20261213-14/pytest.log`.
