# M5-5 H7 Organization schedule and role owner-input evidence reconciliation

Date: 2026-12-14  
Scope: five Organization owner-input rows with blank decision evidence in snapshot 80.  
Classification: source writer, current caller, reader/replay, and registry trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Schedule batch

`OrganizationAuthority.record_schedule` selects four event types in one organization schedule batch: `gameplay.organization.membership_recorded`, `gameplay.organization.role_term_recorded`, `gameplay.organization.shift_offer_recorded`, and `gameplay.organization.work_order_recorded`. The current `main.py` composition invokes `record_schedule`. The method freezes organization and recipient data into the batch and applies the caller's visibility scope to the four events.

`OrganizationAuthority.schedule_view_for` reads these schedule records. The Population member-ledger reader consumes membership records, `organization_due_source` consumes work-order records, and authorized cadence publication validates schedule events. Those paths are direct reader evidence and do not establish canonical Owner or FactType mappings.

## Role assignment writer candidate

`OrganizationAuthority.settle_role_assignment` constructs and appends one `gameplay.organization.role_assigned` event after role validation and exact idempotent-retry checks. No current `backend/app` caller to this durable writer was found. The static `assign_role` validator and bakery setup references do not append this event. No current production reader or replay consumer was found.

## Registry and snapshot reconciliation

Exact central Stormnight registration, governed contract/descriptor, and Pack FactType mappings were absent for all five event types. No exact EventSchema registration was found. The four schedule events remain `unmapped` with source-append evidence. `role_assigned` remains a callable `writer-candidate` because its durable writer has no current app caller or reader evidence. Canonical Owner, FactType, stream mapping, scope, visibility mapping, producer capability, and participant fields remain blank.

Append snapshot `20261214-81` carries forward all 271 source rows unchanged from snapshot 80. The paired owner-input snapshot preserves 449 unique events and counts 19 `canonical-evidence`, 176 `contract-only`, and 254 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-81/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-81/owner-input-template.csv`

## Verification and limits

- Static source review confirmed the four-event schedule batch, its current app caller, the role writer, and bounded reader paths.
- Snapshot checks verified 271 unique append keys, 449 unique owner-input events, unchanged evidence totals, and five rows retaining blank canonical fields.
- No focused pytest suite was rerun because this was a CSV and documentation evidence update only.
- Harness `docs` and `git diff --check` are recorded in the H-A-1191 ledger entry.
- `.harness` received no run artifacts.

This refines source evidence for five H7 candidates. Canonical Owner and FactType mappings, producer capability, the remaining blank owner-input decisions, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
