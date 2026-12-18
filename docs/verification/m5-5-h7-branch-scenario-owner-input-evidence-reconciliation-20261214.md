# M5-5 H7 branch-scenario owner-input evidence reconciliation

Date: 2026-12-14  
Scope: three downstream branch-scenario event candidates with blank decision evidence in snapshot 79.  
Classification: source writer, admission dependency, and projection trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Source evidence

`GovernmentAuthority.settle_branch_inspection` selects `gameplay.government.branch_inspection_recorded` after validating a passed BranchPreview inspection admission. `settle_branch_inspection_remediation` selects `gameplay.government.branch_inspection_remediation_recorded` after validating a failed inspection admission. Both append one event to the Government branch-scenario stream using `GameplayCommandEnvelope` and `EventStoreSettlementPlan`, with `creator_debug` visibility.

`OrganizationAuthority.settle_branch_commerce_commitment` selects `gameplay.organization.branch_commerce_commitment_recorded` after validating the Organization source revision and optional BranchPreview supply admission. It appends one event to the Organization branch-scenario stream with `creator_debug` visibility. BranchPreview accepted inspection, remediation, and supply flows call these settlement methods. Government and Organization `branch_scenario_projection` methods read the resulting events. Outbox projections do not add domain event types.

## Registry and snapshot reconciliation

Exact central Stormnight registration, governed contract/descriptor, and Pack FactType mapping were absent for these three event types in the current registry join. No exact EventSchema declaration was found. All three remain `unmapped`; canonical Owner, FactType, stream, scope, visibility, producer capability, and participant fields remain blank. Source stream, principal, `creator_debug` visibility, and admission dependencies are recorded only as implementation evidence.

Append snapshot `20261214-80` carries forward all 271 source rows unchanged from snapshot 79. The paired owner-input snapshot preserves 449 unique candidates and counts 19 `canonical-evidence`, 176 `contract-only`, and 254 `unmapped`. Three previously blank decision rows now use `source-append-candidate-unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-80/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-80/owner-input-template.csv`

## Verification and limits

- Static source review confirmed the three selected event types, admission checks, branch-scenario append paths, and projection readers.
- Snapshot checks verified 271 unique append keys, 449 unique owner-input events, unchanged status totals, and three candidates retaining blank canonical mappings.
- No focused pytest suite was rerun because this was a CSV and documentation evidence update only.
- Harness `docs` and `git diff --check` are recorded in the H-A-1190 ledger entry.
- `.harness` received no run artifacts.

This refines source evidence for three H7 candidates. Canonical Owner and FactType mappings, producer capability, shared append-boundary enforcement, remaining H7 decisions, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
