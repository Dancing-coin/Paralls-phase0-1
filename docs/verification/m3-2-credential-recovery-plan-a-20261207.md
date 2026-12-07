# Credential captured-read recovery implementation plan

Source baseline `b90d83c2cb14a21568a38ddd6f1d7131759973b6`.

This test-only unit applies the approved Architecture v2 U5/U6 captured-read, durable replay and retry contracts. Architecture, interaction sequence and data flow are linked in [the captured own-stream design](m3-2-credential-own-stream-snapshot-a-20261207.md#architecture-diagram). That companion also contains the sequence and data-flow diagrams. The new matrix places durable generic checkpoints before issuance or after issuance. Existing domain projectors and presentation validators continue to rebuild from committed events.

## Acceptance scope

Six SQLite cases cover legacy v1, right-v2 and bond-v3 at both checkpoint boundaries. Normal Inventory contention rejects a stale issuance with revision_conflict and complete snapshot equality. Reopening before retry must preserve the rejection state and permit an unchanged retry. At the active stage, the original presenter is authorized. The bond-v3 case also verifies its explicit expiration tick. A subsequent revocation forms a nonempty tail. Persisted checkpoint plus tail and continuous generic replay must agree on state, source vector, event IDs and hash. Reopened Credential projection and presentation must agree with their pre-close counterparts. Issuance and revocation duplicate receipts must survive reopening, while a fresh revoke is rejected with no writes.

The checkpoints belong to GameplayProjectionReplay. Domain Credential APIs read the event log and are tested separately against the same persisted history. This unit makes no checkpoint-consumption or performance claim for CredentialProjector. Current per-link authority fences are provisioned before rejection-state measurement, following the existing acceptance contract. First-use lazy provisioning remains outside this unit.

## Execution

- [x] Inspect current writer, projector, retry and generic checkpoint interfaces.
- [x] Add six new test nodes with existing assertions unchanged. First actual result was 6 passed, 44 deselected, 2 warnings, exit 0. Raw F:/paralls-verification/thread-a/m32-credential-recovery-20261207-01/.
- [x] Register six nodes and commit explicit test, selection and plan paths as 89588d310556a4430fc89b937242a00847b8de86.
- [x] On that exact commit, verify focused 97 passed, 142 registered manifests / 980 node executions, and frozen five. All 147 comparisons returned problems=0 improvements=0. Environment probes retained before pytest stages.
- [x] Record exact evidence, U1-U11 status, daily and H-A-575. Evidence commit and A-only publication result are recorded in external delivery.json after push.

Test-only scope does not add a shared mechanism or persisted schema. Full backend and Harness all are not scheduled for this unit. Their existing failures remain tracked under H-A-571/H-A-573/H-A-558. All new temporary and raw output paths are on F. Independent transplant and actual revert are not performed by this plan.
