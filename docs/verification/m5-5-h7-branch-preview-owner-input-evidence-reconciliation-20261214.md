# M5-5 H7 BranchPreview owner-input evidence reconciliation

Date: 2026-12-14  
Scope: four `gameplay.branch_preview.*` owner-input rows with no decision evidence in snapshot 78.  
Classification: source-writer and reader trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Source evidence

`BranchPreviewAuthority.record_isolated_branch_snapshot` writes one `gameplay.branch_preview.isolated_snapshot_recorded` event after validating the branch buffer, scope, idempotency key, and stream revision. `record_isolated_branch_evolution` writes one `gameplay.branch_preview.owner_consequence_applied` event after validating the stored snapshot and evaluated intent. Both create a `GameplayCommandEnvelope`, convert it to an `EventStoreSettlementPlan`, and append a single-event batch.

The accepted supply and inspection flows call `_record_accepted_supply_admission` and `_record_accepted_inspection_admission`. These helpers construct one `gameplay.branch_preview.supply_admission_recorded` or `gameplay.branch_preview.inspection_admission_recorded` event after validating source evidence and candidate pins. Each uses the branch admission stream `gameplay:branch_preview:{branch_ref}`, the implementation principal `authority:branch_preview`, and `creator_debug` visibility. These observed implementation values do not establish canonical mappings.

The current `backend/app` tree constructs `BranchPreviewAuthority` in the batch settlement path to validate and replay an existing branch snapshot. No current `backend/app` caller to the four event-producing entry paths was found. Tests exercise the snapshot/evolution writers directly. Organization and Government promotion methods read and validate supply/inspection admissions as pinned branch evidence. The outbox topics and projections do not introduce more domain event types.

## Registry and snapshot reconciliation

Exact central Stormnight registration, governed contract/descriptor, and Pack FactType mappings were absent for all four event types in the current registry join. The source module declares no `EventSchemaRegistration` for them. The four rows remain `unmapped`; canonical Owner, FactType, stream, scope, visibility, producer capability, and transaction participant fields remain blank. Added source evidence, bounded reader/replay references, and decision references only.

Append snapshot `20261214-79` carries forward all 271 source rows unchanged from snapshot 78. The paired owner-input snapshot preserves 449 unique event candidates and counts 19 `canonical-evidence`, 176 `contract-only`, and 254 `unmapped`. Four previously blank decision rows now use `source-append-candidate-unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-79/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-79/owner-input-template.csv`

## Verification and limits

- Static source review confirmed the four event-producing methods, branch stream/principal/visibility inputs, source-validation order, and current read paths.
- Snapshot checks verified 271 unique append keys, 449 unique owner-input events, unchanged status totals, and four candidate rows retaining blank canonical mappings.
- No focused pytest suite was rerun because this was a CSV and documentation evidence update only.
- Harness `docs` and `git diff --check` are recorded in the H-A-1189 ledger entry.
- `.harness` received no run artifacts.

This refines source evidence for four H7 candidates. Canonical Owner and FactType mappings, producer capability, shared append-boundary enforcement, remaining H7 decisions, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
