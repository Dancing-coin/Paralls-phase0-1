# M5-5 H7 Economy Econ1 and scheduled-policy append-row reconciliation — 2026-12-14

## Scope

Resolved two shared append-helper rows in the H7 crosswalk using the current Econ1 and Economy runtime source plus `backend/app` caller searches. No runtime, schema, Pack, canonical mapping, or shared EventStore policy changed.

## Writer mapping

`Econ1EconomyAuthority._settle` serializes the event selected by its public owner methods into a project-visible `SettlementPlan` and appends to the supplied Economy stream.

| Writer method | Persisted event | Caller and branch evidence |
| --- | --- | --- |
| `accrue_wage` | `gameplay.economy.wage_accrued` | Validates completed work evidence. Called by Bakery reference runtime and obligation settlement adapters. |
| `mark_overdue` | `gameplay.economy.wage_overdue` | Sets the accrual status to overdue. No `backend/app` caller was found. |
| `settle_purchase` | `gameplay.economy.purchase_posted` | Validates quote, quote identity and amount. Called by the Bakery reference path. Existing `purchase_posted` semantic ruling remains authoritative. |
| `settle_sale` | `gameplay.economy.sale_posted` | Appends the supplied sale posting. Called by the Bakery reference path. |
| `settle_period_close` | `gameplay.economy.business_period_closed` | Validates period closure against overdue obligations, then appends the closed period. Called by Bakery reference paths. |

Wage-prefixed events receive scoped wage projection outbox entries. Projector and replay references are readers. The Bakery reference call paths establish reachable source routes and do not establish deployment exercise.

`EconomyAuthorityService._append_scheduled_transfer_policy_event` creates an authority-only scheduled-transfer policy event fragment and projection outbox entry on `gameplay:economy`. Registration selects `gameplay.economy.scheduled_transfer_policy_registered` after privacy, revision, duplicate and policy checks. Revocation selects `gameplay.economy.scheduled_transfer_policy_revoked` after privacy, revision, active-state and policy-revision checks. Both are covered by `inf:economy-scheduled-transfer-policy@1` and read by `EconomyProjector`. No `backend/app` caller of either public policy writer was found.

## Snapshot reconciliation

Append snapshot `20261214-88` retains 271 rows and changes only the `resolution` cell for the Econ1 `_settle` row and scheduled-policy helper row from snapshot `20261214-87`. Owner-input snapshot `20261214-85` is unchanged. This description update does not change any event candidate, event classification, contract count, or pending decision.

Reproduction script and manifest with input/output, source and owner-input SHA-256 values are in `F:/paralls-verification/thread-a/economy-econ1-policy-append-resolution-20261214-01/`. The new append CSV is `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-88/append-payload-classification.csv`.

The full backend suite passed on this A worktree in H-A-1203. No runtime files changed after that run. This static reconciliation does not close the Economy authority or semantic rulings, C-A-003, broader H7 writer-family closure, or Architecture v2 acceptance.
