# Credential durable recovery acceptance

## Source and contract

Test commit `89588d310556a4430fc89b937242a00847b8de86`, parent `b90d83c2cb14a21568a38ddd6f1d7131759973b6`. Three paths changed with 208 insertions. The test file adds 151 lines, the plan adds 21 and the selection adds 36. Runtime source, persisted event fields, Owner, FactType and authority classification have no changes in this unit.

The approved captured-read U5/U6 contract and diagrams are in [the own-stream design](m3-2-credential-own-stream-snapshot-a-20261207.md#architecture-diagram). Its sequence and data-flow diagrams apply to these existing authority and replay boundaries. Execution follows [the recovery plan](m3-2-credential-recovery-plan-a-20261207.md).

Six SQLite vectors combine legacy-v1, right-v2 and bond-v3 with checkpoints before or after issuance. Each test commits a normal Inventory competitor between Credential's captured read and attempted commit. The stale issue returns revision_conflict, and the complete store snapshot equals the competitor's committed snapshot. Immediate SQLite reopen preserves it. The unchanged issue retry commits through the normal Credential API. Active presentation, bond expiry at tick 10, a revocation tail, reopened projection/presentation, durable duplicate receipts and a fresh rejected revoke are checked.

Generic GameplayProjectionReplay consumes the saved checkpoint and nonempty tail. Its state, source revision vector, applied event IDs, last global sequence and projection hash equal continuous replay. CredentialProjector and CredentialPresentationValidator independently read the committed event history. Direct checkpoint consumption by those Credential APIs is unperformed. Per-link v2/v3 authority fences are provisioned before rejection measurement, matching the existing contract. First-use lazy provisioning remains uncovered.

## Environment and exact-source results

Python 3.12.2, SQLite 3.43.1 and app import F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py were verified. TEMP/TMP/TMPDIR used F:/t/a-crc1207 during committed acceptance. Each pytest stage was preceded by an import/temp probe. The tracked backend, packs and selection identity stayed `42bb6607489c0c44a1cdb3a8a142cf0f959848718745db5a56e44ea8ef016a4c`, and HEAD stayed fixed. The board had the current in-progress entry and unrelated inherited untracked paths remained in this checkout. Detached-clean-checkout equivalence is unverified.

| Stage | Actual result | Evidence level |
|---|---|---|
| First six vectors on the precommit workspace | 6 passed, 44 deselected, 2 warnings in 0.69s, exit 0 | Verified workspace result |
| Seven focused files on 89588d31 | 97 passed, 2 warnings in 3.55s, exit 0 | Verified exact tracked source |
| Registered selections | 142 manifests, 980 selected-node executions, every problems=0 improvements=0, exits 0 | Verified exact tracked source |
| Frozen ownership/modifier/equipment/inventory/shared-replay | selected=24/12/87/56/990, every problems=0 improvements=0, exits 0 | Verified exact tracked source |
| Full backend | Unperformed for this test-only unit | Unperformed |
| Harness all | Unperformed for this test-only unit | Unperformed |

There were 147 selection comparisons. Counts describe executions and include overlap between manifests. This unit adds tests for existing behavior. Its actual first run passed and no artificial implementation failure was introduced.

Raw precommit output is F:/paralls-verification/thread-a/m32-credential-recovery-20261207-01/. Exact-source output is F:/paralls-verification/thread-a/m32-credential-recovery-committed-89588d31-20261207-01/. The latter retains run.py, environment.json, focused-command.json, focused.log, aggregate-summary.json, final-summary.json, individual import probes, expanded command JSON, comparison logs and per-batch original results.

The exact focused command uses the pinned interpreter with `-m pytest backend/tests/test_credential_runtime.py backend/tests/test_credential_reference_rebuild.py backend/tests/test_credential_reference_chain.py backend/tests/test_owner_runtime_base.py backend/tests/test_gameplay_event_replay.py backend/tests/test_credential_replay_integrity.py backend/tests/test_credential_declared_replay_consumers.py -q --tb=short`. PYTEST_ADDOPTS disables the cache and puts basetemp under the owned F directory. Each manifest invokes `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A-worktree> --selection <manifest> --output <unique-stage-directory>`. Full expanded arguments are retained in the raw command files.

Two runner-preparation errors occurred before committed pytest execution. An already-existing proposed temp path was left untouched. A nonexistent candidate test filename was replaced with the actual test_gameplay_event_replay.py before launching pytest. Neither produced a test result. The successful run used a separately created empty F:/t/a-crc1207.

## Scope, remaining work and B handoff

Only the new test function, six-node manifest and plan are in the test commit. Existing assertions and application code have no edits. The test uses real durable stores and normal Inventory, Ownership and Credential commands, with read_events wrapping solely to interleave the real competing commit. Static checks establish the changed path list. A fresh comprehensive consumer rg/AST audit is unperformed here. Prior writer/reader enumeration remains linked from the own-stream evidence.

The latest broad backend result retains its original source e6702a14 and result 5 failed, 11270 passed, 2 skipped, 2 xfailed, 245 warnings. H-A-571 records its attribution limits. H-A-573 records a later Harness all diagnostic with 13 profiles passed, profile 14 failed and 66 unexecuted. Complete U9 remains blocked. These outcomes were not rerun by this unit.

B's reported Morale acceptance remains distinct from these Credential results. R-B-002/R-B-003 remain resolved for that reported reader path. No new B input is required for this recovery unit. B publication with the correct upstream and delivery-aware GameplayReadAs propagation remain B-owned follow-ups. A's report-source discovery and exact Morale source_revision APIs are documented in [the M2-3 contract](m2-3-siege-known-time-contract-20261204.md). Pool checkpoint consumption has separate H-A-571 evidence and H-A-574 measurements. Domain Credential checkpoint consumption, first-use fences, corrupted-history repair, complete principal/privacy coverage, production publication configuration, Presence observation authority, deployment, live Unreal and full siege remain uncovered here.

## Unit DoD

| Item | Level and current scope |
|---|---|
| U1 Owner | Static preservation of the existing Credential boundary |
| U2 FactType | Static preservation, no new FactType |
| U3 schema and P-3 | Static unchanged schema, compatibility exercised by focused and selection runs. New-event registration is inapplicable |
| U4 mechanism | Verified use of existing writers/store/replay in six vectors. New mechanism implementation is unperformed |
| U5 rejection/retry | Verified stale issue complete snapshot equality, SQLite reopen, unchanged retry, durable duplicates and fresh rejected revoke with zero writes. First-use lazy fences uncovered |
| U6 consumers/recovery | Verified domain projection/presentation after reopen plus generic checkpoint-tail equivalence. Domain Credential checkpoint consumption and fresh complete rg/AST enumeration unperformed |
| U7 principal reads | Complete read_as/session/privacy audit unperformed |
| U8 packs/Resolver | New migration unperformed, existing contracts preserved statically |
| U9 regression | Focused and all registered/frozen selections verified. Current full backend and Harness all unperformed, overall U9 remains blocked by prior evidence |
| U10 classification | Test/selection/plan and this evidence/coordination documentation classified. Actual revert and transplant unperformed |
| U11 selection | Six exact nodes registered and verified with problems=0 improvements=0 |

## Rollback and retention

Scoped rollback is `git revert 89588d310556a4430fc89b937242a00847b8de86`. It removes test/selection/plan additions and changes no persisted formats. Actual revert and independent transplantation to integration were unperformed. No minimal implementation dependency closure is claimed for this test-only commit.

The owned committed-run temp directory F:/t/a-crc1207 was removed after all child verification completed. Its cleanup record reports 844 files and 39916732 bytes, exists_after=false. Raw/exported evidence stays on F outside Git. Inherited paths and earlier policy-rejected cleanup paths retain their previous handling. The final publication receipt is external delivery.json and records the evidence commit SHA, A remote equality and protected refs after push. P-1 staged scan and whitespace/path checks are recorded with the respective source and evidence batches.

## Documentation checks

Pinned Python/current A import/SQLite probes were repeated before `python -m pytest scripts/verification/tests/test_docs_checks.py -q --basetemp F:/t/a-crdocs1207/pytest`. Actual result was 4 passed in 0.20s, exit 0. Raw command, environment and output are retained in F:/paralls-verification/thread-a/m32-credential-recovery-docs-20261207-01/.
