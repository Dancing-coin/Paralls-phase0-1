# M5-5 H7 candidate Owner-input triage

Date: 2026-12-12  
Scope: the 89 current candidate event names joined in H-A-905.  
Classification: static triage for project-lead and domain-owner input. No source, Pack, common-boundary or ref change was made.

## Status definitions

- `canonical-evidence` means the current join found an exact Stormnight event-type registration or an exact Pack FactType mapping. It is not a complete capability proof.
- `contract-only` means the governed catalog contains at least one contract for the event, while the join found no exact Pack FactType mapping or exact Stormnight event-type registration.
- `unmapped` means the current join found neither of those two forms of evidence. Runtime and test hits may still exist.

## Triage groups

### Canonical-evidence groups

- `information` — 2: `gameplay.information.knowledge_updated@1`, `gameplay.information.siege_report_published@1`
- `stormnight` — 1: `world.stormnight.spatial_snapshot_committed`

### Contract-only groups

- `construction_production` — 11: `facility_decommissioned`, `facility_operationally_verified`, `facility_public_use_enabled`, `facility_repair_compensated`, `facility_repaired`, `facility_transformed`, `maintenance_obligation_created`, `maintenance_state_applied`, `maintenance_state_obligation_opened`, `production_output_certified@1`, `public_project_step_completed`
- `contract` — 3: `record_created`, `record_fulfilled`, `service_completion_recorded`
- `economy` — 6: `account_credited`, `account_debited`, `dynamic_quote_published`, `package_declared_negotiated_exchange_settled`, `production_output_market_eligible@1`, `wage_accrued`
- `ecology` — 1: `region_period_closed@1`
- `government` — 9: `drought_advisory_issued`, `drought_assessment_acknowledged`, `notice_audit_recorded@1`, `permit_inspection_case_recorded@1`, `policy_lifecycle_recorded@1`, `public_milling_notice_recorded`, `public_project_execution_acknowledged`, `public_workshop_notice_recorded`, `tax_treasury_project_proposed@1`
- `inventory` — 1: `production_output_received@1`
- `organization` — 12: `commitment_budget_proposed@1`, `lifecycle_transitioned@1`, `membership_delegation_recorded@1`, `operating_period_recorded@1`, `operating_window_closed`, `operating_window_due_recorded`, `operating_window_opened`, `production_work_contribution_accepted`, `public_milling_activity_recorded`, `public_project_execution_recorded`, `public_workshop_activity_recorded`, `work_order_fulfilled`
- `ownership` — 2: `right_granted`, `right_transferred`
- `social` — 5: `household_group_recorded@1`, `identity_relationship_recorded@1`, `norm_conflict_recorded@1`, `population_signal_recorded@1`, `private_projection_recorded@1`

### Unmapped groups

- `activation` — 3: `population.activation.committed`, `population.activation.pending_recorded`, `population.activation.released`
- `branch_preview` — 4: `inspection_admission_recorded`, `isolated_snapshot_recorded`, `owner_consequence_applied`, `supply_admission_recorded`
- `cadence` — 2: `population.cadence.admitted`, `population.cadence.revoked`
- `construction_production` — 5: `construction_job_completed@1`, `construction_job_failed@1`, `construction_job_started@1`, `facility_acquired`, `work_completion_evidence_recorded`
- `economy` — 1: `gameplay.economy.purchase_posted`
- `effect` — 1: `semantic.effect.settled`
- `government` — 2: `branch_inspection_recorded`, `branch_inspection_remediation_recorded`
- `migrated` — 1: `pack.migrated`
- `organization` — 7: `branch_commerce_commitment_recorded`, `commerce_budget_authorized`, `membership_recorded`, `role_assigned`, `role_term_recorded`, `shift_offer_recorded`, `work_order_recorded`
- `ownership` — 5: `bond_expired`, `bond_granted`, `bond_revoked`, `bond_superseded`, `bond_transferred`
- `reference_data` — 3: `gameplay.reference_data.dataset_corrected`, `gameplay.reference_data.dataset_registered`, `gameplay.reference_data.dataset_revoked`
- `survival` — 2: `gameplay.survival.consumption_accepted`, `gameplay.survival.need_tick`

The unqualified names in family sections preserve the current crosswalk's family-local display form. The joined CSV under `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/` retains the full event names and source-hit columns.

The same evidence directory now contains `owner-input-template.csv`, with one row per candidate and blank fields for event class, canonical Owner, FactType, primitive, EventSchema identity, stream, scope, visibility, producer capability, transaction participants, reader/replay references and decision status.

H-A-1017 reconciled the then-current 127-row CSV against the six catalog partitions. H-A-1018 added `farm.crop_frost_evaluated`, a sample-package event found in a bound-command append path but outside the earlier `gameplay.*` literal extraction. The CSV now contains 128 unique candidates; the 89-name groups above remain the historical crosswalk slice. Current full-CSV counts and the sample-event limits are recorded in `m5-5-h7-current-canonical-registry-coverage-20261212.md` and `m5-5-h7-frost-farm-bound-command-trace-20261213.md`.

## Required input order

1. Mark each unmapped event as canonical v2 FactType, legacy/control-plane event, or migration-only event.
2. For each canonical event, provide Owner, FactType ID and primitive, EventSchema version/digest, canonical stream and identity, scope, visibility and authenticated producer capability.
3. Resolve contract-only groups where catalog metadata is reused across different owners, streams or replay readers.
4. Approve the common append-boundary enforcement stage after the event-level mapping is authoritative.

This triage narrows the required decisions. It does not infer ownership from event prefixes, implementation principal strings, test names or catalog presence.

## Direct-evidence refinement recorded after template creation

The companion owner-input template now contains direct evidence fields for the two Information canonical-evidence rows. The rows identify the Information Owner, Pack FactType, machine primitive, schema version and digest, stream pattern, identity, recipient-private visibility and bounded reader/replay references.

The seven Ownership rows contain explicit EventSchema registration, version and digest evidence. Bond rows remain in the `unmapped` source group and the two right rows remain in `contract-only`. Their decision fields use `schema-only-evidence` because the current 89-name join has no exact event-level Pack FactType mapping. This refinement does not change the triage groups or authorize Owner, FactType, stream, scope, visibility, producer capability or reader inference for Ownership.

Evidence: `docs/verification/m5-5-h7-owner-input-template-authoritative-evidence-20261212.md`; template: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`.

The same template refinement now records direct alias evidence for the three ReferenceData lifecycle events. They resolve to the Information-owned `fact:information:*:dataset_status` FactType through `reference_data_dataset_status_v1`, with authority-only scope, private role visibility and the existing ReferenceData reader/replay paths. Their source evidence status remains `unmapped` because the 89-name join does not treat the alias as an exact event-level Pack mapping. No actor-facing dataset `GameplayReadAs` mapping was inferred.

The sole exact Stormnight factory candidate, `world.stormnight.spatial_snapshot_committed`, now has its registered schema version and digest recorded in the template. It remains without an inferred Owner or FactType mapping because the current join provides no direct Pack, stream, visibility or reader contract.

The template additionally records schema-bundle version/digest evidence for 15 construction, Economy, Inventory and package-migration candidates. Their original triage groups are unchanged. Schema declaration alone does not authorize an Owner, FactType, stream, scope, visibility, producer capability or reader mapping.

It now also records schema-bundle evidence for 15 Ecology and Organization/Government/Social platform candidates. These rows remain in their original `unmapped` groups and carry schema identity only.

## Economy multi-contract follow-up

The six Economy candidates with multiple governed contracts now have a separate transaction matrix in `docs/verification/m5-5-h7-economy-multi-contract-transaction-matrix-20261212.md`.

The matrix records direct append evidence and the contract-provided owner, scope, stream and replay-reader differences for `account_debited`, `account_credited`, `dynamic_quote_published`, `package_declared_negotiated_exchange_settled`, `tax_obligation_settled` and `wage_accrued`. It does not select a canonical Owner, FactType or EventSchema. The required ruling is whether each literal is one canonical fact with a contract-specific receipt identity or separate facts that need distinct event names and migration reads.

The Inventory candidate `gameplay.inventory.production_output_received@1` now has direct source-contract evidence from the closed generic family and `InventoryAuthorityService`. It is `contract-only` in the reconciled catalog join because one exact governed contract exists, while the join finds no exact Pack FactType mapping or Stormnight factory registration. Its template decision is `source-contract-evidence`, with Inventory principal, holder stream, project visibility, custody capability, source-certification revision inputs and bounded replay references recorded. This does not close the canonical FactType or cross-stream transaction ruling.

The `pack.migrated` candidate is now classified as `migration-only` from direct `PackageMigrationAuthority` and `resolve_package_set_at` evidence. It remains `unmapped` in the gameplay join because it is a platform control-plane event without a Pack FactType mapping. The template records its platform stream, authority-only scope/visibility and migration replay path without treating the platform principal as a gameplay Owner or L3 capability.

The Ecology candidate `gameplay.ecology.region_period_closed@1` now has direct source-contract evidence from `EcologyPlatformAuthority`, `EcologyPlatformProjector` and the regional-period-close contract descriptor. It is `contract-only` in the reconciled catalog join because one exact governed contract exists, while the join finds no exact Pack FactType mapping or Stormnight factory registration. Its template decision is `source-contract-evidence`, with Ecology principal, close stream, project visibility, capability, revision-vector inputs and bounded replay references recorded.

The two Population cadence candidates now have direct control-plane/source-contract evidence. `population.cadence.admitted` is written by `RuntimeCadencePublisher.__call__` under `world_runtime.cadence` on the world cadence stream and is consumed by the recovery and domain readers. `population.cadence.revoked` is written by `RuntimeCadencePublisher.revoke_cadence` under the explicit world-admin revocation contract and is consumed by Economy and Inventory cadence guards. Both rows remain in the `unmapped` group and use `source-contract-evidence` because no exact Pack FactType, canonical gameplay Owner or EventSchema registry declaration exists. Evidence: `docs/verification/m5-5-h7-population-cadence-evidence-20261213.md`.

The three Population activation candidates now have direct control-plane/source-contract evidence. `population.activation.committed` is written by `ProfileActivationAuthority.commit` on `population:{world_ref}` and is consumed by `ActivationSourceReader`, Presence admission and downstream lifecycle readers. `population.activation.pending_recorded` and `population.activation.released` are written by the activation authority under `world_runtime.activation_authority` and are consumed by lock/pending projections and exact lifecycle replay. All three rows remain in the `unmapped` group and use `source-contract-evidence` because no exact Pack FactType or production central EventSchema declaration exists. Evidence: `docs/verification/m5-5-h7-population-activation-evidence-20261213.md`.

The two Survival candidates now have direct source-contract evidence. `SurvivalAuthority.settle_tick` and `build_due_tick_fragment` write `gameplay.survival.need_tick`; `SurvivalAuthority.settle_consumption` writes `gameplay.survival.consumption_accepted`. Both are owned by `actor_gameplay.survival_domain`, use `gameplay:survival:{actor_ref}`, project visibility and exact idempotency replay checks. `SurvivalProjector` rebuilds the event family, while the bakery mirror is a read-only `need_tick` reader. Both rows remain in the `unmapped` group and use `source-contract-evidence` because no Survival Pack FactType, central EventSchema declaration or authenticated L3 producer capability exists. Evidence: `docs/verification/m5-5-h7-survival-need-consumption-evidence-20261213.md`.

The Economy candidate `gameplay.economy.purchase_posted` is now a formal ruling packet. `EconomyAuthority.settle_purchase` and `settle_scheduled_procurement` share the event literal, owner principal and buyer stream family, but the scheduled path adds Organization schedule admission, recipient privacy, work-order provenance and a different read/pin set. `EconomyProjector` has no dedicated projection for the buyer-scoped event. The row therefore requires an owner ruling on one canonical fact with contract-specific provenance versus a distinct scheduled-procurement event identity. No canonical mapping was inferred. Evidence: `docs/verification/m5-5-h7-economy-purchase-posted-ruling-packet-20261213.md`.
The Construction/Production candidate `gameplay.construction_production.work_completion_evidence_recorded` now has direct source-contract evidence. `ConstructionProductionAuthority.record_completed_work_evidence` writes the project-scoped, actor-visible event on `gameplay:construction_production:{facility_ref}` after completed-run, contribution, canonical-evidence-ref and current-revision checks. Owner/actor views, Population Continuity admission, Bakery mirror consumption and checkpoint/tail replay are directly covered. The row remains `unmapped` and uses `source-contract-evidence` because no exact Pack FactType, central EventSchema declaration or authenticated L3 capability exists. Evidence: `docs/verification/m5-5-h7-production-completion-evidence-source-contract-20261213.md`.

The Construction/Production candidate `gameplay.construction_production.facility_operationally_verified` now has direct source-contract evidence. `ConstructionProductionAuthority.verify_facility_operationally` writes the project-visible event on `gameplay:construction_production:{facility_ref}` after completed-run, source provenance, facility revision, one-time state and current-head checks. The governed operational-verification contract, Construction projector, public-use readers and commissioning-review source pins are directly covered. The row remains `contract-only` and uses `source-contract-evidence` because no exact Pack FactType, central EventSchema declaration or authenticated L3 capability exists. Evidence: `docs/verification/m5-5-h7-facility-operational-verification-source-contract-20261213.md`.

The Construction/Production candidate `gameplay.construction_production.facility_public_use_enabled` now has direct source-contract evidence across its oven and reinforced-mill writer paths. Both write the project-visible event on `gameplay:construction_production:{facility_ref}` under the Construction/Production principal and share facility identity, current-head checks and projector replay. The two governed lifecycle contracts retain distinct facility admission and reinforcement provenance, and public-workshop/public-milling readers pin those variants. The row remains `contract-only` and uses `source-contract-evidence` because no exact Pack FactType, central EventSchema declaration or authenticated L3 capability exists. Evidence: `docs/verification/m5-5-h7-facility-public-use-source-contract-20261213.md`.

The Construction/Production candidate `gameplay.construction_production.public_project_step_completed` is now a formal ruling packet. The package-selected bounded-project-budget writer and the fixed workshop-bench writer share the event literal, Construction/Production principal, facility stream family, project visibility and governed lifecycle contract, but differ in source admission, step identity, package/family provenance and downstream Economy predicates. The row remains unresolved pending a ruling on one canonical fact with contract-specific provenance versus distinct event identities with migration reads. Evidence: `docs/verification/m5-5-h7-public-project-step-completion-ruling-packet-20261213.md`.

The Construction/Production candidate `gameplay.construction_production.facility_decommissioned` is now a formal ruling packet. The generic `facility_lifecycle_transition@1` writer and the specialized reinforced-mill v3 writer share the event literal, Construction/Production principal, facility stream family, project visibility and terminal lifecycle outcome, but differ in package/family contract, admission predicates and source provenance. The row remains unresolved pending a ruling on shared canonical lifecycle identity versus distinct event identities with migration reads. Evidence: `docs/verification/m5-5-h7-facility-decommission-ruling-packet-20261213.md`.

The Construction/Production candidates `gameplay.construction_production.facility_repaired` and `gameplay.construction_production.facility_repair_compensated` now have direct source-contract evidence. The repair writer and its compensation writer share the Construction/Production principal, facility stream, project visibility, governed repair contract and projector replay. Compensation consumes the repair event and restores its prior condition through a separate append. Both rows remain `contract-only` and use `source-contract-evidence` because no exact Pack FactType, canonical registry mapping or authenticated L3 capability exists. Evidence: `docs/verification/m5-5-h7-facility-repair-source-contract-20261213.md`.

The Construction/Production candidate `gameplay.construction_production.facility_transformed` is now a formal ruling packet. Package-declared transform, identity-upgrade, mill-reinforcement and bakery-reinforcement writers share the event literal, Construction/Production principal, facility stream family, project visibility and projector branch, but differ in target kind, package binding, descriptor/digest, capability or family metadata and source predicates. The row remains unresolved pending a ruling on one canonical transformation fact with typed provenance versus distinct event identities and migration reads. Evidence: `docs/verification/m5-5-h7-facility-transform-ruling-packet-20261213.md`.

The Construction/Production candidates `gameplay.construction_production.maintenance_obligation_created`, `maintenance_state_applied` and `maintenance_state_obligation_opened` now have direct source-contract evidence. Their writers share the Construction/Production principal, facility stream, project visibility and replay spine, while the applied-state path is gated by the closed semantic owner contract and the opened-obligation path by the expiry lifecycle. Ecology consumer contracts are recorded only as readers of `maintenance_obligation_created`. All three rows remain `contract-only` and use `source-contract-evidence` because no exact Pack FactType, canonical registry mapping or authenticated L3 capability exists. Evidence: `docs/verification/m5-5-h7-maintenance-source-contract-20261213.md`.
