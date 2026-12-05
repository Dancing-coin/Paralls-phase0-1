# M3-1 OwnerCommitBuilder U1–U10 applicability audit

## Scope and evidence baseline

- A branch: `thread-a/ownership-bond-followup-20261121`.
- Current documentation tip: `f86a5729303f524d7713b09e26ba80c757df381c`.
- Verified implementation tree: `04ad9e7235992e2283ed292b4f83e42d8984a65e` and registered selections at `dbb56728e7ab603512d625c00c8ad9be7d101b81`.
- `backend/` and `packs/` are identical between `dbb56728` and the current tip. The same code trees are present at `04ad9e72` and `49a900dd` for the evidence cited below.
- Focused implementation and consumer tests: `202 passed, 2 warnings`, exit `0`. The run used Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree. Evidence and raw output are recorded in `m3-1-owner-commit-builder-current-tip-20261206-04ad9e72.md`.
- M3-1 selection: `selected=7 problems=0 improvements=0`, exit `0`.
- All 132 registered selection manifests at `dbb56728` covered 852 node occurrences and returned zero problems and improvements. Frozen selections returned `24/12/87/56/990`, all zero-difference. Evidence is `m3-1-current-tip-registered-selections-20261206-dbb56728.md`.
- Full backend at the same implementation tree returned `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`. The five failures and their diagnostic reruns are listed in `full-backend-current-tip-20261206-49a900dd.md`. This result describes the combined A worktree and does not establish an individual slice result.

## U1–U10 applicability and status

| Requirement | Status for M3-1 | Evidence and remaining work |
|---|---|---|
| U1 Owner declaration and classification | Not applicable to this shared helper | `OwnerCommitBuilder` declares no Owner and changes no D5 classification. Domain declarations and classifications remain independently assessed by their migration units. |
| U2 FactType declarations | Not applicable to this shared helper | The builder creates an append-batch mapping and declares no facts or FactTypes. |
| U3 EventSchema and P-3 graph visibility | Not applicable to this shared helper | It does not define event types or change the schema registry. Its direct tests use sample event mappings. P-3 remains a domain event-schema gate. |
| U4 Shared mechanism contract | Verified for the builder surface | `test_owner_commit_builder.py` asserts caller-provided transaction, command, idempotency, event, expected revision, pinned revision, and result digest values. Explicit `read_stream_revisions` are retained and omitted when unspecified. Focused migrated-consumer tests passed. The builder formats the batch and does not append it itself. |
| U5 R1/R2/R3 replay | Not established by the builder tests alone | `replay_duplicate` is a separate shared helper. Its receipt checks are exercised by the focused migrated-consumer tests and registered selections. The full backend failed as recorded above. Each domain still owns its R1/R2/R3 evidence. |
| U6 Reader inventory and tests | Partially verified, static caller inventory | Direct `OwnerCommitBuilder.build` callers found by `rg` are `credential_runtime.py`, `holdings_runtime.py`, `ownership_runtime.py`, and `pool_runtime.py`. M3-1 focused tests cover these migrated consumers plus Morale and Production Process receipt consumers. `replay_duplicate` has additional callers across the repository, including Construction/Production and B-owned runtimes. This audit does not claim that all those callers are OwnerCommitBuilder consumers or that the full downstream read inventory is closed. |
| U7 Subject-facing read classification | Not applicable to this shared helper | The builder is a write-batch constructor and exposes no subject-facing read API. The migrated domains' reads are covered by M2-1/M2-2 and their domain records. |
| U8 Rule-pack settings and Resolver registration | Not applicable to this shared helper | The builder has no rules package or Resolver behavior. |
| U9 Probe and regression baseline | Partially verified | M3-1's seven-node registered selection and all 132 existing manifests passed with zero differences at the verified code tree. The separate full backend failed with five failures. No frozen declaration-only probe for `OwnerCommitBuilder` was run, and the full backend gate is not green. |
| U10 Evidence and changed paths | Verified for the current evidence set | Implementation evidence identifies the builder, direct tests, migrated consumers and selection. This audit records current verification depth and limitations. Historical implementation commits remain individually reviewable. |

## Decision and open gates

This audit resolves the missing U1–U10 applicability review. It does not mark every criterion as satisfied. U1–U3, U7 and U8 are outside the shared builder's responsibility and remain requirements for domain migration units. U5 and U6 are only partially covered at the shared-mechanism level. U9 has passing registered selections and a failed full-backend run.

M3-1 remains `待门禁`. The evidence does not cover Harness `all`, deployment, live Unreal transport, complete siege, or the full M3-1 acceptance review. No integration or main ref was modified.
