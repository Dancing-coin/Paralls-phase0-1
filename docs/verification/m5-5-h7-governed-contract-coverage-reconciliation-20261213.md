# M5-5 H7 governed-contract coverage reconciliation

Date: 2026-12-13  
Scope: reconcile every event in the 127-row H7 owner-input CSV against the current `GovernedAuthorityContractCatalog` partitions.  
Classification: static current-source catalog join plus bounded Government writer/reader review and focused tests. No runtime, Pack, Owner declaration, shared append boundary or ref changed.

## Reconciliation result

The original crosswalk did not count all current catalog partitions consistently. The H7 triage definition classifies an event as `contract-only` when at least one exact-event `GovernedAuthorityContractCatalog` contract exists and neither exact Pack FactType mapping nor exact Stormnight factory registration exists. The CSV had 16 such events marked `unmapped`. Four other rows undercounted the number of distinct matching contract refs.

The 16 status corrections are:

- `gameplay.construction_production.production_output_certified@1` — 1 contract.
- `gameplay.ecology.region_period_closed@1` — 1 contract.
- `gameplay.government.notice_audit_recorded@1`, `permit_inspection_case_recorded@1`, `policy_lifecycle_recorded@1`, and `tax_treasury_project_proposed@1` — 1 each.
- `gameplay.inventory.production_output_received@1` — 1 contract.
- `gameplay.organization.commitment_budget_proposed@1`, `lifecycle_transitioned@1`, `membership_delegation_recorded@1`, and `operating_period_recorded@1` — 1 each.
- `gameplay.social.household_group_recorded@1`, `identity_relationship_recorded@1`, `norm_conflict_recorded@1`, `population_signal_recorded@1`, and `private_projection_recorded@1` — 1 each.

For all 16, the original `unmapped` classification is corrected to `contract-only`, and `governed_contract_count` is set to one. Existing source notes and evidence refs are retained. The Government rows also receive the direct writer/replay findings below. The other rows receive catalog-coverage evidence only, which does not classify their production writer paths.

The four count-only corrections preserve each row's current evidence status and any pending ruling:

| Candidate | Previous count | Current distinct contract refs |
| --- | ---: | ---: |
| `gameplay.construction_production.facility_decommissioned` | 1 | 2 |
| `gameplay.construction_production.facility_transformed` | 3 | 4 |
| `gameplay.economy.package_declared_negotiated_exchange_settled` | 2 | 4 |
| `gameplay.economy.budget_reserved` | 1 | 2 |

The extra matching contract records do not independently establish distinct canonical facts or require event splitting. Existing semantic ruling notes for decommission and transform remain in place.

## Government writer and read-path distinction

Four Government platform candidates have direct append methods on `GovernmentAuthority`. The methods require an active, exact package capability binding, validate the event-specific intent and revisions, construct the governed event batch, and call the shared store. The current `backend/app` search found no production caller of these four methods. `OrganizationGovernmentSocialProjector` replays the resulting records and is read-only. The current Stormnight factory does not register the four-event OGS schema bundle, although `register_organization_government_social_platform_event_schemas` declares their v1 schemas.

| Candidate | Writer API and contract | Stream and scope | Replay |
| --- | --- | --- | --- |
| `gameplay.government.policy_lifecycle_recorded@1` | `GovernmentAuthority.record_admitted_platform_government_policy_lifecycle`; `inf:government-jurisdiction-policy@1` | `gameplay:government:{jurisdiction_ref}`; project | `OrganizationGovernmentSocialProjector.rebuild` |
| `gameplay.government.permit_inspection_case_recorded@1` | `GovernmentAuthority.record_admitted_platform_government_case`; `inf:government-permit-inspection-enforcement@1` | `gameplay:government:case:{case_ref}`; project | OGS projector; `EconomyPlatformAuthority` recipe source reader |
| `gameplay.government.tax_treasury_project_proposed@1` | `GovernmentAuthority.record_admitted_platform_government_tax_project`; `inf:government-tax-treasury-project@1` | `gameplay:government:{jurisdiction_ref}`; authority-only | OGS projector |
| `gameplay.government.notice_audit_recorded@1` | `GovernmentAuthority.record_admitted_platform_government_notice`; `inf:government-notice-audit@1` | `gameplay:government:{jurisdiction_ref}`; contract declares mixed scope, writer event is project-visible | OGS projector |

`gameplay.government.branch_inspection_recorded` and `branch_inspection_remediation_recorded` remain `unmapped` with zero governed contracts. `GovernmentAuthority.settle_branch_inspection` and `settle_branch_inspection_remediation` append them only to the branch-specific Government scenario stream with `creator_debug` visibility. `BranchPreviewScenarioRuntime` calls those methods after preview evaluation. The scenario projection and later promotion methods read the records; promotion writes a separate `gameplay.government.inspection_recorded` event on the production Government stream. The two branch event names are not counted as production inspection writers.

All 20 corrected rows leave canonical Owner, FactType, primitive, canonical stream identity, producer capability and cross-owner transaction mapping untouched. Governed contract metadata and package binding checks are source evidence. They do not establish the authenticated L3 producer capability required for H7 closure.

## Verification

The 127 CSV names were joined against `contracts`, `organization_government_social_platform_contracts`, `inventory_platform_contracts`, `ecology_platform_contracts`, `economy_platform_contracts`, and `closed_family_contracts` in the current A-worktree source. Matching contract refs were de-duplicated by `contract_ref`. The exact Pack FactType and Stormnight-factory flags already present in the CSV were used to apply the documented status rule.

The branch scenario, inspection promotion, OGS descriptor, OGS platform runtime, OGS schema, OGS family matrix/success matrix and OGS recipe-acceptance tests returned `91 passed, 2 warnings`.

This reconciles catalog evidence for the known 127 candidates. It does not prove completeness of the 267 append-call candidates, production caller coverage, canonical Owner/FactType mappings, shared EventStore capability enforcement, integration, deployment or M8.

## Follow-up candidate from append-site trace — H-A-1018

The 267-call direct append inventory exposed one sample event outside the earlier `gameplay.*` candidate extraction: `farm.crop_frost_evaluated`. H-A-1018 traces its `FrostFarmAuthority.settle` batch to `GameplayEventStore.append_batch`, records that no caller was found under `backend/app`, and adds the row to the owner-input CSV. The current 128-row distribution is 3 `canonical-evidence`, 75 `contract-only`, and 50 `unmapped`. The new row has zero governed contracts and no exact Stormnight or Pack FactType mapping. See `m5-5-h7-frost-farm-bound-command-trace-20261213.md`.
