# Shared R2 persisted JSON type consistency evidence

Source dependency pair cc3081c9ba2331fa12eb87dbd172af61983d0507 followed by a8d12a2e1f348f7ef04d7265db79f78b9bfdd05a. Parent f252197269ce923ae11dbc2113841c2fea51cfc3. Current acceptance pins the second source commit. Plan [shared R2 implementation plan](m3-3-r2-json-types-plan-a-20261207.md). Exact-source acceptance, direct-parent attribution and source-pair rollback/reapplication are recorded below. Overall U9 remains failed.

## Contract and scope

Formal migration success criterion 7 and U5 require R2 transaction consistency. A normal Ownership Bond grant followed by single-copy SQLite corruption and durable reopen reproduced a duplicate receipt for integer 10 versus float 10.0. The minimal shared comparison now serializes complete event models as JSON with sorted object keys. Integer, float and boolean JSON values remain distinguishable. Existing domain mismatch errors, persisted event schemas, Owner classifications and valid receipts retain their contracts. Identical corruption of both copies cannot be authenticated by this equality check.

## Development and regression evidence

Raw F:/paralls-verification/thread-a/m33-r2-json-types-20261207-01/ contains reproduce.log, red-final.log, green-final.log, collect.log, callers-rg.log, callers-ast.json and p1-source.json. The corrected normal-writer reproduction returned duplicate_replayed after SQLite transaction-only type corruption. The first probe used an invalid store class name and failed import before execution.

Final corrected RED with the original comparison reports 16 failed, 4 passed, 7 deselected and 2 warnings in 0.80s. All 16 corruption vectors fail with DID NOT RAISE. GREEN reports 111 passed, 2 warnings in 2.94s across seven relevant files. The matrix covers memory/SQLite reopen, transaction/index corruption, integer/float and boolean/integer nested attributes, type-sensitive zero-write snapshot checks and unchanged indexed events. Four controls verify exact retries and reversed outer/nested JSON object keys preserve the original receipt.

Earlier fixture development outputs are retained. Initial red.log used invalid Bond attribute keys. red-corrected.log and green.log retained shared in-memory event objects, so their memory corruption fixtures could alter both copies. The final helper replaces a detached model copy and asserts single-side divergence before retry. collect.log successfully collected 20 nodes. The first manifest extraction expected backend/tests/ instead of the emitted tests/ prefix and stopped before any manifest write.

## First committed gate failure and correction

At cc3081c9, focused verification completed with 111 passed. The tenth registered manifest m1-5-production-process-adapter reported selected=39 problems=1 improvements=0. Its existing test_process_rebuild_rejects_missing_committed_reference[get_event] returns None from get_event. Serialization raised AttributeError before the established domain mismatch rejection. The runner stopped before the remaining selections, frozen five, full backend and Harness. Raw F:/paralls-verification/thread-a/m33-r2-json-types-committed-cc3081c9-20261207-01/ retains the failed node output.

Follow-up a8d12a2e restores the existing None rejection before serialization. The existing assertion remains intact and its node is now included with the 20 new nodes in the 21-node unit manifest. Development focused verification across eight files reports 147 passed, 2 warnings in 3.75s. Corrected committed focused reports 147 passed, 2 warnings in 3.17s. The first source commit alone retains this regression. The complete delivery requires both commits in order.

## Static direct caller inventory

AST parsed 620 backend/app Python files and found 120 calls across 36 files, resolving direct from-import aliases and full module import aliases. The rg inventory also searches backend/tests and scripts. These are static findings. Dynamic dispatch, imported reexports and external callers remain unverified. Individual registered and full suites provide execution evidence for their selected paths.

| Calling module | Call lines | Functions | Level |
|---|---|---|---|
| backend/app/gameplay/adventure_basic_reference.py | 332 | _append_fixture_event | 仅静态 |
| backend/app/gameplay/canonical_combat_authority.py | 115, 778, 988 | _replay_or_reject, _lifecycle_replay | 仅静态 |
| backend/app/gameplay/construction_production_runtime.py | 2309, 2566, 2667, 2787, 3054, 3157, 3403, 3555, 3815, 3935, 4169, 4406, 4664, 4891, 5102, 5319, 5466, 5646, 5817, 5903, 6012, 6091, 6776, 7077, 7227, 7366, 7645, 7744, 7906 | start_construction_job, complete_construction_job, fail_construction_job, verify_facility_operationally, settle_production_output_certification, certify_mill_flour_output, enable_facility_public_use, enable_mill_reinforced_public_use, settle_bounded_project_budget_project_step, record_public_project_step_completion, transform_facility_from_package, settle_facility_identity_upgrade, reinforce_mill_from_package, settle_facility_lifecycle_transition, decommission_reinforced_mill, settle_frost_due_finish, settle_canonical_frost_due_finish, reinforce_bakery_facility, settle_facility_repair, compensate_facility_repair, settle_facility_acquisition, _validated_run_replay, record_completed_work_evidence, settle_maintenance_obligation, apply_maintenance_state, open_maintenance_state_obligation, settle_canonical_seasonal_maintenance, settle_canonical_weather_front_maintenance, settle_canonical_weather_front_maintenance_fanout | 仅静态 |
| backend/app/gameplay/contract_runtime.py | 1368 | _duplicate | 仅静态 |
| backend/app/gameplay/credential_runtime.py | 683 | _duplicate | 仅静态 |
| backend/app/gameplay/debt_runtime.py | 902 | _duplicate | 仅静态 |
| backend/app/gameplay/facility_gate_layered_runtime.py | 160, 371 | apply_signed_impact, _latch_state | 仅静态 |
| backend/app/gameplay/fixed_offer_purchase.py | 311 | _duplicate | 仅静态 |
| backend/app/gameplay/gift_runtime.py | 177 | _duplicate | 仅静态 |
| backend/app/gameplay/government_treasury_runtime.py | 199 | admit_collector_account | 仅静态 |
| backend/app/gameplay/holdings_runtime.py | 747 | _duplicate | 仅静态 |
| backend/app/gameplay/impact_gate_obligation.py | 148 | _has_complete_receipt | 仅静态 |
| backend/app/gameplay/information_runtime.py | 190, 522, 643, 724 | publish_siege_report, read_knowledge_for_recipient, update_knowledge, _has_committed_delivery | 仅静态 |
| backend/app/gameplay/land_right_runtime.py | 282 | _duplicate | 仅静态 |
| backend/app/gameplay/life_state_runtime.py | 296, 350 | _valid_source_receipt, _prior_event | 仅静态 |
| backend/app/gameplay/m6_5_siege_runtime.py | 674 | _fact_type_for | 仅静态 |
| backend/app/gameplay/morale_refold_runtime.py | 111, 270 | refold_after_casualty, projection_at | 仅静态 |
| backend/app/gameplay/organization_government_runtime.py | 719, 820, 1108, 1443, 1651, 1807, 2397, 2614, 3038, 3209, 3438, 3613, 3830, 3881, 4189, 4374, 4555, 4900, 5110, 5349, 5604, 5753, 5803, 6496, 6716, 7073, 7503 | register_commercial_inspection_policy, issue_drought_advisory, acknowledge_municipal_drought_assessment_certificate, record_public_workshop_notice, record_public_milling_notice, acknowledge_public_project_execution, promote_branch_inspection, promote_failed_branch_inspection, _append_platform_organization_lifecycle, _settle, record_grain_intake_from_inventory, settle_domain_acceptance_marker, _settle_domain_acceptance_marker_generic, record_public_workshop_activity, record_public_milling_activity, record_public_project_execution, accept_production_work_contribution, fulfill_production_work_order, settle_role_assignment, close_operating_window, record_operating_window_due, record_operating_windows_due_batch, settle_canonical_weather_front_supply, settle_canonical_weather_front_supply_fanout, promote_branch_supply, record_admitted_platform_organization_membership | 仅静态 |
| backend/app/gameplay/organization_qualification_runtime.py | 93, 151 | _history, record | 仅静态 |
| backend/app/gameplay/ownership_runtime.py | 1213, 1287, 1411 | validate_existing_receipt, grant_municipal_drought_assessment_certificate, _duplicate | 仅静态 |
| backend/app/gameplay/p5/investigation_conflict.py | 129, 324, 416 | resolve_action_window, confirm_world_death, resolve | 仅静态 |
| backend/app/gameplay/p5/quest_evidence.py | 122 | resolve | 仅静态 |
| backend/app/gameplay/p5/scripted_mystery_case_runtime.py | 132, 262 | resolve_outcome, _append_phase | 仅静态 |
| backend/app/gameplay/p5/social_delivery.py | 98, 221 | record_delivery, expire_delivery | 仅静态 |
| backend/app/gameplay/p5/social_knowledge.py | 693, 913, 1140, 1733 | record_completed_handshake_shared_experience, record_public_milling_notice_social_acknowledgment, _replay_private_follow_on_duplicate, resolve | 仅静态 |
| backend/app/gameplay/p5/stormnight_realtime_session.py | 342 | _replay_action | 仅静态 |
| backend/app/gameplay/package_migration_runtime.py | 201 | migrate | 仅静态 |
| backend/app/gameplay/place_passability_runtime.py | 87, 254, 435 | commit_assessment, _commit_impact_assessment, _valid_source_receipt | 仅静态 |
| backend/app/gameplay/pool_runtime.py | 769 | _duplicate | 仅静态 |
| backend/app/gameplay/production_process_runtime.py | 181, 218, 397 | validate_production_process_transaction, reconcile_legacy_production_finish, _validate_legacy_reconciliation_transaction | 仅静态 |
| backend/app/gameplay/semantic_authority.py | 1120 | _replay_production_process_finish | 仅静态 |
| backend/app/gameplay/siege_physical_input_runtime.py | 273, 347, 375, 439, 474 | _record, _valid_impact_source, _valid_presence_sources, _receipt_event | 仅静态 |
| backend/app/gameplay/soul_life_sources.py | 102, 177 | _validate_receipt, _receipt_matches | 仅静态 |
| backend/app/population_continuity/activation.py | 483, 602, 742, 897 | record_pending, _replay_lifecycle, assign_profile_region, _lifecycle | 仅静态 |
| backend/app/population_continuity/runtime_publication.py | 108 | revoke_cadence | 仅静态 |
| backend/app/population_continuity/world.py | 176 | _prior_member_operation | 仅静态 |

## Exact-source verification

Pinned source a8d12a2e has focused 147 passed, 2 warnings in 3.17s, exit 0. All 146 registered manifests contain 1078 selected-node executions. Registered comparisons and frozen five 24/12/87/56/990 all report problems=0 improvements=0, totaling 151 comparisons with exit 0. Full backend reports 3 failed, 11375 passed, 2 skipped, 2 xfailed and 257 warnings in 1542.69s, exit 1. Harness all reports exit 1 after 77.98s, 13 profiles passed, harness-embodied-task failed and 66 profiles unexecuted. Commands, checkout import probes, Python 3.12.2, SQLite 3.43.1, F-drive environment and raw stage outputs are retained at F:/paralls-verification/thread-a/m33-r2-json-types-committed-a8d12a2e-20261207-01/. The driver pins HEAD and the backend/packs/selection fingerprint after every stage. It observed no B test process before starting the full suite.

## U1–U11 and changed files

| Item | Level | Evidence and limit |
|---|---|---|
| U1 | 仅静态 | Existing Owner declarations and classifications retain their definitions. This shared-mechanism correction adds no Owner. |
| U2 | 仅静态 | Existing FactType definitions retain their definitions. |
| U3 | 仅静态 | No persistent event/schema declaration changes. Selected registration coverage is executed, complete fresh P-3 enumeration is unperformed. |
| U4 | 已验证 | Normal Bond authority retry executes the corrected shared replay primitive on memory and SQLite. |
| U5 | 已验证，范围受限 | R2 type mismatch, zero writes and key-order compatibility have committed regression evidence. Whole-domain R1/R3 completeness remains unverified. |
| U6 | 仅静态与专项已验证 | AST/rg inventory and focused/registered execution are recorded separately. Dynamic/reexport/external completeness remains unverified. |
| U7 | 未验证 | Whole principal-facing visibility and read_as acceptance are outside this correction. |
| U8 | 未做 | New rule-package settings and Resolver migration are outside this correction. |
| U9 | 失败 | Focused and 151 selection comparisons complete. Full backend and Harness fail. The same three full-suite nodes and primary errors reproduce on the direct parent. Parent Harness fails at the same profile. |
| U10 | 已验证，范围受限 | All changed paths are classified. Actual source-pair rollback and reapplication restore complete trees and pass 127/147 focused nodes. Independent integration transplant and publication-tip rollback remain unperformed. |
| U11 | 已验证 | Unit manifest registers 20 new nodes plus one existing Process dependency regression, selected=21 problems=0 improvements=0. |

| Changed code or data path | Level | Verification |
|---|---|---|
| backend/app/gameplay/owner_runtime_base.py | 已验证 | Corrected committed focused 147 nodes and all registered/frozen comparisons. Broad gates execute with failures detailed below. |
| backend/tests/test_ownership_bond_lifecycle.py | 已验证 | 16 rejection vectors and four valid retry/key-order controls execute through the normal writer, including SQLite reopen. |
| docs/verification/selection/m3-3-r2-json-types.json | 已验证 | 21 registered nodes execute with zero problems/improvements. |

Changed Markdown paths are docs/verification/m3-3-r2-json-types-plan-a-20261207.md, this evidence report, docs/v2-coordination/board.md, docs/v2-coordination/handoff.md and docs/v2-coordination/daily/2026-12-07-thread-a.md. Documentation checks and staged-path verification are recorded with the final delivery receipt.

## B handoff and remaining inputs

This correction requires no new B factual input. B reported Morale reader acceptance at local 8600f7f3. Read-only local Git checks confirm its clean checkout remains at that commit on thread-b/morale-read-as-20261203, with upstream origin/thread-a/ownership-bond-followup-20261121 and ahead 5 / behind 293 at this observation. b-local-ref-check.json records exact refs. The numerical acceptance remains supplied B evidence. Remote-server publication was not queried. B should publish its correct B branch and supply the resulting SHA for selective review. This unit does not establish whole-U7 acceptance, production configuration, Presence observation authority, deployment, live Unreal or complete siege.

## Full backend and direct-parent attribution

The exact root-cwd command is `F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests -q --tb=short --junitxml=<raw>/full-backend.xml`. Its literal summary is `3 failed, 11375 passed, 2 skipped, 2 xfailed, 257 warnings in 1542.69s`. The process exits 1. `full-backend-command.json`, `full-backend-import.log`, `full-backend.log` and XML preserve the command and raw results.

A detached shared clone at F:/t/a-r2jt-parent1207/repo checked out direct parent f252197269ce923ae11dbc2113841c2fea51cfc3. The exact three failed nodes were extracted from current XML and rerun there. Result `3 failed, 2 warnings in 23.62s`, exit 1. Both runs report these primary errors.

| Node | Current and direct-parent primary error | Owning input |
|---|---|---|
| tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage | ModuleNotFoundError for tokenizers in character_agent/gateway/laya_provider.py | Character-agent dependency environment maintainer |
| tests/test_population_cold_ready_gate.py::test_cold_ready | KeyError resource_bounds at test line 48 | Population/Harness owner and output contract |
| tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle | Nested Git missing GIT_CONFIG_VALUE_0 at fixture source-identity lookup | Population/Harness environment owner |

The clone has a different checkout path and origin. Python, SQLite and dependency environment are shared. Matching nodes and primary errors establish bounded parent attribution. Complete parent full-suite execution and root-cause repair remain unperformed. The earlier intermittent Process PermissionError did not recur in this full run, and its cause remains unresolved.

## Harness all and parent comparison

Current `run.py` records the complete `scripts/verification/harness.py --profile all --python-exe <Python3.12.2> --godot-exe D:/godot/Godot_v4.6.3-stable_win64_console.exe --export-evidence <raw>/harness-export` command. Current run b428fc7f27854dffb435129de0c4d12d exits 1 after 77.98s. Thirteen profiles pass. Profile 14 harness-embodied-task fails and 66 profiles remain unexecuted. Internal cleanup passes.

Its revision is `a8d12a2e1f348f7ef04d7265db79f78b9bfdd05a+dirty:d8cc9d7db4dd0311f8a5417c5400563bff838192e6e87b6987d340cc4db92f85`. Runtime/tests/packs/registered-selection fingerprint remains `dcd6bd3feec96d17eeec003352ce543d93ffb072d138c77a537137e4f03e1278`. Current coordination/evidence edits and inherited untracked paths are retained during the run. The complete dirty revision is preserved in `harness-export/harness-run-report.json`.

The aggregate embodied-task report marks five checks missing. Its literal focused pytest log separately reports `79 passed, 6 warnings in 6.26s`. Nested session reports prove bounded backend lifecycle, bus and privacy behavior, with `godot_runtime_verified=false`. The live consumer receives zero events and has accepted=false. These observations require the role/Godot Harness owner to handle live session access and aggregate evidence. This unit changes shared replay validation only.

Direct-parent Harness run f86289dbbc37446f8f2d5298cb8ec4f6 exits 1 after 88.625s with the same 13 passed profiles, harness-embodied-task failure, 66 unexecuted profiles and passed cleanup. Its literal focused log is `79 passed, 6 warnings in 7.79s` and nested live consumer also has zero events/verified=false. Parent revision is exactly f252197269ce923ae11dbc2113841c2fea51cfc3. Both exported report trees remain under the raw directory. Complete U9, deployment, live Unreal and whole-siege acceptance remain open.

## Actual scoped rollback and reapplication

In the isolated clone, actual `git revert a8d12a2e1f348f7ef04d7265db79f78b9bfdd05a` followed by `git revert cc3081c9ba2331fa12eb87dbd172af61983d0507` produced temporary commits c1c930c6baa71b846995c9fdc53b54ac1cf68533 and 1b14557e6de9a49e7ef5e5df441577314af070ee. The complete reverted tree equals f252197269ce923ae11dbc2113841c2fea51cfc3. The eight focused files report `127 passed, 2 warnings in 2.53s`, exit 0.

Reverting those two temporary reverts in reverse order produces verification-only commits 9235bc85 and f378b59ade139b46684549cb947431d82575ad44. The complete tree equals corrected source a8d12a2e. The same focused files report `147 passed, 2 warnings in 2.85s`, exit 0. The clone is clean. `rollback-git.log`, stage commands/import probes and `parent-attribution-summary.json` retain literal evidence. These temporary commits remain outside A delivery history.

The delivery requires the ordered source pair cc3081c9 plus a8d12a2e. The first source commit alone contains the missing-event regression. Scoped rollback applies both in reverse order. Independent integration transplant, whole-migration rollback and publication-tip rollback after the final evidence edit remain unperformed. The final evidence edit also modifies the historical plan, so publication-tip revert may require retaining that plan explicitly as documented for H-A-579.

## Delivery and artifact disposition

This unit uses Python 3.12.2, SQLite 3.43.1, verified per-checkout app imports and explicit F-drive TEMP/TMP/TMPDIR/basetemp. Source and parent stage commands live beside raw logs. All 151 comparisons have exit 0 and problems=0 improvements=0. Overall full and Harness gates retain exit 1.

`final-summary.json` records the protected integration/main refs before and after source verification. Final A-only publication, exact evidence commit, remote equality, P-1 scan, staged paths and documentation checks are retained in external `delivery.json`. Current-unit temporary cleanup is recorded in `cleanup.json` after exported evidence is consumed. Previously retained and unrelated paths keep their earlier disposition.
