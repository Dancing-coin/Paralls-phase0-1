# Ownership domain checkpoint consumption acceptance

## Source and authority

Source d7137b62ff9da70c086cd60d9001cf107bcc0bc5, parent b31be1b501a025b3dafeca577377df6d1d6e9de2. Seven paths, 641 insertions and 18 deletions. The [implementation plan](m2-4-ownership-checkpoint-plan-a-20261207.md) contains architecture, sequence and data-flow diagrams. Runtime scope covers OwnershipProjector and A-owned authority, Credential, reference-chain and land-right readers. The registered selection contains 40 nodes.

Existing committed Ownership events remain authoritative. The persisted ProjectionCheckpoint is derived state through existing storage APIs. The checkpoint identity is gameplay.ownership, projector version 1, schema 1. Snapshot fields include rights, legacy and typed indexes, Bonds, revisions, position, applied event IDs and digest. Relevant positions and stream revision ranges must be contiguous under the recorded contract. Corrupt snapshots and discontinuous ranges raise ownership_checkpoint_source_conflict. Supplying checkpoint and checkpoint_at together raises ownership_checkpoint_invalid.

The adapter fences eligible checkpoints against the caller's captured source position and revision vector. It regenerates the canonical prefix, compares type-sensitive canonical JSON hashes, restores immutable state and folds the tail through the existing reducer. Transfer and supersede cuts may occur between transaction events. Final lifecycle links are validated after tail folding. Incomplete final histories preserve ownership_bond_lifecycle_link_invalid. Read paths write zero events or snapshots. Deleting snapshots preserves the projection.

Canonical prefix regeneration continues to consume full source history. Automatic scheduling and bounded-source performance optimization are unimplemented.

## Environment and evidence identity

Python 3.12.2, SQLite 3.43.1, current A backend/app/__init__.py import and F-drive temp were verified. Exact-source runner fixes HEAD and fingerprints backend, packs and registered selections before and after each stage. Only coordination/evidence working-tree edits are permitted during acceptance. Inherited untracked paths remain present. Detached-clean-checkout equivalence is unverified.

Raw committed evidence is F:/paralls-verification/thread-a/m24-ownership-checkpoint-committed-d7137b62-20261207-01/. Precommit and static evidence is F:/paralls-verification/thread-a/m24-ownership-checkpoint-tdd-20261207-01/. Expanded commands, environment probes, logs, exit codes, selection comparisons and JUnit results are retained outside Git on F.

## Working-tree development and bounded review

API RED reported 34 failed and 2 warnings. Projector GREEN reported 1 failed and 33 passed. Consumer RED reported 5 failed and 33 passed. Consumer wiring GREEN reported 146 passed and 2 warnings.

The single bounded independent review identified a real type-corruption defect in ordinary model equality. Two persisted-checkpoint regressions reproduced accepted boolean/integer and float/integer substitutions with 2 failed and 38 deselected. Type-sensitive canonical hashing corrected the defect. The immutability assertion now inspects checkpoint-restored attributes. Focused GREEN reported 148 passed, 2 warnings in 7.78s. Review static conclusions and reproductions have their stated scope. The reviewer did not independently run pytest or SQLite verification.

The initial collection parser assumed backend/tests node prefixes, found zero matches and stopped before a manifest write. The retained collection log showed tests/ node names. The manifest uses those actual names plus the two review regression vectors. No runtime change was needed for this parsing correction.

## Static consumer evidence

The AST scan covers 620 app Python files and 42 candidate calls by name. ownership-consumer-ast.json and ownership-readers-rg.log retain the original static evidence. ownership-consumers-committed-rg.log records exact-source line locations. Aliased, dynamic and external completeness remain unverified.

Twelve Ownership authority read sites, Credential issue and presentation, reference-chain freeze and land-right transfer use checkpoint-aware captured histories. Adventure closure/reference and contract/debt samples retain full-rebuild oracles. ownership_bond_temporal_consumer still reads full histories directly and then calls the checkpoint-aware expire authority. fixed_offer_purchase and gift remain outside the current edit scope. Direct checkpoint consumption for these retained readers is uncovered.

Existing events and schemas keep their contracts. No new event requires P-3 registration. Complete fresh registry enumeration is unperformed. Path review, cached diff whitespace check and P-1 five-pattern source scan were performed, with zero matches in all five patterns.

## Confirmed separate follow-up

A read-only in-memory reproduction on this source found the same ordinary-equality weakness in the existing Credential checkpoint adapter. Changing issued_holder_inventory_revision from integer 5 to float 5.0 is accepted and restored as float. credential-type-followup.json retains the exact-source reproduction. This is outside the current Ownership snapshot validation patch and is queued as the next A-owned bounded correction. It has no persisted event/schema change. No current claim of complete cross-domain corrupted-snapshot rejection is made.

## Exact-source verification

Committed-source focused verification reports 148 passed, 2 warnings in 6.63s, exit 0. All 144 registered manifests completed with 1051 selected-node executions. The five frozen selections contain 24/12/87/56/990 nodes. All 149 comparisons report problems=0 and improvements=0, with exit 0. Registered executions can overlap and are not a count of unique tests. aggregate-summary.json retains every manifest and literal comparison result.

Root-cwd full backend completed with 3 failed, 11349 passed, 2 skipped, 2 xfailed and 257 warnings in 1572.46s, exit 1. Failure nodes are test_all_22_repaired_budgets_equal_fixed_official_usage (missing tokenizers), test_cold_ready (resource_bounds KeyError), and test_recovery_owner_probe_measures_original_startup_before_full_oracle (nested Git missing GIT_CONFIG_VALUE_0). full-failures.json and full-backend.xml retain literal results. The same three nodes were reproduced on earlier parent ead2c4fd during the preceding unit. Attribution against this unit's direct parent b31be1b5 was unperformed. The earlier Process-generation PermissionError did not recur in this full run. Its cause remains unresolved.

Harness all exited 1 after 87.99s. Thirteen profiles passed, harness-embodied-task failed and 66 subsequent profiles were unexecuted. Internal cleanup passed. Its aggregate report marks all five checks missing, including focused_pytest. The exported literal pytest log separately reports 79 passed and 6 warnings in 8.95s. The nested interaction-session report proves backend authority, outbox and privacy checks but records godot_runtime_verified=false. The live Godot log records session_access_unavailable and zero received events. Aggregate evidence collection and live consumer verification require the owning role/Godot Harness maintainer. Current direct-parent Harness attribution was unperformed.

Harness run 2e79a8a34fce43d78ba9594d71d33fde used the existing explicit Godot executable D:/godot/Godot_v4.6.3-stable_win64_console.exe. Revision is d7137b62ff9da70c086cd60d9001cf107bcc0bc5+dirty:ea4823771100c2de98c1ab01579fb54bdb4660b74656d539dc19a6f5fcf591c7. Coordination/evidence edits were present. Runtime, packs and selection fingerprint remained b1635aabf522a81a85f9dd9ec531bcef04224f88839edbf24e9fc87c68d02388 throughout all stages.

## Unit DoD, inputs and limits

U1 and U2 have static preservation of existing Owner/FactType authority. U3 has unchanged persistent event contracts with selected compatibility covered by focused tests, fresh complete P-3 enumeration unperformed. U4 snapshot restore/tail folding, U5 corruption/zero-write/deletion equivalence and U6 actual readers/reopen have focused coverage. Complete dynamic reader audit is unperformed. Full U7/session/privacy and U8 new pack migration are unperformed in this unit. U9 focused and selected verification is complete, while full backend and Harness acceptance failed. U10 actual revert/transplant is unperformed. U11 has 40 registered nodes with committed execution reporting problems=0 and improvements=0.

No new B factual input is required for this unit. User-reported B Morale acceptance at 8600f7f3 has its own evidence. B publication with the correct upstream and delivery-aware principal propagation remain B-owned. Complete U7/U9, Presence direct-observation authority, production issuer/recipient/trigger configuration, live Unreal, deployment and complete siege retain separate gaps. Approved Gate content values require no new numerical decision here.

## Rollback and publication

Scoped rollback command is git revert d7137b62ff9da70c086cd60d9001cf107bcc0bc5. Actual revert and independent integration transplant are unperformed. Acceptance verified unchanged integration/main local and remote-tracking refs. Evidence publication will be recorded in external delivery.json after A-only push. Current owned F:/t/a-oc1207 and F:/t/a-oca1207 remain retained on F. No cleanup was attempted in this finalization. F:/t/a-ocdocs1207 also remains retained. Documentation tests report 4 passed in 0.24s. Two preliminary import probes stopped before pytest because inherited TMPDIR still pointed to D. Explicit TEMP/TMP/TMPDIR on F corrected that environment check before the test run. Previously policy-rejected cleanup paths remain retained.
