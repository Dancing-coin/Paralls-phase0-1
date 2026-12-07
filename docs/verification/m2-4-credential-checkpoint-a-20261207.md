# Credential domain checkpoint consumption acceptance

## Source and authority

Source commit `35655f2214eba85b18684f2612b2b8c7e1f5a222`, parent `ead2c4fd5647c3177f3243b05c2b99caaeecc2ab`. Six paths changed with 514 insertions and 12 deletions. Runtime edits are limited to CredentialProjector and its A-owned authority, presentation, reference-chain and land-right consumers. The source commit also contains 31 checkpoint tests, their registered selection and [the implementation plan](m2-4-credential-checkpoint-plan-a-20261207.md). Its architecture, sequence and data-flow diagrams define the boundaries and interaction order.

The existing ProjectionCheckpoint storage API holds disposable derived state. Credential committed events remain authoritative. Event types, payload formats, Owner and FactType registrations retain their existing contracts. No storage-core, Inventory, Economy, B-owned reader or production-entry edits are included.

## Implemented contract

CredentialProjector.create_checkpoint captures links, internal item-holder claims, source revision vector, relevant event IDs, relevant global position and canonical digest. The identity is gameplay.credential, projector version 1 and projection schema 1. Relevant source positions must be positive and unique, and each relevant stream must be contiguous from revision one.

rebuild_from_store selects a checkpoint bounded by the captured events' position and revision vector. A checkpoint from the future is excluded from a historical captured read. rebuild validates the supplied checkpoint against a regenerated canonical prefix, restores links and holders, and folds the remaining tail. Corrupt snapshot metadata, state, vector, IDs, digest or discontinuous source ranges raise credential_checkpoint_source_conflict. The original no-checkpoint rebuild API remains available.

Issue, revoke, supersede, presentation, reference-chain freeze and land-right transfer use the adapter with their existing captured event snapshot. Adventure closure retains its full-rebuild comparison oracle. Reads write neither events nor checkpoints. Removing derived checkpoints preserves the projection. v1/right-v2/bond-v3, memory/SQLite, checkpoint boundaries around link issuance and item claims, supersede/revoke and durable reopen are exercised.

Canonical prefix regeneration and a full captured event read remain required. Performance improvement, bounded trusted-prefix reads and automatic checkpoint scheduling are unimplemented in this unit. First-use authority fence provisioning and corrupted authoritative-history repair remain separate work.

## Environment and source identity

Pinned interpreter F:/codex-temp/paralls-g0-py312/Scripts/python.exe is Python 3.12.2 with SQLite 3.43.1. app.__file__ resolves to F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py. TEMP, TMP and TMPDIR use F:/t/a-cca1207 for committed acceptance. Each pytest stage is preceded by a current-worktree import/environment probe. All new runtime output and exports use F.

Tracked backend/packs/selection fingerprint is `6d9e7af97e76a800e67eea8b1dea9d36dce616d2ef3b22ba4ab46d5caf20be74`. The runners check HEAD and source identity. The board contains the in-progress entry, and inherited unrelated untracked paths remain present. Detached-clean-checkout equivalence is unverified.

Raw committed evidence is F:/paralls-verification/thread-a/m24-credential-checkpoint-committed-35655f22-20261207-01/. Precommit/static evidence is F:/paralls-verification/thread-a/m24-credential-checkpoint-tdd-20261207-01/. Commands, environment probes, original logs, comparison reports and JUnit output are retained there.

## Exact-source verification

| Stage | Actual result | Level |
|---|---|---|
| Nine focused files | 135 passed, 2 warnings in 6.33s, exit 0 | Verified |
| Registered unit selections | 143 manifests, 1011 selected-node executions, every problems=0 and improvements=0 | Verified |
| Frozen ownership/modifier/equipment/inventory/shared-replay | selected=24/12/87/56/990, every problems=0 and improvements=0 | Verified |
| Selection comparisons combined | 148 comparisons, every exit 0 | Verified |
| Corrected full backend from repository root | 4 failed, 11308 passed, 2 skipped, 2 xfailed, 257 warnings in 1626.96s, exit 1 | Verified failure |
| Direct parent failed-node comparison | 3 failed, 1 passed, 2 warnings in 33.75s, exit 1 | Verified on ead2c4fd |
| Current isolated process-generation node | 1 passed, 2 warnings in 8.44s, exit 0 | Verified on 35655f22 |
| Harness all | Exit 1, 13 profiles passed, harness-embodied-task failed, 66 later profiles unexecuted | Verified failure |

Selection counts describe executions and include overlapping manifests. The exact focused command is retained in focused-command.json. Each selection invokes docs/verification/absorb-main-3bf3418e/compare_selection.py with --repo, --selection and a separate --output directory. Expanded commands and import probes are retained for every stage.

### Full invocation correction

The first full attempt incorrectly used backend as its working directory and pytest tests. Collection failed with 54 ModuleNotFoundError errors for scripts, 6 warnings in 7.04s, exit 2. This invocation produced no completed full regression result. full-backend.log, full-backend-command.json and full-backend.xml preserve it.

The corrected invocation uses repository-root cwd and the pinned interpreter with -m pytest backend/tests -v --tb=short --junitxml=<raw>/full-backend-root.xml. Before execution it verifies import scripts.verification, current app import, Python/SQLite/F temp and no concurrent B pytest process. Its separate runner, command, log, exit and summary filenames have the full-backend-root prefix. Original final-summary.json retains the first invocation's full_exit=2. Repository code and assertions were unchanged by this correction.

### Full failure attribution

| Failed node | Current full failure | Direct parent isolated result |
|---|---|---|
| test_calibration_repair_contracts.py, test_all_22_repaired_budgets_equal_fixed_official_usage | Missing tokenizers | Same missing dependency failure |
| test_population_cold_ready_gate.py, test_cold_ready | KeyError resource_bounds | Same failure |
| test_population_recovery_measurement.py, test_recovery_owner_probe_measures_original_startup_before_full_oracle | Nested git missing GIT_CONFIG_VALUE_0 | Same failure |
| test_runtime_process_generation_recovery.py, test_old_generation_is_rejected_after_actual_owner_restart[result] | PermissionError reading probe-result.json | Passed |

The direct parent comparison used detached F:/codex-temp/a-credential-parent-ead2-verify-20261207 at ead2c4fd. run_parent.py, parent-command.json, parent-import.log, parent-failed-nodes.log/XML and parent-summary.json preserve the command and output. Its initial preparation assertion omitted the backend path prefix when translating JUnit class names and stopped before creating a worktree or running pytest. The external runner was corrected. Its Windows-string basetemp was parsed into an owned ta-ccp1207pytest directory within that F-drive checkout. This path difference is retained in the raw command and status. The parent comparison reproduces three failures and does not establish the fourth as pre-existing. Full-order effects and the PermissionError cause remain unresolved. The failing process test and its writer use role-process/harness files outside A's domain edit set.

### Harness failure scope

The current isolated rerun of test_old_generation_is_rejected_after_actual_owner_restart[result] passed with 1 passed, 2 warnings in 8.44s, exit 0. Its environment uses F:/t/a-ccr1207 and a forward-slash basetemp. isolated-process-import.log, isolated-process.log/XML and isolated-process-exit.txt retain the result. Both parent and current isolated passes leave the observed full-run PermissionError unresolved. U9 remains failed.

Harness used the existing D:/godot/Godot_v4.6.3-stable_win64_console.exe and exported to harness-export. Run ID is 6cd5e6d28f404aa793bc5813aa9e1cb6. Reported revision is `35655f2214eba85b18684f2612b2b8c7e1f5a222+dirty:a9cd94fd503303a63415833ba0ee7b82b184350fd52827f88f1a40ad29fe0387`.

The failing profile's focused pytest reports 79 passed, 6 warnings in 9.57s. Nested authority/outbox/privacy assertions proved. Godot received session_access_unavailable for the embodied session probe and projection pull, and the live consumer received zero events and verified=false. The original Godot log confirms those errors. Internal Harness cleanup passed. Current direct-parent attribution is unperformed. This role/Godot session failure is outside A's Architecture v2 edit boundary and requires its owning maintainer. Complete U9 remains blocked.

## Precommit history

The initial RED run reported 30 failed and 2 warnings in 0.74s. Twenty-four failures were missing create_checkpoint behavior. Six were v3 fixture idempotency mistakes. A first GREEN command named nonexistent test_land_right_runtime.py and exited 4 with no tests. The corrected GREEN2 reported 6 failed, 86 passed, 2 warnings in 4.71s, retaining those six fixture failures. Fixture identity and the test's registered FACT import were corrected. GREEN3 reported 93 passed, 2 warnings in 3.91s. After adding derived-checkpoint-deletion equivalence, GREEN4 reported 93 passed, 2 warnings in 4.71s, exit 0. Final new-test collection is 31 nodes. These are workspace results, separate from committed acceptance.

## Static consumer evidence

credential-callers-rg.log and credential-callers-ast.json are retained in the precommit/static evidence directory. The AST scan covered 620 app Python files and identified 12 candidate calls, including constructors. Current runtime locations include credential_runtime.py constructors at 267/349, presentation at 282, issue/revoke/supersede at 430/499/537, credential_reference_chain.py at 106 and land_right_runtime.py at 131. adventure_basic_closure.py at 253 retains full rebuild. These locations and consumer classification are static evidence. Dynamic dispatch, aliased and external caller completeness remain unverified.

No new event requires P-3 registration. Existing v1/v2/v3 schema compatibility is exercised by focused/selection tests within their coverage. A complete fresh P-3 registry audit is unperformed. Source staged path review, cached diff whitespace check and P-1 five-pattern scan were verified. All five pattern counts were zero.

## Unit DoD and remaining inputs

| Item | Level and bounded result |
|---|---|
| U1 Owner | Static preservation of existing Credential authority |
| U2 FactType | Static preservation, no new FactType |
| U3 schema/P-3 | Static unchanged persisted contracts, selected legacy/right/bond compatibility verified, fresh complete registry audit unperformed |
| U4 mechanism | Domain snapshot validation, restoration and tail fold verified by focused tests |
| U5 rejection/retry | Corrupt snapshots/ranges fail closed, read zero-write and derived deletion equivalence verified. Existing retry paths exercised by selected tests. First-use fences uncovered |
| U6 consumers/recovery | Authority/presentation/reference-chain/land-right actual checkpoint use, historical captured reads and durable reopen verified. Complete dynamic caller audit unperformed |
| U7 principal reads | Complete read_as/session/privacy audit unperformed in this unit |
| U8 packs/Resolver | New pack migration unperformed, existing contracts preserved statically |
| U9 regression | Focused/registered/frozen selections verified, full backend and Harness all failed. Three full failures reproduced on direct parent, fourth attribution unresolved |
| U10 classification | Runtime/test/selection/plan and evidence/coordination paths classified. Actual revert and integration transplant unperformed |
| U11 selection | 31 exact nodes registered and executed with problems=0 and improvements=0 |

This unit needs no additional B factual input. B publication with a correct upstream and delivery-aware GameplayReadAs principal propagation remain B-owned. B's earlier 176-test Morale acceptance retains its own source and logs. Pool checkpoint consumption and later A session coverage have separate evidence. Complete U7/U9, Presence direct-observation authority, production issuer/recipient/trigger configuration, deployment, live Unreal and full siege retain their recorded gaps. Previously approved Gate content values require no new numerical decision here.

## Rollback, publication and retention

Scoped rollback is git revert 35655f2214eba85b18684f2612b2b8c7e1f5a222. Existing event data retain their format. Actual revert, independent transplantation and minimal integration dependency-closure acceptance are unperformed. Documentation checks verified 4 passed in 0.31s, exit 0, with docs-command.json, docs-import.log and docs-checks.log/XML retained. Automatic approval review rejected current-unit cleanup before execution with reason blocked by policy. The five owned F:/t directories and the detached parent checkout including its owned pytest directory remain on F. No alternative deletion or retry occurred. cleanup.json records exact retained paths and sizes. A-only publication is recorded by external delivery.json after remote verification. The .harness Git status was clean and its top-level retained contents were inspected. Raw/exported output stays outside Git on F. Inherited paths and previously policy-rejected cleanup paths retain their previous handling.

Protected refs recorded before acceptance are local integration cd79102589670d64ac8d8b342dd91673c4d710e3, local main ea07b2122936a57cc0cab25ea5b5ffa1a0f74d9b, origin/integration cd79102589670d64ac8d8b342dd91673c4d710e3 and origin/main 1876db21da863b1186d2859eb56ffa8921cc9702. External delivery.json will record evidence SHA, A-only publication and final protected-ref equality.
