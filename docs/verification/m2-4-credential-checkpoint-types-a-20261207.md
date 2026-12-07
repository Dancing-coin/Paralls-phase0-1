# Credential checkpoint numeric-type validation evidence

## Source and reproduced contract

Source be9b3cd113f337a53c6a62c5e27c83884c726e67, parent cf1717b33fce15ab52709366c7273d1670852777. Four paths, 127 insertions and one deletion. The [implementation plan](m2-4-credential-checkpoint-types-plan-a-20261207.md) records the existing canonical checkpoint invariant and architecture, sequence and data-flow diagrams.

The normal Credential authority produces integer issued_holder_inventory_revision. A persisted nested checkpoint with that value changed from integer 5 to float 5.0 was accepted by ordinary model equality. The restored state retained the float. The adapter now compares existing canonical JSON digests of the regenerated checkpoint and persisted checkpoint before restoration. It reuses _digest and raises the existing credential_checkpoint_source_conflict error for the reproduced corruption.

Six regression vectors cover legacy-v1, right-v2 and bond-v3 on memory and SQLite. They exercise normal authority issue, valid integer restoration, persisted type corruption, SQLite close/reopen and rejected reads with zero store writes. Existing event/schema/Owner contracts and existing test assertions apply. Full canonical source-prefix regeneration is still required. Automatic scheduling and bounded-source optimization remain unimplemented.

## Development evidence

Raw development evidence is F:/paralls-verification/thread-a/m24-credential-checkpoint-types-20261207-01/. RED reports 6 failed, 31 deselected and 2 warnings in 0.45s. Each failure is DID NOT RAISE at the corrupted checkpoint read. GREEN across nine focused files reports 154 passed and 3 warnings in 7.00s. The third warning is the existing record_property/JUnit compatibility warning.

consumers-rg.log retains static line matches for Credential authority, presentation, reference-chain and land-right readers. These readers already use the checkpoint-aware adapter. Name matching does not establish complete dynamic, aliased or external caller coverage. source-p1.json records zero matches for all five P-1 patterns. Runtime modification is confined to the comparison in credential_runtime.py. This correction introduces no persistent event or new P-3 event registration.

## Exact-source verification

Raw exact-source evidence is F:/paralls-verification/thread-a/m24-credential-types-committed-be9b3cd1-20261207-01/. The runner fixes the source HEAD and fingerprints backend, packs and registered selections at every stage. Python 3.12.2, exact A backend app import, SQLite 3.43.1 and F-drive temp are recorded in environment.json. TEMP, TMP and TMPDIR are all set explicitly. Inherited unrelated untracked paths remain present. Detached-clean-checkout equivalence is unverified.

Exact-source focused verification reports 154 passed, 2 warnings in 5.74s, exit 0. All 145 registered manifests, comprising 1057 selected-node executions, and the five frozen selections completed, with 150 comparisons reporting problems=0 and improvements=0 and exit 0. The frozen selected counts are 24/12/87/56/990. The six new corruption nodes were selected and executed. aggregate-summary.json retains every result. Selections can overlap and their execution count does not represent unique tests.

Root-cwd full backend reports 3 failed, 11355 passed, 2 skipped, 2 xfailed and 257 warnings in 1760.85s, exit 1. The three failures are test_all_22_repaired_budgets_equal_fixed_official_usage (missing tokenizers), test_cold_ready (resource_bounds KeyError) and test_recovery_owner_probe_measures_original_startup_before_full_oracle (nested Git missing GIT_CONFIG_VALUE_0). full-failures.json and full-backend.xml retain literal details. The same three nodes failed in the preceding d7137b62 full run. Static Git comparison shows d7137b62 to this source's direct parent cf1717b3 changes only five evidence/coordination Markdown files. A fresh detached direct-parent execution remains unperformed. Earlier Process PermissionError did not recur in this full run and its cause remains unresolved.

Harness all exited 1 after 68.86s. Thirteen profiles passed, harness-embodied-task failed and 66 subsequent profiles were unexecuted. Internal cleanup passed. The aggregate marks all five embodied checks missing, while the literal focused pytest log reports 79 passed and 6 warnings in 8.27s. The nested interaction-session report proves backend lifecycle, outbox and privacy checks and reports godot_runtime_verified=false. The Godot log records session_access_unavailable. Live consumer and aggregate-evidence defects require the role/Godot Harness maintainer. Fresh direct-parent Harness attribution is unperformed.

Harness run 6fee5c17534244ff9905ebd40d2c3cd4 reports revision be9b3cd113f337a53c6a62c5e27c83884c726e67+dirty:5742aa851cc5c808d1a3cb839be99a1189d0d196ea4a1d29659c9402818e38ac. Evidence/coordination edits were present. Runtime/packs/selection fingerprint 5ddf814d4b2653deab799f799da3981b7b932762f99abfc033ca3f89ed191484 remained fixed throughout acceptance. The explicit installed engine was D:/godot/Godot_v4.6.3-stable_win64_console.exe. Commands and source/environment probes for every stage are retained alongside the raw logs.

## DoD and remaining scope

U1/U2 authority preservation and U3 unchanged event contracts have static evidence. U4/U5 type-sensitive restoration and zero-write rejection and U6 SQLite reopen have committed focused and selected evidence. Complete U7/session/privacy, U8 new pack migration and U10 actual revert/transplant are unperformed in this unit. U9 exact-source focused and selected verification is recorded. Full backend and Harness acceptance failed. U11 registers six regression nodes with committed execution reporting problems=0 and improvements=0.

This unit requires no new B factual input. B's Morale acceptance and unpublished 8600f7f3 delivery have separate evidence. B publication to its correct branch and delivery-aware principal propagation remain B-owned. Presence observation authority, production issuer/recipient/trigger configuration, deployment, live Unreal and complete siege retain separate gaps. Approved Gate content values require no new numerical decision in this correction.

## Rollback and publication

Scoped rollback command is git revert be9b3cd113f337a53c6a62c5e27c83884c726e67. Actual revert and independent dependency-closure transplant are unperformed. A-only publication and protected refs will be recorded in external delivery.json after acceptance evidence is finalized. Documentation checks report 4 passed in 0.23s, exit 0. Current-unit cleanup removed F:/t/a-cct1207, F:/t/a-ccta1207 and F:/t/a-cctdocs1207, totaling 9489 files and 1017648909 bytes. cleanup.json verifies all three paths absent afterward. Previously policy-rejected cleanup paths retain their recorded disposition. The .harness status is clean and retained contents were inspected.

## Subsequent scoped U10 verification

The original acceptance above recorded revert as unperformed at that time. [Subsequent actual rollback evidence](m2-4-credential-checkpoint-types-u10-a-20261207.md) verifies source rollback/reapplication and controlled evidence-tip rollback. The plain evidence-tip revert conflicts on its subsequently modified plan. Retaining that historical plan is an explicit manual resolution. Integration transplant remains unperformed.
