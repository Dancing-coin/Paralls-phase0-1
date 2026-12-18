# M5-5 H7 Econ1 production-wage and scheduled-procurement append resolution — 2026-12-14

## Scope

Resolved two Econ1 rows previously represented only as literal command-envelope payloads. The audit records each direct append path, its caller boundary and its event provenance. No code, schema, Pack, canonical mapping, or shared append policy changed.

## Production-evidence wage accrual

`EconomyAuthority.settle_production_evidence_wage_accrual` directly appends one `gameplay.economy.wage_accrued` event to `gameplay:economy:wage:{worker_ref}`. It emits actor-scoped visibility and an `economy.wage.scoped_projection` outbox receipt. Admission requires the Production evidence projection digest, source event references and revision vector, wage plan digest, positive amount, wage policy revision and expected wage-stream head.

Two current app-tree callers exist in `ContinuityMergeAuthority.merge_production_evidence_wage` and `merge_branch_work_wage` in `backend/app/population_continuity/batch.py`. Both validate their respective source/evidence inputs and then call the Economy owner method. This producer is distinct from `accrue_wage` and wage-obligation settlement. All use `wage_accrued`, but this path carries Production evidence and actor-scoped visibility. The evidence does not establish canonical identity or equivalence among those paths.

## Organization-scheduled procurement

`EconomyAuthority.settle_scheduled_procurement` directly appends `gameplay.economy.purchase_posted` to the buyer Economy stream with project visibility. It validates Organization ownership of the schedule, recipient and work-order identity, quote and posting, schedule projection digest, and pinned source revision vector. Its payload includes organization, recipient, work order and schedule provenance, with a recipient-scoped procurement-work outbox receipt. No `backend/app` caller of this public method was found.

This is the Organization-scheduled procurement path in the existing `purchase_posted` ruling packet. It shares the event name with ordinary quote settlement while carrying distinct admission inputs and provenance. This source trace adds concrete writer evidence and does not decide whether the two paths share a canonical fact identity or require distinct event identities.

## Snapshot and verification

Append snapshot `20261214-89` retains all 271 rows and changes only these two resolution cells from snapshot `20261214-88`. Owner-input snapshot `20261214-85` is unchanged. The reproduction script verifies the exact changed rows and records input/output/source hashes in `F:/paralls-verification/thread-a/economy-econ1-dual-path-append-resolution-20261214-01/`.

The 68 Economy event names remain represented in the reconciled append and owner-input snapshots. Existing authority and semantic decision statuses remain unchanged. The full backend suite passed on this A worktree in H-A-1203, and runtime source has not changed since. The semantic ruling for `purchase_posted`, five Economy authority inputs, C-A-003, broader H7 closure and Architecture v2 acceptance remain open.
