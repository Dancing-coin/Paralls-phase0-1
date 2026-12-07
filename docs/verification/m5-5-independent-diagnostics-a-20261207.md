# M5-5 independent registry diagnostics evidence

Source commit `0e2a1ca6ea6a39e879a647251fc810c16055367d`, direct parent `e2e482f5f3c6e43e5e3c2ab7294f9cb4a6238389`. Plan [independent diagnostics implementation plan](m5-5-independent-diagnostics-plan-a-20261207.md) contains the architecture, sequence and data-flow diagrams. Exact-source focused and selection gates have completed. Full backend and Harness both exit 1. U9 remains failed.

## Contract and bounded implementation

Formal authority is the migration spec/plan dated 2026-11-22, M5-5, and Architecture v2 rule-pack validator specification sections 4.2 and 4.5 in the read-only documentation repository. The loader previously skipped all registry validation when an independent EventSchema-reference or content-hash check had already failed. Parsed, shape-checked packs now run the existing registry compiler and combine its violations through the existing whole-pack rejection path. Resolver handlers remain unevaluated during loading.

A chose to retain a previously recorded schema-reference diagnostic when constructor schema-index construction reaches that invalid dependency. Schema exceptions without an earlier schema diagnostic propagate. The existing schema resolver now runs before constructing the reference hash index, preserving structured rejection of list/dict references. Existing successful-load behavior, event schemas, Owner classifications and baseline test assertions retain their definitions. Full phase-priority ordering, dependency suppression, report fields and the 200-item limit are separate M5-5 requirements awaiting their own implementation and verification.

## TDD and review

Development raw directory is `F:/paralls-verification/thread-a/m55-independent-diagnostics-tdd-20261207-01/`.

| Stage | Observed result | Level |
|---|---|---|
| Initial new regression nodes on unchanged runtime | 4 failed, 2 passed, 2 warnings | 已验证 expected RED |
| Initial unconditional compile attempt | 1 failed, 184 passed, 2 warnings | 已验证 rejected intermediate attempt |
| Schema dependency handling correction | 185 passed, 2 warnings | 已验证 dirty working tree |
| Fresh static review | List/dict schema-reference TypeError identified | 仅静态 finding, subsequently reproduced |
| Two added review regressions before index-order fix | 2 failed, 6 deselected, 2 warnings | 已验证 expected RED |
| Corrected five-file focused suite | 187 passed, 2 warnings | 已验证 dirty working tree |
| Final fresh read-only review | No remaining important finding | 仅静态 |
| Same five-file focused suite at source commit | 187 passed, 2 warnings in 5.93s | 已验证 exact source |

Every pytest invocation used Python 3.12.2, checkout-specific PYTHONPATH/app import verification and new F-drive pytest basetemp. No existing assertion was changed to accommodate the correction.

## Source environment and commands

Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, version 3.12.2. SQLite 3.43.1. Verified app import `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. Committed-source raw directory `F:/paralls-verification/thread-a/m55-independent-diagnostics-committed-0e2a1ca6-20261207-01/` records command JSON, import logs, stdout/stderr, exit codes, protected refs and tracked source fingerprint.

The focused command runs `python -m pytest backend/tests/test_rule_pack_independent_diagnostics.py backend/tests/test_rule_pack_validator.py backend/tests/test_fact_type_registry.py backend/tests/test_credential_fact_type_registry.py backend/tests/test_holdings_fact_type_registry.py -q --tb=short`. All runs set `PYTEST_ADDOPTS` to disable cache and provide the owned F-drive basetemp. Registered/frozen comparisons use `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A> --selection <manifest> --output <new directory>`. Full and Harness commands and actual results are recorded below.

## Static producer and consumer inventory

`callers-rg.log` and `callers-ast.json` in development raw directory record explicit direct calls. AST identifies the following production calls. This name-based inventory does not establish alias, dynamic, external or deployment coverage.

| File | Line at source commit | Call | Level |
|---|---|---|---|
| backend/app/gameplay/credential_reference_chain.py | 74 | load_pack | 仅静态 |
| backend/app/gameplay/m6_5_siege_runtime.py | 224, 583 | load_pack | 仅静态 |
| backend/app/gameplay/package_migration_runtime.py | 95 | load_pack | 仅静态 |
| backend/app/gameplay/rule_pack_validator.py | 690 | FactTypeRegistry.compile | 仅静态 |

The loader produces LoadedPack on success and RegistrationRejected on invalid pack declarations. Existing credential, siege and package migration consumers use these interfaces. This unit produces no persisted gameplay events, receipts or checkpoint data. Checkpoint replay itself remains outside this loader correction.

## Exact-source acceptance

Pinned source 0e2a1ca6 has 187 passed, 2 warnings in 5.93s, exit 0. All 147 registered manifests contain 1086 selected-node executions. Those comparisons and the frozen five 24/12/87/56/990 all report problems=0 improvements=0, totaling 152 comparisons with exit 0. The unit manifest contains eight nodes. Tracked backend/packs/selection fingerprint 0a976de59acb9ba2947d046380e6dfb751255d66926d3603daa9567a82fcd987 stayed fixed after every stage. No B test process was observed before the serial full suite started.

The root-cwd full command is Python -m pytest backend/tests -q --tb=short --junitxml=<raw>/full-backend.xml. Literal result is 3 failed, 11383 passed, 2 skipped, 2 xfailed, 257 warnings in 1588.40s, exit 1. Harness all exits 1 after 83.01s. Thirteen profiles pass, harness-embodied-task fails and 66 profiles remain unexecuted. Its internal cleanup passes. The driver completes normally while preserving these gate failures.

## Remaining inputs and B handoff

This bounded loader correction requires no additional B input. The user's B report identifies local delivery `8600f7f30b5cdaed94707ca2a6362a489633b5f0` with compatibility `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, dependency `89e9e5f7` and reader `5d5f2566`. Those B results are user-reported and have not been independently revalidated in this unit. Read-only local Git checks confirm those objects exist on local branch thread-b/morale-read-as-20261203. A can inspect the local delivery now. Shared handoff still requires B to publish its intended B branch and supply the resulting remote SHA. A has not rerun B acceptance in this unit. Authority inputs, production configuration, live embodiment and full siege acceptance retain separate evidence requirements.


## B delivery static comparison

The committed-source raw directory includes b-reader-static-comparison.json, a function-AST comparison of B reader commit 5d5f25660303ea785dae9bed4e3d20786180b07e with current A source 0e2a1ca6. MoraleRefoldAuthority.initialize and all eight B Morale read_as test functions have equal ASTs in A. The test helper differs. A siege assembly already combines the Information and siege registries and supplies both Morale and Presence authorities. Its builder has subsequent A changes, so replacing it with B's earlier builder requires a separate dependency review. A's current registered selections exercise their own pinned tests. B's reported 176-node acceptance has not been rerun here. AST equality omits surrounding imports, fixtures and parametrization and establishes static overlap only.

This unit takes no B source commits. The B-only test name test_settings_reject_duplicate_gate_content_profiles remains a separate review candidate. Its absence from A by function name does not establish missing behavior. B publication, U7 principal-facing acceptance, Presence observation authority, production configuration and full siege keep their separately recorded gaps.


## Direct-parent attribution

The isolated shared clone F:/t/a-m55diag-parent1207/repo checks out direct parent e2e482f5f3c6e43e5e3c2ab7294f9cb4a6238389. Its Python 3.12.2, SQLite 3.43.1, exact clone app import and F-drive temp are checked before every test invocation. Its checkout path and origin differ from A. Complete parent full-suite execution is unperformed.

The exact three nodes extracted from current full XML reproduce on the direct parent, with 3 failed, 2 warnings in 25.09s, exit 1. Both runs have the following primary errors.

| Node | Current and parent error | Required owning input |
|---|---|---|
| test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage | ModuleNotFoundError for tokenizers | Character-agent dependency environment maintainer |
| test_population_cold_ready_gate.py::test_cold_ready | KeyError resource_bounds | Population/Harness owner and output contract |
| test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle | Nested Git missing GIT_CONFIG_VALUE_0 | Population/Harness environment owner |

Direct-parent Harness all also exits 1 after 97.859s, with 13 profiles passed, harness-embodied-task failed, 66 profiles unexecuted and internal cleanup passed. Current run fdc79c55ab6d4afc98782277a26d1424 and parent exports preserve their exact report revisions. The current revision is 0e2a1ca6ea6a39e879a647251fc810c16055367d+dirty:6de45d11b0ba20e735b68cf6a30d1b446dd6841973c2c1aabcb2878e243ff727. The pinned tracked source fingerprint above separately excludes documentation and inherited untracked paths. Parent-attribution-summary.json records the checkout differences.

The current and parent aggregate embodied reports mark five checks missing. Their literal focused logs separately report 79 passed, 6 warnings in 8.23s and 9.93s respectively. Nested live-consumer evidence has godot_runtime_verified=false. Live embodiment/session access and aggregate-report repair require the role/Godot Harness owner. A retains Architecture v2 scope. The earlier intermittent Process PermissionError did not recur in the current full suite and its root cause remains unresolved.

## Actual scoped rollback and reapplication

In the isolated clone, actual git revert 0e2a1ca6 produces verification-only commit 22f03fb1eac74431104ca6dcf08c9a68c8276845. The complete reverted tree equals direct parent e2e482f5. The four existing focused files report 179 passed, 2 warnings in 6.02s. Actual revert-of-revert produces cd2570585f90b89a65db1697bbb8f91ed59220d2 and restores the exact corrected tree. The same four files report 179 passed, 2 warnings in 5.06s.

An additional reapplied-source run includes the new eight-node file and all four existing files, reporting 187 passed, 2 warnings in 5.69s. source-reapplied-complete-command.json and import/log/exit artifacts preserve this additional run. The clone remains clean. These temporary commits stay outside A delivery history. Independent integration transplant, whole-migration rollback and final-publication-tip rollback remain unperformed. The evidence edit modifies the historical plan, so a future tip revert may require explicitly retaining that plan as described by H-A-579.

## U1-U11 and changed files

| Item | Level | Evidence and limit |
|---|---|---|
| U1 | 仅静态 | Existing Owner classifications and declarations retain their definitions. |
| U2 | 仅静态 | Existing FactType definitions and selectors retain their definitions. |
| U3 | 仅静态与选集已验证 | No persistent schema changes. Existing registration coverage runs. Complete fresh P-3 enumeration is unperformed. |
| U4 | 已验证，范围受限 | Real-pack load paths execute independent validation and preserve existing accepted-pack tests. Whole-domain commit machinery is outside this correction. |
| U5 | 已验证，范围受限 | Invalid shape, independent rejection, deterministic repeated diagnostics, schema-reference failure and unevaluated handlers have focused evidence. Whole-domain R1/R2/R3 audit is unperformed. |
| U6 | 仅静态与专项已验证 | Explicit callers inventoried, focused and registered paths execute. Dynamic/aliased/external completeness remains unverified. |
| U7 | 未验证 | Whole principal-facing read_as and visibility acceptance is outside this correction. |
| U8 | 未做 | Rule-package content migration is outside this correction. |
| U9 | 失败 | Focused and 152 comparisons complete. Full backend and Harness fail. Direct parent reproduces the same three failed nodes and Harness profile. |
| U10 | 已验证，范围受限 | Actual source revert and reapply restore exact complete trees with 179/187 focused nodes. Independent integration transplant and publication-tip rollback remain unperformed. |
| U11 | 已验证 | Eight registered regression nodes execute with zero problems/improvements. |

Source commit changes six paths, 240 insertions and 13 deletions. Runtime and regression changes are backend/app/gameplay/rule_pack_validator.py (16 insertions, 12 deletions), backend/app/gameplay/fact_type_registry.py (2 insertions, 1 deletion) and backend/tests/test_rule_pack_independent_diagnostics.py (89 new lines). Remaining source paths are the eight-node selection manifest, adjacent plan and board progress entry. This evidence publication also touches this report, the plan, board, handoff and daily/2026-12-07-thread-a.md.

## Delivery and artifact disposition

All new raw evidence and owned temporary paths use F. Explicit command JSON, import probes, source/parent logs, XML, protected-ref snapshots and comparison summaries remain in the committed-source raw directory. Final evidence commit, documentation checks, P-1 five-category scan, staged path inventory, A-only remote publication and ref equality are recorded in external delivery.json. Current-unit owned temporary disposition is recorded in cleanup.json after evidence consumption. Previously rejected cleanup paths and unrelated files keep their existing disposition.

Full structured-report fields, phase ordering, dependent-error folding and the 200-item limit remain separate M5-5 work. This bounded correction adds no new B input requirement. B should publish its intended own branch and provide its exact remote SHA. Whole U7/U9, production configuration, Presence observation authority, deployment/live Unreal and full siege retain separate evidence requirements.

Documentation checks report 4 passed. Automatic approval rejected the current-unit cleanup command with blocked by policy before execution. Eight owned temporary paths remain on F as recorded in cleanup.json. Final publication result is recorded in external delivery.json.
