# M5-5 H7 Organization and Government runtime append candidate trace

Date: 2026-12-13  
Scope: resolve ten append-payload inventory rows in `organization_government_runtime.py`, joining dynamic helper calls and append batches to their actual caller events.  
Classification: source, caller, catalog, EventSchema, Pack, and bounded test evidence. No runtime, schema, Pack, Owner declaration, or shared append boundary changed.

## Append-site resolution

| Append method | Persisted event candidates | Source distinction |
| --- | --- | --- |
| `GovernmentAuthority._append_commercial_inspection_policy_event` | `commercial_inspection_policy_registered`, `commercial_inspection_policy_revoked` | Its two callers supply one fixed lifecycle event each. |
| `GovernmentAuthority.promote_branch_inspection` | `inspection_recorded` | Revalidates branch admission and scenario evidence, then appends the production Government event. The branch source event is read evidence. |
| `GovernmentAuthority.promote_failed_branch_inspection` | `inspection_recorded` | Revalidates the failed branch source and appends the same production event with `passed=false`. |
| `GovernmentAuthority._settle` | `permit_activated`, `inspection_recorded`, optionally `inspection_obligation_created`, `tax_assessed`, `permit_verified` | Four direct Government methods supply fixed event specs. A failed inspection adds the remediation-obligation event. |
| `OrganizationAuthority.record_grain_intake_from_inventory` | `grain_intake_recorded@1` | Requires the exact Inventory grain receipt and appends an Organization event. |
| `OrganizationAuthority._settle_domain_acceptance_marker_generic` | `grain_intake_recorded@1` | Admitted generic marker recipes use the same event name with `domain_acceptance_marker@1` family metadata. |
| `OrganizationAuthority.record_operating_windows_due_batch` | `operating_window_due_recorded` | One accepted Organization window fragment contributes one event to the atomic multi-stream batch. The Population owner adapter calls this API. |
| `OrganizationAuthority.settle_canonical_weather_front_supply` | `commerce_commitment_accepted` | Commits one Organization-owned, project-visible commitment after validating the Ecology source event and revision. |
| `OrganizationAuthority.settle_canonical_weather_front_supply_fanout` | `commerce_commitment_accepted` | Commits one commitment per validated Organization target in a multi-stream batch. |
| `OrganizationAuthority.promote_branch_supply` | `commerce_commitment_accepted` | Revalidates branch admission evidence, then appends the production Organization commitment event. |

The external append-payload inventory retains 267 rows. These ten rows are now resolved without promoting their source, receipt, replay, or branch-scenario reads to additional producers.

## Added owner-input candidates

Nine event candidates were missing from the H7 owner-input CSV and have been added. Five have exact governed contracts and remain `contract-only` with canonical fields unset:

- Both commercial inspection-policy events match `inf:government-inspection-policy@1`.
- `government.inspection_recorded` matches the failed and passed branch-promotion contracts.
- `organization.grain_intake_recorded@1` matches `inf:domain-acceptance-marker@1` and `inf:organization-grain-intake@1`.
- `organization.commerce_commitment_accepted` matches branch supply promotion and both Ecology weather-supply contracts.

`government.permit_activated`, `government.inspection_obligation_created`, `government.tax_assessed`, and `government.permit_verified` have no exact governed-contract entry in the six catalog partitions. They remain `unmapped` pending authority input.

The grain-intake event has an explicit version 1 declaration in the separate INF-4AP EventSchema helper. The other eight event names have no exact EventSchema registration. None of the nine additions has an exact Stormnight factory registration or Pack FactType mapping. Implementation contract owners and code principals do not fill canonical Owner or producer-capability fields.

The H7 owner-input CSV now has 247 unique event rows across 26 columns. Status counts are 8 `canonical-evidence`, 139 `contract-only`, and 100 `unmapped`. A six-partition catalog join across all rows found zero governed-contract count mismatches.

## Verification and limits

The focused Government policy, regulation, inspection promotion, Organization grain intake, generic acceptance marker, operating-window batch, Organization commerce, and weather-supply edge/fanout tests returned `100 passed, 1 warning`.

This closes only the ten traced append rows. Canonical Owner, FactType, stream, visibility and producer-capability decisions remain open for the added candidates. Other direct append families, full 267-site authorization closure, shared append-boundary enforcement, Architecture v2 acceptance, full backend, Harness `all`, integration, deployment and M8 remain open.
