### B | Morale 生产 read-as checkpoint-tail 联合验证 | 2026-12-09

- B 源码组合 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` 基于 A 代码 tip `8db04b050e647b19bd8dba01fd75ff3398ec6a21`。production WebSocket + session/actor binding + delivery-aware 报告 + Pool checkpoint-tail + durable reopen 集成测试通过。三模块 `32 passed, 10 warnings`；Morale/Presence 选集 `34/0/0`、`29/0/0`；冻结五组 `24/12/87/56/990` 均零差异。证据见 `docs/verification/m2-2-b-production-checkpoint-tail-20261209.md`。
- **分支已验证**。是否由 A 在 clean checkout 独立复验：未核实。是否进入 integration 并复验：否，本轮观察到 `integration=cd79102589670d64ac8d8b342dd91673c4d710e3`。全量 backend、Harness all、部署、实时 Unreal 和完整 siege 未执行。M2-2/U7 与 U9 未整体关闭。

### H-A-637 | M1-1 Bond scoped FactType published-tip verification | 有界验证完成，整体待门禁 | 2026-12-08

- Published A tip `61f6a3c8` (parent `465306c7`) was verified with `262 passed, 5 warnings`; the Bond subset was `224 passed, 5 warnings`.
- Bond expiry / Ownership / shared-replay selections returned `12/0/0`, `24/0/0`, and `990/0/0`. Evidence and raw output are centralized in `docs/verification/m1-1-bond-scoped-facttype-read-as-20261208.md` and `F:/paralls-verification/thread-a/bond-published-61f6a3c8-20261208-04/` plus the selection directories.
- This is a published A branch check. M1-1 U1/U2/U7/U8, full registered selections, full backend, Harness all, U9, integration composition, deployment, live Unreal and complete siege remain open. No integration, main or B ref changed.

### H-A-635 | M1-1 transfer schema audit correction | 仅静态，Bond FactType 流映射待定 | 2026-12-08

- At A HEAD `0882c8205a062218abb8d9247e5a373f7675eaf3`, both Bond transfer writers persist `new_bond_ref`, and the projector requires it. This supersedes H-A-634's incorrect transfer-payload omission claim.
- The detailed EventSchema specifies subject replacement with `previous_subject`, `new_subject`, and `new_bond_ref`. The high-level Bond primitive summary instead says `previous_target`/`new_target`. This formal semantic conflict remains to resolve before changing transfer direction.
- The unresolved implementation contract is the Bond FactType identity and mapping from existing `gameplay:ownership` history to independent scoped revision streams. The user approved private visibility limited to subject/target principals. B supplied no additional Morale input needed by A.
- Evidence correction appended to `docs/verification/m1-1-bond-formal-contract-audit-20261208.md`. Static grep outputs are in `F:/paralls-verification/thread-a/m11-bond-audit-correction-20261208-01/`. No tests or selections run.
- No runtime changes. No integration, main or B ref changed.

### H-A-634 | M1-1 Bond formal-contract audit | 仅静态，FactType 合同待收敛 | 2026-12-08

- At A source HEAD `b4b7b6f15c6590e192ba76281a22e8ae198cc6d3`, static comparison found the Ownership Bond FactType/package, read-as visibility selector, and mapping from `gameplay:ownership` revisions to a formal Bond FactType are not declared.
- Current transfer persists a transfer event with `{bond_ref, previous_subject, new_subject}` and a new-grant event in the same transaction. The formal transfer schema also places `new_bond_ref` on the transfer event. Existing v1 event readers prevent a package-only change from resolving this mismatch.
- Write-time grant/supersede enforce the closed attribute allowlist; replay retains historical payload readability. No runtime changes made.
- Evidence: `docs/verification/m1-1-bond-formal-contract-audit-20261208.md`; raw static output `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/static-audit.log`. Python 3.12.2, SQLite 3.43.1 and A-worktree import verified. No pytest or selections run.
- P-1 staged documentation scan: five credential-pattern families, zero hits. Raw output `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/p1-scan.log`.
- No new B input is needed for Morale. B's reported reader results were not independently rerun from B's source.
- M1-1 remains open for FactType identity/scope/revision, justified visibility/read-as, transfer event compatibility, U1/U2/U7/U8 and unit-wide gates. No integration, main or B ref changed.

### H-A-633 | B Morale report received | B 报告已收，A 未独立复验其代码树 | 2026-12-08

- B reports local tip `8600f7f30b5cdaed94707ca2a6362a489633b5f0`, not pushed, with focused Morale `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen `24/12/87/56/990` selections at zero differences.
- This report was supplied by the user. A did not rerun B's exact source tree. B says Morale session/actor binding, delivery-aware principal propagation, and Pool checkpoint + tail remain for its U7 verification. A does not need to provide more Organization qualification input.

### H-A-632 | Ownership native subdomain registry | 有界验证完成，M1-1 整体待门禁 | 2026-12-08

- A adds an explicit `Ownership:credential_reference` native subdomain declaration for the existing `credential_command@1` Resolver and `fact:credential:*:link` write set. It preserves Ownership's stewarded top-level classification and does not add a gameplay Owner or alter persisted events.
- Focused Owner declaration, Credential reference, FactType registry, rejection, and rule-pack validator tests returned `208 passed, 1 warning`. Frozen Ownership/shared-replay selections returned `24/0/0` and `990/0/0`.
- Evidence: `docs/verification/ownership-native-subdomain-a-20261208.md`. M1-1 Bond FactType, production package, visibility/read-as contract, U1/U2/U7/U8 and migration-wide acceptance remain open.

### H-A-636 | A/B 基线与验收记录对账 | 2026-12-08

- 当前远端 A tip 为 `7a9ebd22`，本地独立 A checkout 未推送的 HEAD 为 `465306c7`，integration 为 `cd791025`。一个 A 协调 checkout 仍在 `794a83a0`，相对 upstream 落后四个提交且工作区有未提交文档和未跟踪产物。详细 ref/worktree 状态统一见 [A/B 对账记录](../verification/a-b-baseline-acceptance-reconciliation-20261208.md)。
- B Morale 最新远端 ref 为 `2c28721d`（父提交 `15ff464b`），文档提交的父级测试树为 `8600f7f3`，reader 为 `5d5f2566`，依赖为 `89e9e5f7`。A 已在干净 checkout 复验 `8600f7f3`。该 reader 尚未进入 integration，M2-2/U7 仍有未覆盖项。
- Organization qualification 的 `95b649f7` integration 候选已定向和冻结选集复验，并是当前 integration 的父提交。B 的 Morale 报告、A 的 `482969ad` 组合报告、B 的 Information 全量失败结果均按各自测试 SHA 分开记录。
- 本记录只对账，不改 B、integration、main 或运行时代码。

### H-A-630 | M1-1 Bond shared builder adoption and R1/R2/R3 evidence | 有界验证完成，整体待门禁 | 2026-12-08

- Code commit `5b0b54cf` replaces the hand-built Bond lifecycle append batch with `OwnerCommitBuilder.build`, preserving caller-supplied principal, event specs, CAS/pins, and digest.
- Exact detached-commit focused tests returned `83 passed, 6 warnings`. M1-1 Bond expiry, frozen Ownership and frozen shared-replay selections returned `12/0/0`, `24/0/0`, `990/0/0`.
- R1 exact retry receipt, R2 corrupt/missing event and transaction receipt rejection, and R3 checkpoint removal equivalence are mapped to concrete tests in `docs/verification/m1-1-bond-current-tip-u5-20261208.md`. U4/U5 are bounded verified for the exercised paths.
- The single source-path commit was reverted and reapplied in an isolated worktree. Both resulting trees matched their expected exact tree hashes; focused tests were `83 passed, 6 warnings` on each. This is scoped U10 evidence for `5b0b54cf` only.
- M1-1 remains open for U1/U2/U7/U8, full backend/Harness and broader migration acceptance. No integration, main or B ref changed. Raw output `F:/paralls-verification/thread-a/m11-bond-builder-u4-commit-5b0b54cf-20261208-01/` and the `m11-bond-builder-u10-undo-5b0b54cf-20261208-01/`, `m11-bond-builder-u10-reapply-5b0b54cf-20261208-01/` directories.

### H-A-629 | M1-1 Bond current-tip focused replay verification | 有界验证完成，整体待门禁 | 2026-12-08

- A source HEAD `b3e6521098551ffd66eb5fbffbe452dfbfa93ac4`. Python `3.12.2`, SQLite `3.43.1`, and the imported `app` path were verified in the A worktree. The focused Ownership/Bond/checkpoint/OwnerRuntimeBase/schema/replay suite returned `101 passed, 6 warnings`, exit `0`.
- Bond expiry, frozen Ownership and frozen shared-replay selections returned `12/0/0`, `24/0/0` and `990/0/0`. Raw output is under `F:/paralls-verification/thread-a/m11-bond-u5-current-b3e65210-20261208-01/`.
- The first test invocation referenced a nonexistent schema test path and exited `4` before collection. The corrected invocation used `test_gameplay_event_schema_registry.py` and passed. Both raw logs are retained.
- The focused run verifies selected lifecycle, replay, checkpoint, duplicate receipt and event-visibility paths at the current A tip. It does not close M1-1 U1/U2/U4/U5/U7/U8, full backend, Harness all or Architecture v2. Formal Ownership is stewarded, but A has no Ownership-specific Bond FactType declaration or production rule pack. Evidence: `docs/verification/m1-1-bond-current-tip-u5-20261208.md`.
- No runtime/test source, integration, main or B ref changed. Morale requires no additional A input from B. To continue toward complete M2-2/U7, B should provide an exact published composition SHA with production session/actor binding, delivery-aware principal propagation and Pool checkpoint-plus-tail equivalence verified together.

### H-A-628 | M2-2 B Morale selection 对账 | A 当前节点零差异，B 精确代码树未移植 | 2026-12-08

- 复用 B 远端 `8600f7f30b5cdaed94707ca2a6362a489633b5f0` 发布的九节点 manifest，在当前 A checkout 中按相同 node IDs 执行：`selected=9 problems=0 improvements=0`。这些 node IDs 调用的是 A 当前测试定义，不是 B checkout 的代码。
- 当前 A 四文件定向为 `75 passed, 10 warnings`，A 登记 read-as `34/0/0`，冻结五组 `24/12/87/56/990` 均零差异。旧 H-A-626 的 9 个 `pack_parent_unknown` 只描述当时将 B 测试源 overlay 到较早 A source 的结果，不描述当前 A tests/runtime。
- B reader commit `5d5f2566` 不在 A 历史。B 无需补新的 Organization input；A 当前也不需增加 Facility `1.0.0` fallback。证据 `docs/verification/m2-2-morale-current-a-tip-482969ad-20261208.md`，原始输出 `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`。
- 当前 A Morale 路径定向证据通过。B 提供的 reader 验收仍按 B 的精确提交树归档，本项不把 A node-ID replay 声称为 B 代码验证。M2-2/U7、U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 仍未完成或验证。

### H-A-627 | M2-2 Morale 当前 A-tip 组合复验 | A 侧通过，B 精确提交组合待对齐 | 2026-12-08

- A source HEAD `482969adb1dbd97e5ba209b49f0edbd5f1194201`。Morale reader、M6-5 dispatch、production WebSocket/session/actor 和 connection context 定向套件 `75 passed, 10 warnings`，exit `0`；A 登记 read-as 选择 `34/0/0`。
- 冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 五组选集 `24/12/87/56/990` 均 `problems=0 improvements=0`。Python `3.12.2`、SQLite `3.43.1`、A worktree `app.__file__` 与 F 盘临时路径已核验。
- 证据 `docs/verification/m2-2-morale-current-a-tip-482969ad-20261208.md`；原始日志与选集结果 `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`。
- B 已发布 ref `origin/thread-b/morale-read-as-20261203` 为 `8600f7f3`。其 reader SHA `5d5f2566` 不在 A 当前提交历史。B 九节点 manifest 在 A 当前 tests/runtime 上为 `9/0/0`，但这不验证 B 精确代码树。A 当前 Facility `1.0.1` / Morale-Presence `1.0.3` 父链保持不变。
- 不需要 B 新增 Organization 或其他 Morale 输入。若要将 B 实现本身计入共同基线，需在包含 A 当前父链的 clean checkout 上提交并验证明确 SHA；本项不要求 A 复制 B 已独立完成的实现。
- M2-2/U7、U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 仍未完成或验证。无 integration、main 或 B ref 变更。

### H-A-626 | M2-2 B Morale reader 当前 A 父包合同组合复核 | 待 B 重基线组合 | 2026-12-08

- A 当前 HEAD `e2c0c878ffc6cf1946dc7e70bd7c219c9f28b6d6` 的 Morale/Presence/Pool/Organization/WebSocket 组合定向测试为 `196 passed, 10 warnings`。证据与原始输出位于 `F:/paralls-verification/thread-a/m22-a-current-e2c0-composition-20261208-01/`。
- 将 B reader 测试差异叠加到 A 当前代码后，B 的 9 项 Morale reader 选择集为 `selected=9 problems=9 improvements=0`。九项均因 `pack_parent_unknown` 失败，测试仍要求 `county_siege_facility@1.0.0`，而 A 当前已登记的 `M6_5_PACK 1.0.3` 使用 `county_siege_facility@1.0.1`。这属于 B reader 与 A 当前规则包版本合同不一致，不是 A 当前运行时定向套件失败。
- A 不为旧父包版本添加兼容分支，也不修改已登记的 `1.0.1` 合同。B 需要基于 A 当前父包完整链重新生成 reader 测试和选择集，并提供正确 upstream、完整父链、清洁检出重放命令及准确结果。
- B 重基线交付至少应复验生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 全事件流与 checkpoint+tail 等价性、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、持久重开、重复读取和拒绝/unknown 零写入。B 仍不需要新的 Organization qualification 输入。
- 本次为 A 侧验证和协调文档更新。M2-2/U7、U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 仍未完成或验证。未修改 integration、main 或 B 分支。

### H-A-580 | M3-3 shared R2 persisted JSON type consistency | 定向与选集已验证，U9 失败 | 2026-12-07

- Ordered source pair cc3081c9ba2331fa12eb87dbd172af61983d0507 then a8d12a2e1f348f7ef04d7265db79f78b9bfdd05a. First-source Process missing-event regression was found by registered selection and corrected in the second commit. Deliver both together. Shared replay now rejects different persisted JSON numeric types through the existing mismatch error. Sixteen normal Bond writer corruption vectors and four compatibility controls cover memory, SQLite reopen and zero writes.
- Corrected committed focused147passed/2warnings. Registered146 manifests/1078 node executions and frozen five24/12/87/56/990 total151 comparisons, all problems=0 improvements=0. Unit manifest21nodes. Python3.12.2/current A app import/SQLite3.43.1/F-drive temp and pinned source fingerprint verified.
- Full backend3failed/11375passed/2skipped/2xfailed/257warnings in1542.69s,exit1. Direct parent f2521972 reproduces the same three nodes and primary errors,3failed/2warnings. Missing tokenizers, Population resource_bounds and nested Git GIT_CONFIG_VALUE_0 require their owning environment/domain maintainers. Complete parent full suite unperformed.
- Current and direct-parent Harness each13profilespassed,harness-embodied-taskfailed,66unexecuted,exit1,cleanup passed. Literal focused logs each79passed/6warnings. Nested live consumer receives0events and verified=false. Role/Godot Harness owner input is required. Current dirty revision and clone checkout/origin differences are recorded in evidence.
- Actual source-pair revert restores exact parent tree with127passed/2warnings. Reapplication restores exact corrected tree with147passed/2warnings. Temporary Git commits stay outside A history. Independent integration transplant and publication-tip rollback remain unperformed.
- Evidence docs/verification/m3-3-r2-json-types-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m33-r2-json-types-committed-a8d12a2e-20261207-01/ and development m33-r2-json-types-20261207-01/. AST620files/120calls/36modules is static and alias/dynamic/external completeness remains unverified.
- U1/U2/U3static preservation,U4/U5bounded verified,U6static plus executed paths,U7/U8unperformed,U9failed,U10scoped actual revert/reapply verified,U11registered/executed. This unit requires no new B input. B should publish its own Morale branch and supply the exact SHA. Whole U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open. A-only publication and current-unit temp disposition are recorded in external delivery.json and cleanup.json.

### H-A-579 | Credential numeric-type correction scoped U10 rollback | 实际回退与重新应用已验证，发布 tip 需文档冲突处理 | 2026-12-07

- Source be9b3cd1, published tip ef3b2e4c. Source actual revert148passed/3warnings, reapplied154passed/3warnings. Complete trees equal source parent and original source respectively. Temporary commits2ee524e6/4a45dd6b are outside A delivery history.
- Published-tip plain revert failed with one modified/deleted historical-plan conflict. Keeping that exact HEAD plan explicitly and continuing the temporary revert yields148passed/3warnings. Revert-of-revert restores the exact tip tree with154passed/3warnings. Temporary commits83b38dfa/4f7e9122 remain verification-only. Conflict-free tip revert is unverified. Manual resolution is documented, never implied automatic.
- Evidence docs/verification/m2-4-credential-checkpoint-types-u10-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-types-u10-20261207-01/. Python3.12.2/SQLite3.43.1/current temporary app import verified for every pytest. Protected refs unchanged during verification. Both owned temporary paths removed, cleanup.json retained.
- U10 bounded verified for this correction. U1/U2/U3 inherited static preservation,U4/U5/U6 original committed evidence plus focused reruns,U7/U8 unperformed,U9 focused only with original full/Harness failures retained,U11 six registered vectors reapplied/executed. Independent integration transplant and whole-migration rollback unperformed. No new B input is required. Publication receipt is external delivery.json.

- Documentation checks4passed in2.98s,exit0. Its owned F-drive temp directory was also removed. No further full, Harness or selection runs were made for this evidence-only unit.

### H-A-577 | M2-4 Ownership domain checkpoint consumption | 定向与选集已验证，U9 失败 | 2026-12-07

- Source d7137b62ff9da70c086cd60d9001cf107bcc0bc5, parent b31be1b5. Seven paths, 641 insertions and 18 deletions. Ownership lifecycle/index/Bond checkpoints restore immutable state before tail folding, with type-sensitive canonical validation. Twelve Ownership authority sites and A-owned Credential, reference-chain and land-right consumers use captured-history checkpoints. Full source prefix validation remains required. Automatic scheduling and performance improvement are unimplemented.
- Exact-source focused 148 passed, 2 warnings in 6.63s. Registered 144 manifests /1051 selected-node executions plus frozen five24/12/87/56/990 all problems=0 improvements=0, 149 comparisons exit0. Python3.12.2, SQLite3.43.1, current A app import and fixed runtime/packs/selection identity verified.
- Full backend 3 failed,11349 passed,2 skipped,2 xfailed,257 warnings, exit1. Missing tokenizers, resource_bounds and nested Git GIT_CONFIG_VALUE_0 match failures reproduced on earlier ead2c4fd. Current direct-parent b31be1b5 attribution is unperformed. Earlier Process PermissionError did not recur and its cause remains unresolved.
- Harness all exit1,13 profiles passed, harness-embodied-task failed,66 unexecuted. Aggregate five checks are missing. Literal focused log separately reports79 passed6warnings. Nested session reports godot_runtime_verified=false. Owning role/Godot Harness maintainer must handle live consumer/evidence aggregation. Internal cleanup passed. Direct-parent Harness attribution unperformed.
- Evidence docs/verification/m2-4-ownership-checkpoint-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-ownership-checkpoint-committed-d7137b62-20261207-01/. TDD/static raw m24-ownership-checkpoint-tdd-20261207-01/. AST620 files/42 candidate calls is static, aliased/dynamic/external completeness unverified. Retained full-rebuild callers and temporary paths are listed in evidence.
- U1/U2 static preservation, U3 selected compatibility/fresh complete P-3 enumeration unperformed, U4/U5/U6 bounded verified, U7/U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 forty registered nodes executed. No new B factual input required. B publication and principal propagation remain B-owned. Confirmed Credential checkpoint numeric-type corruption is the next bounded A correction. Source/evidence A-only publication is recorded in external delivery.json.

### H-A-578 | M2-4 Credential checkpoint numeric-type validation | 定向与选集已验证，U9 失败 | 2026-12-07

- Source be9b3cd113f337a53c6a62c5e27c83884c726e67, parent cf1717b3. Four paths, 127 insertions and one deletion. Existing canonical JSON digest comparison rejects persisted integer-to-float revision corruption before restoration. Six v1/v2/v3 memory/SQLite reopen vectors verify valid integer restoration and corrupted reads with zero writes. Existing event/Owner/storage contracts apply.
- RED 6 failed /31 deselected /2 warnings. Development GREEN 154 passed /3 warnings. Exact-source focused 154 passed /2 warnings in5.74s. Registered145 manifests /1057 selected-node executions and frozen five24/12/87/56/990 all problems=0 improvements=0,150 comparisons exit0. Python3.12.2, SQLite3.43.1, exact A app import, F-drive temp and fixed source fingerprint verified.
- Full backend 3 failed,11355 passed,2 skipped,2 xfailed,257 warnings in1760.85s,exit1. The three nodes match the prior d7137b62 run. Static source comparison to parent cf1717b3 has only evidence/coordination Markdown changes. Fresh detached-parent attribution remains unperformed. Missing tokenizers, resource_bounds and nested Git configuration remain owner/environment gaps. Process PermissionError did not recur and its cause remains unresolved.
- Harness all exit1 after68.86s,13 profiles passed,harness-embodied-task failed,66 unexecuted. Aggregate five embodied checks missing. Literal focused log79 passed6warnings. Nested live consumer verified=false with session_access_unavailable. Role/Godot Harness maintainer input is required. Internal cleanup passed. Fresh direct-parent Harness attribution unperformed.
- Evidence docs/verification/m2-4-credential-checkpoint-types-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-types-committed-be9b3cd1-20261207-01/. Development raw m24-credential-checkpoint-types-20261207-01/. rg reader evidence is static, dynamic/aliased/external completeness unverified.
- U1/U2/U3 static preservation, U4/U5/U6 bounded committed verification, U7/U8 unperformed,U9 failed,U10 actual revert/transplant unperformed,U11 six registered/executed vectors. This correction requires no new B input. B branch publication and principal propagation remain B-owned. Production configuration, Presence observation authority, full U7, live Unreal/deployment/full siege retain separate gaps. A-only publication is recorded in external delivery.json.

- Housekeeping verified documentation checks 4 passed in0.23s. Three current-unit F:/t temporary directories were removed, reclaiming 1017648909 bytes. cleanup.json records exists_after=false for each. .harness status clean. Earlier retained paths keep their prior disposition.

### H-A-576 | M2-4 Credential domain checkpoint consumption | 定向与选集已验证，U9 失败 | 2026-12-07

- Source `35655f2214eba85b18684f2612b2b8c7e1f5a222`, parent ead2c4fd. Six paths, 514 insertions and 12 deletions. Canonical domain checkpoints restore links, item holders and source revisions before tail folding. Authority, presentation, reference-chain and land-right consume eligible captured-history checkpoints. Full canonical prefix validation remains required. Automatic scheduling and performance improvement are unimplemented.
- Exact-source focused 135 passed, 2 warnings in 6.33s. Registered 143 manifests / 1011 node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0, 148 comparisons exit 0. Python 3.12.2, SQLite 3.43.1 and current A app import verified. Source fingerprint 6d9e7af97e76a800e67eea8b1dea9d36dce616d2ef3b22ba4ab46d5caf20be74.
- First full invocation used backend cwd and failed collection with 54 errors, exit 2. Corrected root-cwd full is 4 failed, 11308 passed, 2 skipped, 2 xfailed, 257 warnings in 1626.96s, exit 1. Direct parent reproduces missing tokenizers, resource_bounds and nested GIT_CONFIG_VALUE_0 failures, with 3 failed / 1 passed. Process-generation PermissionError occurred in full, while parent/current isolated runs both passed. Its cause remains unresolved and requires the role-process/harness maintainer.
- Harness all exit 1, 13 profiles passed, harness-embodied-task failed, 66 profiles unexecuted. Focused profile pytest 79 passed / 6 warnings. Godot session_access_unavailable leaves the live consumer at zero events / verified=false. Owning role/Godot maintainer input is required for U9. Current direct-parent Harness attribution is unperformed.
- Evidence docs/verification/m2-4-credential-checkpoint-a-20261207.md, adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-checkpoint-committed-35655f22-20261207-01/. Static/RED/GREEN raw m24-credential-checkpoint-tdd-20261207-01/. Static AST scans 620 app files with 12 candidate calls. Dynamic/aliased/external completeness remains unverified.
- U1/U2 static preservation, U3 selected compatibility with complete fresh P-3 audit unperformed, U4 checkpoint restoration bounded verified, U5 corruption/zero-write/deletion equivalence verified with first-use fences uncovered, U6 actual consumers and reopen bounded verified, U7/U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 31 registered/executed nodes. No new B factual input required. B publication and delivery-aware principal propagation remain B-owned. Production configuration, Presence observation authority, full U7, deployment/live Unreal/full siege retain separate gaps.
- Publication and owned-temp disposition are recorded in the evidence and external delivery.json. Broad Architecture v2 work remains active.
- Documentation checks 4 passed in 0.31s. Automatic approval review rejected current-unit owned cleanup before execution with reason blocked by policy. Five F:/t directories and the detached parent with its pytest directory remain on F, recorded in cleanup.json. Alternative cleanup and retry were unexecuted. .harness status was clean and retained contents inspected.


### H-A-575 | M3-2 Credential durable recovery acceptance | 定向与选集已验证，整体 U9 仍阻塞 | 2026-12-07

- Test commit `89588d310556a4430fc89b937242a00847b8de86`, parent b90d83c2. Six added SQLite vectors cover legacy-v1/right-v2/bond-v3 and generic checkpoints before/after issue. Normal competing Inventory commit, stale issue zero writes, immediate reopen and unchanged retry, active/expired/revoked presentation, nonempty checkpoint tail, durable duplicate receipts and fresh rejected revoke are verified. Existing runtime/schema/assertions have no changes.
- Exact-source focused 97 passed, 2 warnings in 3.55s. Registered142 manifests /980 selected-node executions and frozen five24/12/87/56/990 all problems=0 improvements=0. All147 comparisons exit0. Python3.12.2/current A app import/SQLite3.43.1, fixed source fingerprint and protected refs verified. First workspace six-vector result is recorded separately.
- Evidence docs/verification/m3-2-credential-recovery-a-20261207.md, plan adjacent. Raw F:/paralls-verification/thread-a/m32-credential-recovery-committed-89588d31-20261207-01/, precommit m32-credential-recovery-20261207-01/. Generic checkpoint replay and domain event-log reads are independently verified. Credential domain checkpoint consumption, first-use lazy fences and corrupted-history repair remain uncovered.
- U1/U2 static, U3 unchanged schema with selected compatibility, U4 existing mechanism bounded verified, U5 recovery/retry bounded verified, U6 reopen/generic checkpoint-tail verified with fresh complete caller audit unperformed, U7/U8 unperformed, U9 focused/selections verified but current full/Harness unperformed and broad failures remain, U10 actual revert/transplant unperformed, U11 six registered/executed nodes. No new B input required. B publication and propagation reader remain B-owned. Production configuration/Presence observation authority/full U7/U9 retain separate gaps.
- Owned F:/t/a-crc1207 removed after verification,844 files/39916732 bytes, exists_after=false. Inherited and previously rejected cleanup paths retain their previous handling. External delivery.json records evidence SHA and A-only remote publication.

### H-A-574 | Pool checkpoint bounded measurement | 已验证，生产预算未验收 | 2026-12-07

- Published evidence SHA `0ed91230b608bea64a9f47914f087a7d81b164cf`, A remote equality verified.

- Measured source7e24e9afb24bce870634466b3b2bde3cca948d15. Normal-writer memory/SQLite256/1024-event histories,75% prefix checkpoints. Four cases,400 timed reads,48 warmups and20 profiled reads complete with exact projection equality and zero-write snapshot equality. SQLite reopen before baseline and after saved checkpoint verified. Four corrupt checkpoints rejected with pool_checkpoint_source_conflict.
- Store median full/checkpoint ms memory 256 = 1.4123/1.5150, memory 1024 = 9.2613/10.4136, SQLite 256 = 2.7717/2.9274, SQLite 1024 = 15.7995/16.3356. Fixed-order single-run measurements have uncontrolled background/order effects. Current adapter reads full history and regenerates canonical prefix. Production D6 budget,4096-event behavior and automatic scheduling remain open.
- Evidence docs/verification/m1-3-pool-checkpoint-measurement-a-20261207.md, plan adjacent. Raw F:/paralls-verification/thread-a/m13-pool-checkpoint-measurement-7e24-20261207-01/ retains script/samples/profiles/databases. Python3.12.2/current A import/SQLite3.43.1 verified, all outputs on F. Docs-only delivery, complete U7/U9 and full Morale/transport measurement remain unperformed. No new B input needed.
- U1/U2 static, U3 no schema change/new check unperformed, U4 bounded measured, U5 exact replay/zero-write/corruption bounded verified, U6 adapter/reopen bounded verified, U7/U8 unperformed, U9 measurement verified with prior broad failures remaining, U10 docs paths classified/actual revert unperformed, U11 existing17-node selection retained. External delivery.json records documentation SHA/publication. F:/t/a-pm1207 retained.

### H-A-573 | Explicit Godot Harness all | 13 profiles verified, U9 failed | 2026-12-07

- Executed at tracked-clean `d7eb59318a07b8a014283379cfde4db3c30be9b9` with inherited untracked paths retained. Harness revision includes `+dirty:83b9e4c75c902999576cbb691da9e5c3880031fd0b27760d7361bbe280b36289` as fully recorded in the evidence report. Explicit existing Godot `D:/godot/Godot_v4.6.3-stable_win64_console.exe`, version `4.6.3.stable.official.7d41c59c4`, resolves the previous executable-discovery precondition. Python3.12.2, SQLite3.43.1 and current A app import verified. Runtime and exports use F.
- Harness all exit1, 13 profiles passed, profile14 harness-embodied-task failed, 66 profiles unexecuted. Its focused pytest log reports79 passed6warnings in6.41s. Nested session authority/outbox/privacy checks proved, but Godot runtime consumer received session_access_unavailable and verified=false. Parent attribution unperformed. This outside-A role/Godot verification requires its owning maintainer to examine session access setup and the failure aggregation. Existing U9 remains failed.
- Evidence `docs/verification/harness-godot-a-20261207.md`. Raw `F:/paralls-verification/thread-a/harness-godot-a-20261207-01/`, run56642eaeab274654aa232f3a2e95c81f. Harness internal cleanup passed. Top-level owned F:/t/a-hg1207 remains. No deletion attempted for it. Prior policy-rejected cleanup paths remain retained.
- U1/U2/U3 static preservation, U4/U5 outside this diagnostic, U6 bounded live transport evidence with consumer rejection, U7 partial, U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 documentation-only. No new B factual input. Current full backend and selections were not rerun for this diagnostic. Complete deployment/live Unreal/full siege unverified. Source receipt d7eb5931 and external delivery.json prove H-A-572 publication.

### H-A-572 | A plan filename repair | docs 已验证，U9 环境阻塞 | 2026-12-07

- Source `637bcf2b2fb29365026532709721be94f726835d`, parent `679645a8`. Six existing A plans moved to canonical implementation-plan filenames, with committed blob identity preserved and five explicit reference files repaired. Old-to-new map is in `docs/verification/docs-plan-names-a-20261207.md`. External old-path links require this map.
- Parent docs tests 1 failed / 3 passed. Committed-source tests 4 passed in 0.22s. Harness docs six checks proved, exit0. H-A-552 docs discovery defect resolved. Harness all passed docs/boundaries/drift/backend-contract/godot-project, then character-agent-execution blocked before execution because Godot executable was not found. Remaining profiles unexecuted, all exit1, cleanup passed. Full backend and registered/frozen selections not rerun for this docs-only unit. Earlier full failures retain their source SHA.
- Harness revision `637bcf2b2fb29365026532709721be94f726835d+dirty:83b9e4c75c902999576cbb691da9e5c3880031fd0b27760d7361bbe280b36289` includes inherited untracked files. Tracked source clean during acceptance. Raw `F:/paralls-verification/thread-a/docs-plan-names-a-20261207-01/`. Four docs nodes and exact profile outcomes recorded there.
- U1/U2/U3 static preservation, U4/U5 out of scope, U6 bounded verified, U7/U8 not performed, U9 partial and environment blocked, U10 actual revert/transplant unperformed, U11 documentation-only. No new B factual input needed. Production configuration, Presence observation authority, full U7/U9 and Process policy inputs retain separate limits. No character-agent changes made.
- Automatic approval review rejected removal of owned F:/t/a-dn1207 before execution with blocked by policy. It remains on F with no retry. Source and evidence publication use only A branch and external delivery.json records final SHA and protected-ref equality.

### M1-3 Pool checkpoint consumption | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Parent abe9d3ae. Add explicit stream-specific checkpoint creation, canonical prefix validation, checkpoint restoration and tail fold to Pool/Morale projection reads. Existing authority and historical qualification checks remain required. Prefix reconstruction remains part of validation. Plan `docs/verification/m1-3-pool-checkpoint-plan-a-20261207.md`. No additional B factual input required for this mechanism.


- Source `e6702a1424ac4926f039c3be178fb9215f5f0d6c`. Fixed-source focused154 passed2warnings. Registered141 manifests /974 executions plus frozen five24/12/87/56/990 all problems0 improvements0,146 comparisons exit0. Full backend5 failed11270 passed2 skipped2 xfailed245warnings. Prior-run five signatures match, current direct-parent attribution unperformed. Harness all docs failed under H-A-552, later profiles unexecuted, Harness cleanup passed. Evidence `docs/verification/m1-3-pool-checkpoint-a-20261207.md`, H-A-571. Historical Morale consumes eligible checkpoints with qualification and zero-write checks. Full prefix reconstruction remains required, automatic snapshot scheduling unimplemented, U7 partial and U9 blocked. Owned-temp cleanup rejected before execution, both current directories retained on F.

### M3-2 Credential issuance captured Ownership revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Source `0baca959`. Investigate validated Ownership snapshot versus fresh commit revision through real title transfer, with v1/v2/v3, memory/SQLite, rejection, same-key retry and reopen. Plan `docs/verification/m3-2-credential-ownership-snapshot-a-20261207.md`. Preserve existing assertions and protected boundaries. No new B input required.

- Acceptance `10c35d91a65e1f4e21a6c7d6e10eb80f420d557e` returned focused `216 passed, 6 warnings`, 138 registered manifests / 937 executions and frozen five `24/12/87/56/990`, all 143 comparisons zero problems/improvements. Full backend `5 failed, 11233 passed, 2 skipped, 2 xfailed`; signatures match prior evidence, current direct-parent attribution unexecuted. Harness all docs failed under H-A-552, later profiles unexecuted, cleanup passed. H-A-568 and evidence record limits. No additional B factual input required. U7 partial, U9 blocked.

### M3-2 Credential conflict reopen before retry | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Source `d37b06a1`, test-only extension of runtime acceptance `73a27cee`. Add SQLite reopen immediately after rejected issuance for v1/v2/v3, verify unchanged persisted state, same-key retry and duplicate recovery. Preserve existing six cases. Plan `docs/verification/m3-2-credential-conflict-reopen-a-20261207.md`. No new B input required. First-use lazy fence provisioning and checkpoint-tail remain separate.
- Acceptance `30e386104c75ce15d502f93431d821440f9c971c` returned focused `207 passed, 6 warnings`. All 137 registered manifests / 928 selected-node executions and frozen five `24/12/87/56/990` returned problems 0 / improvements 0, all 142 comparisons exit 0. Exact source and protected refs stayed fixed. H-A-567 records evidence and limits. Full backend/Harness were not rerun for this test-only unit, prior failures remain under `73a27cee`, H-A-552/H-A-558. U7 partial and U9 blocked.

### M3-2 Credential issuance captured inventory revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Source `0771c7ea`. Reproduce the issue path's captured inventory validation versus fresh head race, then pin its revision from the captured events if confirmed. Cover v1/v2/v3, memory/SQLite, rejection state, retry and reopen. Plan and evidence `docs/verification/m3-2-credential-issue-snapshot-a-20261207.md`. Runtime tuple caching and broader open gates remain separate.
- Acceptance `73a27cee9a1299faa25d25919fa619d347c40805` returned focused `204 passed, 6 warnings`, 137 registered manifests / 925 selected-node executions and frozen five `24/12/87/56/990` all problems 0 / improvements 0. Full backend `5 failed, 11221 passed, 2 skipped, 2 xfailed`. All five failing nodes/signatures reproduce in direct parent `0771c7ea`. Harness all failed in docs under H-A-552 and subsequent profiles were unexecuted. H-A-566 records evidence and limitations. U7 partial and U9 blocked. No additional B input required.

### M3-2 Ownership 4096-event helper measurement | 已测量，D6 与 U9 待门禁 | 2026-12-07

- Source `b166255b`, normal-writer 256/1024/4096-event memory and SQLite histories, stable positive fragment and rejection samples, durable reopen and zero-write assertions. Measurement-only evidence `docs/verification/m3-2-ownership-long-history-a-20261207.md`. D6 session budgets and complete U7/U9 remain open.
- H-A-565 records exit 0 in 331.01 seconds, 12 rows / 300 samples and four profiles. At 4096 events fragment p95 memory 102.4891 ms / SQLite 70.0249 ms, rejection 101.0551 / 70.9228 ms. Most instrumented cost remains projector rebuild including digest. No before/after 4096 run or production D6 acceptance. This docs-only unit did not rerun pytest/full/Harness. Existing full/Harness failures remain recorded.

### M3-2 Ownership stable-head snapshot | 定向已验证，U9 阻塞 | 2026-12-07

- Runtime `bc13e207e5dfabca61885d3fd67151d04a914b17` adopts existing StoreReadSnapshot after base `4ccccf59` measurements. Focused 38 passed, 136 registered manifests / 919 executions and frozen five `24/12/87/56/990` all zero problems/improvements. Full `11201 passed, 19 failed, 2 skipped, 2 xfailed`; 14 nested evidence failures reproduce only with the long F temp path, and five remaining failures reproduce in the direct parent. Harness all failed in docs and subsequent profiles were unexecuted. Evidence `docs/verification/m3-2-ownership-snapshot-a-20261207.md`, H-A-564. M3-2, U7/U9, H-A-552/H-A-558 remain open.

### M2-1 production read-boundary reconciliation | 待门禁 | 2026-12-07

- Snapshot `6075fa65` reconciled the four Information/Morale/Presence production routes. AST parsed 1136 backend/app and scripts files, enumerating 15 candidate calls including four production read_as callers. Current inventory appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`, H-A-557. Documentation-only static audit, no new pytest run. Existing exact-commit acceptance is cited with its own SHA. Complete U7/U9 and H-A-552 remain open.

### M2-2 Presence production TCP historical qualification clock | 待门禁 | 2026-12-07

- Test-only extension of approved Presence read_as and persisted cadence contracts. Reuse signed authority setup and production TCP/session lifecycle. Verify grant history, exclusive expiry boundary, revoked/unknown transitions, future rejection, durable reopen and protected-stream zero writes. Register three nodes, run focused and exact-commit registered/frozen selections, record remaining U7/U9 limits.

- Acceptance `61ed5c8e8aa1d476516b962d25ce0eb7ea5275f4` returned `121 passed, 26 warnings in 80.95s`, exit 0. Registered 133 manifests / 893 selected-node executions and frozen five `24/12/87/56/990` all returned zero problems/improvements. All 138 comparisons exited 0 and source identity stayed unchanged. Evidence `docs/verification/m2-2-presence-production-tcp-history-a-20261207.md`, H-A-556. U7 remains partial and U9 broad failures under H-A-552 remain open. No additional B input is required for this accepted reader path.

### M2-2 Presence production loopback TCP | 待门禁 | 2026-12-07

- Test-only unit under the approved M2-2 read_as contract. Reuse existing signed Facility impacts, independent Presence assessment, Organization qualification and registered WebSocket protocol. No runtime or persisted schema change is planned.
- Plan is share the existing authority setup between the preserved TestClient node and a new actual TCP node, bind trusted local sessions, check exact allowed output and actor/faction/organization/place/future isolation, repeat after durable reopen, then verify child shutdown and protected-stream zero writes. Register both selections. Run focused tests before commit, then exact-commit registered manifests and frozen five. Record evidence and remaining U7/U9 limits.

- Acceptance `695ca21b5dfb29c66f3467c7287ba7ae17421204` returned `118 passed, 14 warnings in 54.93s`, exit 0. Registered 133 manifests / 887 selected-node executions and frozen five `24/12/87/56/990` all returned zero problems/improvements. Exact HEAD and runtime/pack/selection source identity stayed unchanged. Evidence `docs/verification/m2-2-presence-production-tcp-a-20261207.md`, handoff H-A-555. Fixed-tick TCP scope is explicit. U7 remains partial and H-A-552 broad failures remain open.

### M2-2 Morale production loopback TCP | 待门禁 | 2026-12-07

- Test-only acceptance of the existing approved Morale read_as/session/clock contracts. Use the real production main.app, owned ephemeral loopback listener, Uvicorn HTTP/WebSocket transport and real spawned child. Existing Organization qualification and Morale facts supply authoritative inputs.
- Plan is seed approved facts, enroll and bind across TCP, assert allowed and isolated/future reads, repeat after durable reopen, then validate shutdown and protected-stream zero writes. Reuse the established socket-recovery server pattern. Register the node and run focused/current-commit selections. Existing U9/shared-checker escalation stays open.

- Acceptance `58fb5ff2e47bcdc514fdeae7700020e0ff436211` returned `99 passed, 10 warnings in 45.35s`, exit 0. All 133 registered manifests cover 885 selected-node executions, problems 0/improvements 0. Frozen five `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m2-2-morale-production-tcp-a-20261207.md`. Raw `F:/paralls-verification/thread-a/m22-morale-tcp-committed-58fb5ff2-20261207-01/`. U7 partial, U9 prior broad failures retained. Current full/Harness, Pool checkpoint consumer and complete siege remain open.

### M2-2 production child historical qualification clock | 待门禁 | 2026-12-07

- Acceptance `55e38cd46c05648cadcd9013a221e9fbc038aaf5` verifies grant history and revoked/expired/unknown boundaries after durable world cadence advancement, actual production spawn and two lifespans. Test-only increment, focused `98 passed, 6 warnings`, exit 0.
- All 133 registered selections cover 884 selected-node executions, problems 0/improvements 0. Frozen five `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m2-2-morale-production-history-a-20261207.md`; raw `F:/paralls-verification/thread-a/m22-morale-clock-committed-55e38cd4-20261207-01/`.
- Fixture/invocation corrections and precommit C-temp fallback retained. Exact-commit run verifies existing F temp directory. U7 partial, earlier full/Harness failures under H-A-552 remain. Current full/Harness, TCP/deployment, production Pool checkpoint consumption, live Unreal and full siege unverified. No new Morale input required from B.

### M2-2 Presence schema coverage and current full regression | U9 阻塞，定向已验证 | 2026-12-07

- At exact A `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3`, all seven declared Place/Organization qualification/signed physical-input event versions resolve through the production schema factory, gameplay discovery and graph FactType registry. Four focused files returned `95 passed, 2 warnings`, exit 0.
- Full backend returned `5 failed, 11181 passed, 2 skipped, 2 xfailed`, exit 1. Harness all failed in docs and skipped subsequent profiles. Six existing plans lack checker filename/mapping recognition. Shared-checker escalation is H-A-552. Evidence `docs/verification/m2-2-presence-schema-full-a-20261207.md`; raw roots `m22-full-current-2fc0e3bf-20261207-01` and `m22-harness-all-2fc0e3bf-20261207-01` under `F:/paralls-verification/thread-a/`. Temporary D allocation from inherited TMPDIR was cleaned by the runner and absence checked. Future commands set TMPDIR/TEMP/TMP to F. No runtime source changed.

### M2-2 Presence production spawn transport | 定向与登记选集已验证，其他门禁待验证 | 2026-12-07

- Acceptance commit `4fe19acbfb3b3a44f13a5666dd4de5927b44a39d` verifies signed physical input, layered Facility, independent Presence assessment, production child WebSocket read and durable reopen. Focused result `128 passed, 6 warnings`, exit 0.
- All 133 registered manifests cover 881 selected-node executions with zero problems/improvements. Frozen five cover `24/12/87/56/990`, all zero differences. Runtime, tests, packs and manifests stayed at the acceptance commit.
- Evidence `docs/verification/m2-2-presence-production-spawn-a-20261207.md`; raw aggregate `F:/paralls-verification/thread-a/presence-production-all-registered-4fe19acb-20261207-01/aggregate-summary.json`. Initial invocation failure and policy-blocked owned-temp cleanup are recorded.
- No new Morale input is required from B. B can review the exact A acceptance checkout. Independent runtime dependency closure, complete EventSchema factory coverage, full backend, Harness all, TCP/deployment, live Unreal and full siege remain unverified. U7/U9 and M2-2 remain open.

### M2-2 Morale production spawn transport | 定向与单元选集已验证，其他门禁待验证 | 2026-12-07

- A commit `0928778e5d20bff533a955f8d1dfe715acfe1df7` adds real production spawn-child Morale HTTP enrollment, WebSocket binding, role/actor/faction rejection and two-lifespan durable reopen acceptance. Exact-commit focused result `92 passed, 6 warnings in 47.28s`; registered selection `25/0/0`, both exit 0.
- Evidence `docs/verification/m2-2-morale-production-spawn-a-20261207.md`; raw `F:/paralls-verification/thread-a/morale-production-committed-0928778e-20261207-01/`. Initial narrow-schema fixture startup failure and diagnostic are recorded separately. Production runtime source is unchanged.
- No further Morale input contract is requested from B. Next A unit is exact-revision Presence source/time and transport acceptance. Frozen five and remaining registered selections, full backend, Harness all, U9 completion, deployment, live Unreal and full siege remain unverified at this commit. M2-2/U7 stays open.

### Historical component acceptance | 2026-12-07

- Current committed A acceptance checkout is `1cb44bec81ec021ae1a551397741885cf51033fe`, preceded by reader-vector adoption `71e1b639f615a6d41acf2cabe68a940f88a12d6a`. These test-only commits retain A's existing runtime and Facility parent `1.0.1`.
- At this checkout, four focused files returned `74 passed, 6 warnings`, exit 0. Updated `m2-2-read-as-next-batch` selection returned `24/0/0`. Ten new cases exercise component `/ws` frames, binding, actor/faction isolation, historical revoke/expiry and clock rejection with zero gameplay writes.
- Evidence `docs/verification/m2-2-morale-component-websocket-a-20261207.md`; raw `F:/paralls-verification/thread-a/morale-component-websocket-a-tip-20261207-01/`. A now supplies the committed reader/route acceptance checkout previously requested from B.
- Production `main.app` lifespan and spawned-child IPC remain A-owned verification work. Frozen five selections, full backend, Harness all, U9, deployment, live Unreal and full siege are unverified at this revision. M2-2/U7 stays open. Presence source/time review is tracked separately against the existing A contract and explicit delivery SHA.

### Historical reconciliation record | 2026-12-06

- B reports `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen selections `24/12/87/56/990`, all zero differences. The report covers selector, role/faction isolation, historical grant/revoke/expiry, SQLite reopen, and generic checkpoint + tail replay. It explicitly leaves production WebSocket session/actor binding unverified.
- A HEAD `c94af88dff45042f5d7929a1335ec0bcfdecac78` ran B's Morale reader vectors from an F-drive temporary copy with A's Morale, Pool, Organization qualification, replay, Information, M6-5 and WebSocket tests. Aligning only the temporary Facility parent from `1.0.0` to A's registered `1.0.1` yielded `180 passed, 5 warnings`, exit `0`.
- Evidence: `docs/verification/m2-2-morale-route-reader-compose-a-20261206.md` and `docs/verification/m2-2-morale-b-result-reconciliation-a-20261206.md`; raw A output `F:/paralls-verification/thread-a/m22-morale-route-reader-compose-a-20261206-02/`.
- A source has the bound `morale_read` route and tests for session/actor and authoritative-clock rejection. The A-side temporary composition plus separate tests is not a committed route+reader baseline. B's reader SHA is `5d5f25660303ea785dae9bed4e3d20786180b07e`; dependency SHA is `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`. M2-2/U7 remains open until a committed shared checkout and production message-to-reader matrix are recorded. No integration or main ref changed.
### A combined worktree full backend regression | 阻塞 | 2026-12-02

- Latest evidence `docs/verification/m1-5-production-process-adapter-20261202.md`; raw `F:/paralls-verification/thread-a/m1-5-production-process-adapter-20261202-01/`.
- Working-tree base `a89e015bb2958198aed4577b9829bf3005a90b95` plus uncommitted adapter. Full backend returned `5 failed, 11052 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Source hashes unchanged during execution. Python 3.12.2 / SQLite 3.43.1 / A import verified.
- New failure is immutable recipe @1 family contract mismatch caused by this adapter's catalog expansion. Isolated exact-parent test returned `1 passed, 2 warnings`. The other four match previously recorded tokenizers/Godot/resource-bound failures. Full backend is 未通过. Prior tip results retain their historical evidence files.
- Pending decision is versioned Process-enabled contract/descriptor plus admission/migration scope. AUTONOMY §二 escalation registered because the immutable family matrix/test are outside the notified scope. Adapter source/tests/selection remain uncommitted; only documentation evidence is being delivered. M1-5 and M2-2/U7 remain incomplete.
# 迁移任务账本

### M2-2 Morale and read-as current A-tip verification | 待 B 建立共享提交基线 | 2026-12-06

- A HEAD `948c3aa194c53963807d31cb64f0d1c6256b25f0` passed the nine-file Morale/Pool/Organization/Information/WebSocket focused combination with `177 passed, 6 warnings`, exit `0`.
- `m2-2-read-as-next-batch` returned `14/0/0`; eight M6-5 registered selections returned `3/5/3/8/19/29/26/6`, all zero problems/improvements. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero.
- Evidence `docs/verification/m2-2-morale-current-a-tip-20261206-948c3aa1.md`; raw output `F:/paralls-verification/thread-a/morale-b-current-a-tip-20261206-03/`.
- The old casualty run's `75` versus `75.00` assertion failure is recorded as a historical correction. B's reader results remain attributed to B's checkout. M2-2/U7 stays open pending a shared A+B baseline and broader gates.
- A-side isolated composition check applied B reader `5d5f2566` over A source and returned `64 passed, 6 warnings`, exit `0`. Evidence `docs/verification/m2-2-morale-shared-baseline-20261206.md`; raw output `F:/paralls-verification/thread-a/morale-shared-reader-a-route-20261206-01/`. B still must publish a committed shared baseline SHA and reader SHA.

### M3-1 OwnerCommitBuilder current A-tip gate increment | 待门禁 | 2026-12-06

- Current A HEAD `5fbc60411155b5bad02e1e3ec101065b75fe8b71` passed the focused M3-1 suite with `202 passed, 2 warnings` and the dedicated selection with `selected=7 problems=0 improvements=0`, exit `0`.
- A current-tip full backend returned `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. Failures are calibration tokenizer, Godot CharacterMotor/task probes, population cold/recovery, and role-presentation probes. They are outside the M3-1 focused scope, but no full bisection was performed.
- Evidence `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261206-5fbc6041.md`; raw roots `F:/paralls-verification/thread-a/m31-full-current-5fbc6041-20261206-01/`, `...-02/`, and `...-03/`.
- Current-A-source registered and frozen selections were rerun at code-equivalent HEAD `5fbc6041`: 133 registered manifests covered 868 nodes, all `problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay covered `24/12/87/56/990`, all zero differences. Documentation tip `8ee7cc51` has identical `backend/`, `packs/`, and selection manifests.
- Evidence `docs/verification/m3-1-current-tip-registered-frozen-selections-20261206-5fbc6041.md`; raw output `F:/paralls-verification/thread-a/m31-all-selections-current-5fbc6041-20261206-04/`.
- This remains combined-worktree selection evidence. The full backend result is still `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. M3-1 remains `待门禁`. No integration or main ref changed.

### M6-5 casualty → Morale → bound `morale_read` 组合验证 | A 侧已验证，待 B 共享基线验收 | 2026-12-06

- 使用真实 `build_m6_5_siege_runtime` 的 L5 dispatcher 提交四人守军中一人 casualty，再由绑定 session 的生产 `morale_read` 路由在 tick 8 读到 `75.00`，来源事件时间为 tick 7。
- 定向 WebSocket 文件 `13 passed, 6 warnings`；M6-5 production wiring selection `selected=6 problems=0 improvements=0`。证据 `docs/verification/m6-5-casualty-to-morale-read-20261206.md`，原始输出 `F:/paralls-verification/thread-a/morale-route-casualty-20261206-01/`。
- B 仍需在同时包含 reader 与 A 路由的共享基线报告准确 SHA，并完成 selector、跨角色/阵营、历史资格状态、durable reopen、checkpoint + tail reader 验收。M2-2/U7 不因此关闭。

### M6-5 composition current A-tip focused revalidation | 已验证焦点，待完整流程门禁 | 2026-12-06

- At A HEAD `8d21eed4ee3ccaf44d0e6815dcd487d1cf386386`, seven focused siege/Facility/Presence/Information/Morale tests returned `120 passed, 6 warnings in 9.33s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m6-5-composition-current-a-tip-20261206-8d21eed4.md`; raw output `F:/paralls-verification/thread-a/m6-5-composition-a-head-8d21eed4-20261206-02/`.
- This covers focused composition paths only. Complete siege initialization-to-reader, B's positive Morale reader, full backend, Harness `all`, deployment activation, and live Unreal remain unverified. M6-5 remains in progress.

### M3-2 `StoreReadSnapshot` current A-tip revalidation | 已验证选集，待门禁 | 2026-12-06

- At A HEAD `33d75978a44bf388e7ba780914841c0ec8ec21fe`, the focused M3-2 suite returned `37 passed, 2 warnings in 1.61s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Registered M3-2 selection returned `7/0/0`. Frozen selections returned ownership `24/0/0`, modifier `12/0/0`, equipment `87/0/0`, inventory `56/0/0`, shared-replay `990/0/0`.
- Evidence `docs/verification/m3-2-store-read-snapshot-20261122.md`; raw output `F:/paralls-verification/thread-a/m3-2-current-tip-33d75978-20261206-01/`.
- Full backend and Harness `all` were not run in this check. M3-2 remains `待门禁`; no integration or main ref changed.

### M2-2 R-B-002/R-B-003 live A-tip revalidation | A 输入已验证，待 B reader 验收 | 2026-12-06

- At A HEAD `d20a28b614b4c33f612e2def676c33281e95a70c`, Pool and Organization qualification tests returned `63 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence `docs/verification/m2-2-rb002-rb003-live-tip-d20a28b6-20261206.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-live-20261206-01/`.
- B can consume the bounded direct-child code commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, whose parent is B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. B's positive reader acceptance remains outstanding.

### M3-1 registered and frozen selection verification | 待门禁 | 2026-12-06

- At documentation tip `51bee5560b3ab02f1ab1fc670e5963a0260989ce`, with `backend/` and `packs/` unchanged from code tip `04ad9e72`, all 133 registered selection manifests ran serially: 859 selected-node occurrences, every run `problems=0 improvements=0`.
- Frozen absorb-main selections also ran serially: ownership `24`, modifier `12`, equipment `87`, inventory `56`, shared-replay `990`, all zero problems/improvements. Total `1,169` frozen nodes.
- Evidence `docs/verification/m3-1-registered-and-frozen-selections-20261206-51bee556.md`; raw roots `F:/paralls-verification/thread-a/m31-registered-20261206-51bee556-01/` and `F:/paralls-verification/thread-a/m31-frozen-20261206-51bee556-01/`.
- Full backend remains the recorded `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`. M3-1 remains `待门禁`; this does not establish M2-2/U7 or Architecture v2 completion.

### M2-2 R-B-002/R-B-003 B direct-child compatibility delivery | A 输入已验证，待 B 消费 | 2026-12-06

- 最小代码提交 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` 的父提交为 B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`。它只包含 Pool `event_time` 与 Organization qualification 的 runtime/schema/registry/test 闭包，不含 A 的其他迁移。
- 在该提交的 detached worktree 上，Python 3.12.2、SQLite 3.43.1、A worktree 对应 import 已核验；Pool 与 Organization qualification 两个完整测试文件 `60 passed, 2 warnings`，exit `0`。证据 `docs/verification/m2-2-rb002-rb003-b-direct-child-20261206.md`；原始日志 `F:/paralls-verification/thread-a/rb002-rb003-a94f98bb-20261206-02/pytest.log`。
- B 消费后仍需验证正向 `GameplayReadAs`、selector/session、跨角色/阵营、历史 grant/revoke/expiry/unknown、持久重开与 checkpoint + tail。M2-2/U7 尚未完成。

### M3-1 OwnerCommitBuilder 当前 A-tip 复验 | 聚焦与单元选集已验证，整体待门禁 | 2026-12-06

- 当前 A tip `889cb2b60c39ae20b6b9b40fea7c27048798ba39` 的 M3-1 定向测试返回 `202 passed, 2 warnings`，M3-1 选集返回 `selected=7 problems=0 improvements=0`。Python 3.12.2、SQLite 3.43.1 与 A worktree import 已核验。
- 证据 `docs/verification/m3-1-and-morale-compat-current-a-tip-20261206-889cb2b6.md`；原始输出 `F:/paralls-verification/thread-a/m31-current-889cb2b6-20261206-01/` 与 `F:/paralls-verification/thread-a/m31-current-889cb2b6-20261206-02/`。
- 133 份 registered selection 的最近全覆盖仍是代码等价 tip `c246f195`，859 个节点零差异。全 backend 在代码等价 tip `49a900dd` 为 `5 failed, 11164 passed, 2 skipped, 2 xfailed`，exit `1`。M3-1 保持待门禁。

### M2-2 Morale 输入兼容交付 | A 已交付，待 B 消费并验收 | 2026-12-06

- 最小兼容提交 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` 的父提交是 B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`，因此该 SHA 可直接提供给 B 消费，不需要把 A 分支 tip 混入 B。
- 它包含 Pool 可选 `event_time` 初始化、Organization qualification schema/runtime、事件注册及对应测试。A 侧当前接口复验与 M3-1 证据见 `docs/verification/m3-1-and-morale-compat-current-a-tip-20261206-889cb2b6.md`。
- B 必须在消费后运行正向 Morale `GameplayReadAs` 的 selector/session、跨角色/阵营、历史撤销/到期/unknown、持久重开及 checkpoint + tail 验收。此交付不代表 M2-2/U7 已完成。

### M2-2 R-B-002/R-B-003 current A-head revalidation | 已验证 A 输入，待 B reader 验收 | 2026-12-06

- At A HEAD `8986d88cac8a4af66389c695a70b1abc815bf013`, focused Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.32s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-head-20261206-8986d88.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-8986d88-20261206-04/`.
- The A implementation covers optional timestamped Pool initialization, event-time persistence and idempotency binding, plus hierarchical Organization references and malformed-reference rejection. Existing qualification tests cover durable reopen and checkpoint + tail reconstruction.
- B positive Morale reader acceptance still requires the merge executor to reconcile the shared baseline or apply a bounded port. Full backend, Harness `all`, integration application, deployment, live Unreal, complete siege and M2-2/U7 remain unverified. No B-owned path or integration/main ref changed.

### M2-2 R-B-002/R-B-003 current A-tip verification | 已验证 A 输入，待 B 消费 | 2026-12-06

- At A HEAD `c246f195057f789ba6438eeeeed5af180203a25b`, Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.31s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- All `133` registered selection manifests (859 node occurrences) were compared serially at this A code tip. All returned exit `0` with `problems=0 improvements=0`.
- Evidence: `docs/verification/m2-2-rb002-rb003-and-registered-selections-current-a-tip-20261206-c246f195.md`; focused output `F:/paralls-verification/thread-a/rb002-rb003-current-c246f195-20261206-01/`; selection output `F:/paralls-verification/thread-a/m31-all-registered-current-c246f195-20261206-01/`.
- A contains optional timestamped Pool initialization with idempotency binding and accepts hierarchical Organization references while rejecting malformed references. B reader acceptance remains unverified because the reported reader tip `8e83b7c6` diverges from the independently tested compatibility commit's B base `5252b2cf`. Full backend, Harness `all`, deployment, live Unreal, complete siege and M2-2/U7 remain unverified. No B-owned path or integration/main ref changed.

### M2-2 R-B-002/R-B-003 current A-head revalidation | 已验证 A 输入，待 B 消费 | 2026-12-06

- At A HEAD `f0476c04aaa757a72b903f39068c707d6d57bc5b`, focused Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-head-20261206-f0476c04.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-20261206-03/`.
- A already contains both fixes. B reader tip `8e83b7c6` diverges from the independently verified B-baseline compatibility commit `aed65fda` based on `5252b2cf`. B must reconcile the shared baseline or port the compatibility change before its positive reader acceptance. No B-owned path or `integration`/`main` ref changed.
- Full backend, Harness `all`, B positive reader acceptance, deployment, live Unreal and complete siege remain unverified. M2-2/U7 and Architecture v2 remain incomplete.

### M2-2 R-B-002/R-B-003 current A-head revalidation | 已验证 A 输入，待 B 消费 | 2026-12-06

- At A HEAD `23362ad32fae15b669fb2123eb3af09ab08b82df`, focused Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.35s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-head-20261206-23362ad3.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-head-23362ad3-20261206-01/`.
- The interface fixes are present on A. B reader tip `8e83b7c6` diverges from compatibility commit `aed65fda` parented by B baseline `5252b2cf`, so B reader acceptance still requires merge-executor baseline reconciliation or a bounded port. No B-owned path or `integration`/`main` ref changed.
- Full backend, Harness `all`, B positive reader acceptance, deployment, live Unreal and complete siege remain unverified. M2-2/U7 and Architecture v2 remain incomplete.

### M1-3 Pool current A-tip verification | 待门禁 | 2026-12-06

- At A HEAD `d88e1770ef9f9b1c9c9facf7562a73d561dee06f`, focused Pool, Organization qualification and Morale tests returned `74 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` in the A worktree.
- M1-3 selections returned Pool `51/0/0` and Pool domain-owner `1/0/0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements.
- Evidence: `docs/verification/m1-3-current-tip-20261206-d88e1770.md`; raw logs `F:/paralls-verification/thread-a/rb002-rb003-current-A-d88e1770-20261206-01/`, `F:/paralls-verification/thread-a/m1-3-current-tip-d88e1770-20261206-02/`, and `F:/paralls-verification/thread-a/m1-3-current-tip-d88e1770-20261206-03/`.
- R-B-002/R-B-003 commit `aed65fda` is independently valid on B base `5252b2cf`, while the reported reader tip `8e83b7c6` is divergent and lacks the Organization qualification module. The complete commit is not directly applicable to that reader tip. It needs a shared-baseline resolution or a bounded port. This A-side verification does not establish B reader acceptance. Full backend, Harness `all`, B positive reader acceptance, deployment, live Unreal and complete siege remain unverified. M1-3, M2-2/U7 and Architecture v2 remain incomplete.

### M2-2 R-B-002/R-B-003 A-tip interface recheck | 已验证 A 输入，待 B 消费 | 2026-12-06

- Current A HEAD `841cb67c7f4554e87bec1f2a7f6cef6cc91134c8` focused Pool and Organization qualification files returned `63 passed, 2 warnings`, exit `0`, using Python `3.12.2`, SQLite `3.43.1`, and an A-worktree import.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261206-841cb67c.md`; raw log `F:/paralls-verification/thread-a/morale-input-current-a841-20261206-01/pytest.log`.
- The implementation addresses B's R-B-002 timestamped Pool initialization and R-B-003 hierarchical Organization reference requirements. The reported B reader tip `8e83b7c6` is divergent from compatibility commit `aed65fda` and still needs a merge-executor resolution or bounded port. B reader acceptance remains unverified. No integration/main or B-owned path changed.

### A current-tip full backend verification | 未通过 | 2026-12-06

- Tested A commit `49a900dd506fc4857161ba6ecc2d17ea9c6cdf58`. Full backend returned `5 failed, 11164 passed, 2 skipped, 2 xfailed, 227 warnings` in `1599.49s`, exit `1`.
- Evidence: `docs/verification/full-backend-current-tip-20261206-49a900dd.md`; raw output `F:/paralls-verification/thread-a/full-backend-current-49a900dd-20261206-01/`.
- Four failures match known optional-tokenizer, Godot Task45/Task8, and Population cold-ready failures. The recovery measurement node failed because inherited `GIT_CONFIG_VALUE_0` is empty. Its isolated rerun with inherited `GIT_CONFIG_*` removed returned `1 passed, 2 warnings`, exit `0`; raw output `F:/paralls-verification/thread-a/full-current-49a900dd-recovery-clean-env-20261206-01/`.
- `backend/` and `packs/` are unchanged relative to the prior full-run commit `8aab4ee1`. This is combined worktree evidence, not per-slice evidence. Harness `all`, deployment, live Unreal, complete siege, and B's M2-2/U7 acceptance remain unverified. No integration/main ref changed.

### M1-5 Production Process adapter current A-tip revalidation | 待门禁 | 2026-12-06

- At A code HEAD `de976c75bf32f6b3d0cb4fa8a6526e7396cf818b`, focused Process tests returned `160 passed, 2 warnings`; the registered selection ran 39 nodes with `selected=39 problems=0 improvements=0`, both exit `0`.
- Evidence: `docs/verification/m1-5-process-current-a-tip-20261206-de976c75.md`; focused raw output `F:/paralls-verification/thread-a/m1-5-process-current-head-de976c75-20261206-01/focused.log`; selection raw output `F:/paralls-verification/thread-a/m1-5-process-current-tip-de976c75-20261206-02/`.
- The manifest uses `head=working-tree`, so the selection is current-tree evidence, not isolated commit verification. M1-5 remains incomplete pending authoritative tick/exit namespaces, scheduler ownership/dispatch and temporal policies, durable domain instances, package migration, Pool settlement, and remaining domain adoption. Status still lacks its domain-authoritative Pool target, cadence, and exit inputs. Frozen five selections, all registered selections, full backend, Harness `all`, deployment, live Unreal, and complete siege were not run in this revalidation.

### M6-5 versioned Facility Gate content current A-tip revalidation | 待门禁 | 2026-12-06

- At A HEAD `09eb8e783680a660c999115aaf9b3043e719542c`, the focused Facility/Gate/Information/package suite returned `267 passed, 6 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m6-5-versioned-gate-content-current-tip-20261206.md`; raw logs: `F:/paralls-verification/thread-a/m6-5-gate-current-tip-20261206-01/`.
- Current A-tip registered selections subsequently returned `5/19/29/26/3/3/8/6` for the eight M6-5 manifests and `24/12/87/56/990` for the frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections. Every comparer exited `0` with `problems=0 improvements=0`. Evidence: `docs/verification/m6-5-versioned-gate-content-current-tip-selections-20261206.md`; raw logs: `F:/paralls-verification/thread-a/m6-5-current-tip-selections-20261206-01/`.
- This verifies A-branch versioned content at focused and registered-selection depth. Full backend, Harness `all`, deployment, live Unreal, and complete siege were not run. M6-5 remains in progress.

### M3-1 OwnerCommitBuilder current A-tip registered selections | 待门禁 | 2026-12-06

- At A HEAD `dbb56728e7ab603512d625c00c8ad9be7d101b81`, focused Pool, Organization qualification and Morale refold/read tests returned `74 passed, 2 warnings`, exit `0`, under Python `3.12.2` and SQLite `3.43.1`, with `app.__file__` in the A worktree.
- All 132 registered selection manifests (852 node occurrences) completed with `problems=0 improvements=0`. Evidence `docs/verification/m3-1-current-tip-registered-selections-20261206-dbb56728.md`; raw output `F:/paralls-verification/thread-a/m31-current-tip-dbb56728-20261206-01/`.
- R-B-002/R-B-003 are present and verified in A. Their bounded candidate closure remains pending merge-executor application to the shared baseline. This does not establish B reader acceptance. Full backend remains failed at tested code `04e2b574` with 12 failures, as separately documented. M3-1, M2-2/U7, Harness `all`, deployment, live Unreal and complete siege remain open.
- A later A-tip recheck at `04ad9e72` reran the four focused Pool/Organization/Morale files: `74 passed, 2 warnings`. `backend/` and `packs/` are unchanged from `dbb56728`, so the 132-selection evidence above still covers the same source tree. B-branch application of the Pool candidate hit an EventSchema registry conflict and is recorded as an integration blocker, not a test failure. Details: `docs/verification/m2-2-rb002-rb003-current-tip-20261206-04ad9e72.md`.

### A current-tip full backend verification | 2026-12-05

- Tested A commit `8aab4ee18bcafcec202498dd764e7011fa2742c5`. The full backend suite returned `4 failed, 11165 passed, 2 skipped, 2 xfailed, 226 warnings`, exit `1`, in `1780.45s`.
- Failures were the optional tokenizer-backed calibration test, two Godot type-resolution probes (`CharacterMotor` and `CharacterEmbodimentAssetRegistry`), and the Population cold-ready resource-bound assertion. This run did not compare the failures against a parent, so it does not establish their baseline status or attribute them to Architecture v2.
- Evidence: `docs/verification/full-backend-current-tip-20261205-8aab4ee1.md`; raw output and environment under `F:/paralls-verification/thread-a/a-full-backend-8aab4ee1-20261205-01/`.
- The run did not execute frozen selections or Harness `all`. It is full-suite failure evidence for the combined A worktree, not per-slice evidence. No integration/main ref changed.

### M3-1 OwnerCommitBuilder current A-tip revalidation | 待门禁 | 2026-12-05

- Current A HEAD `f636e1b85c70fdf313b8fa405316cbdda4d01f08` focused OwnerCommitBuilder, Ownership, Credential, Holdings, Pool, Organization qualification and Production Process receipt tests returned `105 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified.
- Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261205-f636e1b8.md`; raw output `F:/paralls-verification/thread-a/m31-current-f636e1b8-20261205-01/`.
- The exact backend source was previously checked at `50d65c27` across 132 registered selection manifests (852 node occurrences) and frozen selections `24/12/87/56/990`, all with zero differences. This current-tip entry does not claim those selections were rerun. Full backend, Harness `all`, U1-U10 reassessment, deployment, live Unreal and complete siege remain unverified. M3-1 remains `待门禁`; no integration/main ref changed.

### M1-5 Process checkpoint unit | 待门禁 | 2026-12-02

- Following `c7b1d69f`, A implemented lifecycle checkpoint encoding/decoding and tail replay through the existing EventStore checkpoint API in `7191eb4415fcd3b16e109d93d48d3d317ebb6cb1`, pushed to A. Evidence is `docs/verification/m1-5-process-checkpoint-20261202.md`.
- Final focused run: `71 passed, 2 warnings`; registered Process selection `selected=37 problems=0 improvements=0`. Independent review's duplicate-terminal-key defect was reproduced RED and corrected GREEN. Committed-tip full backend returned `4 failed, 11007 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1481.77 seconds. The four failing nodes and causes match earlier evidence. Invalid inherited Git configuration was removed in the test shell; the recovery measurement node passed. Complete M1-5 still requires domain adapters, command/receipt authority, temporal scheduling, Pool settlement and concrete family migrations. Registered selections completed with two path corrections and fresh reruns, recorded in H-A-370 below. Harness all remains unrun.
- Final frozen five selections returned `selected=24/12/87/56/990`, each `problems=0 improvements=0`. This is scoped regression evidence; complete G5 remains pending.

### A tip full backend regression | 待门禁 | 2026-12-02

- Evidence: `docs/verification/full-backend-current-tip-20261202-4ff77723.md`; raw output: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-4ff77723/` and `F:/paralls-verification/thread-a/full-failure-triage-20261202-4ff77723/`.
- Tested code HEAD `4ff7772339b3b3f08718114e25534a9326e6ebed`, Python `3.12.2`, SQLite `3.43.1`, A-worktree `app.__file__` verified. Full backend result: `5 failed, 10969 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1.
- The failures are two Godot type-resolution probes, missing `tokenizers`, the Population cold-ready resource-bound assertion, and a recovery child-process failure from invalid inherited Git config. A clean-environment focused rerun passed the recovery test while cold-ready still failed its resource-bound assertion. This is merged-state evidence, not a slice result. No production Gate values were changed or verified.
- `integration` and `main` were not modified. Frozen selections, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

### M2-2 Organization qualification issuer decision | 已裁定，生产接线未完成 | 2026-12-02

- 项目负责人确认资格命令只能由 Organization authority 显式签发。`OrganizationQualificationAuthority.record` 固定使用 `actor_gameplay.organization_domain`，命令不接受调用方自报 principal。
- 当前 A HEAD `a4ed28b87b47095158093955bcfca2a5b2281504` 的定向测试为 `33 passed, 2 warnings`。静态 `rg` 扫描仍只发现测试调用，没有应用层生产命令组装或 `qualification_at` 消费者。
- 资格事件与历史读取合同可供 B 使用。生产命令接线及其认证的 Organization authority 上下文仍未实现。M2-2/U7 仍未完成。当前证据：`docs/verification/m2-2-organization-qualification-a4ed28b8-current-tip-20261202.md`。

### M2-2 Organization qualification issuer follow-up | 阻塞于认证身份来源与接线归属 | 2026-12-02

- 项目负责人明确确认：资格命令只能由 Organization authority 显式签发。A 已核对 `OrganizationQualificationAuthority.record` 固定写入 principal `actor_gameplay.organization_domain`，但生产调用仍不存在。
- `main.py` 和 Organization government application runtime 均不属于 A 独占路径。World Admin credential 身份不能推导为 Organization authority。当前缺少认证的 Organization-authority 身份来源及生产命令 assembly 的路径归属，故没有新增生产写入入口。
- 资格历史读取合同、签发/撤销/unknown 事件和 checkpoint + tail runtime 测试可供 B 使用。M2-2/U7 仍不完整，B 仍负责正向 `GameplayReadAs` reader 与验证。

### M2-2 Organization qualification producer contract status | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m2-2-organization-qualification-contract-status-20261202.md`. The previously reported missing Organization historical qualification contract is now present as `gameplay.organization.membership_qualification_recorded@1`, with explicit grant/revoke/unknown records, half-open tick intervals, source revisions, receipt validation, and `qualification_at(as_of_tick, authoritative_tick)`.
- The six-file runtime verification at `21c7d74c` returned `123 passed, 6 warnings`; the backend tree is unchanged through current documentation tip `893dbcf0`. This documentation-only update did not rerun pytest. Fresh static scans are under `F:/paralls-verification/thread-a/org-qualification-contract-20261202-893dbcf0/`.
- `role_assigned` lacks effective world time and revoke semantics. `role_term_recorded` describes schedule time. Neither is an approved source for deriving historical qualification. The qualification API has no application-level command assembly caller found by static scan. B can consume the contract, while any positive production fixture requires explicit Organization qualification records.
- B still owns positive Morale/Presence `GameplayReadAs`, selector/session/clock wiring, cross-role/cross-faction tests, durable reopen, and checkpoint + tail reader validation. M2-2/U7 remains incomplete. Production Gate values, complete U7 and full siege remain unverified.

### M2-2 B reader status reconciliation | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m2-2-b-reader-status-20261202-22220607.md`; raw output: `F:/paralls-verification/thread-a/m2-2-b-reader-status-20261202-22220607/`.
- Re-fetched `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c6`. It still has no positive Morale/Presence `GameplayReadAs` reader, selector/session/authoritative-clock binding, or checkpoint + tail replay reader.
- A-owned Organization qualification and Facility/Production → Presence input contracts remain available and were revalidated with `95 passed, 6 warnings` under Python 3.12.2 and SQLite 3.43.1. No additional A producer is justified without a new registered Owner or source stream.
- M2-2/U7 remains blocked on B-owned reader implementation and validation. Production Gate values, full backend, Harness all, deployment, live Unreal transport and complete siege remain unverified.
### M2-2 B reader delivery audit at current A tip | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m2-2-b-reader-delivery-audit-20261202-bc248b57.md`; raw output: `F:/paralls-verification/thread-a/m2-2-b-reader-delivery-audit-20261202-bc248b57/`.
- A-owned Organization qualification and Facility/Production input contracts were revalidated at `bc248b576e35256b142d0d8a1106e534d2989268` with `34 passed, 6 warnings`, Python `3.12.2`, SQLite `3.43.1`, and A-worktree import.
- `origin/thread-b/m2-2-morale-read-20261129` remains documentation and unavailable-boundary tests only at `8e83b7c6`. No positive Morale/Presence `GameplayReadAs` reader or selector/session/authoritative-clock/replay implementation is available to A.
- M2-2/U7 remains blocked on B-owned positive reader implementation and validation. No A runtime change was warranted.
### M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-e6ad22d6.md`; raw output: `F:/paralls-verification/thread-a/m2-2-input-contracts-e6ad22d6-20261202-rerun/`.
- At A HEAD `e6ad22d6f54250a47f7228ea3ee81fb42fbcdf0f`, the seven-file Organization qualification, Facility/Production to Presence, Presence admission, replay-participant and checkpoint run returned `118 passed, 6 warnings` under Python `3.12.2` and SQLite `3.43.1`. The A-worktree `app.__file__` was verified.
- This is merged-state evidence for A-owned inputs only. B-owned positive Morale/Presence `GameplayReadAs`, selector/session/authoritative-clock wiring, cross-role/cross-faction historical reads, expiry/revocation/unknown, durable reopen, and checkpoint + tail reader validation remain outstanding. M2-2/U7 remains incomplete. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege were not run.

### M3-3 municipal certificate replay boundary | 2026-12-02

- 状态：待门禁。Evidence: `docs/verification/m3-3-municipal-certificate-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-municipal-certificate-replay-20261202-1/`。
- 修复市政证书 advisory 缺失/无效分支绕过持久 receipt 校验的问题。定向测试 `12 passed, 2 warnings`。仅关闭该 A-owned replay 子项，未改变 M3-3、M2-2/U7、M1-5 或 Architecture v2 总体状态。

### M3-3 Population Presence owner replay audit | 2026-12-02

- 状态：待门禁。Evidence: `docs/verification/m3-3-presence-owner-replay-audit-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-presence-owner-replay-20261202-01/`。
- 对 `presence_runtime.py` 的幂等索引候选读取做只读审计。`_recover` 后续完整重建请求、校验持久事件和 receipt，并重放历史；定向测试 `6 passed, 2 warnings`，Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。文件不在 BOUNDARIES 明确归属表中，未修改代码。
- 仅关闭本次审计。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### M3-3 A-owned activation source and resource replay audit | 2026-12-02

- 状态：待门禁。Evidence: `docs/verification/m3-3-activation-source-resource-replay-audit-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-activation-source-resource-audit-20261202-final/`。
- 静态审计确认 `activation_sources.py` 与 `activation_presence.py` 的持久幂等索引读取在返回成功前分别校验完整 transaction、event vector、receipt、source facts 和原始 timeline。定向测试 `56 passed, 1 xfailed, 2 warnings`，Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。未改生产代码。
- 仅关闭本次候选路径审计。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### M3-3 Profile region assignment replay ordering | 2026-12-02

- 状态：待门禁。Evidence: `docs/verification/m3-3-profile-region-duplicate-replay-20261202.md`。精确重复命令现在先验证持久 receipt，再检查新提交所需的当前 stream revisions。流头推进后重复重试仍返回 duplicate，损坏 revision vector 零写入拒绝。
- 验证：activation 定向三文件 `71 passed, 2 warnings`，Python 3.12.2、SQLite 3.43.1，A worktree import 已核验。原始输出：`F:/paralls-verification/thread-a/assign-profile-region-replay-20261202/final.log`。
- 仅关闭该重放顺序子项。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 未完成或未验证。

### M3-3 Population activation replay receipt validation | 2026-12-02

- 状态：待门禁。Evidence: `docs/verification/m3-3-activation-replay-20261202.md`。修复 `ProfileActivationAuthority` 的 `lock`、`release_lock`、`suspend`、`requeue` 和 `record_pending` 重试路径，使持久幂等结果先经共享 `replay_duplicate` 完整校验。修复前基线可复现损坏 `resulting_stream_revisions` 被作为 `duplicate_replayed` 返回，修复后拒绝且零写入。
- 当前定向回归：`59 passed, 2 warnings`，覆盖内存与 durable store。Python 3.12.2、SQLite 3.43.1、A-worktree `app.__file__` 已核验。原始输出：`F:/paralls-verification/thread-a/m3-3-activation-replay-20261202-final2/focused.log`。
- 仅关闭该 activation receipt slice。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-8a08736a.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-tip-8a08736a-20261202/`.
- At A tip `8a08736aa2193f33d35e3a4ca00ef83426e7a7db`, the seven-file Organization, Facility/Production, signed physical input, Presence/Place, M6-5 and checkpoint replay run returned `156 passed, 6 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree import path was verified.
- The remote B Morale reader tip remains documentation-only. A-owned Organization qualification and Facility/Production → Presence inputs are ready. M2-2/U7 remains blocked on B-owned positive reader wiring and validation for selectors, session binding, cross-role/cross-faction historical reads, expiry, durable reopen and checkpoint + tail replay.

### M3-3 A-owned replay candidate audit | 2026-12-02

- Evidence: `docs/verification/m3-3-a-owned-replay-candidate-audit-20261202-7fe6f155.md`; raw candidate scan: `F:/paralls-verification/thread-a/m3-3-a-direct-replay-candidates-20261202.log`.
- The current-tip audit found no new A-owned direct replay bypass. Reviewed candidate paths either delegate receipt integrity to `replay_duplicate` or are discovery-only reads followed by complete event/transaction/payload validation. Non-A-owned and common-boundary candidates were not modified.
- The shared focused run returned `156 passed, 6 warnings`. M3-3 remains in progress. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.

### M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-7fe6f155.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-20261202/`; static rg output: `F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-rg.log`.
- At A tip `7fe6f15506ee1c0f6eeb7d5bd7b65536c5dcb903`, Organization qualification, Facility/Production, signed physical input, Presence/Place, M6-5 orchestration and checkpoint replay focused tests returned `156 passed, 6 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree `app.__file__` was verified.
- This confirms the A-owned historical input contracts remain consumable. M2-2/U7 is still blocked on B-owned positive Morale/Presence `GameplayReadAs`, selector/session binding, cross-role/cross-faction historical reads, expiry, durable reopen and checkpoint + tail reader validation.
- Full backend, Harness all, frozen five-group selections, production Gate values, deployment, live Unreal transport and complete siege were not run.

### M1-3 Pool selection refresh | 2026-12-02

- Commit: pending. Evidence: `../verification/m1-3-selection-refresh-20261202-0ecfb2ff.md`; raw output: `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-0ecfb2ff/`.
- Refreshed `docs/verification/selection/m1-3-pool.json` for the current parameterized node IDs and added the existing write/deny overlap regression. The current selection returned `selected=50 problems=0 improvements=0`.
- This resolves the prior selection-manifest mismatch only. M1-3 remains in progress because M1-5 temporal scheduling, production content, full backend, Harness all, production Gate values, deployment, live transport, and complete siege remain unverified.

### M1-3 Pool/Morale current A-tip recheck | 2026-12-02

- Evidence: `../verification/m1-3-current-tip-recheck-20261202-8fd06bf4.md`; raw output: `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-8fd06bf4/`.
- At A HEAD `8fd06bf4`, the focused Pool/Morale/Owner declaration/schema/siege run returned `98 passed, 6 warnings` under Python 3.12.2. M1-3 domain-owner returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements.
- The registered 49-node M1-3 Pool selection is stale. Its comparator collected zero nodes because two parameterized test IDs changed, returning `selected=49 problems=41 improvements=0`. This is recorded as a selection-manifest mismatch and does not count as a runtime failure. The registered Pool selection remains unverified until refreshed.
- M1-3 remains in progress. M1-5 temporal scheduling, production Gate values, full backend, Harness all, deployment, live transport, and complete siege remain unverified.

### M3-3 A-owned Population member-ledger replay boundary | 2026-12-02

- Commit: `fff426ecc1bd746da73eaab3b39048a1b3dcd90d`. Evidence: `../verification/m3-3-a-population-member-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-population-member-replay-20261202-2e05d906-final/`.
- Added durable receipt validation to the member-ledger duplicate command path. Incomplete event vectors and missing receipts are rejected without writes. Focused tests returned `43 passed, 2 warnings`; frozen shared-replay returned `selected=990 problems=0 improvements=0`.
- This closes only this A-owned replay case. M3-3 remains in progress; full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified.

### M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Evidence: `../verification/m2-2-a-owned-contracts-current-tip-20261202-f445eb40.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-contracts-recheck-20261202-f445eb40/`.
- At A tip `f445eb405d85282af01c34e6269790363f6deb22`, the five focused A-owned input/replay files returned `79 passed, 2 warnings` under Python 3.12.2. The A-worktree `app.__file__` and SQLite 3.43.1 were verified.
- The remote B Morale branch remains documentation-only at `8e83b7c6`. M2-2/U7 is still blocked on B-owned positive Morale/Presence `GameplayReadAs`, selectors, session binding, historical reads, expiry, durable reopen, and checkpoint + tail validation. No A runtime change was warranted.

### M2-2 B reader handoff recheck | 2026-12-02

- Rechecked `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The tip changes coordination documents only and contains no positive Morale/Presence `GameplayReadAs`, selector, session-binding, authoritative-clock, or replay-reader implementation.
- A-owned inputs are ready at the current A history. B can consume `dc2add1c` (Organization qualification authority) and `900945b0` (Facility/Production → Presence source contract), together with their follow-up authoritative-tick fix `2d38f923`.
- M2-2/U7 remains blocked on B-owned positive reader wiring and validation. No new A runtime change is justified by this recheck.

### M2-2 A-owned input contract recheck | 2026-12-02

- Evidence: `../verification/m2-2-a-owned-contracts-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-contracts-recheck-20261202-92c64c9f/`.
- Current A tip focused contract/replay tests returned `79 passed, 2 warnings`. Organization qualification, Morale/Pool refold, Place passability, and Presence source paths are reverified. This does not test B's subject-facing reader.
- M2-2/U7 remains blocked on B positive reader implementation and validation.

### M3-3 Organization replay current-tip audit | 2026-12-02

- Evidence: `../verification/m3-3-organization-replay-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-organization-replay-current-20261202-51ccee42/`.
- Scanned Organization, qualification, Facility integrity, Holdings, and package migration duplicate paths. Focused tests returned `60 passed, 2 warnings`. No production change was warranted.
- This closes only the reviewed A-owned slice. M3-3 remains in progress, with common-boundary, B-owned, unassigned, production Gate, full backend, Harness, deployment, live transport, and complete siege coverage open.

### M2-2 B Morale read branch delivery audit | 2026-12-02

- Evidence: `../verification/m2-2-b-morale-read-delivery-audit-20261202.md`.
- Remote `thread-b/m2-2-morale-read` at `8e83b7c6` is documentation-only. It contains no positive Morale/Presence `GameplayReadAs` implementation or tests and its own evidence leaves U7 positive reads and historical qualification reconstruction uncovered. No code was cherry-picked.
- M2-2/U7 remains blocked on B implementation and verification.

### M3-3 shared Owner replay helper audit | 2026-12-02

- Evidence: `../verification/m3-3-owner-replay-helper-audit-20261202.md`.
- Audited `owner_runtime_base.replay_duplicate` and its corruption tests. It validates digest, transaction, command, principal, event count/vector, event identity, optional event types, sequence range and resulting stream revisions. Focused tests returned `4 passed, 2 warnings`.
- No production change was needed. M3-3 remains in progress and broad regression evidence is still open.

### M3-3 Combat lifecycle replay audit | 2026-12-02

- Evidence: `../verification/m3-3-combat-lifecycle-replay-audit-20261202.md`.
- Audited `canonical_combat_authority.py` encounter begin/end replay. The prior-receipt lookup is followed by shared `replay_duplicate` plus exact transaction, event, payload, stream, schema, visibility, and ownership checks. Focused combat tests returned `41 passed, 2 warnings`.
- No production change was needed. M3-3 remains in progress. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.

### M3-3 LifeState initial-alive receipt boundary | 2026-12-02

- Evidence: `../verification/m3-3-life-state-alive-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-life-state-alive-replay-20261202-2d38f923/`.
- Added a regression for a corrupted initial-alive idempotency receipt. The focused LifeState/Population run returned `41 passed, 1 xfailed, 2 warnings` under Python 3.12.2. The retry rejects with `life_state_idempotency_key_reused` and performs no write.
- Static review confirms the existing `_prior_event` path delegates receipt integrity to shared `replay_duplicate`, so no production runtime change was needed for this case. The direct lookup at `life_state_runtime.py:79` remains only candidate discovery.
- M3-3 remains in progress. The new test has no frozen-baseline comparator result because the baseline lacks the node. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.

### M2-2 A-owned historical inputs current-tip recheck | 2026-12-02

- Evidence: `../verification/m2-2-a-owned-input-contracts-current-tip-20261202.md`.
- At A HEAD `2d38f92350720aeed0b33af60f889a7acdba1be4`, seven focused A-owned Pool/Morale, Organization, Facility/Presence, Place and replay-participant test files returned `112 passed, 6 warnings`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified. Raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-input-contracts-current-tip-20261202-2d38f923/`.
- A's Organization historical qualification and Facility/Production→Presence source inputs remain available to B. A bounded AST scan parsed 617 `backend/app` Python files and found no direct-name `qualification_at` call. B still owns positive Morale/Presence `GameplayReadAs`, selector and cross-role/cross-faction reads, historical subject reads, expiry behavior, durable reopen, and checkpoint + tail reader verification. M2-2/U7 remains incomplete.

### M2-2 A-owned authoritative input contracts current-tip verification | 2026-12-01

- Evidence: `../verification/m2-2-organization-qualification-20261201.md`, `../verification/m2-2-facility-presence-source-contract-20261201.md`, and `../verification/m2-2-input-contracts-current-tip-20261201.md`.
- At A HEAD `2d38f92350720aeed0b33af60f889a7acdba1be4`, the direct seven-file focused run returned `112 passed, 6 warnings`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw output and exact command: `F:/paralls-verification/thread-a/a-owned-input-contracts-final-20261201-2d38f923/`.
- Organization historical qualification and Facility/Production→Presence source inputs are available to B from this A branch. B still owns positive Morale/Presence `GameplayReadAs`, selector and cross-role/cross-faction reads, historical subject reads, expiration behavior, durable reopen, and checkpoint + tail reader verification. M2-2/U7 remains incomplete.

### M2-2 `read_as` Facility/Production → Presence source contract | 2026-12-01

- 状态：A 输入合同已交付，待 B reader 接线与门禁验证。
- 合同与证据：`../verification/m2-2-facility-presence-source-contract-20261201.md`、`../verification/m2-2-organization-qualification-20261201.md`；当前 tip 联合记录见 `../verification/m2-2-input-contracts-current-tip-20261201.md`。
- 当前 A tip 定向测试 `112 passed, 6 warnings`，Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 已核验。原始输出 `F:/paralls-verification/thread-a/a-owned-input-contracts-final-20261201-2d38f923/`。
- 已交付给 B：Organization 历史角色/阵营资格、服务端 authoritative tick 上界、Facility layered input、signed impact/assessment、source event/revision、event_time、receipt/replay、Place passability 的可执行合同和最小向量。
- 仍阻塞：B-owned 正向 `GameplayReadAs`、跨角色/跨阵营正向验证、历史 subject reader、过期资格、联合 checkpoint + tail reader。生产 Gate 数值、全量 backend、Harness all、实时 Unreal transport 和完整 siege 未验证。

### M1-3 Pool production scheduler boundary audit | 2026-12-01

- 证据：`../verification/m1-3-pool-scheduler-boundary-audit-20261201.md`。
- 当前 A tip `900945b0` 的 AST 扫描在 `backend/` 全树只找到 `PoolAuthorityService.integrate` 的 3 个测试调用（`backend/tests/test_pool_runtime.py:391,393,395`），没有生产调度调用方。现有 `PoolDefinition.rate_per_tick` 与显式 `integrate` 原语仍可用。
- 本单元已验证生产调用缺口为静态事实，未新增 scheduler、事件字段或 Owner。M1-5 temporal process 合同、scheduler ownership、world-window cadence、revision/threshold/pause/handoff/version 边界和非零 rate-bearing Pool 声明仍需输入。
- M1-3 保持进行中。全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 未运行。

### M2-2 `read_as` current-tip verification | 2026-12-01

- HEAD `2abfd11e4865246990945a2eabcab37312434fdd`; evidence `../verification/m2-2-read-as-contract-current-tip-20261201-2abfd11e.md`.
- Contract selections deduplicated to 10 pytest nodes: `10 passed, 6 warnings`. Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` verified. Remote A branch points to the same SHA.
- The first recheck used stale/nonexistent test filenames and collected no tests. It is retained as a failed attempt. The corrected run is the reported result.
- M2-2/U7 remains blocked on Organization historical qualification and Facility/Production temporal source contracts. Full backend, Harness all, production Gate, deployment, live Unreal transport, and complete siege remain unverified.

### M2-2 `read_as` current-tip verification | 2026-12-01

- HEAD `bc8e6f983291e6502801cd162fb9bb25b7d16205`; evidence `../verification/m2-2-read-as-contract-current-tip-20261201-bc8e6f98.md`.
- Direct A-worktree selections passed: Information `7 passed, 6 warnings`; Morale/Presence unavailable boundary `5 passed, 6 warnings`. Focused runtime files returned `75 passed, 6 warnings`. Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` verified.
- Required frozen comparator could not compare because `paralls-merge-baseline-20261119-m` lacks the selected test files. It returned `passed -> missing` for all selected nodes and is recorded as unverified baseline comparison, not as a current test failure.
- M2-2/U7 remains blocked on Organization historical qualification and Facility/Production temporal source contracts. Full backend, Harness all, production Gate, deployment, live Unreal transport, complete siege, and frozen five-group migration selections remain unverified.

### M2-2 `read_as` current-tip contract handoff | 2026-12-01

- Contract: `../verification/m2-2-read-as-next-batch-contract-20261130.md`.
- Current-tip evidence: `../verification/m2-2-read-as-contract-current-tip-20261201-767b0c00.md`.
- Information selection `7/0/0`, Morale/Presence unavailable boundary `5/0/0`, deduplicated pytest `10 passed, 6 warnings`; Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified.
- M2-2/U7 remains blocked on Organization historical qualification and Facility/Production temporal source contracts. Full backend, Harness all, production Gate, deployment, live Unreal transport, and complete siege were not run.

### M5-5 Owner declaration rules increment | 2026-12-01

- Evidence: `../verification/m5-5-owner-declaration-rules-20261201.md`.
- Focused registry tests `15 passed, 2 warnings`; added-rule selection `2/0/0`. The increment rejects empty invariants and overlapping writes/denies.
- Full backend and Harness all were not run. Existing `Godot/` remains untracked and was not staged.

### M2-2 `read_as` 当前 A-tip 合同复验 | 2026-12-01

- 在 A HEAD `02b1d90b4ed38353188f7f5e0d29029072e9b901` 复跑 Information recipient-private 7 节点和 Morale/Presence unavailable 5 节点选择集，结果分别为 `selected=7 problems=0 improvements=0`、`selected=5 problems=0 improvements=0`。去重直接 pytest 为 `10 passed, 6 warnings in 1.95s`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。
- 当前 tip 证据 `../verification/m2-2-read-as-contract-current-tip-20261201-02b1d90b.md`；完整执行合同 `../verification/m2-2-read-as-next-batch-contract-20261130.md`；原始输出 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-06/`。
- 正向支持范围仍限 Information 两个 recipient-private FactType。Morale 历史资格流和 Presence breach/impact 有效时间、revision 与主体资格合同仍待相关 Owner。M2-2/U7 继续阻塞。冻结五组选集、全量 backend、Harness all、生产 Gate、部署、Unreal transport 与完整 siege 未运行。

### M2-2 `read_as` 当前 A-tip 合同复验 | 2026-12-01

- 在 `ffce84c5b36775caad27dc93590406fd8a406473` 复跑 Information recipient-private 7 节点和 Morale/Presence unavailable 5 节点冻结选择集，分别 `selected=7 problems=0 improvements=0`、`selected=5 problems=0 improvements=0`。去重后直接 pytest 为 `10 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。
- 当前 tip 证据：`docs/verification/m2-2-read-as-contract-current-tip-20261201-ffce84c5.md`；完整合同与测试向量：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-ffce84c5-20261201-03/`。
- 已验证限 Information 两个 recipient-private FactType 和 Morale/Presence unavailable 边界。Morale 仍需 Organization 历史资格事实流；Presence 仍需 Facility/Production 历史 breach/impact 时间、source revision 与主体资格合同。M2-2/U7 仍阻塞。冻结五组、全量 backend、Harness all、生产 Gate、部署、Unreal transport 与完整 siege 未运行。

### M2-2 `read_as` 合同当前 A-tip 复验 | 2026-12-01

- 在 A HEAD `a6f1244de61fb01ec2dd51b0df0fa43737a64236` 复跑 Information recipient-private 7 节点与 Morale/Presence unavailable 5 节点选择集，分别为 `selected=7 problems=0 improvements=0` 和 `selected=5 problems=0 improvements=0`。单独 checkpoint + tail replay 测试为 `1 passed, 2 warnings`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。
- 本轮 fresh pytest 复核在相同 HEAD 上为 Information `7 passed, 6 warnings`、unavailable 边界 `5 passed, 6 warnings`。选择集 comparator 结果仍来自上方 `20261201-03` 原始记录，本轮重跑未执行 comparator；日志位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-04/`。
- 完整合同与最小验证向量：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`；本轮当前 tip 结果和 rg/AST 证据：`docs/verification/m2-2-read-as-contract-current-tip-20261201-a6f1244d.md`。原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-20261201-03/`。
- 已验证范围仍限 Information 两个 recipient-private FactType 和 Morale/Presence unavailable 边界。M2-2/U7 仍待 Organization 历史资格事实流与 Facility/Production 历史 breach/impact 合同及对应 reader。全量 backend、Harness all、生产 Gate、部署、Unreal transport 与完整 siege 未验证。

### M2-2 `read_as` 合同 A-tip 复验 | 2026-12-01

- 在 A HEAD `6f1834f3bb3e90d7681be00e79055e843ee71d08` 复跑 Information recipient-private 选择集与 Morale/Presence unavailable 边界选择集，分别为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings, exit 0` 和 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。
- 执行合同：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`；本轮环境、测试、选择集及限定 rg/AST 证据：`docs/verification/m2-2-read-as-contract-current-tip-20261201.md`。原始日志：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-02/`。
- 已验证仍仅为 Information 两个 recipient-private FactType 及 Morale/Presence unavailable 边界。扫描为限定范围静态证据。M2-2/U7 仍阻塞，待 Organization 历史资格流和 Facility/Production 历史 breach/impact 合同，未运行冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 或完整 siege。

### M3-3 LifeState case-death durable receipt validation | 2026-12-01

- LifeState duplicate replay now validates the existing transaction and complete committed-event receipt, including the digest of the reconstructed command and pinned input revisions. Added a corrupted payload-digest regression case. Code and test remain in this unit's pending commit.
- Focused test `22 passed, 2 warnings`; new selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. All 91 registered selections completed, 503 nodes, zero differences.
- Backend full suite returned `10,919 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five failures reproduced at clean base `eae6bcfe`. Repository-root pytest also stopped during collection due missing `jsonschema`. Evidence: `docs/verification/m3-3-life-state-case-death-replay-20261201.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-life-state-case-death-followup-20261201-01/`.
- M3-3 remains in progress. The full suite is not reported as passed. `integration` and `main` were not modified.

### M2-2 `read_as` 合同 A-tip 复验 | 2026-12-01

- A HEAD `58555d458dbcbfa7a43aa1bd3ce8842eb3d26b6b` 的 Information recipient-private 7 节点选择集为 `selected=7 problems=0 improvements=0`，Morale/Presence unavailable 边界 5 节点选择集为 `selected=5 problems=0 improvements=0`；对应定向测试分别 `7 passed, 6 warnings` 与 `5 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`，导入路径位于临时 A worktree。详细证据见 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`，原始输出在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-01/`。
- 已验证范围仍仅为 Information 的 report/report_knowledge 私有读取及 Morale/Presence reader-unavailable 零写入边界。M2-2/U7 继续阻塞。Morale 需 Organization Owner 登记历史 faction/role 资格事实流；Presence 需 Facility/Production 提供可历史重建的 breach/impact 时间及 source revision，并补主体 reader/资格合同。生产 Gate 数值未在本轮检查或配置。

### H-A-272 | A-tip Information/Morale/Presence 合并状态全量 | 2026-11-29

- 当前 A tip 全量 backend 已完成，结果为 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1。原始输出：`F:/paralls-verification/thread-a/a-tip-full-backend-20261129-01/full.log`。
- 失败集中在固定预算校准、Godot CharacterMotor、cold-ready、7 个深层临时路径 harness 用例、恢复探针和 Task8 Godot 注册探针。未出现 Information、Morale、Presence、Pool 或 A-owned replay 的新增失败证据。
- 这是合并状态全量证据，不是任何单个切片的独立通过。M6-5、M1-3、M3-3 仍为进行中，`integration` 与 `main` 未修改。

- 短 F 盘临时根复跑相关失败用例为 `59 passed, 3 failed, 2 warnings`。7 个深层临时路径 harness 用例通过，剩余失败是外部 `tokenizers` 缺失、注入的 `GIT_CONFIG_VALUE_0` 错误和 cold-ready 报告缺少 `resource_bounds`。这只是环境/既有基线分类，不改变全量退出码 1。

### M3-3 Facility integrity replay receipt validation | 2026-11-29

- `FacilityIntegrityAuthority.apply_signed_impact` 的新命令 revision 预检改用 `get_idempotency_record`，提交后的重放统一交给 `PoolAuthorityService.adjust` 的共享 `replay_duplicate`。新增损坏 Pool receipt 零写入回归测试。代码与测试已提交于 `d4ef6a67`。
- 定向 Facility/Presence 测试 `41 passed, 6 warnings`。冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 选择为 `24/12/87/56/990`，均 `problems=0 improvements=0`。证据：`docs/verification/m3-3-facility-integrity-replay-20261129.md`，原始输出：`F:/paralls-verification/thread-a/m3-3-facility-integrity-replay-20261129-01/`。
- M3-3 仍为进行中。全量 backend、生产 Gate 数值、部署、实时 Unreal transport 和完整 siege 未验证，`integration` 与 `main` 未修改。

### M3-3 A-owned replay audit follow-up | 2026-11-29

- 当前 A-owned 文件重新扫描未发现新的未验证写入重放路径。`siege_physical_input_runtime.py` 中的 `get_by_idempotency` 仅用于事件查询，`canonical_combat_authority.py` 和 `organization_government_runtime.py` 的重复入口均已有 `replay_duplicate` 校验或委托到已校验路径。
- 仍存在的未处理路径属于 B-owned、共同禁区、存储核心或未分配 runtime。A 不越界修改。M3-3 仍为进行中。

### M3-3 A-owned replay path ownership audit | 2026-11-29

- A-owned Credential、Ownership/Bond、LandRight、Pool/Morale、Information、Place、Facility/Presence input、Combat faction/Threat/Encounter 路径已核对为使用共享 `replay_duplicate`。证据：`docs/verification/m3-3-a-owned-replay-audit-20261129.md`，原始输出：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-audit-20261129.log`。
- 剩余直接 `get_by_idempotency` 路径属于 B-owned、共同边界、存储核心或未分配文件。本轮未越界修改。M3-3 仍为进行中。
- M6-5 生产 Gate 数值、部署目标、实时 Unreal transport 和完整 siege 仍未验证。`integration` 与 `main` 本轮未修改。

### M3-3 Combat faction replay receipt validation | 2026-11-29

- A-owned `CombatFactionRelationAuthority` duplicate replay now validates the complete durable receipt through `replay_duplicate` before faction-specific checks. RED reproduced a corrupted transaction `payload_digest` returning `duplicate_replayed`; the fixed path rejects with `faction_idempotency_key_reused` and performs no write.
- Focused combat authority/lifecycle tests returned `39 passed, 2 warnings`. Frozen selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each with `problems=0 improvements=0`.
- Evidence: `docs/verification/m3-3-faction-replay-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-faction-replay-20261129-01/`. Full backend, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. M3-3 remains in progress.

### M1-3 Pool R3 applicability decision | 2026-11-29

- At A HEAD `5272959c5e9a696ab945dda7b92f8ad23157865a`, the Morale Pool consumer's checkpoint-free full-replay recovery path returned the same canonical digest after durable SQLite close/reopen. The current M1-3 selection returned `36/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Since Pool has no checkpoint writer, reader, or cache, physical checkpoint deletion is inapplicable to this consumer. U5 R3 is verified for its applicable full-replay path; no physical deletion is claimed. Evidence: `docs/verification/m1-3-pool-r3-current-tip-20261129.md`; raw output: `F:/paralls-verification/thread-a/m1-3-r3-applicable-20261129-01/`. Full backend was not run; M1-3 remains in progress.

### M3-3 Soul Life reader source receipt validation | 2026-11-29

- Code/test commit `5e7e34ab`. `SoulLifeSourceReader` now validates complete durable receipts for LifeState and linked sources through `replay_duplicate`, rejecting mismatched result `command_id`. RED reproduced both malformed-receipt paths; focused tests returned `7 passed, 2 warnings`. New selection `2/0/0`, existing M3-3 R2 selection `9/0/0`, frozen selections `24/12/87/56/990`, all zero differences. Full backend returned `10,892 passed, 12 failed, 2 skipped, 2 xfailed`, exit 1. Seven additional temporary-path failures passed when rerun with short F-drive temp paths; the other five match prior known full-suite failures. Evidence: `docs/verification/m3-3-soul-life-source-receipt-20261129.md`; output under `F:/paralls-verification/thread-a/m3-3-soul-life-*-20261129-01/`. M3-3 remains in progress; `integration` unchanged.

### M3-3 LifeState Population source receipt validation | 2026-11-29

- Code/test commit `9d48ab68`. LifeState initial-alive admission now validates complete activation and Presence transaction receipts through `replay_duplicate`, preserving the existing principal rules. RED reproduced both damaged-source paths committing `alive`; both now reject without writes. Focused tests returned `46 passed, 1 xfailed, 2 warnings`; frozen five selections returned `24/12/87/56/990`, all zero differences; 87 registered selections totaling 475 nodes returned zero differences. Full backend returned `10,897 passed, 5 failed, 2 skipped, 2 xfailed`; the same five failures occurred at `677a30ac`. Evidence: `docs/verification/m3-3-life-state-presence-source-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-*-20261129-01/`. M3-3 remains in progress; `integration` unchanged.

### M3-3 LifeState case-death source receipt validation | 2026-11-29

- Code/test commit `677a30ac`. `_source_owned` now validates complete durable receipts through `replay_duplicate` before accepting case-death confirmation or terminal source events. RED reproduced both damaged-receipt paths; both now reject without writes. Focused tests returned `57 passed, 2 warnings`; M3-3 world-death selection returned `1/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Full backend returned `10,895 passed, 5 failed, 2 skipped, 2 xfailed`; the same five failures were present at `25e78206`. Evidence: `docs/verification/m3-3-life-state-source-receipt-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-life-state-source-*-20261129-01/`. M3-3 remains in progress; `integration` unchanged.

### M3-3 Place state reader receipt validation | 2026-11-29

- Code/test commit `7b250500`. `PlacePassabilityAuthority.state` now validates the complete durable Presence receipt before reconstructing passability history. RED reproduced a malformed `resulting_stream_revisions` vector being trusted as current state. Focused tests returned `63 passed, 6 warnings`; M3-3 Facility/Presence, M3-3 physical input, M6-5 Place, Presence, and layered impact selections returned `7/4/3/8/29`, all with zero differences. Frozen five returned `24/12/87/56/990`, all zero differences. Full backend returned `10,893 passed, 5 failed, 2 skipped, 2 xfailed`; the same five failures were recorded at the preceding full run `25e78206`. Evidence: `docs/verification/m3-3-place-state-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-place-state-reader-*-20261129-01/`. M3-3 remains in progress; `integration` unchanged.

### M3-3 layered Facility latch-state reader receipt validation | 2026-11-29

- `_latch_state` now validates complete durable receipts before trusting Facility machine transitions and their condition adjustments. RED reproduced a damaged latch result being accepted as current state. Focused tests returned `40 passed, 6 warnings`; M6-5 layered impact selection `29/0/0`, frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-latch-state-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-latch-state-reader-{red,focused,selections}-20261129-01/` (the corrected RED run is in the `-02` directory). Full backend not run; M3-3 remains in progress.

### M3-3 impact-gate obligation rebuild receipt validation | 2026-11-29

- `rebuild_impact_gate_obligations` now validates the complete durable receipt before reconstructing impact, Facility, Presence-input, or Place steps. RED reproduced a damaged Gate impact still appearing as an open obligation. Focused tests returned `48 passed, 6 warnings`; M6-5 layered impact selection `28/0/0`, frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-impact-obligation-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-impact-obligation-reader-{red,focused,selections}-20261129-01/`. Full backend not run; M3-3 remains in progress.

### M3-3 Physical input receipt validation at Facility impact reader | 2026-11-29

- `SiegePhysicalInputAuthority._receipt_event` now validates the full durable idempotency result before returning legacy/v2 Gate impact and Presence input events. RED reproduced a damaged v2 impact receipt authorizing Facility durability writes. Focused tests returned `51 passed, 6 warnings`; M3-3 physical-input selection `4/0/0`, M6-5 layered impact `27/0/0`, and frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-physical-impact-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-physical-impact-reader-{red,focused,selections}-20261129-01/`. Full backend not run; M3-3 remains in progress.

### M3-3 Information report-source reader receipt validation | 2026-11-29

- M6-5 L5 now validates the complete Information report transaction receipt before classifying a delivered report as a knowledge-update source. RED reproduced a damaged stream-revision result causing an Information knowledge write. Focused tests returned `73 passed, 6 warnings`; M3-3 reader selection `1/0/0`, M6-5 Information source `25/0/0`, and frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-information-report-reader-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-information-report-reader-{red,focused,selections}-20261129-01/`. Full backend not run; M3-3 remains in progress.

### M3-3 Place source receipt validation | 2026-11-29

- Code/test commit `3a7b98e1094879a1a4c70a238ca5ac09cd074f49` closes two incomplete-receipt source paths in Place passability. RED reproduced a truncated Facility breach receipt causing a Place write; focused tests returned `85 passed, 6 warnings`. Six registered selections returned `36/7/3/5/26/8` selected with zero differences; frozen five returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-place-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-place-source-final-20261129-01/`. M3-3 remains in progress; full backend not run.

### M3-3 Presence v2 impact-source receipt validation | 2026-11-29

- Code/test commit `0d8a7e3d9a54f62fb3ad3b1e984dd64790623d9f` closes the truncated v2 Gate impact receipt path used by Presence assessment. TDD RED reproduced a Presence write from an empty committed-event vector; the fixed path validates the complete durable receipt before writing. Focused tests returned `83 passed, 6 warnings`; registered selections returned `36/5/3/5/26/6` selected with zero differences; frozen five returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-presence-v2-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-presence-v2-source-final-20261129-01/`. M3-3 remains in progress; full backend not run.

### M3-1 OwnerCommitBuilder current-tip revalidation | 2026-11-29

- At A HEAD `d1ddf01e`, focused OwnerCommitBuilder/Ownership/Credential/Holdings/Pool tests returned `64 passed, 2 warnings`. Frozen selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each `problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Evidence: `docs/verification/m3-1-owner-commit-builder-20261122.md`; raw outputs: `F:/paralls-verification/thread-a/m3-1-current-tip-20261129-01/`.
- Full backend was not run for this revalidation. M3-1 remains `待门禁`; `integration` and `main` were not modified. Production Gate values remain unconfigured.

### M3-3 Presence legacy-source receipt validation | 2026-11-29

- Code/test commit `08283bf91b53c494e8efb0bab6b577bbc60e2778` closes the legacy Presence path that accepted a truncated Facility transaction receipt. Fresh focused tests returned `82 passed, 6 warnings`; six registered M1-3/M3-3/M6-5 selections returned zero differences; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-presence-legacy-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-presence-legacy-source-final-20261129-01/`. M3-3 remains in progress; full backend not run.

### M3-3 Information read-chain receipt validation | 2026-11-29

- Information delivery and knowledge readers now validate complete durable transaction receipts through `replay_duplicate`. RED reproduced both paths returning private knowledge after a mismatch between the persisted transaction event and indexed event. Focused tests returned `34 passed, 6 warnings`; M3-3 Information selection `3/0/0`; Information selection `28/0/0`; frozen five `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m6-5-information-frozen-selection-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/information-delivery-read-red-20261129-01/`, `information-knowledge-transaction-red-20261129-01/`, `information-receipt-consumer-focused-20261129-01/`, and `information-receipt-consumer-selections-20261129-01/`. Full backend not run; M3-3 remains in progress.

### M6-5 Information frozen-selection current-tip recheck | 2026-11-29

- At A code tip `53def9d5`, the Information selection and frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `26/24/12/87/56/990`, all with zero problems and improvements. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified. B's `e185cfa8` delivery was already patch-equivalent on A; no cherry-pick or merge was needed. Evidence: `docs/verification/m6-5-information-frozen-selection-20261129.md`; raw outputs: `F:/paralls-verification/thread-a/information-a-tip-frozen-20261129-01/`. Full backend, production Gate values, deployment target, live Unreal transport, and complete siege run remain unverified. M6-5 remains in progress.

### M3-3 Facility source receipt validation for Presence | 2026-11-29

- `SiegePhysicalInputAuthority._valid_impact_source` previously accepted a committed Facility result without validating its transaction and event references. The fix uses `replay_duplicate`; a malformed source now rejects before the signed Presence input writes. Focused tests returned `81 passed, 6 warnings`; facility/presence and physical-input selections returned `5/0/0` and `1/0/0`; frozen selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-presence-facility-source-receipt-20261129.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-red-20261129-01/`, `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-green-20261129-01/`, and `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-selections-20261129-01/`. Full backend not run; M3-3 remains in progress.

### M1-3 Pool/Morale U6 A-repository reader inventory (2026-11-29)

- Static search enumerated A-repository Pool/Morale projection and command readers, downstream siege obligation/Presence consumers, L5 threshold-crossing dispatch, graph visibility, declaration parsing, and test-only fixtures. Focused reader suite returned `319 passed, 6 warnings`; M1-3/domain-owner/Morale replay selections returned `35/0/0`, `1/0/0`, and `1/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. A-repository U6 inventory is complete for the inspected paths. The A worktree's untracked `Godot/` contains only one `app_userdata` file and no application source, so external Godot consumers remain unverified along with Unreal and deployment consumers. U6 remains partial overall. Evidence: `docs/verification/m1-3-pool-reader-inventory-20261129.md`; raw logs: `F:/paralls-verification/thread-a/m1-3-reader-audit-20261129-01/`. Full backend was not run.

### M1-3 Pool R3 checkpoint applicability recheck (2026-11-29)

- At A HEAD `49a4731a`, Pool/Morale focused tests returned `26 passed, 2 warnings`. M1-3 Pool/domain-owner and Morale replay selections returned `35/0/0`, `1/0/0`, and `1/0/0`; frozen selections returned `24/12/87/56/990`, all zero differences. Pool has no checkpoint producer or consumer. Its durable reopen regression proves checkpoint-free full event replay preserves the canonical digest, but does not physically delete a persisted Pool checkpoint. U5 remains partial under a literal R3 interpretation. Evidence: `docs/verification/m1-3-pool-r3-checkpoint-applicability-20261129.md`; raw logs: `F:/paralls-verification/thread-a/m1-3-pool-r3-applicability-20261129-02/`. Full backend was not run.

### M1-3 Pool/Morale current A-code replay revalidation (2026-11-29)

- At A code tip `a39e07a2`, Pool/Morale/RulePack focused tests returned `205 passed, 6 warnings`. M1-3 Pool/domain-owner and Morale R2 selections returned `35/0/0`, `1/0/0`, and `1/0/0`; frozen selections returned `24/12/87/56/990`, all zero differences. R1 and R2 have exact retry/corrupt-receipt coverage. R3 has durable checkpoint-free rebuild digest coverage, but no test creates and deletes a populated checkpoint, so U5 remains partial. Evidence: `docs/verification/m1-3-morale-rulepack-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m1-3-r1-r3-current-tip-20261129-01/`. Full backend was not run.

### M6-5 Information checkpoint-tail current-code recheck (2026-11-29)

- At A code tip `a39e07a2` (documentation tip `6cc6c837`), the Information checkpoint/replay, runtime, and production-wiring tests returned `32 passed, 6 warnings`; `siege_information` returned `26/0/0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. A contains patch-equivalent code/tests for B `e185cfa8`, so no B merge or cherry-pick was needed. Evidence: `docs/verification/information-replay-a-current-tip-20261128.md`; raw output: `F:/paralls-verification/thread-a/information-a-tip-20261129-01/`. Frozen five selections and full backend were not run; M6-5 remains in progress.

### M3-3 Organization marker and batch replay integrity (2026-11-29)

- Code/test commit `25e78206` validates the generic Domain Acceptance Marker idempotency fallback through `replay_duplicate` and reuses validated transaction events during operating-window batch replay. Parent RED reproduced a dangling marker receipt returning `committed=True` and duplicate batch event reads; both regressions now pass.
- Focused tests returned `50 passed, 2 warnings`; registered selections returned `2/0/0` for marker and `2/0/0` for batch. Frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences.
- Current-code full backend returned `10,881 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. Failures are the recorded tokenizer, Task45, `cold_ready`, recovery-measurement, and Task8 nodes; no parent full run was performed this turn. Evidence: `docs/verification/m3-3-organization-marker-batch-replay-20261129.md`; raw output: `F:/paralls-verification/thread-a/organization-m3-3-final-full-20261129-01/full.log`. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization idempotency entry static audit (2026-11-29)

- At A tip `a39e07a2`, all 11 `get_by_idempotency` call sites in `organization_government_runtime.py` were traced. Duplicate success validates through `replay_duplicate` directly or delegates to `record_operating_window_due`, which does so. No uncovered path or reproducible defect was found. Evidence: `docs/verification/m3-3-organization-idempotency-entry-audit-20261129.md`. This is static-only and does not close repository-wide M3-3.

### M3-3 Organization lifecycle replay receipt validation (2026-11-29)

- `GovernmentAuthority._append_platform_organization_lifecycle` now validates its durable duplicate receipt before reading the event. A same-length missing event reference previously raised `KeyError`; the retry now returns `ogs_organization_lifecycle_idempotency_reused` without writes.
- Focused Organization descriptor-binding and platform runtime tests returned `22 passed, 3 warnings`. The registered selection returned `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. Full backend was not run for this increment.
- Evidence: `docs/verification/m3-3-organization-lifecycle-replay-20261129.md`; raw RED, focused, and frozen-selection outputs are under `F:/paralls-verification/thread-a/organization-lifecycle-replay-red-20261129-01/`, `F:/paralls-verification/thread-a/organization-lifecycle-replay-focused-20261129-01/`, and `F:/paralls-verification/thread-a/organization-lifecycle-replay-selections-20261129-01/`. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization weather-front single-response replay receipt validation (2026-11-29)

- The single-response `settle_canonical_weather_front_supply` duplicate path now validates the durable transaction and committed event before semantic checks. The regression injects a same-cardinality dangling event reference; it now returns `idempotency_key_reused` with no writes.
- Focused weather-front edge/fanout tests returned `11 passed, 2 warnings`. The current selection sweep contains 85 registered selections plus the five frozen selections, 90 runs total, all with zero problems and improvements. Full backend was run at parent `a2412742` before this increment: `10,878 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The same six IDs reproduced at that parent under inherited environment; after clearing malformed injected `GIT_CONFIG_*` variables, five remain failed and one passes. Current increment full backend was not run.
- Evidence: `docs/verification/m3-3-weather-front-single-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-20261129-01/`, `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-20261129-02/`, `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-selections-20261129-01/`, and `F:/paralls-verification/thread-a/weather-front-single-parent-a241-recheck-20261129-02/` / `-03/`. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization weather-front fanout replay receipt validation (2026-11-29)

- Code/test commit `42474331` validates the full durable receipt in `settle_canonical_weather_front_supply_fanout` before reading its committed events. RED reproduced `KeyError('evt:missing')` with a same-cardinality corrupted event vector; the retry now returns `idempotency_key_reused` without writes.
- Focused related tests returned `11 passed, 2 warnings`. The new selection and all 83 pre-existing registered selections plus five frozen selections returned zero problems and improvements, 89 comparison runs total. Full backend suite returned `10,877 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1; all six failures reproduced on parent `d441548d`.
- Evidence: `docs/verification/m3-3-weather-front-fanout-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-20261129-03/`, `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-selections-20261129-02/`, `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-full-20261129-01/`, and `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-parent-20261129-02/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization branch supply promotion replay receipt validation (2026-11-29)

- Code/test commit `ffb86023` validates the durable transaction/event vector before reconstructing duplicate supply-promotion receipts. A dangling event ID now returns `idempotency_key_reused` with no writes.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Focused tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-organization-supply-promotion-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-organization-supply-promotion-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-organization-supply-promotion-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Government failed branch inspection promotion replay receipt validation (2026-11-29)

- Code/test commit `012f796f` validates the durable transaction/event vector before duplicate success in `promote_failed_branch_inspection`, using its distinct failed-promotion command identity. Corrupt event references now reject with `idempotency_key_reused` and no writes.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Focused tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-failed-inspection-promotion-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-government-failed-inspection-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-government-failed-inspection-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Government branch inspection promotion replay receipt validation (2026-11-29)

- Code/test commit `c61240a8` validates the transaction/event vector before reconstructing duplicate branch-inspection receipts. A dangling event ID now returns `idempotency_key_reused` with no writes.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Focused tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-inspection-promotion-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-government-inspection-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-government-inspection-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Government municipal certificate acknowledgment replay receipt validation (2026-11-29)

- Code/test commit `777e1090` validates the transaction and event vector before duplicate success in the Government certificate acknowledgment path. A corrupt event reference now returns `idempotency_key_reused` with no writes.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Focused tests returned `15 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-municipal-ack-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-municipal-ack-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-municipal-ack-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization operating-window due batch replay receipt validation (2026-11-29)

- Code/test commit `d9578e4c` validates the stored transaction/event vector before splitting a duplicate batch result by stream. Corrupt receipt references now return per-request `idempotency_key_reused` with `append_count=0` and no writes.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Related tests returned `25 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-operating-window-batch-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-operating-window-batch-replay-20261129-03/` and `F:/paralls-verification/thread-a/m3-3-operating-window-batch-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Organization operating-window replay receipt validation (2026-11-29)

- Code/test commit `64230527` validates complete durable receipts before duplicate success in `close_operating_window` and `record_operating_window_due`. Corrupt event references reject with no event or transaction writes; the due event-recovery path is unchanged.
- Python 3.12.2, SQLite 3.43.1, and A-worktree import path verified. Related tests returned `24 passed, 2 warnings`; registered selection `2/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 code/test scan returned zero credential-pattern hits. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-operating-window-replay-20261129.md`; raw output under `F:/paralls-verification/thread-a/m3-3-operating-window-replay-20261129-04/` and `F:/paralls-verification/thread-a/m3-3-operating-window-replay-20261129-selections-01/`. B was notified in comms. M3-3 remains in progress; `integration` is unchanged.

### M3-3 Government Treasury replay receipt validation (2026-11-28)

- Code/test commit `6f0214bb` adds `replay_duplicate` validation for Treasury collector admission and a corrupt committed-event receipt regression. The exact retry rejects with no writes after injection.
- Python 3.12.2, SQLite 3.43.1 and the A-worktree import path verified. Treasury focused tests returned `10 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-treasury-replay-20261128.md`; raw output under `F:/paralls-verification/thread-a/m3-3-government-treasury-replay-20261128-02/`. `government_treasury_runtime.py` is unassigned in `BOUNDARIES.md`; A notified B in `comms/2026-11-28-thread-a.md`. This closes one candidate path only; M3-3 remains in progress and `integration` is unchanged.

### M3-3 Organization public project execution replay receipt validation (2026-11-28)

- Code/test/selection commit `956fbe67` validates the durable receipt before duplicate success in `record_public_project_execution`. A receipt with an extra missing event ID now rejects with the existing reused-key code and no writes.
- Python 3.12.2, SQLite 3.43.1 and the A-worktree import path verified. Related tests returned `19 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero problems and improvements. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-organization-project-execution-replay-20261128.md`; raw output under `F:/paralls-verification/thread-a/m3-3-organization-project-execution-replay-20261128-02/`. `organization_government_runtime.py` is a shared fourth-wave boundary; A notified B in comms. This closes one replay path only; M3-3 remains in progress and `integration` is unchanged.

### M1-3 Morale durable Pool rebuild regression (2026-11-28)

- Code/test commit `02534c86` verifies that a casualty-driven Morale Pool projection rebuild after SQLite close/reopen matches the pre-close canonical digest. The event store snapshot has no projection checkpoints, and PoolProjector has no checkpoint input. This is checkpoint-free replay evidence, not physical checkpoint deletion.
- Focused Morale tests returned `6 passed, 2 warnings`; the new node alone returned `1 passed, 2 warnings`. M1-3 Pool selection is now 35 nodes. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements. Full backend suite was not run.
- Evidence: `docs/verification/m1-3-morale-durable-rebuild-20261128.md`; raw output under `F:/paralls-verification/thread-a/m1-3-morale-durable-rebuild-20261128-01/`. U5 remains partial, and `integration` was not modified.
- H-A-220 records why U9 is not runnable yet: M1-3 is not frozen, and the formal stage-5 watershed probe depends on completed Inventory migration. Existing package tests remain focused package evidence and are not counted as U9.
- H-A-221 reconciles Pool R3 with M2-4: Pool's checkpoint-free durable rebuild is verified, while checkpoint-tail and physical checkpoint deletion are inapplicable to its current implementation. Whether checkpoint-free replay alone satisfies Pool R3 remains pending interpretation; U5 stays partial.

### M1-3 Morale Owner declaration contract audit (2026-11-28)

- Static review confirms the formal Owner table lists Morale / Formation as stewarded, while A has a code-backed `MoraleRefoldAuthority` and code Resolver. The FactType, Resolver and command declarations exist in the package, but the full L3 Owner declaration and code consumer do not.
- U1 remains partial. The Owner classification/runtime discrepancy and missing declaration contract are recorded for project-owner ruling. No Owner write/deny patterns or invariant grammar were inferred.
- Evidence: `docs/verification/m1-3-owner-declaration-gap-20261128.md`. Static only; no tests ran. `integration` was not modified.

### M1-3 Morale native subdomain Owner declaration (2026-11-29)

- The formal Owner definition allows a stewarded Owner to grow a Resolver-bearing native subdomain. The D8 Morale refold is registered as native; Formation remains stewarded. Required code commits are `f3b3e9c0` and loader activation `639d2173`. `FactTypeRegistry` validates the immutable declaration against package facts, Resolver outputs and commands. Missing declared commands are rejected as `owner_command_missing`.
- Current focused tests returned `236 passed, 6 warnings`; M1-3 selection `49/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all zero differences. Information replay focused tests returned `35 passed, 6 warnings` and `siege_information` returned `28/0/0`.
- Backend full suite returned `10,898 passed, 19 failed, 2 skipped, 2 xfailed`, exit 1. Rerunning the failed nodes with shorter F-drive temporary paths yielded `14 passed, 5 failed`; the remaining failures are missing `tokenizers`, Godot type resolution for `CharacterMotor` and `CharacterEmbodimentAssetRegistry`, the `cold_ready` bound assertion, and malformed `GIT_CONFIG_VALUE_0` in the recovery probe. Evidence: `docs/verification/m1-3-morale-owner-declaration-20261129.md`; raw output under `F:/paralls-verification/thread-a/m1-3-owner-declaration-command-missing-*`, `m1-3-owner-declaration-command-missing-selections-20261129-01/`, `m1-3-owner-declaration-current-full-20261129-01/`, `ownerdecl-short-20261129-02/`, and `shrt01/`.
- This increment does not close M1-3. Production scheduling/content, subject-facing Morale reads, external consumers, complete migration probes, production Gate values, live Unreal transport, and complete siege execution remain open or unverified. `integration` was not modified.

### M1-3 Pool reader inventory current-tip recheck (2026-11-28)

- Static inventory now maps eight A-side production reader/consumer paths across Pool, Morale, Facility integrity/layered settlement, impact obligations, Place passability, siege physical input, and the graph projector. Direct test coverage is mapped per reader. Formal Owner definitions classify Morale/Formation and Production/Facility as domain Owners; Pool remains the shared primitive, not an Owner.
- Eight focused reader test files returned `142 passed, 6 warnings` at code/test tip `0b7852fe`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. No runtime or package content changed.
- Evidence: `docs/verification/m1-3-pool-reader-inventory-20261128.md`; raw output under `F:/paralls-verification/thread-a/m1-3-reader-inventory-20261128-01/`. This is complete for the searched A repository paths, static for external services, and does not close U7 or all of U6.

### M1-3 Pool replay receipt consumer check (2026-11-28)

- Test commit `0b7852fe` verifies that Pool maps an unresolvable `committed_event_ids` receipt to `pool_replay_event_missing` and leaves the store snapshot unchanged. Pool U11 is now 34 nodes.
- Pool focused tests returned `20 passed, 2 warnings`; M1-3 Pool selection `34/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m1-3-pool-r2-receipt-consumer-20261128.md`; raw outputs under `F:/paralls-verification/thread-a/m1-3-pool-r2-receipt-consumer-20261128-01/`. This closes the tested Pool consumer R2 path only; M1-3 remains in progress.

### M1-3 Pool checkpoint-free state digest recheck (2026-11-28)

- Test commits `d9f1206a` and `b398cddf` make the Pool rebuild regression compare a canonical public projection state digest after SQLite ledger close/reopen and full event replay. The durable snapshot has no projection checkpoints; this verifies the Pool no-checkpoint branch, not physical deletion of a Pool checkpoint.
- Pool focused tests returned `19 passed, 2 warnings`; M1-3 Pool selection `33/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m1-3-pool-r3-checkpoint-free-20261128.md`; raw outputs under `F:/paralls-verification/thread-a/m1-3-pool-r3-checkpoint-free-20261128-02/`. U5 remains partial because physical checkpoint deletion and other M1-3 consumer paths are not covered. M1-3 remains in progress.

### M3-3 Information replay current-tip recheck (2026-11-28)

- Fetched B Information replay tip `e185cfa8`. Its writer, checkpoint-tail test, and selection are already present in A through `07db5404`, `400d4ff9`, and `0c3173f2`; no B branch merge or duplicate cherry-pick was needed.
- At A tip `66bb9116`, focused tests returned `32 passed, 6 warnings`; Information selection `26/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-information-knowledge-replay-20261127.md`; raw outputs under `F:/paralls-verification/thread-a/information-b-delivery-current-20261128-01/`. M3-3 remains in progress. The next Organization candidate is in a shared fourth-wave ban and was not modified.

### M3-3 Public project execution acknowledgment replay increment (2026-11-28)

- Code commit `a47dacd0` routes acknowledgment retries through `replay_duplicate`; corrupt transaction receipts reject with the existing domain error and no writes. Focused acknowledgment/execution/workshop tests `16 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-public-project-ack-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-public-project-ack-replay-20261128-01/`. Full backend suite was not run. M3-3 remains in progress.

### M3-3 Government public milling notice replay increment (2026-11-28)

- Code commit `5f823c51` routes milling notice retries through `replay_duplicate`; corrupt transaction receipts reject with the existing domain error and no writes. Focused milling/acknowledgement/private follow-on tests `26 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-government-public-milling-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-government-public-milling-replay-20261128-01/`. Full backend suite was not run. M3-3 remains in progress.

### M3-3 Government public workshop notice replay increment (2026-11-28)

- Code commit `e1b520d1` routes public notice retries through `replay_duplicate`; corrupt transaction receipts reject with the existing domain error and no writes. Focused public notice/private follow-on tests `17 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-government-public-notice-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-government-public-notice-replay-20261128-01/`. Full backend suite was not run. M3-3 remains in progress.

### M3-3 Government drought advisory replay increment (2026-11-28)

- Code commit `e2d44b66` routes advisory retries through `replay_duplicate`; corrupt transaction receipts reject with `idempotency_key_reused` and no writes. Focused advisory/assessment/closed-loop tests `13 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-government-drought-advisory-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-government-drought-advisory-replay-20261128-01/`. Full backend suite was not run. M3-3 remains in progress.

### M3-3 Government commercial policy registration replay increment (2026-11-28)

- Code commit `dff05751` routes policy-registration retries through `replay_duplicate`; corrupt transaction receipts reject with `idempotency_key_reused` and no writes. Focused government policy tests `10 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-government-policy-registration-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-government-policy-replay-20261128-01/`. Full backend suite was not run. M3-3 remains in progress.

### M3-3 Organization membership replay integrity increment (2026-11-28)

- Code commit `f1f6b30b` routes Organization admitted membership retries through shared `replay_duplicate`; corrupt receipts retain `ogs_organization_membership_idempotency_reused` and make no writes. Focused tests `25 passed, 3 warnings`; new selection `1/0/0`; frozen five selections 1,169 nodes with zero differences.
- Full backend: `10,836 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. All five failed nodes reproduced on parent `60d206d4` in a targeted comparison. Evidence: `docs/verification/m3-3-organization-membership-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/organization-membership-replay-20261128-01/` through `-04/`.
- M3-3 remains in progress. This increment verifies one Organization custom replay path only.

### Current A-tip verification update (2026-11-27)

- M6-5 focused startup/runtime recheck with explicit F-drive pytest `--basetemp`: `55 passed, 6 warnings`; evidence H-A-130.
- Current A-tip full backend suite at `3e87cadb`: `10,806 passed, 11 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Seven nested harness evidence failures from the long F-drive temp path passed when rerun with a short F-drive temp root (`7 passed`); the remaining four are known dependency/Godot/runtime failures. Full details: H-A-173 and `docs/verification/a-tip-full-backend-20261127.md`. This is not a full-suite pass.
- M6-1 through M6-4 combined offline composition regression: `162 passed, 2 warnings`; evidence H-A-127. Production application activation and deployment dispatch remain unverified.

### M2-2 Morale event-time producer selection follow-up (2026-11-27)

- Code commit `4b2caed1` is now covered by registered U11 selection `docs/verification/selection/m2-2-morale-event-time.json`; frozen-baseline comparison returned `selected=2 problems=0 improvements=0`.
- Evidence: `docs/verification/m2-2-morale-event-time-20261127.md`. M2-2 remains blocked on shared principal/selector semantics, event-to-FactType visibility mapping, and a subject-facing reader.

### M2-2 Morale event-time producer (2026-11-27)

- Morale casualty refold now forwards an optional trusted `event_time` through the Pool adjustment commit. Evidence: `docs/verification/m2-2-morale-event-time-20261127.md` and H-A-121.
- M2-2 remains `阻塞` because the shared principal qualification/selector contract, event-to-FactType visibility mapping, and a subject-facing `read_as` entry point are still absent.

### M2-2 event-time producer inventory (2026-11-27)

- Static search and M6-5 call-path trace found source-time writes only for Information report publication and Morale propagation from an already timed casualty event. Signed physics `physics_tick` has no established mapping to session `world_tick`; Facility and Presence events have no demonstrated authoritative event-time producer. Evidence: `docs/verification/m2-2-event-time-producer-audit-20261127.md`, H-A-143. No tests ran and M2-2 remains blocked.

### M3-3 InvestigationConflictAuthority resolve replay increment (2026-11-28)

- Code commit `0bb4b9e7` routes direct `InvestigationConflictAuthority.resolve` retries through shared `replay_duplicate` and preserves `idempotency_key_reused` zero-write rejection. Focused P5, bakery, action-window and scripted-mystery tests: 39 passed; registered selection `1/0/0`; frozen five selections `1,169/0/0`. Full backend: `10,823 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at parent `1127b431` in a targeted run. Evidence: `docs/verification/m3-3-investigation-conflict-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-investigation-conflict-replay-20261128-01/`. M3-3 remains in progress.

### M3-3 Quest Evidence resolve replay increment (2026-11-28)

- Code commit `9ee8eb23` routes `QuestEvidenceAuthority.resolve` retries through shared `replay_duplicate` and preserves `idempotency_key_reused` zero-write rejection. Focused Quest Evidence/P5 bakery/InvestigationConflict tests: 49 passed; registered selection `1/0/0`; frozen five selections `1,169/0/0`. Full backend: `10,824 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at parent `0bb4b9e7` in a targeted run. Evidence: `docs/verification/m3-3-quest-evidence-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-quest-evidence-replay-20261128-01/`. M3-3 remains in progress.

### M3-3 world-death confirmation replay increment (2026-11-28)

- Code commit `36d589c4` routes `confirm_world_death` retries through `replay_duplicate`, retaining the exact death-decision payload and causal checks. Focused ActionConsequence/LifeState caller/ActionWindow/P5 tests: 55 passed; registered selection `1/0/0`; frozen five selections `1,169/0/0`. Full backend: `10,825 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at parent `335e85be` in a targeted run. Evidence: `docs/verification/m3-3-world-death-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-world-death-replay-20261128-01/`. M3-3 remains in progress.

### M3-3 Stormnight legacy action replay increment (2026-11-28)

- Code commit `20934a37` routes the legacy-compatible `StormnightRealtimeSessionService` action retry through `replay_duplicate`. Focused realtime/action-window/world-death/P5 tests: 56 passed; registered selection `1/0/0`; frozen five selections `1,169/0/0`. Full backend: `10,826 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at direct parent `5e178aeb` in a targeted run. Evidence: `docs/verification/m3-3-stormnight-legacy-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-stormnight-replay-20261128-02/`. M3-3 remains in progress.

### M3-3 shared Owner replay receipt validation increment (2026-11-27)

- Commit `78fa4548`: `replay_duplicate` now validates the durable transaction and all committed event references before returning a duplicate receipt. Credential's local R2 check moved to the shared helper while preserving legacy/current event-type expectations. Focused shared and domain tests: 112 passed; other helper callers: 87 passed. New M3-3 selection `9/0/0`; frozen five selections `1,169` nodes with zero differences. Evidence: `docs/verification/m3-3-shared-owner-replay-validation-20261127.md`, H-A-144. M3-3 remains in progress because replay paths not using this helper still need inventory and validation. Full backend suite not run.

### M3-3 SocialFactAuthority resolve replay increment (2026-11-28)

- Code commit `8b755240` routes direct P5 `resolve` duplicate retries through `replay_duplicate`, preserving the existing `idempotency_key_reused` zero-write contract. Focused tests `22 passed, 2 warnings`; new selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend suite `10,817 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five failed nodes reproduced at parent `f34dd3a6` in a targeted five-node comparison. Evidence: `docs/verification/m3-3-social-resolve-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-social-resolve-20261128-01/`.
- M3-3 remains `进行中`; this closes only the direct `resolve` path. Other direct/custom replay paths remain to inventory and validate.

### M3-3 private follow-on replay increment (2026-11-28)

- Code commit `c48503c1` routes both legacy milling and package-generic workshop private follow-on retries through durable receipt validation. Focused tests `44 passed, 2 warnings`; unit selection `2/0/0`; frozen five selections `1,169/0/0`.
- Full backend suite `10,819 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five failed nodes reproduced at parent `8b755240` in a targeted comparison. Evidence: `docs/verification/m3-3-social-private-follow-on-replay-20261128.md`; raw logs: `F:/paralls-verification/thread-a/m3-3-private-follow-on-20261128-01/`.
- M3-3 remains `进行中`; other direct/custom replay paths still need inventory and validation.

### M3-3 A-owned current-tip audit (2026-11-27)

- At current tip `684b4b1f`, Credential, Ownership, LandRight, Holdings, Pool, and package migration migrated command paths use `replay_duplicate`. The municipal drought assessment certificate remains a special settlement-plan path whose durable digest derives from the full command envelope after advisory/contract admission. It was classified without changing its contract. Focused municipal certificate and shared-helper tests returned `17 passed, 2 warnings`. Evidence: `docs/verification/m3-3-a-owned-current-tip-audit-20261127.md`.
- The municipal certificate retry gap was then closed in `7ba82daf`: the complete command-envelope digest and expected command/transaction/event type are validated through `replay_duplicate`. Focused tests returned `18 passed`; the new selection returned `1/0/0`; frozen five selections returned `1,169/0/0`. Evidence: `docs/verification/m3-3-municipal-certificate-replay-20261127.md`.
- The Morale casualty refold retry gap was closed in `11fd1754`/`2d0ef9c6`: shared replay validation now covers the durable Pool receipt while preserving historical-input retry behavior. Focused tests returned `27 passed`; the new selection returned `1/0/0`; frozen five selections returned `1,169/0/0`. Evidence: `docs/verification/m3-3-morale-refold-replay-20261127.md`.
- Facility layered impact and legacy/signed Presence retry paths now validate durable receipts through `replay_duplicate` in `32373b52`. Focused Facility/Presence/physical-input/M6-5 tests returned `76 passed, 6 warnings`; new selection `4/0/0`; frozen five selections `1,169/0/0`. Evidence: `docs/verification/m3-3-facility-presence-replay-20261127.md`. M3-3 remains in progress because other direct/custom replay paths remain.
- Information siege-report publication now validates its durable report receipt through `replay_duplicate` in `094669f1`, preserving retry at the committed publication tick. Focused Information/M6-5 tests returned `51 passed, 6 warnings`; new selection `1/0/0`; M6-5 Information selection `25/0/0`; frozen five selections `1,169/0/0`. Evidence: `docs/verification/m3-3-information-report-replay-20261127.md`. Knowledge-update and signed physical-input paths remain outside this increment.
- Signed siege physical-input retries now validate the durable receipt through `replay_duplicate` in `81e047e0`. Focused physical-input/Facility/Presence/M6-5 tests returned `77 passed, 6 warnings`; new selection `1/0/0`; M6-5 impact-gate selection `26/0/0`; frozen five selections `1,169/0/0`. Evidence: `docs/verification/m3-3-physical-input-replay-20261127.md`.
- M3-3 remains `进行中`; repository-wide direct/custom paths outside the A-owned migrated set still need inventory and validation.

- 版本 1（2026-11-22）。配套：[AUTONOMY.md](AUTONOMY.md)（自主推进规则与门禁）、[PROTOCOL.md](PROTOCOL.md)、[BOUNDARIES.md](BOUNDARIES.md)。
- 上位文档（文档仓库）：`docs/superpowers/specs/2026-11-22-architecture-v2-migration-spec.md`（成功标准 1–11、单元 DoD U1–U10）、`docs/superpowers/plans/2026-11-22-architecture-v2-migration.md`（里程碑 M0–M8）。
- **本文件是"现在在做什么"的唯一权威。** 状态只在这里更新；线程每完成一个单元或换任务，改本文件对应行，不要只在对话里说。
- 状态取值：`待开工` / `进行中` / `待门禁` / `已合并` / `阻塞`。
- "标准"列指本任务服务的成功标准编号（规格第三节）。

## 一、当前里程碑

线程 A 已提交 M0.5、M1-1、Pool、共享提交构造与快照读取、部分规则包内容校验和 L5 声明编译。M5-3 deployment contract/startup archive wiring 已提交，listener 查询修复提交 `4d366b9e` 后，冻结 shared-replay 990 节点为零差异（H-A-081）。Pool 与 M6-5 后续均未进入 `origin/integration`。生产部署、生产执行与域级 U1–U11 仍有缺项，具体状态见任务表及各单元证据。线程 B 的进度以其交付的账本更新为准。

## 二、任务表

| 任务 | 归属 | 状态 | 产出 | 阻塞 / 放行条件 | 标准 |
|---|---|---|---|---|---|
| M0-1 runtime→Owner 映射（含 Combat 落点、Contract 事实清单） | B | 待门禁 | `docs/verification/m0-inventory-20261122/m0-1-runtime-owner-map.md` | 提交 `a7a66301`；只读，未跑测试 | 1、2 |
| M0-2 共享机制采用表 | B | 待门禁 | 同目录 `m0-2-mechanism-adoption.md` | 提交 `a7a66301` | 3 |
| M0-3 第二真相复核 | B | 待门禁 | 同目录 `m0-3-second-truth.md` | 提交 `a7a66301` | 11 |
| M0-4 读取方静态图 | B | 待门禁 | 同目录 `m0-4-readers.md` | 提交 `a7a66301`；993 调用 / 115 文件 | 4 |
| M0-5 Command 信封抽查 | B | 待门禁 | 同目录 `m0-5-command-envelope.md` | 提交 `a7a66301` | 1 |
| M0-6 波次表 | B | 待门禁 | 同目录 `m0-6-waves.md` | 提交 `a7a66301`、`c4a53e75`；静态输入，未验证 | 全部 |
| **M0.5 Owner 登记名单扩展** | A | 待门禁 | 规范短名名单 + validator 测试 + `docs/verification/m0.5-owner-registry-20261122.md` | 提交 `4b876f3d4dd92deba72aa2b49685fa4c39920ce2`；允许名单不表示 Owner 已实现 v2 声明 | 1、2 |
| M1-1 Bond 分片提交 | A | 进行中 | 历史 Bond/Credential 分片及已有 U4/U5 证据；新增 Ownership EventSchema factory 提交 `794a83a0f91ca07a224e5ade53cdecdcc241360c`；证据 `docs/verification/m1-1-ownership-event-schema-factory-20261208.md` 与 `docs/verification/m1-1-ownership-declaration-gap-20261208.md`；U11 `m1-1-bond-expiry.json` | 精确提交 detached 验证 `17 passed, 1 warning`；冻结 Ownership/shared-replay 选集 `24/990` 均零差异。U3 的 factory 登记与域映射有界验证。U1/U2/U7/U8、实际图投影投递、M1-1 全单元验收仍未完成；全量 backend 与 Harness all 未运行 | 3 |
| M1-2 Holdings 原语 | A | 阻塞 | Holdings runtime、v1 事件投影、FactType primitive 接受、checkpoint_at 前缀/后缀回放、按 item sum 聚合；`docs/verification/m1-2-holdings-runtime-20261125.md` 与 24 节点登记选集 | 当前 A tip `5d1b90954036591d738ecc6e21e53dd09217ef59` 的定向测试 `24 passed, 2 warnings`；Holdings/Ownership/shared-replay 冻结选集为 `24/24/990`，均 `problems=0 improvements=0`。最新证据 `docs/verification/m1-2-holdings-current-tip-20261202-5d1b9095.md`。生产迁移需将现有 Inventory 命令消费接到 Holdings/Pool FactType，但 `inventory_runtime.py` 是 A/B 共同边界，故集成仍暂停。Resolver 消费、生产规则包、M1-2 全部 U1–U11、全量 backend 与 Harness all 未验证 | 3 |
| M1-3 Pool 原语 | A | 进行中 | Pool runtime `e6cb728c`、`022f1772`；Stormnight schema factory `39ecc2bb`；casualty refold `84d12a87`；Morale D8 窄规则包/装配增量 `f76089a4`；Pool P-3 图投影回归 `2cbe48d5`；Pool checkpoint 的 Morale casualty refold consumer `6c2fca9617156276abca29a32fa58084b0982398`；[Morale 规则包证据](../verification/m1-3-morale-rulepack-20261128.md)；[Pool 读取方盘点](../verification/m1-3-pool-reader-inventory-20261129.md)；[Pool checkpoint consumer 证据](../verification/m1-3-pool-checkpoint-consumer-20261208.md)；[Pool R3 适用性复核](../verification/m1-3-pool-r3-checkpoint-applicability-20261129.md)；[当前 tip R3 复验](../verification/m1-3-pool-r3-current-tip-20261129.md)；[A-tip 复验](../verification/m1-3-current-tip-recheck-20261201-554fae85.md)；[当前 tip Pool 选择复验](../verification/m1-3-pool-current-tip-20261204-a526136f.md)；[正式规格静态审计](../verification/m1-3-pool-spec-audit-20261124.md)；[U10 回退证据](../verification/m1-3-pool-u10-rollback-a-20261208.md)；[Gate 内容验证](../verification/m6-5-gate-content-a-current-tip-20261208.md)；[当前生产调度边界审计](../verification/m1-3-production-scheduler-boundary-current-audit-20261208.md)；当前调用与内容审计见 H-A-074、H-A-204、H-A-205、H-A-206、H-A-207 | Exact commit `6c2fca9617156276abca29a32fa58084b0982398` focused Morale refold + Pool checkpoint tests `19 passed, 1 warning`; checkpoint selection `18/0/0`. Evidence and exact-commit raw paths are in `m1-3-pool-checkpoint-consumer-20261208.md`. Older A-tip Pool selection `a526136f` is historical and does not describe this commit. Pool/Morale/Facility/Impact/Place/physical-input readers have bounded A-side evidence, but a general Pool subject-facing reader, complete U7, external consumer completeness, frozen migration probe, full backend and Harness all remain open. Production temporal integration still depends on M1-5 Process tick policy, scheduler ownership/dispatch, durable process instances, package migration and Pool settlement. The approved Gate profile is now verified through M6-5 package loading at 100/40/45 with impact -20, while the package uses `integration: none`; it does not supply a continuous-rate model. H-A-622 verifies U10 rollback only for Pool implementation/test paths. Static searches at current code tip found only the Pool `integrate` method definition, no production caller, no non-zero Pool rate, and no production caller for `temporal_process_work` (H-A-624). | 3 |
| M1-4 Place 原语 | A | 待决 | 静态合同审计 `docs/verification/m1-4-place-contract-audit-20261127.md`；当前仅有 Presence 通行性路径 | 需要空间注册表、通用 Place Owner/权限、持久事件字段及生产读写合同。不得复用 Presence 作为通用 Place 权威 | 3 |
| M1-5 Process 归并 | A | 进行中 | Process 首片 `c7b1d69f`，48 项定向测试；生命周期纯投影器与定向证据：`docs/verification/m1-5-process-contract-discovery-20261202.md`；tick identity 修复 `d81a339c`，证据 `docs/verification/m1-5-process-tick-identity-20261204-d81a339c.md`；生产启动重试输入身份 `docs/verification/m1-5-production-start-input-replay-20261205.md`；新路径范围通知见 `comms/2026-12-02-thread-a.md` 与 `comms/2026-12-05-thread-a.md` | 在共享 selector 中新增 `work_ref` tick 与 `due_time.step_index` 相等约束。定向 Process/Status/Ecology `82 passed, 2 warnings`；新增 temporal 选集 `10/0/0`；生产启动输入重试定向 `107 passed, 2 warnings`，Production Process adapter 选集 `39/0/0`，冻结五组 `24/12/87/56/990` 零差异。用户确认 Process 生命周期事件由启动它的领域 Owner 写入自己的流。M1-5 总体仍缺权威 tick namespace、scheduler ownership/dispatch、catch-up/pause/handoff、版本化 exit inputs、durable temporal instance、package migration、Pool settlement 和首批三个域迁移。Production @2 已接领域 lifecycle writer，时序候选现在遵从重放得到的 next_tick（76a81735，见 H-A-450）。生产时序调度尚未接线，不把 `SimulationClock` 或 `PopulationDriver.current_tick` 提升为统一 Process runtime。全 backend 与 Harness all 未在本增量运行 | 3 |
| M2-1 读取边界清单更新 | A | 待门禁 | Ownership / Credential、Holdings / Pool、M6-5 Information / Morale / Presence / impact Pipeline、SocialDelivery，以及 Organization qualification、Facility/Presence source 当前调用静态分类见 `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`；H-A-074、H-A-086、H-A-109、H-A-116、H-A-170、H-A-174、H-A-177、H-A-276、H-A-313 | Information recipient-private、Morale 和 Presence 已有 GameplayReadAs 正向主体 reader。Morale 生产 spawn/TCP 见 `58fb5ff2`，Presence 生产 spawn/source/time/schema 见当日独立证据。Organization qualification 与 Facility/Presence source 已有 Owner writer、EventSchema、历史回放和内部 settlement/recovery 读者。其他 projection/view_for 路径属于 B/共同边界/未分配范围，未越界修改。M2-2 的通用 selector/visibility、legacy attribution 和 U7 仍未完成 | 4 |
| M2-2 `read_as` | A | 进行中，Morale/Presence 生产 spawn/TCP 已验证 | Morale acceptance `58fb5ff2` and Presence acceptance `695ca21b` with separate evidence `docs/verification/m2-2-morale-production-tcp-a-20261207.md` and `docs/verification/m2-2-presence-production-tcp-a-20261207.md` | Presence 七文件 `118 passed, 14 warnings`；133 登记选集共 887 次节点执行，problems=0/improvements=0；冻结五组 `24/12/87/56/990` 全部零差异。两条 TCP 路径覆盖真实生产子进程、session binding 和持久重开。R-B-002/R-B-003 已解除。Presence 推进世界时钟的生产 TCP 历史资格矩阵已由 61ed5c8e 验证，定向 121 passed、26 warnings，133 登记集/893 次执行及冻结五组零差异，见 H-A-556。完整 U7/U9 仍待验证。当前全量/Harness 未重跑，H-A-552 失败记录保留 | 4 |
| M2-3 known_time 推广 | A/B | 进行中 | 来源发现 ef2ca8bd + 必需修复 a2e7c8c0，H-A-559；精确 Morale source_revision b403ada9，H-A-560；来源 API 恢复验收 7d60bf76，H-A-561；61 passed、135 登记集/917 次节点执行与冻结五组零差异 | A 来源能力与恢复验收待门禁。B 主体传播筛选待接入。生产发布触发/收件人配置和 Presence 观察依据仍待补 | 4 |
| M2-4 投影增量推进 | A | 待门禁 | 现有 `GameplayProjectionReplay` / `GameplayProjectionStartup`；证据 `docs/verification/m2-4-projection-incremental-20261123.md` | replay/startup 定向 15 passed；cursor、stream 连续性、失败关闭与 checkpoint-free rebuild 有测试；未修改共享 replay 源码。缓存性能方案已由共享 Owner 文档改列 M3-2 `StoreReadSnapshot` | 7 |
| M2-5 B4 前置设计 | A | 待门禁 | `docs/verification/g2-visibility-budget/b4-handoff-design-20261122.md` | 当前调用链与事务接口已静态核对。实施须负责人确认。 | 4 |
| M2-6 首条生产流受 epoch 保护 | A | 阻塞 | 实现 + 证据 | 待负责人选流并确定存储核心变更边界，见 H-A-008 | 4 |
| M3-1 `OwnerCommitBuilder` | A | 待门禁 | `docs/verification/m3-1-owner-commit-builder-current-tip-20261205-b45d37a4.md`; regression isolation/fix `docs/verification/m3-1-production-reopen-regression-20261205.md`; U1–U10 applicability audit `docs/verification/m3-1-owner-commit-builder-u1-u10-audit-20261206.md` | Fixed exact durable retry comparison by serializing `reservation_refs` in the same list form persisted by JSON. Focused suite `202 passed, 2 warnings`; M3-1 selection `7/0/0`; all 132 registered manifests (852 occurrences) and frozen five selections `24/12/87/56/990` returned zero problems/improvements. U1–U10 applicability is now documented. Full backend remains `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit 1. | Harness `all`, deployment, live Unreal transport and complete siege remain unrun. U5/U6 are partial at shared-mechanism level; domain U1–U11 remain per-unit. M3-1 remains `待门禁` | 3 |
| M3-2 `StoreReadSnapshot` 推广 | A | 定向已验证，U9 阻塞 | 早期 Credential/LandRight `7c24d136`；本轮 Ownership `bc13e207`，`docs/verification/m3-2-ownership-snapshot-a-20261207.md`，H-A-564 | 本轮定向 38 passed，136 登记选集及冻结五组零差异。全量 11201 passed / 19 failed。14 项长临时路径失败短路径通过，另五项父提交复现。Harness docs 失败，后续 profile 未执行。完整推广和 U9 未完成 | 3 |
| M3-3 R2 推广 | A/B | 进行中 | Shared `replay_duplicate` R2 validation and static audit, H-A-144/H-A-146; municipal certificate `7ba82daf`; Morale `2d0ef9c6`; Facility/Presence `32373b52`; signed input `81e047e0`; current Presence Facility-source receipt path `7d520f11` / H-A-249; Information report `094669f1`; Information knowledge `33a1c38a`; SocialDelivery `aeb339a3`; SocialFactAuthority public-milling acknowledgment `93aa1127`, completed-handshake history `f431c896`, direct `resolve` `8b755240`, private follow-on `c48503c1`, scripted mystery phase/outcome replay `8e6d70df`, action-window replay `4409b6fe`, InvestigationConflictAuthority direct `resolve` `0bb4b9e7`, QuestEvidenceAuthority direct `resolve` `9ee8eb23`, world-death confirmation `36d589c4`, Stormnight legacy action `20934a37`, Frost due-finish receipt validation `4be76d4a` / H-A-385, maintenance-state receipt validation `ef5bb71c` / H-A-386, maintenance obligation open receipt validation `534024b2` / H-A-387; current evidence `docs/verification/m3-3-presence-facility-source-receipt-20261129.md` and P5 audit `docs/verification/m3-3-p5-replay-path-audit-20261128.md` | Current Facility/Presence/physical-input/M6-5/Place tests `81 passed, 6 warnings`; facility/presence and physical-input selections `5/0/0`, `1/0/0`; frozen five `24/12/87/56/990`, all zero differences. The previous full backend result at `10,826 passed, 5 failed, 2 skipped, 2 xfailed` belongs to an earlier code tip and is not current-tip evidence. M3-3 remains in progress; shared, B/other-domain and remaining repository-wide direct/custom replay paths remain outside the current audit. | 7 |
| M3-4 `pinned_revisions` 校验 | A | 阻塞 | — | S-4 未决 | 3 |
| M4 第 1 波其余域 | 未定 | 待开工 | 每域一份设计与证据 | 待 M0-6 | 1–11 |
| M4 第 2 波 | 未定 | 待开工 | 同上 | 待 M0-6 | 1–11 |
| M4 第 3 波（含 debt） | 未定 | 待开工 | 同上 | debt 归属 Economy/Market，枢纽 | 1–11 |
| M4 第 4 波（枢纽） | 未定 | 待开工 | 同上 | 前序波次回归证据 | 1–11 |
| M5 规则包完整化 | A | 进行中 | M5-1 已接入 6 种离线声明，最新 `eebd34e5`。M5-2 父包叠层与哈希 `4747acaf`。M5-3 控制面事件/authority/archive hash-pin/global-sequence replay 实现 `aa871168`，可信 archive bootstrap API `2a5d6640`；世界级 M6-5 package consumer 接线 `29492189`，部署合同与启动 archive wiring 提交 `45480fb2`，exact-tip 定向 71 passed，证据 `docs/verification/m5-3-startup-contract-20261126.md`。项目负责人确认 `pack.migrated` 属平台控制面事件，不新增玩法 Owner；当前 tip migration 定向 21 passed 见 H-A-087。listener 查询修复 `4d366b9e` 后 shared-replay `990/0/0`（H-A-081）。M5-5 已提交 `facttype_refold_missing`、`facttype_scope_missing`、`primitive_missing`、`pack_defines_primitive`、`primitive_unknown`、`primitive_count_exceeded` 结构保证、FactType ID naming limits、`facttype_process_kind_invalid`、`event_schema_ref` 注册解析和 Resolver 确定性策略（`14f4fbd7`）；当前 tip M5-5 登记选择 `22` 节点零差异见 `../verification/a-current-tip-g5-20261126.md`，`temporal_effects` 正式合同审计见 `../verification/m5-5-temporal-effects-contract-audit-20261126.md`。M5-3/M6-5/Morale/Presence/Information 当前 tip 定向组合 `128 passed, 6 warnings`（H-A-120）。全量 at `7ab4d72e` collected 10,745, exited 1 with 23 failures; see H-A-097. | M5-3 runtime、bootstrap API、显式 M6-5 consumer 和可选部署合同已验证；冻结 shared-replay 990 节点在 `4d366b9e` 为零差异。真实服务器仍需提供四项环境输入，可信外部 manifest 来源、跨语言 hash canonicalization、生产启动和 UE transport 未验证。M5-5 仍在进行中；Credential 历史 schema 符号保留；M1-2 生产接线仍受共同 `inventory_runtime.py` 边界阻塞。`temporal_effects` 缺条目字段、引用空间、校验规则/拒绝码和消费者合同，生产命令注册及 package-version 写边界仍未完成，详见 H-A-079。Gate 首版内容已由负责人批准并版本化为 Facility `1.0.1`（H-A-504/H-A-505）；integration/deployment 激活仍未验证。详见 H-A-066、H-A-068、H-A-069、H-A-076、H-A-077、H-A-078、H-A-079、H-A-081、H-A-087、H-A-097、H-A-120 | 5 |
| M6 L5 引擎 | A | 进行中 | M6-1 reaction dispatch `dabb7f4e`、精确输出校验 `90af2255`、Place machine 输出兼容 `4023c182`；声明加载 `6e7da420`；M6-5 main startup 注册、三个 trusted output、Morale/Presence/Information handlers、规则包/condition 装配、signed input recovery 及基于 durable receipts 的 obligation metadata 投影已实现，证据见 `docs/verification/m6-5-production-assembly-audit-20261126.md` 与 H-A-091；原始四流 `input_revision_vector` 可从 signed input 的 event-sequence snapshot 重建并 durable replay，提交 `4cf77e5d`，证据见 `docs/verification/m6-5-shared-pipeline-input-vector-20261126.md`；M6-5 versioned Pipeline declaration/consumer 和 Resolver handler 接线在当前工作区验证，见 `docs/verification/m6-5-impact-gate-pipeline-20261127.md`、H-A-115 | Gate 首版内容已由负责人批准并版本化为 Facility `1.0.1`，数值见 H-A-504；integration/deployment 激活仍未验证。`deadline_world_tick` 保持 unknown。无生产部署、UE 实机传输或完整 siege run 证据；全量 backend suite 未运行 | 6 |
| M6-1 Reaction 离线校验 | A | 待门禁 | `40df5929`、`7b0d69bf`；[证据](../verification/m6-1-reaction-20261123.md) | 定向 113 passed，17 组选集 1,268 节点零差异。全量 31 failed，其中 7 项额外路径错误在同 SHA 短路径复跑通过。异步触发前置见 H-A-011 | 6 |
| M6-2 Pipeline 声明与输入绑定 | A | 待门禁 | `abfe1443`；[证据](../verification/m6-2-pipeline-20261123.md) | 定向 121 passed，18 组选集 1,276 节点零差异。全量 24 个既有失败。生产前置见 H-A-012 | 6 |
| M6-3 Workflow 声明校验 | A | 待门禁 | `9eb80fe9`；[证据](../verification/m6-3-workflow-declarations-20261123.md) | 定向 129 passed，19 组选集 1,284 节点零差异。全量 10,530 passed、24 个既有失败，退出 1。生产重建需要可查询的步骤命令、回执及义务证据，见 H-A-013 | 6 |
| M6-4 Play pattern 声明与包加载 | A | 待门禁 | 编译器 `b7bb3605`，正常包加载 `6e7da420`；[加载证据](../verification/m6-composition-pack-loading-20261123.md) | 定向 133 passed，19 组选集 1,288 节点零差异。全量 10,534 passed、24 个既有失败、2 skipped、2 xfailed，退出 1，相对 `9eb80fe9` 无新增失败。应用注册与激活未做 | 6 |
| M6-5 守城 Demo 最小集 | A | 进行中 | H-A-020；Organization roster 9cb0cbd5、Facility integrity 34d7e734、Morale 7ff3a3cb、Presence d7ae1d38、L5/dispatcher 4506d907、signed input/recovery 6cf4ea86/102e4380、Information report 0fd74b4c/f442c1f9/3fe50ca5；layered Gate a9f5385a + Presence-v2 obligation settlement e246f2c0；formal obligation metadata projection H-A-091；shared input vector snapshot projection `4cf77e5d` / H-A-113；Place schema reference H-A-114；versioned `impact_gate` declaration and production Resolver consumer H-A-115；approved versioned `gate-03` content commit `9a97a728`, package versions `county_siege_facility@1.0.1` + `county_siege_morale_presence@1.0.3`, see H-A-463 and `../verification/m6-5-versioned-gate-content-20261204.md` | A implementation: focused 265 passed; 130 registered selections / 817 nodes and frozen 1,169-node five groups zero differences after correcting a stale test ID. Full backend exited 1 with five failures; Harness `all` stopped in docs. This versioned content slice is ready for normal branch gate review. M6-5 remains in progress: deployment target, live Unreal transport, complete siege flow, full backend zero-failure acceptance, and Architecture v2 acceptance are not established. | 6 |
| M7 第二真相收口 | A/B | 阻塞 | — | S-2、S-3 未决 | 11 |
| M8 综合验收 | 负责人 | 待开工 | 逐条对照 | 全部里程碑完成 | 1–11 |

### M3-1 current-tip evidence correction | 2026-12-08

- Current A tip is `27e3b3887fb93897303a3d66fa0c18072390b3b3`.
- Focused exact-tip result is `7 passed, 2 warnings`. Registered M3-1 selection is `selected=7 problems=0 improvements=0`.
- The prior `59 passed` value had no matching raw log in its named evidence directory and is superseded by `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208.md`.
- M3-1 remains `待门禁`. This correction does not change U7/U9, full backend, Harness all, deployment, live Unreal or complete siege status.

### M3-3 cross-owner replay finding (2026-11-28)

- H-A-194 records a reproducible corrupt-receipt acceptance in B-owned `contract_runtime.py`, limited to public-milling fulfillment. A did not modify the file. The finding is handed to the owning thread; M3-3 remains in progress. Evidence: `docs/verification/m3-3-contract-fulfillment-replay-audit-20261128.md` and the raw reproduction under `F:/paralls-verification/thread-a/m3-3-contract-r2-static-repro-20261128-01/`.
- H-A-219 adds a static candidate in `government_treasury_runtime.py`: its duplicate path returns `get_by_idempotency` after digest comparison without shared transaction/event-reference validation. No damaged receipt was injected. The file has no current A/B owner in `BOUNDARIES.md`; assign domain ownership before changing it. This is not yet a reproduced R2 failure.

### M6-5 production Gate numeric inputs (2026-11-28)

- H-A-195 confirms the formal demo does not supply production numbers. Existing test values are not authoritative. The deployment/gameplay authority must provide a versioned target-world Gate profile before production deployment and live siege verification. Evidence: `docs/verification/m6-5-production-gate-profile-source-audit-20261128.md`.

### M5-3 package migration current-tip revalidation (2026-11-28)

- At code tip `4cf42fa3` (documentation HEAD `d24c303e`), package migration/schema/startup/RulePack focused tests returned `213 passed, 6 warnings`; M5-3 selection `23/0/0`; frozen Ownership/shared-replay `24/0/0` and `990/0/0`. Evidence: `docs/verification/m5-3-startup-contract-20261126.md`; raw output: `F:/paralls-verification/thread-a/m5-3-current-tip-recheck-20261128-01/` and selection outputs under `F:/paralls-verification/thread-a/m3-1-four-owner-current-20261128-01/`. Production manifest trust, target-world invocation, Gate values, cross-language hash contract, deployment startup and UE transport remain unverified.

### M1-1 Bond formal delta (2026-11-28)

- H-A-196 records the formal closed-attribute-set discrepancy and the missing production world-clock caller for durable `bond.expired` events. The task-card-approved behavior remains in code; M1-1 stays `待门禁` pending specification reconciliation and an owned scheduler/Process path. Evidence: `docs/verification/m1-1-bond-formal-delta-audit-20261128.md`.

### M5-5 FactType primitive-field increment (2026-11-26)

- 本增量证据：`docs/verification/m5-5-facttype-primitives-20261126.md`。在 exact tip `30c4bf50` 定向 136 passed；M5-5 selection 38/0/0；冻结 ownership/modifier/equipment/inventory/shared-replay 选择分别 24/0/0、12/0/0、87/0/0、56/0/0、990/0/0。
- 合并工作区全量在 `1be69ba3` collected 10,759，exit 1：10,693 passed、62 failed、2 skipped、2 xfailed。失败尚未逐项对照 parent 基线，保持未分类。M5-5 仍进行中。

### M5-5 failure triage follow-up (2026-11-26)

- `955fd258` aligns the M1-2 Holdings test fixtures with the required FactType identity and primitive-field rejection contract. Focused validator/registry/Holdings tests: `139 passed`; M5-5 selection: `38/0/0`.
- The prior 62 full-suite failure node IDs now return `57 passed, 5 failed`; those five node IDs reproduce at parent `9cee2f25`. This is a sampled parent comparison, not full-suite or frozen G0 baseline evidence. Full backend suite at exact tip `955fd258` remains unrun. Details: `docs/verification/m5-5-facttype-primitives-20261126.md` and H-A-106.

### M5-5 exact-tip backend regression follow-up (2026-11-26)

- Backend suite at `8febee38`, scoped to `backend/tests`: `10,750 passed, 7 failed, 2 skipped, 2 xfailed`, exit 1. Three failures match frozen G0; `cold_ready` is the known out-of-scope H-A-098 failure; recovery-measurement reproduces at parent `c0f85969`; two repeated-profile variants conflict with the existing `D:\cl-laya` backend on Port 8000. No new M5-5 failure was identified.
- Raw output: `F:/paralls-verification/thread-a/m5-5-current-tip-backend-full-20261126-01/full.log`. Full suite is not a zero-failure pass. M5-5 remains in progress.

### M5-5 rule-catalog current-tip correction (2026-11-26)

- At A tip `27c2aaa0`, resolution-order uniqueness/density and all four FactType identity values have regression coverage; the earlier H-A-099 statement that direct ordering assertions were absent is superseded by H-A-101/H-A-102. Current-tip validator/registry tests: `136 passed, 2 warnings in 3.32s`; evidence is `docs/verification/m5-5-rule-catalog-coverage-20261126.md` and raw output is `F:/paralls-verification/thread-a/m5-5-rule-catalog-current-tip-20261126-01/focused.log`.
- M5-5 remains in progress. Formal Owner declaration fields exist, but code has no machine-readable declaration registry/compiler or complete code-consumable declaration set. Invariant expressions lack a complete grammar; Resolver purity lacks a consumed capability/side-effect attestation. Impact-profile cycles are not expressible in the flat format, and `temporal_effects` still lacks its entry/consumer/persistence contract. Clarified in H-A-110 and `docs/verification/m5-5-rule-catalog-coverage-20261126.md`.

### M5-5 temporal_effects static package declaration increment (2026-11-28)

- A added offline `temporal_effects` loading and validates references to registered temporal-process and Pool FactTypes. Three new tests, all 140 validator tests, the 38-node M5-5 selection, the new 3-node selection, and frozen five selections (1,169 nodes) returned zero differences. Evidence: `docs/verification/m5-5-temporal-effects-20261128.md`; raw output: `F:/paralls-verification/thread-a/m5-5-temporal-effects-20261128-01/`.
- The entry shape is provisional. Tick and exit-condition namespaces remain unresolved. No scheduler, persisted process instance, package migration contract, or Pool settlement consumer was implemented. M5-5 remains in progress; full backend suite was not run.

### M5-5 process_kind enum validation increment (2026-11-28)

- FactType registration now accepts explicit `process_kind` values `temporal` and `stepwise` only on the `process` primitive. Three invalid-value tests, 169 registry/validator tests, the 38-node M5-5 selection, a new 3-node selection, and frozen five selections (1,169 nodes) returned zero differences. Evidence: `docs/verification/m5-5-process-kind-20261128.md`; raw output: `F:/paralls-verification/thread-a/m5-5-process-kind-20261128-01/`.
- This closes only the `process_kind` value-validation gap. M5-5 remains in progress; full backend suite was not run.

## 三、待决（负责人需表态）

### M6-5 最新进展（2026-11-24）

- A 已提交并独立验证三片。signed physical evidence `22bf0615` + replay decoder `6cf4ea86`，Owner consumers 和 HTTP Gateway `43490816` + Presence route assertion `da7d9a1b`，可选 gate content config `55161d47`。各片定向与冻结选集结果见 `docs/verification/m6-5-siege-physical-inputs-plan-20261124.md`。
- `SIEGE_FACILITY_GATE_PROFILES_JSON` 已接入生产启动。未提供权威配置时仍保持 `not_configured`，不采用测试值写完整度事实。Presence 缺可信证据仍 unknown 且零写入。
- 当前 HTTP handler 在有效签名 evidence 入库后直接调用 Facility Owner。正式 `impact_gate` 的耐久 obligation executor 尚未接入现有 L5 生产路径。因此 M6-5 仍未端到端完成；全量未运行，shared-replay 每片各有两项 Port 8000 外部服务失败。
- Information report source delivered in A commits `0fd74b4c`, `f442c1f9`, and `3fe50ca5`. Exact-tip focused tests: 199 passed, 6 warnings; the Information report selection: 25 selected, 0 problems, 0 improvements. The merged-worktree full suite had 10,603 passed, 21 failed, 2 skipped, 2 xfailed, exit 1. Failures were not rerun on the parent SHA, so they are not classified as baseline failures. Details: `docs/verification/m6-5-information-report-source-20261124.md`.

### M6-5 本地 Gate 配置 follow-up（2026-11-25）

- A worktree 根 `.env` 配置了 `gate-03`，三层耐久各为 0–100、初始 100；完整度破口进出阈值为 40/45；攻城槌输入为 -20。该文件被 Git 忽略，配置目前只作用于 A worktree。
- 配置运行探针 14 次签名输入后，门扇和门闩耐久为 0，完整度为 20，产生一次 breach-enter；没有自动写 Place。定向 184 passed, 6 warnings，M6-5 选集 21 节点零差异。原始输出与边界见 `docs/verification/m6-5-impact-gate-layered-execution-20261124.md`。
- 这不是服务器部署值，也没有完成 UE 实机传输或完整 siege playthrough。M6-5 仍进行中。

| 编号 | 事项 | 影响 | 状态 |
|---|---|---|---|
| S-2 | B0 六字段的 Owner 归属 | M7；涉及 B0 的域迁移 | 未决，等 M0-3 事实 |
| S-3 | 司命 Heavenly Graph 保留或砍 | M7 | 未决，等 M0-3 事实 |
| S-4 | `pinned_revisions` 补校验是否算行为改变 | M3-4 | 未决 |
| S-1 | Combat 分类 | M4 波次、M0-1 | 未决，等 M0-1 |
| S-7 | 11-09 的逐域探针并入成功标准 8 | 验收口径 | 未决 |
| — | 谁做 M4 各波（A 或 B 或轮换） | 全部域迁移 | 未决，等 M0-6 |
| — | M2-6 选哪条生产流受 epoch 保护 | L0 强制 | 未决 |
| M5-3 | `pack.migrated` 的 authority 分类及初始包版本/归档/replay 接线 | M5 L4 | 平台控制事件分类已决定；运行切片 `aa871168`、目录/hash bootstrap API `2a5d6640`；`main.py` 启动合同与 archive consumer 已在 `45480fb2` 接入。A tip `3d81875f` 当前验证：定向 `223 passed, 6 warnings`；M5-3/Ownership/Modifier/Equipment/Inventory/shared-replay 选择 `23/24/12/87/56/990` 均零差异，见 H-A-267 与 `docs/verification/m5-3-current-tip-20261129.md`。历史多次迁移回放修复 `c9a22c53` 的证据见 H-A-095/H-A-096。仍需部署侧提供真实 world 上下文、初始 pin、archive 目录和可信 hash，并完成生产启动与历史 replay |

## 四、更新规则

- 线程开工某任务：状态改 `进行中`，填单元名。
- 单元完成且自测通过：改 `待门禁`，填提交 SHA。
- 合并后：改 `已合并`，填合并 SHA 与标签。
- 遇到 AUTONOMY §二"必须停"的项：状态改 `阻塞`，并在对应行写清卡在哪，同时在 `handoff.md` 记一条。
- 本文件由两个线程共同追加/修改；同一行同一时间只有一个线程在改。


### M6-5 本地 Gate→Presence obligation follow-up（2026-11-25）

- 已在配置探针的 14 次签名 Gate impact 后提交签名 Presence assessment。输出确认 `breach_events=1`、完整度保持 20、`place_commits=1`、`passability=passable`、`latest_impact_obligation=settled`。原始日志在 `F:/paralls-verification/thread-a/m6-5-gate-presence-obligation-20261125-01/runtime.log`。这是本地运行时闭环，未覆盖 UE 实机传输、生产部署或完整 siege playthrough。

### M6-5 tracked Gate profile follow-up（2026-11-26）

- 已将本地验证过的 `gate-03` integrity/durability 初始值、阈值与 battering-ram delta 写入跟踪的根 `.env.example`。配置 JSON 通过 `FacilityGateProfileSettings` 验证；A worktree 定向配置/runtime 测试 `52 passed, 6 warnings`，原始输出 `F:/paralls-verification/thread-a/m6-5-gate-profile-template-20261126-02/pytest.log`。应用启动通过 `SIEGE_FACILITY_GATE_PROFILES_JSON` 消费该配置。仓库没有生产部署清单或服务器目标，故不声称生产实例已加载。M6-5 保持进行中。

### M5-3 shared-replay revalidation（2026-11-26）

- 当前 A 代码状态下 frozen shared-replay `selected=990 problems=0 improvements=0`。停滞节点单独通过。根因为 `common._find_listener_pid` 的 PowerShell listener 查询挂起；独立 `netstat` 确认端口 8000 无监听后，通过 F 盘临时 shim 完成完整比较，没有停止外部进程。原始输出在 `F:/paralls-verification/thread-a/m5-3-shared-replay-complete-20261126-01/shared-replay/`。M5-3 的部署 manifest 与 package startup wiring 仍未完成。

### M5-3 shared-replay current-tip attempt（2026-11-26）

- At `bd02be3c`, the frozen 990-node comparison completed 10 of 25 batches, then stopped in batch 0010 at `test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]`. The run has no aggregate result and is incomplete. Evidence: `docs/verification/m5-3-shared-replay-current-tip-20261126.md`; raw output: `F:/paralls-verification/thread-a/m5-3-shared-replay-exact-tip-20261126-02/`.
- This partial attempt was superseded by the completed exact-code comparison at `4d366b9e`, recorded in H-A-081.

### M6-5 versioned Gate profile contract（2026-11-26）

- Commit `d693686b` adds compatible `schema_version=1` parsing and rejects invalid or unknown Gate profile fields. Focused tests returned `71 passed, 6 warnings`; the 19-node registered selection returned `problems=0 improvements=0`.
- The backend full-suite attempt was interrupted at about 31% after roughly 40 minutes. The first failure was reproduced on parent `6d31a831` as the same missing-`tokenizers` baseline failure; the second marker remains unclassified. Evidence: `docs/verification/m6-5-gate-profile-contract-20261126.md`.
- Follow-up triage located the second marker at node 2308, `test_task45_headless_probe_observes_shared_path_and_contact_contract`. It fails with the same Godot `CharacterMotor` parse errors on current `cdf99158` and parent `6d31a831`. Both visible failures are pre-existing for this change; the interrupted full suite is still incomplete. See H-A-073 and the evidence addendum.
- Production Gate values remain unset under H-A-039. The profile values in `.env.example` are explicitly a demonstration profile; M6-5 remains in progress.

- M3-2 current-tip revalidation: A tip `259314e2`, focused `34 passed, 2 warnings`; registered selection `7/0/0`; frozen ownership/modifier/equipment/inventory/shared-replay selections `24/12/87/56/990`, all `problems=0 improvements=0`. Evidence: `docs/verification/m3-2-store-read-snapshot-20261122.md`. The M3-2 task remains pending integration gate.

- M2-1 current-tip static increment: A tip `bc639342` enumerated `OwnerCommitBuilder` callers in Credential, Holdings, Ownership and Pool, and `StoreReadSnapshot` callers in Credential and LandRight. Evidence appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md` and H-A-134. No tests ran; M2-2 contracts remain open.

- M2-4 current-tip revalidation: A tip `74a291c4`, replay/startup focused `15 passed, 2 warnings`, explicit F-drive basetemp. Evidence `docs/verification/m2-4-projection-incremental-20261123.md` and H-A-135. No code changed; task remains pending integration gate.

- M6-1 current-tip revalidation: A tip `1e318bb5`, focused `154 passed, 2 warnings`; Reaction selection `14/0/0`; L5 dispatch selection `5/0/0`. Evidence `docs/verification/m6-1-reaction-20261123.md` and H-A-136. Offline behavior is current-tip verified; production dispatch remains unverified and task stays pending gate.

- M6-2 current-tip revalidation: A tip `9f4cfd82`, focused `154 passed, 2 warnings`; Pipeline selection `8/0/0`; ownership `24/0/0`; shared-replay `990/0/0`. Evidence `docs/verification/m6-2-pipeline-20261123.md` and H-A-137. Offline behavior is current-tip verified; production activation remains unverified and task stays pending gate.

- M6-3 current-tip revalidation: A tip `8ff452c7`, focused `162 passed, 2 warnings`; Workflow selection `8/0/0`; ownership `24/0/0`; shared-replay `990/0/0`. Evidence `docs/verification/m6-3-workflow-declarations-20261123.md` and H-A-138. Offline behavior is current-tip verified; production workflow/obligation recovery remains unverified and task stays pending gate.

- M6-4 current-tip revalidation: A tip `90e72a67`, focused `162 passed, 2 warnings`; Play Pattern selection `12/0/0`; ownership `24/0/0`; shared-replay `990/0/0`. Evidence `docs/verification/m6-4-play-pattern-20261122.md` and H-A-139. Offline behavior is current-tip verified; production activation remains unverified and task stays pending gate.

- M6-5 current-tip regression at `cd1b1c9b`: focused `228 passed, 6 warnings`; layered impact/production wiring/Information selections `26/6/25`, each zero differences; frozen ownership/shared-replay `24/990`, zero differences. Evidence `docs/verification/m6-5-impact-gate-pipeline-20261127.md`, H-A-140. Production Gate values, deployment target, UE transport and complete siege execution remain unverified; `deadline_world_tick` unknown; M6-5 remains in progress.

- M5-5 current-tip validator/registry revalidation at `e002eb24`: focused `165 passed, 2 warnings`; M5-5 selection `38/0/0`; frozen five selections 1,169 nodes, all zero differences. Evidence `docs/verification/m5-5-facttype-primitives-20261126.md`, H-A-141. Machine-readable Owner declarations, invariant grammar, Resolver capability attestation and `temporal_effects` remain unspecified; M5-5 remains in progress.

- M5-5 principal selector registration increment at current worktree: FactType `learnable_by` selector syntax and nested `group_of` rejection. Evidence `docs/verification/m5-5-selector-registration-20261127.md`; new selection `6/0/0`; focused FactType/RulePack/package/Information tests `218 passed, 6 warnings`. All 30 existing registered selections plus frozen five selections completed with zero differences. Runtime principal qualification and `read_as` remain unimplemented; M2-2 remains blocked and M5-5 remains in progress. Full backend suite not run for this increment.

- M5-3 current-tip package migration/archive revalidation at `e09bcf1a`: focused `74 passed, 6 warnings`; M5-3 selection 23/0/0; Ownership 24/0/0; shared-replay 990/0/0. Evidence `docs/verification/m5-3-startup-contract-20261126.md`, H-A-142. Production manifest trust source, cross-language hash canonicalization, Gate values, deployment target, UE transport and complete siege execution remain unverified; M5-3/M6-5 remain in progress.

### M5-5 FactType identity contract increment (2026-11-26)

- A 将正式 FactType identity contract 接入 `fact_type_registry.py`。缺失 identity、未知 identity、singleton 与非 global scope、以及非 singleton 与 global scope 均有专用拒绝路径和回归测试；直接编译测试 fixture 已补齐 `entity_ref`。证据：`docs/verification/m5-5-facttype-identity-20261126.md`。
- 本增量状态为待门禁。定向 124 passed；M5-5 登记选集 27/0/0；冻结五组选集 ownership 24/0/0、modifier 12/0/0、equipment 87/0/0、inventory 56/0/0、shared-replay 990/0/0。全量 10,745 节点未因本增量重跑，M5-5 broader catalog 仍进行中。
- 后续测试断言增量已提交 `7690df59deb49f5af179dcca92f552a1caaf890f`，验证 resolution order 唯一且从 10 连续递增。M5-5 broader catalog 仍进行中。
- 四种 FactType identity 的正反例现均登记在 M5-5 selection，validator 定向 123 passed，29 节点选择零差异；增量提交待创建。全量未重跑，M5-5 broader catalog 仍进行中。

### M6-5 B Information checkpoint-tail replay verification (2026-11-27)

- At A baseline `99c7be5f`, B added a durable Information report/knowledge checkpoint-tail test and persisted the existing top-level `event_time` on the knowledge event. Focused Information tests returned 24 passed. Full backend regression returned 10,769 passed and 22 failed; 17 failed on the unchanged parent, while five other failures passed in isolated reruns on parent and current worktrees. Evidence: `docs/verification/information-replay-20261127/evidence.md`. The Information unit remains pending gate.

### M6-5 A-tip Information delivery recheck (2026-11-28)

- B's `a61c93ad`, `a1719826`, and `e185cfa8` have effective equivalents on A. Event-time and selection changes are patch-equivalent, and the checkpoint-tail test blob is identical. No cherry-pick was needed. At A tip `51d88a4c47e9b92bc8cb24080d540034eecf30b3`, focused Information/checkpoint/wiring tests returned `32 passed, 6 warnings`; `siege_information` returned `selected=26 problems=0 improvements=0`. Python `3.12.2`, A-worktree import path, SQLite `3.43.1`. Raw logs: `F:/paralls-verification/thread-a/information-b-recheck-20261128-01/`. Full backend and frozen five selections were not rerun. M6-5 remains in progress.

### M6-5 B Information delivery rechecked at current A tip (2026-11-28)

- At documentation HEAD `58f5efd8` and backend tip `616d9815`, focused Information checkpoint/runtime/production-wiring tests returned `32 passed, 6 warnings`; the registered `siege_information` selection returned `selected=26 problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under A were verified. Evidence: `docs/verification/information-replay-a-current-tip-20261128.md`; raw output: `F:/paralls-verification/thread-a/information-current-tip-20261128-02/`. The B test blob and selection match A; no B merge/cherry-pick was needed. Frozen five selections and full backend were not run. M6-5 remains in progress.

### M1-3 current A-tip Pool regression recheck (2026-11-28)

- At A HEAD `72082ffd`, focused Pool/Facility integrity/Morale Pool tests returned `27 passed, 2 warnings`. The M1-3 Pool selection returned `17/0/0`; the domain-owner selection returned `1/0/0`; frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990` nodes, all with zero problems and improvements. Python `3.12.2`, A-worktree import path, SQLite `3.43.1`. Evidence and raw output: `docs/verification/m1-3-pool-spec-audit-20261124.md`, `F:/paralls-verification/thread-a/m1-3-current-tip-20261128-01/`. Full backend was not run. M1-3 remains `待门禁`; production scheduling and domain declaration gaps remain open.

### M1-3 Pool regression rechecked after Bond expiry code (2026-11-28)

- At documentation HEAD `6f84de9e` and backend tip `616d9815`, focused Pool/Facility integrity/Morale Pool tests returned `27 passed, 2 warnings`; registered Pool/domain-owner selections returned `17/0/0` and `1/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, A-worktree import path verified. Evidence: `docs/verification/m1-3-pool-spec-audit-20261124.md`; raw output: `F:/paralls-verification/thread-a/m1-3-current-tip-20261128-02/`. An initial frozen-selection path typo was corrected before those five tests ran. Full backend suite not run. M1-3 remains `待门禁`; production scheduling and domain declaration gaps remain open.

### M2-2 Organization qualification source audit (2026-11-28)

- Static review found Organization membership/delegation history can be reconstructed at `global_sequence`, but its event has no effective world tick and does not define faction membership or a complete membership roster. It cannot establish selector qualification at `read_as(as_of_tick)` without an Organization-owned temporal qualification contract. Evidence: `docs/verification/m2-2-selector-qualification-source-audit-20261128.md`; no tests ran. M2-2 remains incomplete.

### M3-3 Organization grain-intake replay receipt validation (2026-11-28)

- Code/test commit `2cf41e18` routes `record_grain_intake_from_inventory` retries through `replay_duplicate`. TDD RED reproduced a corrupted committed-event vector returning `committed=True`; the new path rejects with the existing reused-key error and leaves the store snapshot unchanged. Focused related tests returned `47 passed, 3 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero differences. Evidence: `docs/verification/m3-3-organization-grain-intake-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-organization-grain-intake-replay-20261128-01/`. Full backend suite not run. M3-3 remains in progress; `integration` unchanged.

### M3-3 Government settlement replay receipt validation (2026-11-28)

- Code/test increment validates shared `GovernmentAuthority._settle` retries via `replay_duplicate` while preserving the persisted digest and per-event semantic checks. A corrupted tax receipt previously raised uncaught `KeyError`; it now rejects with `idempotency_key_reused` and no writes. Focused tests `26 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-government-settle-replay-20261128.md`; raw outputs `F:/paralls-verification/thread-a/m3-3-government-settle-replay-20261128-01/`. Full suite not run; M3-3 remains in progress.

### M3-3 Domain Acceptance Marker replay receipt validation (2026-11-28)

- Code/test commit `d9d3f92e` makes the generic marker recovery path validate the transaction and complete committed-event vector before replay success. RED reproduced a corrupt vector returning `committed=True`; the retry now returns the existing reused-key rejection with no writes. Focused tests `37 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-domain-acceptance-marker-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-domain-acceptance-marker-replay-20261128-04/`. Full suite not run; M3-3 remains in progress.

### M3-3 Organization role assignment replay receipt validation (2026-11-28)

- Code/test commit `880cb39b` validates the durable transaction and event references before role-assignment replay. RED reproduced an uncaught `KeyError` for a missing committed-event ID; the retry now returns `idempotency_key_reused` without writes. Focused tests `22 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-organization-role-assignment-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-organization-role-assignment-replay-20261128-04/`. Full suite not run; M3-3 remains in progress.

### M3-3 Organization public workshop activity replay receipt validation (2026-11-28)

- Code/test commit `81b1f657` validates the full durable receipt before workshop-activity replay. RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now returns `public_workshop_activity_idempotency_key_reused` without writes. Focused tests `11 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-public-workshop-activity-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-public-workshop-activity-replay-20261128-03/`. Full suite not run; M3-3 remains in progress.

### M3-3 Organization public milling activity replay receipt validation (2026-11-28)

- Code/test commit `e4f66c3f` validates the full durable receipt before milling-activity replay. RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now returns `public_milling_activity_idempotency_key_reused` without writes. Focused tests `14 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-public-milling-activity-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-public-milling-activity-replay-20261128-03/`. Full suite not run; M3-3 remains in progress.

### M3-3 Organization work order fulfillment replay receipt validation (2026-11-28)

- Code/test commit `9d165634` validates the complete durable receipt before work-order fulfillment replay and preserves the API's retry with a new command ID. RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `organization_work_order_fulfillment_idempotency_key_reused` and no writes. Focused tests `15 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-work-order-fulfillment-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-work-order-fulfillment-replay-20261128-04/`. Full suite not run; M3-3 remains in progress.

### M3-3 Organization work contribution replay receipt validation (2026-11-28)

- Code/test commit `0863c824` validates the complete durable receipt before contribution-acceptance replay and preserves retries with a new command ID. RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `organization_work_contribution_idempotency_key_reused` and no writes. Focused tests `16 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-work-contribution-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-work-contribution-replay-20261128-03/`. Full suite not run; M3-3 remains in progress.

### M3-3 Legacy Domain Acceptance Marker replay receipt validation (2026-11-28)

- Code/test commit `6751d3d9` validates the complete durable receipt on the legacy source-event recovery path. RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `idempotency_key_reused` and no writes. Focused tests `22 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-domain-marker-legacy-replay-20261128.md`; raw output `F:/paralls-verification/thread-a/m3-3-domain-marker-legacy-replay-20261128-03/`. Full suite not run; M3-3 remains in progress.

## M3-3 Threat replay receipt validation (2026-11-29)

- Current worktree change updates `CanonicalCombatThreatAuthority._replay_or_reject` to validate the durable transaction and event vector through `replay_duplicate` before returning `duplicate_replayed`. RED reproduced a corrupted transaction payload digest being accepted by the old manual path. The new regression rejects with `threat_idempotency_key_reused` and no write.
- Focused combat tests returned `54 passed, 2 warnings`; frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements. Evidence: `docs/verification/m3-3-threat-replay-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-threat-replay-20261129-01/`.
- Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified. M3-3 remains in progress; `integration` was not modified.

### M3-3 Threat and Encounter replay verification correction (2026-11-29)

- Fresh current-worktree verification covered both Threat and Encounter changes. Focused combat selection returned `41 passed, 10883 deselected, 6 warnings`; frozen ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all `problems=0 improvements=0`. Raw output is under `F:/paralls-verification/thread-a/m3-3-combat-lifecycle-replay-20261129-02/`; evidence is `docs/verification/m3-3-threat-encounter-replay-20261129.md`.
- The earlier `54 passed` and `...-01` figures were stale and are superseded by the fresh results above. M3-3 remains in progress. Full backend, production Gate values, deployment, live Unreal transport and complete siege execution remain unverified.

### M3-3 remaining replay-path ownership audit (2026-11-29)

- A-owned replay paths currently use shared `replay_duplicate`; no additional A-owned manual duplicate path was found. Remaining manual paths are B-owned, shared-boundary, or prohibited storage-core-adjacent files and were not modified. H-A-022 records the inventory and ownership boundary. M3-3 remains in progress.
- M6-5 Information/Morale/Presence current-tip revalidation | 2026-11-29
  - B Information branch `e185cfa8` was fetched and compared. A already contains patch-equivalent Information replay behavior and tests, so no B merge or cherry-pick was needed. Current A tip `6b97eeef` focused tests returned `87 passed, 6 warnings`; `siege_information` selected `28/problems=0/improvements=0`; `m1-3-pool` selected `49/0/0`. Evidence: `docs/verification/m6-5-information-morale-presence-current-tip-20261129.md`; raw output: `F:\paralls-verification\thread-a\a-tip-information-morale-presence-20261129-01\`. Full backend, production Gate values, deployment, Unreal transport, and complete siege remain unverified.

### M5-5 temporal FactType metadata and process-kind validation — current-tip revalidation (2026-11-29)

- **状态**：进行中 / 待门禁
- **当前单元**：M5-5 current-tip registry and temporal-effect revalidation
- **HEAD**：`f0a887bd4a6f826bb440b959e814ec647aa4f4d2`
- **证据**：`docs/verification/m5-5-current-tip-20261129.md`
- **验证**：focused `172 passed, 2 warnings`; frozen `m5-5-temporal-effects=3/0/0`, `m5-5-process-kind=3/0/0`
- **未决**：`temporal_effects` entry shape is provisional. Tick/exit-condition namespaces, scheduler ownership, process-instance persistence, package migration, and Pool settlement consumer contract are not assigned or verified. No full backend pass is claimed.

### M3-2 StoreReadSnapshot current-tip revalidation | 2026-11-29

- A HEAD `009e01d4b5a4025783b295bc59c51d9857baf2b1` current-tip focused tests returned `37 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified.
- Current-tip selections returned M3-2 `7/0/0`, ownership `24/0/0`, modifier `12/0/0`, equipment `87/0/0`, inventory `56/0/0`, shared-replay `990/0/0`. Raw output: `F:/paralls-verification/thread-a/m3-2-current-tip-20261129-01/`. Evidence appended to `docs/verification/m3-2-store-read-snapshot-20261122.md`.
- This revalidation does not establish full-suite success, integration readiness, or Architecture v2 completion. Full backend was not rerun. M3-2 remains `待门禁`; `integration` and `main` were not modified.

### M5-5 temporal effects current-tip contract audit | 2026-11-29

- **状态**：阻塞 / 进行中
- **当前单元**：M5-5 temporal effects formal contract audit
- **HEAD**：`c11f898db3a3a7ec79d936f5b9193e6ff9d0dfec`
- **证据**：`docs/verification/m5-5-temporal-effects-current-tip-20261129.md`
- **已核对**：正式 temporal process 字段、`process_id + scheduled_world_tick` 幂等键、事件词汇，以及 A 当前 validator 的 provisional 四引用形状。
- **待输入**：tick namespace、exit-condition namespace、scheduler ownership/dispatch、durable process-instance persistence、package migration、Pool settlement consumer contract。
- **结论**：仅静态审计。M5-5 不能推进到完成，`pack.migrated` 继续作为 L4 平台控制面事件。生产 Gate 数值仍未配置，未做任何推断。

### H-A-278 | M2-2 `read_as` 下一批合同（2026-11-29）

- 新增 `docs/verification/m2-2-read-as-next-batch-contract-20261129.md`。以已验证的 Information report/knowledge recipient-private 读取为基线，定义 Morale 为优先下一批 FactType，并记录 Presence 为阻塞候选。
- Morale 的 Pool 生产、LifeState 输入、Organization roster 的 global-sequence 回放和 `gameplay.pool@1` schema 已有静态证据。现有 Organization membership delegation 事件没有 `event_time`/`effective_from_tick`，不能支撑 `read_as(as_of_tick)` 的历史 faction/role 资格。B 需要 Organization-owned temporal qualification stream、revision、有效 tick 区间和 receipt 合同后再接入生产 reader。
- Presence 的 `fact:place:gate-03:passability` 已有 rule-pack 与 `place@v1` schema，但没有已登记的权威 Facility/Production breach 来源、source revision/effective tick 或可验证 `read_as` reader。该候选保持阻塞，不伪造输入。
- 文档列出允许、拒绝、资格缺失/未知、过期、重开、checkpoint+tail replay 行为，`rg`/AST 证据及 B 的 11 个最小测试向量。没有运行本轮 pytest，没有修改 runtime、schema、storage core、`integration`、`main` 或外部文档仓库。
- 状态：M2-2 继续 `阻塞`，U7 未完成。生产 Gate 参数、Presence 权威来源和 Organization temporal qualification 仍需负责人/域负责人输入。
### H-A-279 | M2-2 `read_as` 合同向量映射（2026-11-29）

- 新增证据 `docs/verification/m2-2-read-as-next-batch-vector-map-20261129.md`，把合同中的 M2-2-M1..M2-2-M8、M2-2-P1、M2-2-I1..I2 映射到当前实际 pytest 节点。
- 当前 A-tip 定向底层测试 `100 passed, 6 warnings`。M1/M2/M6/M8 仅证明 Morale/Pool 生产、event-time、durable reopen 或 receipt 拒绝，不能证明主体 `GameplayReadAs`。I1/I2 已验证 Information recipient-private reader、session binding、authoritative clock 和 knowledge chain。
- M3/M4/M5/M7/P1 没有可运行主体 reader 节点。原因是 Organization 没有 temporal qualification stream，Presence 没有已登记 breach 权威来源。未新增虚构选择集或 runtime。
- B 可在 Organization temporal qualification 和 Facility/Production breach 合同到位后直接按映射补测试与选择集。M2-2、U7 仍阻塞。

### M2-2 B read_as Morale 阻塞边界 | 2026-11-29

- 对 A 的 H-A-278 合同完成一段式续进。Morale/Presence `reader_unavailable` 零写入回归和 Information 正向读取回归在五文件定向组合中 `110 passed, 6 warnings`；Morale 选择集 `5/0/0`，冻结五组选集 `24/12/87/56/990` 均零差异。Morale 正向 faction reader 等 R-B-001 的 Organization 历史资格源；Presence 等权威 breach/time 来源。证据 `docs/verification/m2-2-read-as-morale-boundary-20261129.md`，选择集不表示 11 个合同向量都已实现。M2-2/U7 仍阻塞。

### H-A-285 | M2-2 `read_as` 合同与 Information 验证基线 | 2026-11-30

- 更新 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`，并新增 Information 7 节点验证选择集 `docs/verification/selection/m2-2-information-recipient-read-contract.json`。合同明确当前仅 Information report / report_knowledge 两个 recipient-private FactType 已接入；Morale 为待资格事实流的正向候选；Presence 已有 Facility breach → passability 生产路径，但历史时间合同和主体资格未闭环。
- 本轮选择集在 A 基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe` 返回 `selected=7 problems=0 improvements=0`，对应 pytest `7 passed, 6 warnings, exit 0`。环境和原始日志：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 均记录于 `environment.log`。
- Morale 正向 reader 仍须等 Organization 登记并提供可按 `as_of_tick` 重建的主体 faction/role 资格流、有效区间、权威 revision、连续 stream revision、durable receipt 与 checkpoint/tail 恢复规则。不得把 `membership_delegation_recorded@1` 或当前 roster 解释为历史资格。
- Presence 生产链已从源码和现有生产/回放调用确认。仍需 Facility/Production 明确可历史重建的 breach/impact 有效时间、source revision 与 passability 输入合同，并需接入主体 `GameplayReadAs` reader。生产 Gate 数值仍未配置。
- 已验证：Information recipient-private 读取、session binding、authoritative clock、durable receipt、checkpoint + tail replay。仅静态：FactType 矩阵、生产者/reader/回放参与者扫描、Organization 当前 delegation/roster 边界。未覆盖：Morale/Presence 正向 reader、跨角色/跨阵营历史向量、资格 checkpoint + tail reader、冻结五组选集、全量 backend、部署、实时 Unreal transport、完整 siege。M2-2/U7 继续阻塞。
- 该交付只改文档与验证选择集，不改变 runtime、Owner、FactType registry 或 EventSchema，不修改 `integration`、`main` 或用户已有 `Godot/`。

### H-A-286 | M2-2 Information 合同 A-tip 复验 | 2026-11-30

- 在 A HEAD `5646f50dc760efc2b7ee5a4fce9fedd9d1cdf398` 重跑合同中的 7 个 Information pytest 节点，结果 `7 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 均指向预期环境与 A worktree。
- 选择集代码基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe` 与当前 HEAD 的 `backend/`、`packs/` 无差异。新原始输出在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-05/`。本次没有重跑选择集比较器、冻结五组选集或全量 backend。
- 仅复验 Information report / report_knowledge 基线，不提升 Morale/Presence 正向 reader 状态。M2-2/U7 仍阻塞，Organization 历史资格流、Facility/Production 历史 breach 输入、生产 Gate 参数及端到端调用方仍未覆盖。

### H-A-280 | M2-2 `read_as` 下一批合同审计（2026-11-30）

- 本轮新增 `docs/verification/m2-2-read-as-next-batch-audit-20261130.md`。合同以已验证的 Information report / knowledge recipient-private FactType 为基线，列出 FactType、Owner、scope、visibility、selector、EventSchema、历史资格、错误码、跨角色/跨阵营/历史时点/过期/重开/checkpoint+tail 语义，以及读取方、生产者、回放参与者和静态 `rg`/AST 接线证据。
- Information 两个 recipient-private reader、session binding、authoritative clock、durable receipt 与 checkpoint + tail replay 已验证。Morale 的 Pool 100→75 refold 和底层回放已验证，但主体 `GameplayReadAs` 仍等待 Organization temporal qualification 事实流。现有 `membership_delegation_recorded@1` 只有 `global_sequence`，不能作为历史 selector 资格源。
- B 可直接使用的 Organization 输入合同要求 `gameplay.organization.membership_qualification_recorded@1`、`effective_from_tick`/`effective_to_tick`、`qualification_state`、`source_revision`、连续 stream revision、source stream 和 durable receipt，并按 `as_of_tick` 折叠。Presence 仍等待已提交的 Facility/Production breach/impact 权威事实、FactType、payload、source stream/revision、effective tick 和 passability 输入。
- 本轮只补合同审计与协作记录，没有修改 runtime、EventSchema、FactType registry、storage core、`integration`、`main` 或用户已有 `Godot/`。未猜测历史资格来源、生产 Gate 参数或未登记 Owner。
- M2-2/U7 继续标记为阻塞。已验证、仅静态、未覆盖项和 11 个最小测试向量均见审计文件。全量 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings` 仅代表合并状态，不能归属于本合同或任何单个切片。

### H-A-281 | M2-2 审计交付与 Owner 分类确认 | 2026-11-30

- 合同审计已推送至 A 分支，提交 `cb209d2b116a31825ff1cf209cdf1eefcf293445`。项目负责人选择 Morale Owner 分类为 Native，审计文件已记录。此选择不解除 Organization 历史资格事实流缺失造成的 Morale reader 阻塞。
- 复核 B 分支 `d3b2b2dd10bfe1b7dc62546bec3e045f0171d0f7` 后，确认交付只补 unavailable 零写入边界测试及文档，没有 Organization temporal qualification writer 或事实流。Morale 正向 reader 和 Presence 来源继续阻塞。M2-2/U7 未完成。

### H-A-289 | M2-2 `read_as` 下一批执行合同 | 2026-11-30

- A 基线为 `ce76422fb700814fd513c4643bdc095fc9baca1c`。Information 7 节点定向测试 `7 passed, 6 warnings`；Morale/Presence unavailable 边界 5 节点 `5 passed, 6 warnings`。环境与逐项原始日志见 handoff H-A-289。
- 合同和 B 的选择集入口见 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。Information report 与 report_knowledge 是当前唯一可正向执行的 FactType 批次，已有主体 reader。Morale 和 Presence 继续 gated，M2-2/U7 未完成。
- B 的未来 faction/role reader 对缺资格、unknown、无资格和过期/撤销资格统一返回 `read_as_qualification_unavailable` 并零写入，避免错误码透露事实存在性或资格状态。

### M1-3 Pool/Morale current A-tip recheck | 2026-12-01

- **状态**：进行中
- **当前单元**：M1-3 Pool/Morale current A-tip regression recheck
- **HEAD**：`de6d5b97f7ea5cbc4f67a2242c6fa6a338b844d6`
- **证据**：`docs/verification/m1-3-current-tip-recheck-20261201.md`
- **验证**：focused `96 passed, 6 warnings`; M1-3 Pool `49/0/0`; Pool Domain Owner `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/Shared Replay `24/12/87/56/990`, all zero differences.
- **未决**：M1-3/U7 subject-facing Pool/Morale `read_as`, external reader completeness, frozen migration probe, and M1-5 temporal scheduling/production content remain open. Full backend and Harness all were not run. This recheck does not complete M1-3 or Architecture v2.

### M2-2 Organization temporal qualification | 2026-12-01

- 状态为待门禁。A 已按跨域授权交付 R-B-001 的资格 writer、schema 和历史 reader，提交前验证已完成。合同与 U 状态见 `docs/verification/m2-2-organization-qualification-20261201.md`，选择集见 `docs/verification/selection/m2-2-organization-qualification.json`，原始输出在 `F:/paralls-verification/thread-a/organization-qualification-a-tip-8512c572-20261201-171039/`。B 可吸收后接入 Morale/Presence 正向 `GameplayReadAs`。
- 已验证：Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__`；31 个 Organization 资格节点 `31 passed, 2 warnings`；A `backend/app` 617 个 Python 文件 AST `parse_errors=0`；变更范围 4 个文件 AST `parse_errors=0`。
- 未覆盖：Morale/Presence 正向 reader、Facility/Production breach 历史输入、联合 checkpoint + tail、冻结五组选集、全量 backend、生产 Gate、部署、实时 Unreal transport 和完整 siege。全 `backend` AST 的 1,713 个文件中有一个既有 BOM 测试文件，未修改。
### M2-2 authoritative input contracts current tip | 待门禁 | 2026-12-01

- Evidence: docs/verification/m2-2-input-contracts-current-tip-20261201.md.
- Organization historical qualification and Facility/Production to Presence source contracts are delivered and jointly verified at the current A tip. Focused run: 82 passed, 6 warnings. Python 3.12.2, SQLite 3.43.1, and the A-worktree app.__file__ were verified.
- B can now implement the positive GameplayReadAs reader using qualification_at, pinned source_stream_id/source_revision, Facility/Production event time and revision vectors, and fail-closed unknown behavior.
- M2-2/U7 remains blocked on B-owned positive reader wiring and validation for cross-role/cross-faction reads, expired qualification, durable reopen, and checkpoint plus tail replay. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

### M1-3 scheduler dependency status | 阻塞 | 2026-12-01

- The scheduler boundary audit remains valid. No production scheduler or world-tick dispatch was added.
- Required next input is the M1-5 temporal-process contract covering scheduler Owner, cadence, revision/threshold/pause/handoff/version boundaries, and non-zero rate-bearing Pool declarations. A will not infer these values.

### M1-5 Process contract audit at current tip | 阻塞 | 2026-12-01

- 证据：`docs/verification/m1-5-process-contract-audit-current-tip-20261201.md`。当前 HEAD `699d17675ad0616cb218cded75351bccc49010db` 的静态审计确认 `temporal_effects` 仍只有 provisional validator 形状，`PoolAuthorityService.integrate` 在生产树没有调用方，只有 `backend/tests/test_pool_runtime.py:391,393,395` 的测试调用。
- 已验证：Python 3.12.2、SQLite 3.43.1、A-worktree `app.__file__`、正式 temporal process 字段/事件词汇、validator 引用和 Pool 调用图。未运行 pytest。
- 仍缺：tick/exit namespace、scheduler Owner/dispatch、world-window identity、revision/threshold/pause/handoff/version 边界、durable process instance/replay、Process EventSchema、package migration、Pool settlement consumer、非零 rate-bearing Pool 声明及零轨迹持久化语义。不得从 `SimulationClock`、`PopulationDriver.current_tick`、demo 或测试推断。M1-5 保持阻塞。

### M3-3 LifeState case-death current-tip recheck | 待门禁 | 2026-12-01

- 证据：`docs/verification/m3-3-life-state-case-death-current-tip-20261201.md`。
- 当前 A tip 定向测试 `27 passed, 2 warnings`，Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 已核验。
- 冻结选择比较器返回 `selected=1 problems=2 improvements=0`，节点为 `passed -> missing`，因冻结基线缺少该测试文件而未验证，不计为零差异通过。
- 仅确认当前 tip 的 LifeState case-death/replay 定向行为。M3-3、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### M2-2 authoritative input contracts current A-tip recheck | 待门禁 | 2026-12-01

- 在 A HEAD `7d252d1c` 对 Organization qualification 与 Facility/Production → Presence 输入重新运行 5 个定向测试文件，`85 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 指向 A worktree。
- 证据追加于 `docs/verification/m2-2-input-contracts-current-tip-20261201.md`，原始输出在 `F:/paralls-verification/thread-a/m2-2-authoritative-contracts-current-tip-20261201-02/`。首个测试命令引用不存在的测试文件，未收集测试，已更正且未计入结果。
- A-owned 权威输入合同当前 tip 可复验。M2-2/U7 仍等 B-owned 正向 `GameplayReadAs` 接线与历史/跨角色/跨阵营/过期/checkpoint-tail 验证。

### M3-3 B public milling fulfillment replay delivery review | 已审查增量 | 2026-12-01

- 独立审查 B evidence `49dbf8013b90d565822c2abb4f84195809b69d19` 与 implementation `af68af743633e8bdd28ecc81da755215da462bd5`。A 未合并或拣取 B 代码。
- 在 B implementation commit 的 F 盘 detached worktree 验证：定向测试 `7 passed, 2 warnings`；使用 evidence commit 中选择集对 implementation commit 比较为 `selected=3 problems=0 improvements=0`；冻结五组选集 `24/12/87/56/990` 均零差异；SQLite durable reopen 损坏第二事件引用拒绝且快照不变。
- 原始输出：`F:/paralls-verification/thread-a/b-m3-3-public-milling-review-20261201-01/`。证据：`docs/verification/m3-3-b-public-milling-fulfillment-review-20261201.md`。该审查仅覆盖此 M3-3 增量，不表示 M3-3 完成。
- 未覆盖：完整 backend、Harness all、其他 receipt 损坏分支、生产 Gate、部署、实时 Unreal transport、完整 siege。临时 worktree 因存在未跟踪 `Godot/` 与 `backend/0` 而保留，未删除用户数据。

### M2-2 Organization authoritative_tick boundary | 待门禁 | 2026-12-01

- `qualification_at` 现要求调用方提供 `authoritative_tick`，超前读取或无效 tick 返回 `unknown`。回归节点先按预期因参数缺失失败，修复后 Organization qualification runtime 定向测试 `32 passed, 2 warnings`。
- 合同及证据更新于 `docs/verification/m2-2-organization-qualification-20261201.md`。原始输出：`F:/paralls-verification/thread-a/organization-qualification-clock-boundary-20261201-01/`。Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 已核验。
- A-owned 输入 reader 现在要求 B 的正向 reader 绑定服务端 authoritative clock。M2-2/U7 仍阻塞于 B-owned `GameplayReadAs`、selector/跨角色跨阵营读取及 durable reopen、checkpoint + tail reader 验证；本增量未运行冻结选择集或全量 backend。

### M3-3 A-owned Credential/LandRight replay current-tip audit | 2026-12-02

- Evidence: `../verification/m3-3-a-credential-landright-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-a-credential-landright-replay-20261202-30454b17/`.
- Current A-owned Credential issue/revoke/supersede and LandRight/Adventure transfer replay tests returned `42 passed, 2 warnings`. Corrupted receipts, missing events, event-count mismatch, transaction mismatch, sequence/revision mismatch, stale commit and durable facade replay were covered.
- Static call-chain review found all reviewed A-owned write retries route through shared `replay_duplicate`; no production change was needed. This closes only the reviewed Credential/LandRight slice. M3-3 remains in progress. B-owned, common-boundary, unassigned paths, production Gate values, full backend, Harness all, deployment, live transport and complete siege remain unverified.

### M3-3 A-owned Owner replay current-tip recheck | 2026-12-02

- Evidence: `../verification/m3-3-a-owner-replay-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-a-owner-replay-current-tip-20261202-fb93f08f/`.
- Shared Owner helper, OwnerCommitBuilder, Ownership/Bond lifecycle, Holdings, Pool/Morale and package migration focused tests returned `85 passed, 2 warnings`.
- No new A-owned direct replay bypass was found. M1-3 scheduler remains blocked on unresolved Process/tick-policy/scheduler/settlement contracts. M3-3 remains in progress. Frozen comparator, full backend, Harness all, production Gate, deployment, live transport and complete siege remain unverified.

### M3-3 A-owned replay current-tip audit | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m3-3-a-owned-replay-current-tip-20261202-688ded90.md`; raw output: `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261202-688ded90/`.
- At A HEAD `688ded9024f055ac2dcc6738a88524c5239dbe48`, A-owned Owner, Ownership/Bond, municipal certificate, Credential/reference-chain, Pool/Morale replay tests returned `64 passed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree import path was verified.
- No new A-owned direct replay bypass was found. The `world_runtime` and `construction_production_runtime` candidates are not A-owned in BOUNDARIES and were not modified. M3-3 remains in progress.
- M2-2/U7, M1-5 Process, full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.
### M3-3 activation pending retry contract | 2026-12-02

- 状态：待门禁。
- Evidence: `docs/verification/m3-3-activation-pending-retry-contract-20261202.md`; raw output: `F:/paralls-verification/thread-a/activation-pending-replay-fix-20261202-3593b9c3/`。
- `record_pending` 现在将 changed payload 返回 `idempotency_key_reused`，将损坏 transaction/event receipt 返回 `owner_replay_transaction_mismatch`，两者均零写入。定向回归 `59 passed, 2 warnings`。
- 该修复仅覆盖前一轮全量中的两个 A-owned pending retry 断言失败。前一轮全量证据早于本修复，仍为失败结果。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### H-A-339 | A tip full backend regression after pending-retry fix | 2026-12-02

- Evidence: `docs/verification/full-backend-current-tip-20261202-9ad9d7bd.md`; raw output: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-9ad9d7bd/`.
- At A HEAD `9ad9d7bd2e1b0da618f6f1e04b8f60f0a7770e01`, Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified.
- Full backend returned `5 failed, 10966 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1. The two prior pending-retry failures are absent. Remaining failures are calibration repair, character Task45, population cold-ready, population recovery measurement, and role-presentation adapter.
- This is merged-state evidence only. It does not close M3-3, M2-2/U7, M1-5, Harness all, production Gate, deployment, live Unreal transport, or complete siege.

### H-A-340 | M3-3 activation replay current-tip verification | 2026-12-02

- Evidence: `docs/verification/m3-3-activation-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-activation-current-tip-20261202-1b3f8b55/`.
- At A tip `1b3f8b55`, activation dehydration/survival/overheated/profile-region/source/presence focused tests returned `79 passed, 1 xfailed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree import path was verified.
- Static call-chain review found no additional A-owned direct replay bypass. This closes only the reviewed activation slice. M3-3 remains in progress; M2-2/U7, M1-5, full backend, Harness all, production Gate, deployment, live transport and complete siege remain open.

### M3-3 A-owned replay audit follow-up | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m3-3-a-owned-replay-audit-20261202-2.md`; current tip `e88bdc7e`.
- Fresh focused validation returned `41 passed, 1 xfailed, 2 warnings`, with Python 3.12.2, SQLite 3.43.1, and the A-worktree import path verified.
- Static call-site scan found no new A-owned direct replay bypass. Existing population activation/presence candidate reads perform receipt, transaction, event, revision, and source-field checks before replay.
- No production change was warranted. M3-3 remains incomplete. M2-2/U7 remains blocked on B-owned positive Morale/Presence reader and replay validation. Production Gate values, full backend, Harness all, deployment, live transport, and complete siege remain unverified.

### M1-3 Pool/Morale current A-tip recheck | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m1-3-current-tip-recheck-20261202-3e8d9173.md`; raw output: `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-20261202-062525/`.
- At A HEAD `3e8d9173`, the five-file focused run returned `98 passed, 6 warnings`. The refreshed registered M1-3 Pool selection ran directly against the current tip with `50 passed, 6 warnings`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay comparisons returned `24/12/87/56/990`, each `problems=0 improvements=0`.
- Passing the current 50-node selection directly does not make the old baseline comparator pass because the baseline predates those nodes and reports them missing. M1-3 remains in progress. M1-5 Process scheduling/content, subject-facing read_as, production Gate values, full backend, Harness all, deployment, live transport and complete siege remain unverified.

### A tip full backend regression recheck | 2026-12-02

- 状态：待门禁。
- Evidence: `docs/verification/full-backend-current-tip-20261202-3a87f2d1.md`；原始输出：`F:/paralls-verification/thread-a/full-backend-current-tip-20261202-20261202-063853/`。
- 代码状态对应 A tip `3a87f2d16b1316044ffc203e1909055f73a61ff3`，Python `3.12.2`，SQLite `3.43.1`，A-worktree `app.__file__` 已核验。
- 全量 backend 结果为 `5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings`，退出码 1。失败为缺少 `tokenizers`、两项 Godot 类型解析、恢复报告缺 `resource_bounds`、恢复子进程继承无效 `GIT_CONFIG_VALUE_0`。
- 这是合并状态证据，不归因于任何单片。pytest 临时目录位于 D 盘且与其他运行共享，未在缺乏归属证据时清理。M2-2/U7、M1-5、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### H-A-345 | M2-2 A-owned input contract current-tip recheck

- 当前 A tip `9bfd5ebc4bce6798a275e9e77d7985ac309d0daf` 对 Organization qualification 与 Facility/Production → Presence 输入合同运行 7 个定向测试文件，结果 `118 passed, 6 warnings`，退出码 0。
- Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。证据：`docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-9bfd5ebc.md`，原始输出目录：`F:/paralls-verification/thread-a/m2-2-a-owned-input-contracts-current-tip-20261202-9bfd5ebc/`。
- 该结果只证明 A-owned 输入合同可复验，不关闭 M2-2/U7。B 仍需接入正向 `GameplayReadAs`、selector/session/authoritative-clock，以及跨角色/跨阵营、历史 `as_of_tick`、过期/撤销/unknown、持久重开和 checkpoint + tail replay。

### H-A-346 | B M2-2 reader delivery audit | 2026-12-02

- Fresh `git fetch origin` and history review found `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c6` with documentation and unavailable-boundary tests only. No positive `GameplayReadAs` Morale/Presence reader, selector, session binding, or checkpoint/tail replay implementation is present in that branch.
- A's Organization qualification and Facility/Production → Presence authoritative input contracts are available at the current A tip and were revalidated in H-A-345. B can consume them directly.
- No A code change is warranted from this audit. M2-2/U7 remains B-owned for positive reader implementation and validation. M1-5 remains blocked on the formal Process/tick/scheduler/settlement contract and non-zero Pool declarations.

### H-A-348 | A tip full backend regression at bc5de554 | 2026-12-02

- Evidence: `docs/verification/full-backend-current-tip-20261202-bc5de554.md`; raw output: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-bc5de554/`.
- At HEAD `bc5de554255d2e37324119b83bb503b5381dd92e`, Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified. `backend/tests` returned `5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings`, exit code 1.
- Failures are the known optional `tokenizers` gap, two local Godot type-resolution failures, missing `resource_bounds` in the population recovery report, and inherited invalid `GIT_CONFIG_VALUE_0`. They do not identify A-owned Bond, Owner, Organization qualification, Facility/Production input, or replay-audit regressions.
- This is merged-state evidence and is not evidence for any individual slice. M2-2/U7 remains blocked on B's positive Morale/Presence `GameplayReadAs`, selector/session/authoritative-clock wiring, historical and expired reads, durable reopen, and checkpoint + tail reader validation. M1-5, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain incomplete or unverified.
- The shared D-drive pytest temporary directory was not cleaned because ownership could not be established safely. Existing untracked `Godot/` and `backend/0` paths were preserved.

### M3-1 OwnerCommitBuilder current-tip revalidation | 待门禁 | 2026-12-02

- At A HEAD `c3c6ebb6de22298d093aa098d2277f79b5baa091`, the five focused OwnerCommitBuilder consumer files returned `64 passed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree `app.__file__` was verified.
- Frozen selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each `problems=0 improvements=0`. Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261202-c3c6ebb6.md`; raw output: `F:/paralls-verification/thread-a/m3-1-current-tip-20261202-c3c6ebb6/`.
- This is current-tip slice evidence only. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege were not run. M3-1 remains `待门禁`, and `integration`/`main` were not modified.

### M3-1 OwnerCommitBuilder revalidation at A tip 53df9fb2 | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m3-1-owner-commit-builder-a-tip-53df9fb2-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-1-current-a-tip-20261202-53df9fb2/`.
- At A HEAD `53df9fb21f75c8ec65239ed4b501c9243ada43df`, the five focused consumer files returned `64 passed, 2 warnings`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with `problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- This revalidates only the M3-1 slice. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. M3-1 remains `待门禁`.

### M2-2 A-owned Organization qualification contract current-tip | 2026-12-02

- Evidence: `docs/verification/m2-2-organization-current-tip-20261202-42033694.md`; raw output: `F:/paralls-verification/thread-a/m2-2-organization-current-tip-20261202-42033694/`.
- Current A HEAD `42033694a3c5f62832b26e253ec1360a94dd95aa`. Corrected focused run across Organization qualification, M6-5 siege, Place passability, Presence admission/replay and checkpoint closure returned `110 passed, 6 warnings` under Python `3.12.2`, SQLite `3.43.1`; A-worktree import verified.
- A-owned P0 contract is ready for B. Static scan found no registered production守军名单 writer. B still owns subject-facing `GameplayReadAs`, session/authoritative-clock wiring, positive Morale/Presence reads, cross-role/cross-faction isolation, expiry/revocation/unknown, durable reopen and checkpoint + tail replay. Production Gate values remain unconfigured. This does not complete M2-2/U7.

### H-A-351 | M2-2 Organization qualification contract recheck | 2026-12-02

- At A HEAD `00bd5ba23591f25ab2234a11adeda17f065f2c45`, the Organization qualification contract and Morale/Presence unavailable boundaries returned `34 passed, 6 warnings` with Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path verified. Raw output: `F:/paralls-verification/thread-a/m2-2-organization-current-tip-00bd5ba2/`.
- This confirms the A-owned input contract is consumable by B. It does not provide the B-owned positive Morale/Presence `GameplayReadAs` reader or its selector, session, authoritative-clock, historical, expiry, durable reopen, and checkpoint + tail behavior.
- M2-2/U7 remains incomplete. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-354 | M2-2 Organization input and B reader current-tip reconciliation | 2026-12-02

- Evidence: `docs/verification/m2-2-organization-input-current-tip-20261202-21c7d74c.md`; raw output: `F:/paralls-verification/thread-a/m2-2-organization-reconcile-20261202-21c7d74c/`.
- At A HEAD `21c7d74ca83ce21e4ad6d95bb6c8340f3ec7f105`, the Organization qualification, Morale/Presence boundary, Information, Presence, Place and checkpoint-focused run returned `123 passed, 6 warnings`. Python `3.12.2`, SQLite `3.43.1`, A-worktree import and F-drive temporary output were verified.
- The Organization qualification event and `qualification_at` history contract already exist and are available to B. They are separate from the garrison membership-delegation stream used by Morale roster reconstruction. Static scan found no application-level caller of `record` or `qualification_at`, so production composition remains unverified.
- Freshly fetched B tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed` still has only unavailable-boundary coverage for Morale/Presence in `GameplayReadAs`, without positive reader or qualification-stream wiring. A-owned input is delivered. M2-2/U7 remains incomplete on B's reader and replay tests.

### M3-3 Population cadence revocation retry audit | 待归属 | 2026-12-02

- Evidence: `docs/verification/m3-3-population-cadence-revocation-replay-audit-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-cadence-revocation-audit-20261202-1be39679/`.
- At A HEAD `1be39679a48c9391637bad4341ecf169f9f86738`, focused cadence recovery and inventory revocation tests returned `35 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified.
- Static review found the unassigned `runtime_publication.py` retry path compares one prior event payload before returning `duplicate_replayed`, while `replay_duplicate` validates the full receipt and event vector. No runtime change was made pending ownership disposition. M3-3 remains in progress.

### H-A-355 | M3-3 Population cadence revocation receipt validation | 待门禁，文件归属待确认 | 2026-12-02

- Code/test/evidence commit: `45c9bf46`. `RuntimeCadencePublisher.revoke_cadence` now validates an exact retry through `replay_duplicate`, including transaction identity, event type/vector, and resulting stream revisions. Changed payloads retain `idempotency_key_reused`; corrupted matching receipts are rejected without another append.
- Evidence: `docs/verification/m3-3-population-cadence-revocation-receipt-20261202.md`; fresh post-change raw output: `F:/paralls-verification/thread-a/cadence-revoke-tdd-20261202-03/`.
- RED reproduced the corrupted revision vector being returned as committed `duplicate_replayed`. Fresh focused cadence recovery tests returned `29 passed, 2 warnings`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all `problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Earlier `20261202-02` logs remain historical and are not the final post-change evidence.
- The code path is not assigned in `BOUNDARIES.md`. A's prior notice is in `comms/2026-12-02-thread-a.md`; the fetched B branch `8e83b7c6` contains no response establishing bilateral ownership. This bounded change proceeded under the user's explicit authorization to continue Thread A. Ownership remains unconfirmed and M3-3 remains in progress.
- Full backend, Harness all, M3-3 completion, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. `integration` and `main` were not modified.

### M2-2 Organization qualification checkpoint + tail validation | 待门禁 | 2026-12-02

- At A worktree base HEAD `2e76141dc60402b40e011a8206e2d79e77bcf2cd`, `backend/tests/test_organization_qualification_runtime.py` returned `33 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, and A-worktree import. The working tree included this test change, so this is worktree-state evidence, not committed-slice evidence.
- Coverage includes grant in checkpoint, revocation in tail, durable reopen, full-replay/checkpoint-tail equivalence, and allowed-at-19/denied-at-20 historical reads. Evidence: `docs/verification/m2-2-organization-qualification-checkpoint-tail-20261202.md`; raw output: `F:/paralls-verification/thread-a/org-qualification-checkpoint-tail-20261202-rerun-01/`.
- Static `rg` found runtime definitions and test calls, but no application-layer production command assembly calling `record` or reader calling `qualification_at`. This does not establish production producer wiring. M2-2/U7 remains incomplete and B still owns positive `GameplayReadAs` reader integration and validation.

### M2-2 Organization input current A-tip recheck | 待门禁 | 2026-12-02

- Evidence: `docs/verification/m2-2-organization-input-a-tip-55d94b15-20261202.md`; raw output: `F:/paralls-verification/thread-a/m2-2-org-a-tip-55d94b15-rerun-20261202-01/`.
- At A HEAD `55d94b150a9ddb979ed5103b083dc6b324b923f1`, six focused Organization/Presence input and replay test files freshly returned `111 passed, 6 warnings`, Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified. Temporary files and bytecode cache were directed to F.
- The explicit qualification event/API and checkpoint + tail behavior are available on the pushed A branch. Static `rg` finds no application-layer qualification command assembly. Fetched B tip remains `8e83b7c6` and does not contain the A delivery in its ancestry.

### M5-5 temporal effects validator current-tip correction | 进行中 | 2026-12-02

- At A HEAD `51a3831eccc40f8417367fd945a0993507872dff`, the focused validator/FactType registry suite returned `172 passed, 2 warnings`. Frozen `m5-5-temporal-effects` and `m5-5-process-kind` selections each returned `selected=3 problems=0 improvements=0`. Python 3.12.2, SQLite 3.43.1, and the A-worktree import path were verified. Evidence: `docs/verification/m5-5-temporal-effects-current-tip-20261202-51a3831e.md`; raw output: `F:/paralls-verification/thread-a/m5-5-temporal-effects-current-20261202-51a3831e/`.
- Current code loads declarations and validates references. Prior status describing this loader as absent is stale. The declaration shape remains provisional. Tick/exit semantics, scheduler ownership, durable process persistence/replay, package migration, and Pool settlement still lack executable contracts or production consumers. M5-5 remains in progress.

### M2-2 Organization qualification issuer entry audit | 阻塞于认证身份来源与接线归属 | 2026-12-02

- At A HEAD `51a3831eccc40f8417367fd945a0993507872dff`, `backend/tests/test_organization_qualification_runtime.py` returned `33 passed, 2 warnings`, with Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified. Evidence: `docs/verification/m2-2-organization-issuer-entry-audit-20261202-51a3831e.md`; raw output: `F:/paralls-verification/thread-a/organization-qualification-issuer-audit-20261202-51a3831e/`.
- Static scan found no application-layer `OrganizationQualificationAuthority.record` caller and no authenticated Organization-authority identity source. `main.py` only has the World Admin verifier in the reviewed route path. Organization runtime ownership and `main.py` are not A-exclusive under BOUNDARIES, so no production route was added.
- The principal decision is settled: only Organization authority may explicitly issue qualification. The remaining integration input is an authenticated Organization-authority identity source plus agreed production assembly ownership. M2-2/U7 remains incomplete; B still owns positive Morale/Presence `GameplayReadAs` and reader validation.

### M1-5 production run receipt prerequisite | 待门禁 | 2026-12-02

- A is repairing Construction/Production start/finish/failure duplicate receipt integrity before the first Process lifecycle adapter. The file is unassigned and the bounded scope is recorded in `comms/2026-12-02-thread-a.md` under the user's full authorization.
- Fresh RED reproduced 15 corrupted receipts being accepted, with six valid retry/reopen cases passing. Final 19-file suite returned 219 passed, 2 warnings and was repeated before commit. Frozen five selections and all 96 registered selections returned zero problems/improvements, totaling 1,169 and 707 selected occurrences. Evidence is `docs/verification/m1-5-production-run-receipts-20261202.md`; delivery SHA follows in H-A-371.
- Code SHA `b327ab57e24337e82d58715ef7285b43d068b4bf`; committed-code 19-file rerun returned `219 passed, 2 warnings`, exit 0. Full backend and Harness all were not run for this repair. Independent bounded review found no findings. Full new-request equality remains limited to existing field checks and requires follow-up.
- Process adapter, lifecycle EventSchemas, scheduler, settlement and three migrations remain unimplemented.

### H-A-370 | M1-5 registered-selection sweep and A contract path repair | 2026-12-02

- Tested HEAD `433952b592ca16128e780c78eaf463842ea4b35a`. All 95 registered unit selections completed serially, totaling 686 selected node occurrences. Initially 93 exited 0 with zero problems/improvements. Facility/Presence input selection returned `112/115/0`; Organization qualification returned `31/32/0`, both due to nonexistent runner-relative test paths.
- A corrected only the node prefixes in those two selection JSON files. Expected outcomes, failure contracts, historical provenance and node membership are preserved. Fresh comparisons returned `selected=112 problems=0 improvements=0` and `selected=31 problems=0 improvements=0`, both exit 0; all 143 corrected nodes were collected and executed.
- Evidence is `docs/verification/m1-5-all-unit-selections-20261202.md`. Original raw outputs remain under `F:/paralls-verification/thread-a/m1-5-all-unit-selections-20261202-433952b5-r1/`; repair outputs are under `F:/paralls-verification/thread-a/m1-5-selection-path-repair-20261202-433952b5-r1/`. Python 3.12.2, SQLite 3.43.1 and A-worktree imports were checked before each selection.
- Prior frozen five results remain separately recorded. Full backend retains `4 failed, 11007 passed, 2 skipped, 2 xfailed`, exit 1. Harness all remains unrun. M1-5 remains incomplete on domain adapters, production receipts/authorization, temporal scheduling, Pool settlement and three migrations. No new owner decision is required for the metadata repair.

### H-A-372 | M1-5 package finish receipt entry | 2026-12-02

- Working-tree base `521f452642a67a61988178b0f62288d38cf93d67`. The package completion retry now validates its original transaction before the existing run/tick checks. Scope was notified under continuing user authorization. Code SHA follows in the delivery record.
- Evidence `docs/verification/m1-5-package-finish-receipts-20261202.md`. Raw output `F:/paralls-verification/thread-a/m1-5-package-finish-receipts-20261202-01/`. Focused final result `107 passed, 2 warnings`, frozen five 1,169 occurrences and all 97 selections 714 occurrences, each `problems=0 improvements=0`. These are working-tree results. Python 3.12.2, SQLite 3.43.1 and A import checked.
- Independent scoped review found no findings. Runtime shape/cardinality remains compatible. Full backend and Harness all were not run. M1-5 remains in progress on actual Production lifecycle adaptation, scheduler, Pool settlement and three families. A recorded the next adapter design and plan under continuing implementation authorization.

### M1-5 Production Process adapter | 进行中：@2 验证器修复后复跑 | 2026-12-03

- Start after receipt repair `a89e015b`. Plan `docs/superpowers/plans/2026-12-02-production-process-adapter-implementation-plan.md`. Domain-owned lifecycle batches, exact legacy/new receipts and durable replay are the current unit.

- The project owner approved @2. Production code 17720946 passed the original immutable @1 assertion, with three downstream verifier regressions exposed by full backend. The reader repair 491c113e returned 76 passed on five targeted test files. The repaired frozen five (1,169) and 98 registered selections (742) returned zero differences. Full backend exited 1 with 19 failures. A short F temporary-root full run completed with 4 failures identical to the prior short-path run. H-A-374 records the remaining scope. M1-5 remains incomplete.

### M1-5 Temporal Process | 进行中 | 2026-12-03

- A advances shared confirmed-time scheduling and Pool receipt handoff. The shared API handoff has a durable-reopen contract test, but no production Status adapter is wired. Status remains the next family candidate and its domain lane is outside the shared Process files. Ecology awaits an Owner decision. See H-A-376, H-A-379 and the linked plan.

### M1-5 Temporal Process selection | 待门禁 | 2026-12-03

- Shared due-work selection is implemented in `5009719d`; Pool tick receipt recovery test is in `e304803f`. The six-node temporal selection, 63 Process/Pool focused tests, frozen five (1,169 nodes), and all 99 registered selections (748 occurrences) returned zero differences. The prior full backend run at the selector commit exited 1 with four previously reproduced failures; this test-only increment did not rerun the full backend. See H-A-377, H-A-379 and `docs/verification/m1-5-pool-process-handoff-20261203.md`.
- Still open: durable next-tick reconstruction by a production domain, tick/exit policy resolution, authorized temporal consumer, a production Pool-to-Process adapter, Status domain adoption, third family and remaining lifecycle commands.

### M1-5 Temporal next_tick projection | 待门禁 | 2026-12-03

- Code commit `8a3c958f8e64772684591d30cb20fa3a3a069981` adds optional committed `next_tick` and `scheduled_world_tick` projection fields, validates that a Process step matches its scheduled tick, and retains legacy checkpoint compatibility. This is shared projection state only. No Owner writer, EventSchema, scheduler or production adapter was added.
- Evidence: `docs/verification/m1-5-temporal-next-tick-20261203.md`. Focused Process/Pool/Status/Ecology tests returned 100 passed. Temporal selection 9, frozen five 1,169 occurrences, and 99 registered selection files covering 751 occurrences all returned zero problems/improvements. Full backend exited 1 with 4 failures, 11069 passed, 2 skipped, 2 xfailed, 227 warnings. All four failed nodes match the immediately prior full backend run.
- The code slice can be reverted independently while later code does not consume its temporal projection fields. A worktree import and Python 3.12.2 were verified. Harness all remains unrun.

### M1-5 Status temporal effect input | 待输入 | 2026-12-03

- Formal mapping names Status as a temporal Process family, but committed `StatusTagDefinition` only has modifier templates and expiry; no package declares `temporal_effects:`. Production migration needs a domain-authored target Pool, quantity per tick, tick policy/cadence and exit condition. See `docs/verification/m1-5-status-effect-source-audit-20261203.md` and H-A-381.

### M3-3 Adventure Basic fixture receipt validation | 待门禁 | 2026-12-03

- Code `7e114728` routes the fixed scenario fixture retry through `replay_duplicate`. RED reproduced corrupted receipt acceptance. Exact-commit focused tests passed 37 nodes; the registered one-node selection and frozen five selections `24/12/87/56/990` returned zero differences. Exact-commit full backend returned `5 failed, 11069 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The recovery-measurement failure passed in isolation after clearing inherited `GIT_CONFIG_*` (`1 passed, 2 warnings`), but the full suite was not rerun. Evidence: `docs/verification/m3-3-adventure-fixture-replay-20261203.md`, H-A-383.

### M3-3 Frost due-finish replay receipt validation | 待门禁 | 2026-12-03

- A repaired the two legacy/canonical Frost due-finish duplicate branches in unassigned `construction_production_runtime.py` under the user's continuing full Thread A authorization. Code SHA `4be76d4a5d7ce57b1762063501ef9b105769865f`; comms notice is in `comms/2026-12-03-thread-a.md`.
- Corrupted `resulting_stream_revisions` RED tests failed before the repair. Focused Ecology, canonical hazard and Production run-receipt tests returned `52 passed, 2 warnings`. The registered selection returned `2/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-frost-replay-receipts-20261203.md`; raw output under `F:/paralls-verification/thread-a/m3-3-frost-replay-*`.
- Full backend and Harness all were not run. M3-3 remains in progress; this closes only these two Frost retry branches.

### M3-3 Construction maintenance-state replay receipt validation | 待门禁 | 2026-12-03

- A repaired the `apply_maintenance_state` duplicate branch in the unassigned Construction/Production runtime under continuing user authorization. Code SHA `ef5bb71cea43c89993e10783c049181eae048efd`; scope notice is recorded in `comms/2026-12-03-thread-a.md`.
- RED reproduced a corrupted resulting-revision receipt returned as a successful duplicate. Four focused maintenance-state/lifecycle test files returned `62 passed, 2 warnings`. The registered selection returned `1/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-maintenance-state-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-*`.
- Full backend and Harness all were not run. M3-3 remains in progress; this closes only this retry branch.

### M3-3 Maintenance obligation open replay receipt validation | 待门禁 | 2026-12-03

- A repaired the duplicate retry in `open_maintenance_state_obligation` in the unassigned Construction/Production runtime under continuing user authorization. Code SHA `534024b2a048bfc02bb8e86831d7711cd0112086`; notice is recorded in `comms/2026-12-03-thread-a.md`.
- RED reproduced acceptance of a corrupted resulting-revision receipt. Four focused maintenance-state/lifecycle files returned `63 passed, 2 warnings`; the new selection returned `1/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-maintenance-open-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-*`.
- Full backend and Harness all were not run. M3-3 remains in progress; this closes only this obligation-open retry branch.

### M3-3 Maintenance obligation settlement replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `0a4cf7893c95472b398fc74b28de4004fdcaee2c` validates the complete shared replay receipt before returning a duplicate maintenance obligation settlement. TDD RED reproduced accepting a corrupted resulting revision map. Five focused files returned `81 passed, 2 warnings`; the registered regression selection and frozen five `24/12/87/56/990` had zero differences. Evidence: `docs/verification/m3-3-maintenance-settle-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-maintenance-settle-*`.
- Full backend and Harness all were not run. Other malformed receipt fields and durable reopen remain untested for this branch. The runtime is unassigned in BOUNDARIES, with bounded scope notice in `comms/2026-12-03-thread-a.md`; M3-3 remains in progress.

### M3-3 Production completed-work evidence replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `3dd6f39b85b0fa94394b38f1295f3c83c680a5ee` validates the shared durable replay receipt before returning duplicate completed-work evidence. RED reproduced acceptance of a corrupted result revision map. Four focused consumer test files returned `40 passed, 2 warnings`; the one-node selection and frozen five `24/12/87/56/990` had zero differences. Evidence: `docs/verification/m3-3-production-evidence-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-production-evidence-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. The Construction/Production runtime is unassigned by BOUNDARIES, with bounded scope notice in comms. M3-3 remains in progress.

### M3-3 Facility acquisition replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `33e42a2ea4f7ef6b194ce9b3e9abb1cfa036931f` validates the shared durable receipt before returning duplicate facility acquisition. RED reproduced acceptance of a corrupted result revision map. Five focused files returned `67 passed, 2 warnings`; the registered regression selection and frozen five `24/12/87/56/990` all had zero differences. Evidence: `docs/verification/m3-3-facility-acquisition-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-facility-acquisition-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. M3-3 remains in progress.

### M3-3 Public project step replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `6044f6266e4cf9263305f53762514e6e09eb8b3d` validates the shared replay receipt before returning duplicate project-step completion. It preserves the accepted new-command-ID retry behavior and existing domain error contract. RED reproduced accepting a corrupted result revision map. Two focused files returned `9 passed, 2 warnings`; the registered selection and frozen five `24/12/87/56/990` had zero differences. Evidence: `docs/verification/m3-3-public-project-step-replay-receipts-20261203.md`; raw output under `F:/paralls-verification/thread-a/m3-3-public-project-step-*`.
- Full backend, Harness all, malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES, with the bounded scope recorded in comms. M3-3 remains in progress.

### M3-3 Facility repair replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `12a10dc1435fc628710a2e2e2f91f29996e4b311` validates the complete replay receipt before returning duplicate facility repair and preserves `idempotency_key_reused`. RED reproduced acceptance of a corrupted result revision map. Focused repair/compensation/lifecycle tests returned `103 passed, 2 warnings`; registered regression and frozen five `24/12/87/56/990` had zero differences. Evidence: `docs/verification/m3-3-facility-repair-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-facility-repair-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production is unassigned in BOUNDARIES, with bounded scope notice in comms. M3-3 remains in progress.

### M3-3 Facility repair compensation replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `32f1e98c1a849af1de0acc0a1ee2c0bc8192a162` adds complete shared receipt validation to `compensate_facility_repair` duplicate retries while retaining event-level checks and `idempotency_key_reused`. TDD RED reproduced a corrupted `resulting_stream_revisions` map returning success; the repaired path rejects it without changing the store snapshot.
- Nine focused repair/maintenance-state/construction files returned `160 passed, 2 warnings`. The registered M3-3 repair selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-facility-repair-compensation-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-*`.
- Full backend, Harness all, malformed receipt variants beyond the resulting revision map, and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes only the compensation retry branch; M3-3 remains in progress.

### M3-3 Bakery reinforcement replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `fede003dca541552dfa48873f059dbad5ceb156e` adds full shared receipt validation to `reinforce_bakery_facility` duplicate retries while preserving the event-level request checks and existing reused-key error. TDD RED reproduced acceptance of a corrupted `resulting_stream_revisions` map; the repaired path rejects it without changing the store snapshot.
- Four focused files returned `45 passed, 2 warnings`. Registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-bakery-reinforcement-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-bakery-reinforcement-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes only the bakery reinforcement retry branch; M3-3 remains in progress.

### M3-3 Construction job start replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `e1eb866f3a9c9fa69382d0171eeb3f9975962525` adds complete shared receipt validation to `start_construction_job` retries while preserving request/event checks and `idempotency_key_reused`. TDD RED reproduced a corrupted `resulting_stream_revisions` map being accepted; the repaired path rejects it without writes.
- Five focused construction/job/recipe files returned `74 passed, 2 warnings`. Registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-construction-job-start-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-construction-job-start-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes only the job-start retry branch; M3-3 remains in progress.

### M3-3 Construction job completion replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `f00e05f92faca225682e81405340a7c768867f3e` adds complete shared receipt validation to `complete_construction_job` retries while preserving request/event checks and `idempotency_key_reused`. TDD RED reproduced a corrupted result revision map being accepted; the repaired path rejects it without changing the store snapshot.
- Five focused construction/job/recipe files returned `75 passed, 2 warnings`. Registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-construction-job-complete-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-construction-job-complete-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes only the job-completion retry branch; M3-3 remains in progress.

### M3-3 Construction job failure replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `bb9e817b74d907c518372d62808f74df7d5fe42c` adds complete shared receipt validation to `fail_construction_job` retries while preserving failure-reason comparison and `idempotency_key_reused`. TDD RED reproduced accepting a corrupted `resulting_stream_revisions` map; the repaired path rejects it without changing the store snapshot.
- Five focused construction/job/recipe files returned `76 passed, 2 warnings`. Registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-construction-job-failure-replay-receipts-20261203.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-construction-job-failure-*`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes only the job-failure retry branch; M3-3 remains in progress.

### M3-3 Facility operational verification replay receipt validation | 待门禁 | 2026-12-03

- Code `1724c7736f303828bcdb228c9a36ff3d2f05e465` validates the complete duplicate receipt for `verify_facility_operationally`, preserving the reused-key error and persisted event shape. The corrupted result-revision regression was RED before the fix and passes without writes after it.
- Focused test file: `22 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-facility-operational-verification-replay-receipts-20261203.md`.
- Other malformed receipt fields, durable reopen, full backend and Harness all were not run. M3-3 remains in progress.

### M3-3 Production output certification replay receipt validation | 待门禁 | 2026-12-03

- Code `3abda0b3e0e8ffad28d16f1bcaefa699ddda2b6a` validates duplicate output-certification receipts through the shared replay verifier while retaining family/cause/correlation checks and the existing reused-key error.
- Six related files returned `75 passed, 6 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-production-output-certification-replay-receipts-20261203.md`.
- Other malformed receipt fields, durable reopen, full backend and Harness all were not run. M3-3 remains in progress.
### M3-3 Mill-flour certification replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `e25679a9051b248ef4db0e8021aae2bc03844445`; exact-commit six-file suite `76 passed, 6 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- P-1 scanned five credential-pattern families across additions with zero hits.
- Evidence: `docs/verification/m3-3-mill-flour-certification-replay-receipts-20261203.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-03/` and `...-04/`.
- M3-3 remains in progress. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES, with bounded scope notice under continuing Thread A authorization.
### M3-3 Facility public-use replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `49052663bcb47ad198684681d662c3184439ee12`; exact-commit three-file suite `20 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-facility-public-use-replay-receipts-20261203.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-01/` and `...-02/`.
- M3-3 remains in progress. Full backend, Harness all, other malformed receipt fields, durable reopen, and the separate reinforced-mill public-use command were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms.
### M3-3 Reinforced-mill public-use replay receipt validation | 待门禁 | 2026-12-03

- Code SHA `a0a5e5a2eb12fe0457d7c33972b04ccad9aefaba`; exact-commit three-file suite `13 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-mill-reinforced-public-use-replay-receipts-20261203.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-mill-reinforced-public-use-replay-a0a5e5a2-20261203-01/` and `...-02/`.
- M3-3 remains in progress. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms.
### M2-2 Pool initialization event time input | 待门禁 | 2026-12-03

- Code SHA `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`; exact-commit Pool suite `22 passed, 2 warnings`; registered selection `2/0/0`; frozen five `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m2-2-pool-initialize-event-time-20261203.md`; raw output: `F:/paralls-verification/thread-a/m2-2-pool-init-time-d2db862f-20261203-01/` and `...-02/`.
- This closes the A-owned Pool initialization timestamp input only. Morale writer forwarding, `GameplayReadAs` assembly, session/clock binding and `main.py` route remain outstanding. M2-2/U7 remains incomplete.
### M2-2 Organization hierarchical reference support | 待门禁 | 2026-12-03

- Code SHA `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`; exact-commit qualification suite `40 passed, 2 warnings`; registered selection `1/0/0`; frozen five `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m2-2-organization-hierarchical-ref-20261203.md`; raw output: `F:/paralls-verification/thread-a/m2-2-organization-ref-7fa0ea22-20261203-01/` and `...-02/`.
- This resolves the A-owned `organization:garrison:east@1` input rejection in R-B-003. Morale writer and positive reader route are not included. M2-2/U7 remains incomplete.

### M2-2 Morale initialization event time propagation | 待门禁 | 2026-12-03

- Code SHA `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` forwards the committed casualty `event_time` through `MoraleRefoldAuthority.initialize` to the first Pool initialization event. The RED regression observed initialization time `None` beside adjustment time `42`; the exact-commit focused suite returned `28 passed, 2 warnings`.
- Exact-commit `m2-2-morale-event-time` and M1-3 Pool selections returned `2/0/0` and `50/0/0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero differences. Evidence: `docs/verification/m2-2-morale-init-event-time-20261203.md`.
- This completes only A's timestamp propagation input. The full backend, Harness all, production command assembly, and B's positive `GameplayReadAs` verification remain outstanding. M2-2/U7 remains incomplete.

### A full backend at pushed tip 6a18f5ef | 未通过 | 2026-12-04

- Exact source HEAD `6a18f5ef982a92299cbdab52966d766c48611df5` returned `5 failed, 11096 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Four failures are the missing optional tokenizer, two existing Godot type-resolution probes, and Population cold-ready report shape. The fifth was an inherited `GIT_CONFIG_VALUE_0` environment failure; the same recovery measurement node passed alone after removing inherited `GIT_CONFIG_*` variables.
- Evidence `docs/verification/a-full-backend-current-tip-20261204-6a18f5ef.md`; raw output `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-20261203-01/`. This is current-tip full-backend evidence and remains a failed run. Harness all was not run.

### M1-5 Process selection current-tip revalidation | 待门禁 | 2026-12-04

- At A tip `891c55c532d3fb2bca254670153aadd81ca6c93b`, the registered Production Process @2 selection returned `28/0/0`, and the shared temporal Process selection returned `9/0/0`. Python 3.12.2, SQLite 3.43.1 and A-worktree import were verified.
- Evidence `docs/verification/m1-5-current-tip-process-selections-20261204-891c55c5.md`; raw output `F:/paralls-verification/thread-a/m1-5-current-tip-891c55c5-20261204-01/`. The current-tip full backend result is recorded separately and remains failed. The selections do not close M1-5.

### M3-3 A-owned replay current-tip recheck | 待门禁 | 2026-12-04

- HEAD `69a6f4f49e381f3a3428e4dc7d7f5fdceca8e468`，代码与 `6a18f5ef` 相同。11 个 A-owned Owner/receipt 定向测试文件返回 `144 passed, 2 warnings`；Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。
- AST 清点 8 个 A-owned runtime，仅发现 Ownership 市政凭证与 Morale casualty refold 两个直接幂等记录 lookup，均在重复返回前调用 `replay_duplicate`。静态清单和原始测试日志见 `docs/verification/m3-3-a-owned-replay-current-tip-20261204-69a6f4f4.md` 及 `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261204-69a6f4f4-02/`。
- 这是 A-owned 候选路径复核，不关闭 M3-3。冻结五组选集、全部登记选集、Harness all 和全量 backend 未在本单元重跑。

### M3-3 bounded project budget step replay receipt | 待门禁 | 2026-12-04

- Code/test commit `6b6aab795c986be0a8dfaea494f9f108b9a7a25f` validates duplicate receipts with `replay_duplicate` before preserving the existing source/correlation checks. Persisted event shape and success semantics are unchanged; corrupted receipts return the existing reused-key rejection without writes.
- RED reproduced `committed=True` with a forged `resulting_stream_revisions`. Exact-commit focused tests returned `24 passed, 2 warnings`; the new registered selection returned `2/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Evidence: `docs/verification/m3-3-bounded-project-budget-step-replay-20261204.md`; raw results under `F:/paralls-verification/thread-a/m3-3-bounded-project-step-committed-6b6aab79-20261204-01/`.
- This closes one retry branch only. Full backend and all registered selections were not run for this unit; M3-3 remains in progress.

### M3-3 facility identity upgrade replay receipt | 待门禁 | 2026-12-04

- Code/test commit `18296cdcd5632d088e5d8abcfd50efb7ce05e2bc` validates duplicate receipts through shared `replay_duplicate` before existing event checks. RED reproduced corrupted `resulting_stream_revisions` returning `committed=True`; exact-commit focused suite returned `9 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-identity-upgrade-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt fields, and durable reopen were not run for this unit. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.
- Follow-up code/test `1786e7b90bf96b61732b2e95d37eb71b4a0aaa71` rejects a consistently corrupted persisted event payload that retained a valid receipt. Exact-commit four-file tests returned `52 passed, 2 warnings`; selection `4/0/0`; frozen five `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-identity-upgrade-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-identity-upgrade-payload-exact-1786e7b9-20261204-01/`. Durable reopen and broader gates remain unrun.

### M3-3 package facility transform replay receipt | 待门禁 | 2026-12-04

- Code/test commit `2b1524d006888287e7aa5967825f0053c5794c5a` validates package-declared facility transform duplicate receipts through shared `replay_duplicate`. RED reproduced a corrupted `resulting_stream_revisions` map being accepted; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-package-facility-transform-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-package-facility-transform-replay-20261204-01/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run for this unit. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 mill reinforcement replay receipt | 待门禁 | 2026-12-04

- Code/test commit `1c981c30476f1c597f437662c95d45b7aad721db` validates `reinforce_mill_from_package` duplicate receipts with shared `replay_duplicate`. RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-mill-reinforcement-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 facility lifecycle transition replay receipt | 待门禁 | 2026-12-04

- Code/test commit `27613be4a864b3bd165ef1984666ecf0be2a588a` validates lifecycle transition duplicate receipts through shared `replay_duplicate`. RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `12 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-lifecycle-transition-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 reinforced mill decommission replay receipt | 待门禁 | 2026-12-04

- Code/test commit `f2ed3118e0de555200a50e48186eb5b728bd9fee` validates `decommission_reinforced_mill` duplicate receipts through shared `replay_duplicate`. RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-mill-decommission-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 seasonal Ecology maintenance replay receipt | 待门禁 | 2026-12-04

- Code/test commit `b06d44adfe9adbda01a313156a150a3a19a0c658` validates seasonal maintenance duplicate receipts with shared `replay_duplicate`, preserving Ecology source and command checks. RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `11 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-seasonal-maintenance-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 weather-front construction maintenance replay receipt | 待门禁 | 2026-12-04

- Code/test commit `4d24908ded9cd36bf0321e022361efa02a663547` validates single-target weather-front maintenance receipts with shared `replay_duplicate` before checking the exact propagation. RED reproduced a forged result revision map returning committed success; exact-commit focused tests returned `12 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-weather-front-maintenance-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-20261204-02/`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains in progress.

### M3-3 weather-front construction fanout replay receipt | 待门禁 | 2026-12-04

- Code/test SHA `fa8089abb80b8b694522453ebba06eeffefc1e1b` validates the complete persisted duplicate receipt for two-stream weather-front maintenance fanout. The corrupt `resulting_stream_revisions` regression now rejects without writes.
- Exact-commit focused suite returned `73 passed, 2 warnings`; the dedicated existing-node selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990` with zero problems and improvements. Evidence `docs/verification/m3-3-weather-front-construction-fanout-replay-receipts-20261204.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-03/` and `...-05/`.
- This closes only the fanout retry branch. Full backend, Harness all, all registered selections, other corrupt receipt fields and durable reopen remain unrun. M3-3 remains in progress.

### M3-3 recipe production start replay validation order | 待门禁 | 2026-12-04

- Code/test SHA `9df65ab1434e66dc044c9c3756a94a07883e6fd6` ensures persisted receipt validation happens before recipe-start duplicate event dereference. A missing referenced event now returns `owner_replay_event_missing` without writes instead of raising `KeyError`.
- Exact-commit focused tests returned `63 passed, 2 warnings`; dedicated selection `2/0/0`; frozen five selections `24/12/87/56/990`, zero problems and improvements. Evidence `docs/verification/m3-3-recipe-production-start-replay-order-20261204.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-20261204-02/` and `...-red-01/`.
- This closes one retry-order defect. Full backend, Harness all, other malformed receipt fields and full package Process lifecycle remain unrun. M3-3 and M1-5 remain incomplete.

### M3-3 recipe production finish malformed legacy payload replay | 待门禁 | 2026-12-04

- Code commit `c5da751823e3941a75d05c3f015de87308ad5ca6` rejects persisted singleton run receipts with missing or invalid `facility_ref` / `run_ref` before lifecycle detection can raise `KeyError`. Exact-commit focused tests returned `61 passed, 2 warnings`; registered Production Process selection `28/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence `docs/verification/m3-3-recipe-finish-malformed-legacy-payload-20261204.md`; raw output under `F:/paralls-verification/thread-a/m3-3-recipe-finish-malformed-payload-exact-c5da7518-20261204-01/`. Full backend and Harness all were not run. M3-3 remains incomplete.

### M3-3 Production Process failure malformed payload replay | 待门禁 | 2026-12-04

- Code commit `b5f262ffe46c9a4d7533be771576f99899e98445` rejects a `run_failed` persisted event without valid `failure_reason` as `owner_replay_transaction_mismatch`, instead of raising `KeyError`. Exact-commit focused tests returned `71 passed, 2 warnings`; Production Process and temporal Process selections `28/0/0`, `9/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence `docs/verification/m3-3-production-failure-malformed-payload-20261204.md`; raw output under `F:/paralls-verification/thread-a/m3-3-production-failure-payload-exact-b5f262ff-20261204-01/`. Full backend and Harness all were not run. M3-3 and M1-5 remain incomplete.

### M3-3 Production Process start missing snapshot replay | 待门禁 | 2026-12-04

- Code commit `9051bfca2493fbdb63aed9cbae376ed8ebbafff2` rejects a `run_started` transaction without object-valued `recipe_snapshot` as `production_process_definition_source_missing`, preventing a duplicate-replay `KeyError`. Exact-commit focused tests returned `72 passed, 2 warnings`; Production Process/temporal Process selections `28/0/0`, `9/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Evidence `docs/verification/m3-3-production-start-missing-snapshot-replay-20261204.md`; raw output under `F:/paralls-verification/thread-a/m3-3-process-start-snapshot-exact-9051bfca-20261204-01/`. Full backend and Harness all were not run. M3-3 and M1-5 remain incomplete.

### M2-2 B Morale input blocker reconciliation | 待门禁 | 2026-12-04

- B's R-B-002 and R-B-003 interface fixes are already present on the verified A branch: Pool initialization `event_time` (`d2db862f`, with Morale forwarding in `4b2caed1`/`7a191ebd`) and hierarchical Organization references (`7fa0ea22`). Current A-tip Pool + qualification tests returned `62 passed, 2 warnings`; evidence `docs/verification/m2-2-b-morale-input-blockers-current-tip-20261204.md`, raw output `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-01/`.
- They are not yet available from `integration`. Organization qualification authority/schema/read code is already present there by static tree comparison, while Pool and Morale runtimes are absent. The merge executor must selectively transfer the Organization reference fix and a coherent Pool/Morale dependency closure. A did not modify `integration` or `main`. B's reader and replay verification remain outstanding.

### M3-3 facility identity upgrade replay compatibility | 待门禁 | 2026-12-04

- Code/test commit `e6f414d4eeaf23c7b73bc574aef8075bcfd822c9` uses the committed event's original active patch-set revision when reconstructing the retry digest. This preserves exact replay after unrelated package activation while retaining complete payload and digest validation.
- Exact detached commit tests: identity upgrade + Pool + Organization qualification, `73 passed, 2 warnings`; dedicated selection `5/0/0`; frozen five `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and detached A import verified.
- Evidence: `docs/verification/m3-3-facility-identity-upgrade-activation-replay-20261204.md`; selection `docs/verification/selection/m3-3-facility-identity-upgrade-replay.json`; raw output `F:/paralls-verification/thread-a/m3-3-identity-upgrade-replay-compat-20261204-01/`.
- This closes one replay compatibility case only. Full backend, all registered selections, Harness all and Architecture v2 acceptance remain unverified. M3-3 remains incomplete.

### M2-2 B blocker integration baseline audit | 待门禁 | 2026-12-04

- Refreshed `origin/integration` is `cd79102589670d64ac8d8b342dd91673c4d710e3`. The Organization qualification contract, registration, tests and replay dependency closure are already integrated through `f3c59c8a`, `a1e835d9`, `ee5eef2b`, and `95b649f7`. The B report that the qualification delivery is still A-only is stale against this fetched integration ref.
- R-B-003 still needs A commit `7fa0ea22`. It applied cleanly on the integration tip in an isolated worktree; qualification tests returned `40 passed, 2 warnings`. Evidence `docs/verification/m2-2-b-morale-blockers-integration-current-20261204.md`.
- R-B-002 is fixed on A by `d2db862f` plus Morale forwarding `4b2caed1`/`7a191ebd`, but current integration has neither Pool nor Morale runtime. A coherent dependency closure is required. B's positive reader and checkpoint-tail validation remain outstanding. M2-2/U7 is incomplete.
- Follow-up isolated integration candidate `b8a5a781` combines the minimal direct-base commits `9b799928` (timestamped Pool foundation) and `9761ce2f` (hierarchical Organization reference). The two commits are independent and both parent `cd791025`. Combined focused tests returned `62 passed, 2 warnings`; Pool and Organization selections returned `2/0/0` and `31/0/0`; frozen five returned `24/12/87/56/990`, all with zero differences. Evidence `docs/verification/m2-2-b-morale-blockers-integration-candidate-20261204.md`; raw output under `F:/paralls-verification/thread-a/morale-input-mergeverify-20261204-01/`. No integration/main ref changed. Full backend, Harness all, and B's reader remain unverified.

### M1-3 Pool current-tip selection revalidation | 待门禁 | 2026-12-04

- Current A code HEAD `a526136fe9a24bfc4e535a01a3d2b0835eb78465`: registered Pool selection `50 passed, 6 warnings`; frozen ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements.
- Evidence `docs/verification/m1-3-pool-current-tip-20261204-a526136f.md`; raw outputs `F:/paralls-verification/thread-a/m1-3-pool-current-tip-a526136f-20261204-01/`.
- This is current-tip selection evidence only. Full backend, Harness all, production schedule integration, subject-facing reader, and full M1-3 U1–U11 remain incomplete.

### M2-2 B Morale interface blockers current-tip recheck | 待门禁 | 2026-12-04

- At A code tip `1c0d2d5e`, `test_pool_runtime.py`, `test_morale_refold_runtime.py`, and `test_organization_qualification_runtime.py` returned `68 passed, 2 warnings`. Python 3.12.2, SQLite 3.43.1, and A-worktree import were verified. Raw output: `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-03/`.
- R-B-002 is covered by `d2db862f` and Morale forwarding `4b2caed1`/`7a191ebd`. R-B-003 is covered by `7fa0ea22`, including durable reopen/read and malformed-reference rejection in its exact-commit suite. `7fa0ea22` is independently transferable against the observed integration tree. Pool/Morale runtime foundations are absent from that tree, so timestamp code alone is not a complete integration dependency closure.
- The current-tip run verifies A code only. B's latest remote tip was not fetched in this recheck. No integration/main ref was changed. B's positive Morale GameplayReadAs and checkpoint + tail reader validation remain open; M2-2/U7 is incomplete.

### M1-5 Process checkpoint schedule consistency follow-up | 待门禁 | 2026-12-04

- Code commit `0c865a2934862510cd6002ef38a6ca933075d281` rejects invalid checkpoint schedule metadata. Test/selection commit `ebaedfd4972b98fa4de333a94708cd19dcd68547` adds a separate legacy-steps-plus-`next_tick` regression and isolates mixed temporal/legacy history. Exact RED reproduced acceptance on `ee9a2453`; current A focused tests returned `117 passed, 2 warnings`; Process selection `12/0/0`.
- Evidence `docs/verification/m1-5-checkpoint-schedule-consistency-20261204.md`; raw RED/GREEN and selection logs are under `F:/paralls-verification/thread-a/`. Frozen five selections remain zero-difference at the code SHA. Full backend returned `5 failed, 11114 passed, 2 skipped, 2 xfailed`, exit 1, with known environment/probe failures plus inherited Git configuration affecting one recovery test.
- M1-5 remains incomplete. Status temporal inputs, production scheduler/tick authority and domain Process adoption remain open.

### M1-5 Production projector receipt source validation | 待门禁 | 2026-12-04

- Code/test/selection commit `df69251738f516d199f2ce9c3ee1977daa22fbb6` binds Process lifecycle projection to a committed `recipe_production@2` run. RED reproduced acceptance of a forged uncommitted lifecycle event matching a legacy run. Exact-commit focused tests returned `118 passed, 2 warnings`; Process, checkpoint and temporal selections returned `29/0/0`, `37/0/0`, and `12/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences after a fresh-temp rerun of shared-replay. Full backend returned `4 failed, 11117 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. All four failures reproduced at parent `e5aaf5d5`.
- Evidence `docs/verification/m1-5-projector-receipt-validation-20261204.md`; raw output under `F:/paralls-verification/thread-a/m1-5-projector-receipt-*20261204*`. This closes one projector provenance case. M1-5 remains in progress.

### M3-3 Recipe production failure retry tick identity | 待门禁 | 2026-12-04

- Code/test/selection commit `661f2bbf` rejects a `run_failed@1` retry whose tick differs from persisted `failed_tick`; RED reproduced erroneous duplicate success, and the rejection returns `recipe_production_failure_idempotency_reused` with zero writes. Exact-commit focused tests returned `120 passed, 2 warnings`; registered Production Process selection returned `30/0/0`; frozen five selections `24/12/87/56/990`, all zero differences.
- Full backend returned `5 failed, 11116 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. One Population recovery measurement failure came from inherited Git config and passed when rerun in a clean process environment. The other four failures were missing `tokenizers`, two Godot parser probes and Population cold-ready `resource_bounds`. Full suite was not rerun after environment cleanup.
- Evidence `docs/verification/m3-3-recipe-production-failure-retry-tick-20261204.md`; raw output under `F:/paralls-verification/thread-a/m3-3-recipe-failure-tick-*20261204-01/`. This closes one bounded retry case only. M3-3 and M1-5 remain incomplete; Production Gate values remain unconfigured.

### M2-2 Morale reader 依赖交付 | 待门禁 | 2026-12-04

- R-B-003 独立交付 `9761ce2f836c134dd838a60f94ba70a301b10d4b`，待合并执行者门禁。R-B-002 已在 A 验证，共同基线仍需 Pool/Morale 底座。
- B reader 在 A `0c448e32` 的隔离组合中通过定向测试和真实初始化后的持久重开读取探针。U7 的跨阵营、真实伤亡正向读取和 checkpoint + tail 由 B 继续验证。见 H-A-436。

- Pool 时间底座子片待门禁。Pool/OwnerCommitBuilder、生产 EventSchema/P-3 与初始化时间的独立交付为 `9b7999289b4474f81d5802e134efd62f1803842a`，远端 `origin/thread-a/pool-reader-foundation-20261204`，直接基于 `cd79102589670d64ac8d8b342dd91673c4d710e3`。定向 `58 passed, 2 warnings`，冻结五组 `24/12/87/56/990` 各为 `problems=0 improvements=0`。原始日志 `F:/paralls-verification/thread-a/pool-integration-foundation-20261204-02/`。 Morale reader 依赖闭包仍进行中，见 H-A-437。

- Morale runtime 子片待门禁，独立交付 `ff071185d205a04c5fc695879d0e6d23f43e8561`，定向 80 passed，冻结 ownership 和 shared-replay 零差异。Reader 与 Resolver 接入仍进行中。见 H-A-438。

- Morale 历史联测已覆盖伤亡前后与资格撤销、跨阵营隔离。仍需验证名单写入的生产 EventSchema assembly 与 GameplayReadAs 依赖闭包，见 H-A-439。

- Morale 子片更新至 4cd88e52，Stormnight 严格 registry 的名单写入与重开已验证，待门禁。见 H-A-440。

- M2-2 Information runtime 子片 22d86cd4 待门禁。FactType 事件映射、规则包加载与 GameplayReadAs 共同交付仍进行中。见 H-A-441。

- Information 共享读取入口子片 1263ac17 待门禁，Morale reader 和规则包接线仍进行中。见 H-A-442。

- Morale 规则包与依赖 57f18e7c 待门禁，已与 B reader 隔离验证。生产接线与 checkpoint + tail 待验证，见 H-A-443。

- Morale 交付 57f18e7ca89b7cdd182ac767449fb3c137312a13 已补齐冻结五组精确提交证据，待门禁。见 H-A-444。

- Morale 交付 tip 更新至 `5872b12b`，兼容 LifeState 旧包，交付树两份登记选集零差异，待门禁。见 H-A-445。

- 5872b12b 冻结五组复验零差异，全量退出 1，失败复验见 H-A-446。Morale 交付仍待门禁。

- 5872b12b 短路径全量复验退出 1，剩余三项均在 integration 基线复现。Morale 交付待门禁，见 H-A-447。

- M2-2 Morale 交付 `5872b12b` 待门禁，R-B-002/R-B-003 已在交付闭包。B reader 隔离组合 `844e72b1` 定向 72 项通过，验证 SQLite 重开、非空尾放与全量回放等价、伤亡前后读值和阵营隔离。生产入口和 B 的验收仍待完成，M2-2/U7 保持开放。见 H-A-448。

- M2-2 / M6-5 Presence 历史输入证据已补，测试 `386bdd87`。已验证 tick 700 的破口与 tick 701 的独立评估，重开恢复时保留原 tick、来源 revision 和结果。B 的主体 reader 验收及共同基线交付仍待推进。见 H-A-449。

- M1-5 待决子项 | 阻塞 | Production @2 的 legacy/canonical Frost 终态均绕过 Process batch，两个真实调用探针都复现回放拒绝。需裁定领域 writer 接线与可能已持久化的异常终态处置。见 H-A-451；共享 semantic writer 触达范围仅静态。

- M1-5 待决补充 | H-A-452 确认两条 Semantic 结算路径同样能写已迁移运行的单事件终态。Production Owner receipt 与 Semantic receipt principal 边界需一并裁定。

- M2-2 Presence 历史输入 | 待门禁 | Pool 底座独立提交 `ad4cc2cd`，Morale 闭包接续提交 `2647362e`，按共同基线择一。已验证输入，B 的主体 reader 和生产 session/clock 仍待验收。见 H-A-453。

### M1-5 Production Process terminal owner receipts | 进行中 | 2026-12-04

- Scope is the Production @2 Frost and Semantic finish paths plus explicit reconciliation for existing singleton `run_finished` transactions. Keep @1 receipts unchanged. The domain-Owner stream decision is already in force, and the user authorized autonomous A continuation.
- Design and test plan are in `docs/verification/m1-5-process-terminal-owner-design-20261204.md` and `docs/verification/m1-5-process-terminal-owner-plan-20261204.md`. Unassigned Semantic and Construction/Production path notice is recorded in `comms/2026-12-04-thread-a.md`.
- Implementation and evidence are in `docs/verification/m1-5-process-terminal-owner-evidence-20261204.md`. The 121-test Production/Semantic/Frost regression passed. Five frozen selections and all 130 registered selections returned zero differences, covering 817 registered test-node executions.
- Full backend on the verified worktree returned `5 failed, 11127 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The five failed nodes match H-A-458's earlier full-run failure names. This is not a full-suite pass.
- Full-suite execution preceded a mechanical helper-signature cleanup. The final worktree received focused, registered, and frozen-selection reruns, but not another full backend run.
- Active @2 Frost and Semantic finish vectors, exact retry, additive historical reconciliation, full replay, checkpoint-plus-tail, and invalid-input zero-write behavior are covered. The terminal-receipt slice is verified at these stated depths. Broader M1-5 remains in progress.

### M1-3 Pool current A-tip selection revalidation | 进行中 | 2026-12-04

- At A tip `848a958c2bef27b589e428b3f6f58d942222773a`, registered Pool selection returned `50/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Relevant Pool/Morale/Facility/OwnerCommitBuilder code is unchanged since `a526136f`.
- Evidence `docs/verification/m1-3-pool-current-tip-20261204-848a958c.md`; raw output `F:/paralls-verification/thread-a/m1-3-current-tip-848a958c-20261204-01/`.
- Full backend, Harness all, M1-3/U7 reader, production temporal scheduling/settlement, migration probe and remaining U1–U11 were not run or remain incomplete. M1-3 remains in progress.

### M6-5 Versioned Facility Gate content | 待门禁 | 2026-12-04

- A implementation and package content are recorded in H-A-462 and `docs/verification/m6-5-versioned-gate-content-20261204.md`.
- Focused suite with the specified Python 3.12.2: `265 passed`. M6-5 registered selections: `5/19/26/3/3/8/29/6`, zero problems/improvements. Frozen five: `24/12/87/56/990`, zero differences.
- Backend full suite: `5 failed, 11131 passed, 2 skipped, 2 xfailed`, exit 1. Four failures are external tokenizer, two Godot type-resolution probes, and Population cold-ready evidence. The fifth recovery-node file-access failure passed isolated retry. Harness `all` stopped at the docs profile (`superpowers_specs_have_plans=missing`).
- A-branch startup and deployment-archive composition verified. Live deployment, Unreal transport, complete siege, remaining M6-5 criteria, and Architecture v2 acceptance remain unverified. No integration/main branch update.

### M1-3 Pool current A-tip audit | 进行中 | 2026-12-05

- At A code tip `a1111f3b63e0a5899ddbd640785966a601574456`, focused Process/Production/Pool/Status/Ecology tests returned `136 passed, 2 warnings`. M1-3 Pool and Pool Owner selections returned `50/0/0` and `1/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences.
- Current `rg` call inventory found no production caller of `PoolAuthorityService.integrate`. Production temporal scheduling still needs an owner-defined rate-bearing Pool declaration and world-window boundary contract. Evidence: `docs/verification/m1-3-pool-current-tip-audit-20261205.md`; raw output: `F:/paralls-verification/thread-a/m1-5-current-a1111f3b-20261204-01/`.
- No code changed. Full backend and Harness `all` were not run. M1-3/M1-5 remain incomplete.

### M2-2 B Morale interface current A-tip verification | 待门禁 | 2026-12-05

- At A HEAD `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4`, `test_pool_runtime.py` and `test_organization_qualification_runtime.py` returned `62 passed, 2 warnings`. Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` were verified.
- This confirms current A code supports timestamped Pool initialization and valid hierarchical Organization references. The independently reviewable integration candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, as recorded in H-A-460.
- Evidence: `docs/verification/m2-2-b-morale-interfaces-current-a-tip-20261205.md`; raw output: `F:/paralls-verification/thread-a/morale-interface-current-tip-b96e5f3e-20261205-01/`. B's positive reader and checkpoint-plus-tail acceptance, full backend, and Harness `all` were not run.

### M6-5 approved versioned Facility Gate current-tip revalidation | 待门禁 | 2026-12-05

- Project-owner approval reconfirmed the existing `gate-03` values. At A HEAD `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4`, the focused Facility, M6-5, Information wiring, Owner declaration, package validator, and package migration suite returned `265 passed, 6 warnings`. Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` were verified.
- Evidence is recorded in `docs/verification/m6-5-versioned-gate-content-20261204.md`; raw output is under `F:/paralls-verification/thread-a/gate-content-current-tip-b96e5f3e-20261205-01/`. Full backend, all registered selections, Harness `all`, deployment, live Unreal transport, and complete siege were not run in this revalidation.

### M1-3 Pool window integration event time | 待门禁 | 2026-12-05

- Code/test/selection commit `4659e28966bd2104ee0f5f79b94ed7295437d829` adds optional `event_time` propagation through `PoolAuthorityService.integrate` to the existing adjustment, digest, and persisted event-envelope path.
- Pool focused tests returned `23 passed, 2 warnings`. M1-3 registered selection returned `51/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m1-3-pool-integration-event-time-20261205.md`; raw logs under `F:/paralls-verification/thread-a/pool-integrate-event-time-final-20261205-01/` and `pool-integrate-event-time-selections-20261205-01/`.
- Production scheduler caller and domain-authoritative rate/window inputs remain absent. M1-3/M1-5 remain in progress. Harness `all` was not run.
- Current full backend on the exact Pool integration code returned `18 failed, 11119 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fourteen nested Population harness-evidence failures were caused by the long F: run path and the test file passed `40/40` with a short F: temp root. Four failures remain: missing optional `tokenizers`, Task45/Task8 Godot type-resolution probes, and Population cold-ready resource bounds. Full evidence and raw outputs are in `docs/verification/m1-3-pool-integration-event-time-20261205.md`.

### M3-3 / M1-5 Production finish output replay | 待门禁 | 2026-12-05

- Fixed `ConstructionProductionAuthority.settle_finish_run` replay matching to include persisted output quantity, output quality, and recipe provenance. Three RED cases on detached parent `7675d6da` incorrectly returned `duplicate_replayed`; GREEN rejects changed inputs with zero writes and preserves exact retry.
- Focused Production/Process regression: `71 passed, 2 warnings`. Production adapter selection `33/0/0`; all 130 registered selections executed 821 nodes with zero problems/improvements; frozen five `24/12/87/56/990`, all zero differences.
- Full backend returned `5 failed, 11135 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Recovery failure from inherited `GIT_CONFIG_VALUE_0` passed isolated clean-environment rerun. Other four nodes match the previously recorded failure names. This is not a full-suite pass.
- Evidence: `docs/verification/m3-3-production-finish-output-replay-20261205.md`; raw logs `F:/paralls-verification/thread-a/production-finish-replay-*20261205-*` and `F:/pv/ta/production-finish-replay-full-20261205-01/`. The Construction runtime remains unassigned in BOUNDARIES; scope was notified in `comms/2026-12-05-thread-a.md`. M1-5 and Architecture v2 remain incomplete.

### M2-2 Morale GameplayReadAs 接线 | 待门禁 | 2026-12-05

- 当前工作区已接入 `fact:unit:garrison-east:morale` 的 `GameplayReadAs` reader，使用 Organization `qualification_at(organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` 和 Pool `projection_at`。
- 生产 `M6_5SiegeRuntime` 已把已构造的 `morale` authority 传入 reader。未新增生产 WebSocket 命令或 Owner。
- 定向 Morale reader `4 passed, 2 warnings`，Morale/Organization/Information 联测 `72 passed, 2 warnings`。证据 `docs/verification/m2-2-morale-read-as-20261205.md`。
- B 仍需在其分支完成跨角色/跨阵营、session binding、持久重开与 checkpoint + tail reader 选择集。全量 backend、Harness all、实时 Unreal 与完整 siege 未运行。M2-2/U7 未完成。

### M2-2 Morale durable reopen/checkpoint-tail 补充 | 待门禁 | 2026-12-05

- 提交 `fd7fbdae32ee3891fd56b648a7a500799b16b92f`：本轮只增加 A 侧测试覆盖，未改生产 runtime。	est_morale_read_as.py 与 Organization qualification 联测返回 `45 passed, 1 warning`。
- 证据 `docs/verification/m2-2-morale-reader-reopen-checkpoint-tail-20261205.md`，原始输出 `F:/paralls-verification/thread-a/morale-reader-reopen-checkpoint-tail-20261205-04/`。
- 该向量验证 durable reopen、撤销后历史读取和 checkpoint + tail 与 full replay 等价。B 的完整 reader 选择集、Gateway/session 接线、全量 backend、Harness all 和完整 siege 仍待验证。M2-2/U7 未完成。

### H-A-473 | Approved versioned Facility Gate current-tip revalidation

- Tested A HEAD `3cb4b0f0ea9e41fbbfb5faa69d1a1de82ba4d176` with the existing versioned Gate packages. The approved values are Pool bounds `0–100`, initial `100`, breach hysteresis `40/45`, and battering-ram impact `-20`.
- **已验证：** focused package/Facility/M6-5/Information/Owner/validator/migration suite returned `265 passed, 6 warnings in 11.08s`, exit `0`, with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` in the A worktree.
- Evidence: `docs/verification/m6-5-versioned-gate-content-current-tip-20261205.md`; raw output `F:/paralls-verification/thread-a/gate-content-current-tip-3cb4b0f0-20261205-03/`.
- **未验证：** values on `integration` or deployment, full backend, Harness `all`, live Unreal transport and complete siege. Historical board entries saying Gate values were unconfigured refer to the pre-package state and are superseded by the approved package evidence. This does not complete M6-5 or Architecture v2.

### M2-2 Morale WebSocket session route | 待门禁 | 2026-12-05

- A added the shared-boundary `morale_read` envelope route. It validates the exact payload, active session binding, actor scope, authoritative world tick and registered Morale definition, then delegates historical qualification and Pool projection to `GameplayReadAs`. Unauthorized, future-tick and unavailable history fail closed without writes.
- Focused regression returned `63 passed, 5 warnings` with Python 3.12.2, SQLite 3.43.1 and A-worktree import verified. Evidence `docs/verification/m2-2-morale-websocket-route-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-route-regression-20261205-02/`.
- B still needs broader selector/session acceptance on the shared baseline. Cross-role/faction matrix, production Gateway deployment, full backend, Harness `all`, live Unreal and complete siege remain unverified. M2-2/U7 remains open.

### M2-2 Presence WebSocket session route | 待门禁 | 2026-12-05

- A added the `presence_read` WebSocket route using the bound actor, authoritative world clock and existing historical `GameplayReadAs` reader. Exact scope, invalid input, future tick, unauthorized actor and zero-write behavior have focused coverage.
- Evidence `docs/verification/m2-2-presence-websocket-route-20261205.md`; focused regression `146 passed, 5 warnings`; route selection `1/0/0`; frozen five selections `24/12/87/56/990`, all with zero differences.
- Detached commit `cfa4911f` focused route/historical reader test returned `25 passed, 5 warnings`. Full backend failed with `11163 passed, 6 failed, 2 skipped, 2 xfailed`. All six failures reproduced in isolation and are documented in the evidence. M2-2/U7 remains incomplete.
### M2-2 Facility initialization event-time propagation | 待门禁 | 2026-12-05

- Added optional `event_time` to both Facility initialization entry points and forwarded it to the existing Pool initialization path. Existing callers remain valid and no persisted event type or payload changed.
- Focused Facility tests returned `32 passed, 5 warnings`. Five applicable M6-5 selections returned `5/29/8/19/6` selected with zero problems and improvements. Evidence: `docs/verification/m2-2-facility-initialize-event-time-20261205.md`; raw outputs under `F:/paralls-verification/thread-a/facility-init-event-time-focused-final-20261205-01/` and `F:/paralls-verification/thread-a/facility-init-event-time-selections-20261205-01/`.
- This supplies historical initialization ticks for Presence replay. Full backend, Harness all, deployment, live Unreal transport and complete siege were not run. M2-2/U7 and M6-5 remain incomplete.

### M2-2 Presence historical GameplayReadAs | 待门禁 | 2026-12-05

- 工作区变更接入 `fact:place:gate-03:passability` 的历史 `GameplayReadAs` reader。它复用 Organization `qualification_at`、Presence `state_at`、已登记 `place@v1` schema 和 faction selector。M6-5 builder 同时装配 checked siege 与 Information registry，并注入 Presence，真实 builder 回归覆盖 Morale/Presence。
- 定向联测返回 `145 passed, 5 warnings`，exit 0。最新复跑证据 `docs/verification/m2-2-presence-read-as-20261205.md`，原始输出 `F:/paralls-verification/thread-a/presence-read-as-final-current-20261205-09/`。
- 冻结五组选集 `24/12/87/56/990` 全部 `problems=0 improvements=0`。本单元选集 `24/0/0`。全部已登记选集串行执行，唯一新增差异是既有 `m1-5-production-run-receipts` 的 durable reopen start 节点，在当前工作区独立复现，未归因于本单元。完整结果和原始日志位于 `F:/paralls-verification/thread-a/presence-read-as-selections-20261205-06/summary.log`。
- 提交 `8b2a854339019ac0c0a49a38b2dcc05430b6644f` 的 detached 定向测试 `145 passed, 5 warnings`，本单元选择集 `24/0/0`。原始输出 `F:/paralls-verification/thread-a/presence-read-as-detached-8b2a8543-20261205-10/`。
- 生产 Presence session route、full backend、Harness `all`、部署、实时 Unreal 与完整 siege 仍未验证。M2-2/U7、M6-5 和 Architecture v2 未完成。

### M3-1 OwnerCommitBuilder current A-tip revalidation | 待门禁 | 2026-12-05

- Revalidated A tip `b45d37a4730df36c5bc31dee87bdd383e42fdc4f`. Focused OwnerCommitBuilder/Ownership/Credential/Holdings/Pool suite returned `67 passed, 2 warnings`; frozen five selections returned `24/12/87/56/990`, all zero differences.
- All 132 registered selection manifests ran, covering 852 node executions. One existing `m1-5-production-run-receipts` durable-reopen start node failed at the current tip and passed at checkpoint `a6aaee54aa540334673af4cedb66069364da07ea`. The exact causal change is unresolved and the failure is not attributed to M3-1.
- Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261205-b45d37a4.md`; raw outputs under `F:/paralls-verification/thread-a/m31-current-b45d37a4-20261205-01/` and `...-02/`. M3-1 remains `待门禁`; full backend and Harness `all` were not run.

### M2-2 R-B-002 / R-B-003 current A-tip revalidation | 待门禁 | 2026-12-05

- Current A HEAD `e369013a271e722561fd4f84ffb86585bdf59473` revalidated the Pool initialization `event_time` contract and hierarchical Organization reference acceptance with `63 passed, 2 warnings`, Python `3.12.2`, SQLite `3.43.1`, and A-worktree import.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205.md`; raw output `F:/paralls-verification/thread-a/current-rb002-rb003-check-20261205-02/`.
- Independent integration candidate closure remains `9b799928` plus `9761ce2f`, based on `cd791025`; combined candidate `b8a5a781` was previously verified. These topic commits are not ancestors of the current A tip, whose equivalent implementation commits are `d2db862f` and `7fa0ea22`.
- No integration/main ref changed. B consumption, positive Morale reader acceptance, full backend, Harness `all`, deployment, live Unreal transport and complete siege remain unverified.

### M2-2 R-B-002 / R-B-003 current branch-tip rerun | 待门禁 | 2026-12-05

- **已验证：** Current A HEAD `f6bcb191b2c70d73779d0fa7130a3e627e437f3c`; `tests/test_pool_runtime.py` plus `tests/test_organization_qualification_runtime.py` returned `63 passed, 2 warnings in 0.70s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- **证据和原始输出：** `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205.md`; `F:/paralls-verification/thread-a/rb002-rb003-current-f6bcb191-rerun-20261205-01/`.
- **边界：** verification used F: for interpreter venv, pytest temp and output, with `PYTHONDONTWRITEBYTECODE=1`; base interpreter path is `D:\python`. No integration/main changes. B reader acceptance remains unverified.

### M2-2 Morale input dependency closure for B | 待合并执行者审查 | 2026-12-05

- Revalidated current A branch `69c576045f4d4b3578850df2d6e3db573bf633cd`: Pool plus Organization qualification tests returned `63 passed, 2 warnings`. Detached direct-base candidates `9b7999289b4474f81d5802e134efd62f1803842a` (Pool runtime/schema and OwnerCommitBuilder foundation) and `9761ce2f836c134dd838a60f94ba70a301b10d4b` (hierarchical Organization reference) returned `22 passed, 2 warnings` and `40 passed, 2 warnings`. Python 3.12.2, SQLite 3.43.1, and checkout-local `app.__file__` were verified.
- The candidate pair is independently based on `cd79102589670d64ac8d8b342dd91673c4d710e3`, the current integration tip, and addresses B's R-B-002/R-B-003 input issues. It is not a complete Morale reader delivery.
- Static inspection of B `8e83b7c63a135cf274e00d0220a9f05a802b39ed` confirms Pool initialize lacks `event_time`, Organization qualification runtime is absent, and `read_as.py` lacks a positive Morale reader. B has not consumed an A reader implementation.
- Evidence: `docs/verification/m2-2-morale-input-dependency-closure-20261205.md`. No `integration` or `main` ref changed. B reader matrix, session/clock integration, checkpoint-tail acceptance, full backend, Harness `all`, deployment, Unreal transport, and complete siege remain unverified.

### M2-2 Morale current A-tip revalidation | 待门禁 | 2026-12-05

- Current A HEAD `22ad220284ac5dfe4e76a1d3615fdf1ddfb8d560` focused Morale reader, Organization qualification, Pool timestamp, and WebSocket route run returned `81 passed, 5 warnings`. Evidence `docs/verification/m2-2-morale-a-tip-revalidation-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-a-tip-20261205-03/focused.log`.
- Minimal R-B-002/R-B-003 candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, based on integration `cd79102589670d64ac8d8b342dd91673c4d710e3`. A's current Morale reader slice is broader and requires its own dependency-closure review before shared-baseline delivery.
- B `8e83b7c63a135cf274e00d0220a9f05a802b39ed` still lacks positive Morale `GameplayReadAs` code. B acceptance, complete selector/session and cross-role/faction matrix, checkpoint-tail selection, full backend, Harness `all`, deployment, live Unreal and complete siege remain outstanding. M2-2/U7 remains incomplete.

### M2-2 R-B-002 / R-B-003 current A-tip verification at 50d65c27 | 待合并执行者审查 | 2026-12-05

- Current A HEAD `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec` returned `63 passed, 1 warning` for the Pool and Organization qualification interface suite. Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-50d65c27.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-50d65c27-20261205-01/`.
- The narrow integration candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, each directly based on `cd79102589670d64ac8d8b342dd91673c4d710e3`. They can be reviewed independently of A's other migration work.
- B reader acceptance, integration application, full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified. No integration or main ref changed.

### M2-2 B Morale reader status correction | 2026-12-05

- A read-only check of B worktree `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127` found Morale reader code at `e2e79a3241a233e3cf7f9e9b92255c71e62f6316` and its first-slice selection. Older entries saying B had no positive reader describe the earlier `8e83b7c6` baseline and are historical.
- B's current reader slice is not an integration baseline. Its own evidence records positive production assembly, full selector/session acceptance, checkpoint + tail acceptance, and full-suite regression as outstanding. A's R-B-002/R-B-003 interface evidence remains available for the merge executor through `9b799928` and `9761ce2f`.

### M2-2 R-B-002 / R-B-003 current A-tip rerun | 待合并执行者审查 | 2026-12-05

- At A HEAD `76f8f0c52beebf5a301cfb6a9ebd77e7aa6d9f59`, `backend/tests/test_pool_runtime.py` plus `backend/tests/test_organization_qualification_runtime.py` returned `63 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-76f8f0c5.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-20261205-76f8f0c5-rerun-01/`.
- The minimal integration review candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`. No integration or main ref changed. B reader acceptance and end-to-end M2-2/U7 remain open.

### M2-2 R-B-002 / R-B-003 current A-tip revalidation at 0660c885 | 待合并执行者审查 | 2026-12-05

- Current A HEAD `0660c885f2c64ddf937b5870694caa63e6f9d698` revalidated Pool initialization `event_time`, hierarchical Organization qualification references, and Morale initialization/read consumers: `74 passed, 2 warnings`.
- Frozen selections: ownership `24/0/0`; shared-replay `990/0/0`. Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-0660c885.md`; raw output under `F:/paralls-verification/thread-a/rb002-rb003-current-0660c885-20261205-02/` and `.../rb002-rb003-selections-0660c885-20261205-01/`.
- Existing implementation commits `d2db862ff11fe26b3cada65048e2e96d7dfc30d6` and `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b` are ancestors of A HEAD. This does not establish integration inclusion or B's complete M2-2/U7 acceptance. Full backend and Harness `all` were not run. No integration/main ref changed.

### M2-2 R-B-002 / R-B-003 current A-tip revalidation at 7d9f7f8e | 待合并执行者审查 | 2026-12-05

- Current A HEAD `7d9f7f8e26fbb144f3b6a7305906c7ba9ea7d482`: focused Pool, Organization qualification, Morale refold and Morale read tests `74 passed, 2 warnings`; frozen ownership/shared-replay selections `24/0/0` and `990/0/0`. Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-7d9f7f8e.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-7d9f7f8e-20261205-01/`.
- This records A-side interface verification only. Independently based review candidates `9b799928` and `9761ce2f` remain for merge-executor review. Integration inclusion and B complete Morale reader acceptance are unverified.

### M2-2 R-B-002 / R-B-003 current A-tip verification | 待合并执行者审查 | 2026-12-05

- At A HEAD `3f85333d338c1a66be81a0442b7f37c7b48224b9`, Pool initialization timestamp and hierarchical Organization qualification tests returned `63 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-3f85333d.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-3f85333d-20261205-01/focused.log`.
- The existing narrow candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`. Their parent/base relationship was documented against integration `cd79102589670d64ac8d8b342dd91673c4d710e3` by earlier evidence, not refreshed in this run. No integration or main ref changed.
- B branch consumption and complete Morale reader acceptance remain unverified. Full backend, Harness `all`, deployment, live Unreal, and complete siege were not run.

### M2-2 Morale R-B-002 / R-B-003 input dependency transfer | 待合并执行者审查 | 2026-12-05

- Narrow candidate branch `thread-a/morale-input-dependencies-20261205` is based on `cd79102589670d64ac8d8b342dd91673c4d710e3` and contains only the Pool timestamp and hierarchical Organization-reference dependency closure. Implementation SHAs: `9b7999289b4474f81d5802e134efd62f1803842a`, `9761ce2f836c134dd838a60f94ba70a301b10d4b`; candidate tip `81776b2b95aa6e8c970fe001b3efb7c7e489450d`.
- Candidate focused tests returned `62 passed, 1 warning`, exit `0`, with Python `3.12.2`, SQLite `3.43.1`, and candidate-worktree `app.__file__` verified. Evidence `docs/verification/m2-2-morale-input-transfer-candidate-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-input-transfer-81776b2b-20261205-01/`.
- Candidate branch is pushed for merge-executor review and B consumption. Integration application and B's complete reader acceptance remain unverified. The current A-tip full backend result remains `4 failed, 11165 passed, 2 skipped, 2 xfailed`, exit `1`. Harness `all`, deployment, Unreal transport, and complete siege remain unverified.

### M2-2 R-B-002 / R-B-003 current A-tip revalidation after B blocker report | 待合并执行者审查 | 2026-12-05

- A HEAD `b82f74ee768c2cf4fd3dd916ddd672303113bb5b` re-ran the two reported interface suites with `63 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- `origin/integration` is `cd79102589670d64ac8d8b342dd91673c4d710e3`. The independent candidate commits remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled at `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. None is currently included in integration.
- Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-b82f74ee.md`; raw output `F:/paralls-verification/thread-a/morale-blockers-current-b82f74ee-20261205-01/`. This confirms A-side inputs only. B reader acceptance and broad gates remain open.

### M2-2 R-B-002 / R-B-003 current A-tip revalidation | 待合并执行者审查 | 2026-12-06

- **已验证：** A HEAD `4408f33a084f6d0db87828f028c737d67d64fea3` reran Pool, Organization qualification and Morale reader tests with `68 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- **证据：** `docs/verification/m2-2-rb002-rb003-current-a-tip-20261206-4408f33a.md`; raw output `F:/paralls-verification/thread-a/current-morale-blockers-4408f33a-20261206-8f0cf59a7d5a471fa326b422e18e9f3c/`.
- **待合并执行者：** review the minimum input dependency commits `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`. No integration/main ref changed. B's complete reader acceptance and broad runtime gates remain open.

### M3-1 durable-reopen registered-selection regression | 已解决，待门禁 | 2026-12-06

- The stale M3-1 entry above records a durable-reopen start divergence from before the fix. The retry payload normalization is in A ancestor `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec`; A tip contains no later backend diff relative to that fix.
- Post-fix evidence `docs/verification/m3-1-production-reopen-regression-20261205.md` records all 132 registered manifests (852 node occurrences) and frozen five selections `24/12/87/56/990`, all with zero problems/improvements. This corrects the historical regression status only. M3-1 and Architecture v2 remain incomplete pending their other gates and acceptance criteria.
### M2-2 R-B-002 / R-B-003 and M3-1 current A-tip revalidation | 待门禁 | 2026-12-06

- At A HEAD `ae1218a3b62657f92eadd5d1730ca39e36b2846a`, the Pool, Organization qualification and Morale reader focused suite returned `74 passed, 2 warnings` using Python `3.12.2`, SQLite `3.43.1`, and A-worktree import.
- Frozen selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each `problems=0 improvements=0`. An initial shared-replay run was interrupted without a summary and is excluded. The completed rerun returned `selected=990 problems=0 improvements=0`.
- Evidence: `docs/verification/m2-2-rb002-rb003-and-m3-1-current-tip-20261206.md`; raw output roots are recorded there. This revalidates A interfaces and frozen selections only. B's consumption, Integration application, all 132 registered manifests, full backend, Harness `all`, deployment, live Unreal, complete siege and full M2-2/U7/M3-1 acceptance remain unverified.

### M2-2 B R-B-002/R-B-003 status against fetched reader branch | 待合并执行者审查 | 2026-12-06

- Fresh fetch confirms `origin/thread-b/m2-2-morale-read-20261129` is still `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. At that revision `PoolAuthorityService.initialize` has no `event_time`, and `organization_qualification_runtime.py` is absent, matching B's reported blockers.
- A's fixes are present and verified at code ancestor `ae1218a3b62657f92eadd5d1730ca39e36b2846a`: focused Pool/Organization qualification/Morale reader tests returned `74 passed, 2 warnings`; frozen selections returned `24/12/87/56/990`, all with zero problems and improvements. Current evidence is `docs/verification/m2-2-rb002-rb003-and-m3-1-current-tip-20261206.md`.
- The narrow candidate commits remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, directly based on integration `cd79102589670d64ac8d8b342dd91673c4d710e3`. A did not update integration. B must rebase or consume the shared-baseline delivery before reader-side verification can exercise these interfaces.
- This resolves no B-owned reader acceptance. Cross-role/faction matrix, full selector/session acceptance, checkpoint + tail reader selection, full backend and Harness `all` remain outstanding. M2-2/U7 remains incomplete.

### H-A-500 | A HEAD 全量 backend 与短路径失败复验 | 2026-12-06

- 状态：待门禁。
- A HEAD `04e2b574e07005c8d10fe58d955e19268a8e04aa` 全量为 `11157 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 `1`。短路径复跑为 `7 passed, 5 failed, 2 warnings`。
- 七个嵌套 Population 证据节点只受长临时路径影响。剩余五项是 `tokenizers` 缺失、Task45/Task8 Godot 类型解析、`cold_ready` 资源边界和 recovery 测量。
- 证据：`docs/verification/full-backend-04e2b574-20261206.md`，原始输出位于 `F:/paralls-verification/thread-a/full-backend-04e2b574-20261206-01/` 与 `F:/paralls-verification/thread-a/full-backend-failure-recheck-04e2b574-20261206-01/`。
- 该全量结果不归属于单个切片。M2-2/U7、M3-1、Harness `all`、部署、实时 Unreal 和完整 siege 仍未闭合。

### M2-2 R-B-002 / R-B-003 current A-tip verification | 待合并执行者审查 | 2026-12-06

- **已验证：** At A HEAD `2c12c9a64b32b7fb0cd4dd2a3bc88e5f7652e63e`, Pool, Organization qualification, and Morale read tests returned `68 passed, 2 warnings in 1.14s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were confirmed.
- **证据：** `docs/verification/m2-2-rb002-rb003-current-tip-20261206-2c12c9a6.md`; fresh raw output `F:/paralls-verification/thread-a/rb002-rb003-current-2c12c9a6-20261206-01/`.
- **待合并执行者：** Apply the bounded dependency closure `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled at `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. No integration/main ref changed. B's shared-baseline reader matrix remains unverified.
- **未覆盖：** Full backend, Harness `all`, deployment, live Unreal, complete siege, and B's full M2-2/U7 acceptance.

### H-A-508 | R-B-002 / R-B-003 direct B-baseline compatibility delivery | 2026-12-06

- **已验证：** 在 B 当前基线 `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` 复现了 `PoolAuthorityService.initialize(event_time=...)` 缺失和 `organization:garrison:east@1` 被拒绝。最小修复提交为 `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`，父提交就是该 B 基线，已推送 `origin/thread-a/morale-b-compat-20261206`。
- **实现：** Pool 初始化新增向后兼容的可选非负整数 `event_time`，持久化并参与幂等摘要。Organization qualification 接受非空分层组织引用并继续拒绝空段、缺失/重复版本分隔符和空白。
- **验证：** B 基线隔离工作区两个完整测试文件 `60 passed, 2 warnings`，exit `0`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 均已核验。原始输出 `F:/paralls-verification/thread-a/rb002-rb003-b-compat-20261206-01/`。初始失败复现日志 `F:/paralls-verification/thread-a/rb002-rb003-b-baseline-20261206-01/pytest.log`。
- **交付范围：** B 可只 cherry-pick `aed65fda` 到 `5252b2cf`。该提交脱离 A 其他提交独立成立。没有修改 integration/main，也没有改 B 工作区。
- **未覆盖：** B 正向 Morale reader、selector/session、跨角色/跨阵营、历史/过期/unknown、durable reopen、checkpoint + tail、全量 backend、Harness `all`、部署、实时 Unreal、完整 siege。M2-2/U7 和 Architecture v2 仍未完成。

### M3-1 OwnerCommitBuilder U11 current A-tip selection | 待门禁 | 2026-12-06

- **已验证：** A 代码 tip `04ad9e7235992e2283ed292b4f83e42d8984a65e` 的 OwnerCommitBuilder 与已迁移 Owner 消费方定向测试 `202 passed, 2 warnings`。新增专属 selection `docs/verification/selection/m3-1-owner-commit-builder.json`，冻结基线对照 `selected=7 problems=0 improvements=0`。
- **证据：** `docs/verification/m3-1-owner-commit-builder-current-tip-20261206-04ad9e72.md`；原始输出 `F:/paralls-verification/thread-a/m31-ownerbuilder-current-20261206-01/` 与 `F:/paralls-verification/thread-a/m31-ownerbuilder-selection-20261206-01/`。
- **门禁状态：** U11 专属选择集补齐。既有 132 组选集证据在 backend/packs 内容相同的 `dbb56728`，本次未重跑。全量 backend 最近结果仍失败，Harness `all` 和 U1–U10 完整复核未运行，M3-1 保持待门禁。

### M3-1 U11 fresh verification | 待门禁 | 2026-12-06

- Fresh run at A HEAD `04ad9e7235992e2283ed292b4f83e42d8984a65e`: focused `202 passed, 2 warnings`; dedicated selection `selected=7 problems=0 improvements=0`。
- Evidence `docs/verification/m3-1-owner-commit-builder-current-tip-20261206-04ad9e72.md`; raw output `F:/paralls-verification/thread-a/m31-final-20261206-7b57d9be/`。
- R-B-002/R-B-003 independent B-baseline delivery remains `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`; integration/main unchanged。

### M2-2 R-B-002 / R-B-003 A-tip revalidation | 待合并执行者审查 | 2026-12-06

- A HEAD `3ab4ff5264810058481fceaadefdc4a74b894796` revalidated the two B-reported Morale input blockers. `tests/test_pool_runtime.py` and `tests/test_organization_qualification_runtime.py` returned `63 passed, 2 warnings`, exit `0`, with Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-a-tip-20261206-3ab4ff52.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-a-3ab4ff52-20261206-01/`.
- B can consume the independent B-baseline child `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` on parent `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`. No integration/main ref changed.
- B's positive reader acceptance and the earlier bounded A closure `9b799928` + `9761ce2f` remain subject to merge-executor reconciliation. M2-2/U7 and Architecture v2 remain incomplete.

### M3-1 OwnerCommitBuilder current A-tip verification | 待门禁 | 2026-12-06

- At A tip `33b2c423a68670963dc1bab09c72f0cd451a99ff`, the focused OwnerCommitBuilder and migrated-consumer suite returned `202 passed, 2 warnings`, exit `0`.
- All 133 registered selection manifests ran serially, totaling 859 selected-node occurrences. Every comparer exited `0` with `problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, also with zero problems or improvements.
- Evidence `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261206-33b2c423.md`; raw outputs `F:/paralls-verification/thread-a/m31-a-head-33b2c423-20261206-01/`.
- The latest full backend at code ancestor `04e2b574` failed with `11157 passed, 12 failed, 2 skipped, 2 xfailed`, exit `1`. It is combined-worktree evidence, not per-slice evidence. Harness `all`, U1–U10 full reassessment, integration application, deployment, live Unreal and complete siege remain unverified. M3-1 stays `待门禁`.

- Fresh isolated recheck of B compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` returned `60 passed, 2 warnings`, exit `0`, on its exact B-baseline child. Raw output: `F:/paralls-verification/thread-a/morale-b-compat-final-20261206-02/pytest.log`. The first run's missing `--basetemp` parent was corrected before the recorded run.

### M3-1 / R-B-002 / R-B-003 current A-tip revalidation | 待门禁 | 2026-12-06

- A HEAD `e16e9b8dbef8311219f12c6b3811e5723a5cbe88` focused Pool, Organization qualification, Morale refold/read tests returned `74 passed, 2 warnings`, exit `0`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Registered selections returned `7/51/5/31/1/1/3/24` for M3-1, Pool, read_as, Organization qualification, hierarchical reference, Morale replay, Information and Presence. Every comparer returned `problems=0 improvements=0`.
- Evidence `docs/verification/m3-1-rb002-rb003-current-a-tip-20261206-e16e9b8d.md`; raw output `F:/paralls-verification/thread-a/m3-1-current-e16e9b8d-20261206-01/`.
- B reader tip remains `8e83b7c6` and lacks the A-side Pool timestamp and Organization qualification runtime. The independent `aed65fda` compatibility child targets B `5252b2cf`, so it is not a direct child of the fetched reader tip. Merge-executor reconciliation and B positive reader acceptance remain pending. Full backend, Harness `all`, deployment, live Unreal, complete siege and integration application remain unverified.

### M2-2 R-B-002/R-B-003 current F-only A-tip verification | 待合并执行者处理共享基线 | 2026-12-06

- At A HEAD `23362ad32fae15b669fb2123eb3af09ab08b82df`, Pool, Organization qualification, Morale refold and Morale read focused tests returned `74 passed, 2 warnings`, exit `0`, under Python `3.12.2` and SQLite `3.43.1`; `app.__file__` resolves inside the F-only A worktree.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-fonly-tip-20261206-23362ad3.md`; raw logs `F:/paralls-verification/thread-a/rbb002-rb003-current-fonly-23362ad3-20261206-01/`.
- The A-owned fixes are verified. Compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` targets B parent `5252b2cf`, while B reader tip `8e83b7c6` is divergent. Merge-executor baseline reconciliation or a bounded port is still required before B reader acceptance. A did not modify B paths or `integration`/`main`.

### M2-2 R-B-002/R-B-003 current A-head revalidation | 已验证 A 输入，待 B reader 验收 | 2026-12-06

- At A HEAD `063c6f859ee250b7d45b2dd9b65107e622993f2d`, Pool initialization, Organization qualification, Morale refold, and Morale read tests returned `74 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-head-20261206-063c6f85.md`; raw logs `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-063c6f85-20261206-01/`.
- A-side R-B-002/R-B-003 are implemented and verified. B's positive reader acceptance remains unverified because its reader branch diverges from the baseline of independently verified compatibility delivery `aed65fda`. Merge-executor baseline reconciliation or a bounded port is still required. No B-owned files or integration/main refs changed.

### M2-2 B compatibility delivery relationship correction | 已核实 | 2026-12-06

- The bounded R-B-002/R-B-003 code commit is `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, whose parent is exactly B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. It is the direct-child minimum code delivery. Evidence/documentation follow-up is `8bf965e3c34dea987427596bfa1d9fc091d96e75`. B reader acceptance remains pending consumption and rerun. No B-owned files or integration/main refs changed.

### M2-2 read_as current A-tip verification | 待门禁 | 2026-12-06

- A current HEAD `dd2067b5c7bd8e408e4bedc055cf3c0e09663bd7` ran the 14-node `m2-2-read-as-next-batch` selection with `selected=14 problems=0 improvements=0`, exit `0`. Raw output is `F:/paralls-verification/thread-a/m22-read-as-current-a-20261206-02/` and evidence is `docs/verification/m2-2-read-as-current-a-tip-20261206.md`.
- A-side coverage includes Information recipient-private reads, Morale and Presence historical qualification boundaries, durable reopen, checkpoint + tail reconstruction, and bound actor/authoritative-clock routes. This is combined current-tree evidence, not an isolated slice.
- B's Morale reader remains a separate delivery. B must provide the exact applied baseline and reader SHA, and report production transport/session binding, selector and cross-role/faction isolation, historical granted/revoked/expired/unknown behavior, durable reopen, checkpoint + tail reader equivalence, and whether checkpoint-backed Pool projection is in scope. M2-2/U7 remains `待门禁`.

### M2-2 Morale B-reader acceptance reconciliation | 待共享基线验收 | 2026-12-06

- At A HEAD `61fb15e502ea433db3cdee803474168bbde72eec`, focused Morale/Pool/Organization/replay/M6-5/Information/WebSocket tests returned `177 passed, 6 warnings`; the registered A read-as selection returned `selected=14 problems=0 improvements=0`. Python 3.12.2, SQLite 3.43.1, and A-worktree import were verified.
- Evidence `docs/verification/m2-2-morale-b-acceptance-reconciliation-20261206.md`; raw logs `F:/paralls-verification/thread-a/morale-b-slice-current-a-tip-61fb15e5-20261206-01/` and `F:/paralls-verification/thread-a/morale-read-as-selection-a-tip-61fb15e5-20261206-01/`.
- B report at reader commit `5d5f25660303ea785dae9bed4e3d20786180b07e` records focused reader and replay acceptance but accurately reflects its own baseline, which has no `morale_read` route. Current A has the route from `74ffd8eae35eea22ba1f8e8385143cfc1b29aa4c` with actor/session/clock test coverage. B must verify the combined route + reader on a reconciled shared baseline and report exact tested vectors. Generic checkpoint-plus-tail replay is covered; checkpoint-backed Pool projection is not established or assumed required.
- U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and M2-2/U7 completion remain unverified. No B-owned path or integration/main ref changed.

### M6-5 composition current A-tip verification | 已验证焦点与选集，完整流程待门禁 | 2026-12-06

- At A HEAD `01d1347b7037e1fa839c1f5f3288f5c49984a732`, the focused siege/Information/Morale/Presence/Facility/Pool/WebSocket suite returned `138 passed, 6 warnings in 11.00s`, exit `0`.
- M6-5 selections returned `5/19/29/26/3/3/8/6` selected, all with `problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all zero differences.
- Evidence `docs/verification/m6-5-composition-current-a-tip-20261206-01d1347b.md`; raw logs and comparison outputs `F:/paralls-verification/thread-a/m6-5-current-a-head-01d1347b-20261206-01/`. Python `3.12.2`, SQLite `3.43.1`, A-worktree import verified. All new output is on F:.
- This does not verify complete siege initialization-to-reader, B's combined Morale reader path, full backend, Harness `all`, deployment activation, live Unreal, or U9. M6-5 remains in progress.

### M2-2 Morale reader report reconciliation at A tip | 待共享基线验收 | 2026-12-06

- A HEAD `f441ace467b4364a57bd97411a7ef5dfd718eb36` reran `docs/verification/selection/m2-2-read-as-next-batch.json` with `selected=14 problems=0 improvements=0`; environment was Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__`.
- Evidence `docs/verification/m2-2-morale-b-report-reconciliation-a-tip-20261206.md`; raw output `F:/paralls-verification/thread-a/morale-b-report-reconciliation-a-f441ace-20261206-01/`.
- B report `m2-2-b-morale-read-as-20261206.md` records `176 passed`, Morale selection `9/0/0`, and frozen selections `24/12/87/56/990` on B's own checkout. These are separately attributed and do not establish a combined route-plus-reader run.
- B must provide a shared-baseline run containing A's production `morale_read` route and B's reader assembly, with exact base/reader SHAs and selector/session, role/faction, grant/revoke/expiry/unknown, durable reopen, and checkpoint-tail vectors. Checkpoint-backed Pool projection remains unestablished.
- M2-2/U7, U9, full backend, Harness `all`, deployment, live Unreal, and complete siege remain open. No integration or main ref changed.

### M2-2 Morale reader plus bound route on A source | 待共享基线验收 | 2026-12-06

- B reader test fixture was aligned in an F-drive temporary copy from facility parent `1.0.0` to A's current registered `1.0.1`. Combined with A's bound WebSocket route tests, `21 passed, 6 warnings`, exit `0`.
- Evidence `docs/verification/m2-2-morale-reader-a-route-20261206.md`; raw output `F:/paralls-verification/thread-a/morale-b-reader-a-route-20261206-03/`.
- The original unmodified copy failed at `pack_parent_unknown` during fixture setup and is retained as a version-contract mismatch. No source was changed for this adaptation.
- B still needs to provide exact shared-baseline reader SHA and confirm whether checkpoint-backed Pool projection is a required contract. M2-2/U7, U9 and broader gates remain open.

### M3-1 failure attribution follow-up | 待门禁 | 2026-12-06

- Evidence `docs/verification/m3-1-failure-attribution-20261206.md` records exact-parent reproduction for the tokenizer and two Godot failures, a fresh passing hard-kill recovery node, and the inherited empty `GIT_CONFIG_VALUE_0` failure for recovery measurement.
- The recorded full backend remains `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. Five stable failures are outside A's file ownership. One prior hard-kill failure passed on fresh isolated rerun.
- M3-1 remains `待门禁`. No A runtime fix was made for external calibration, Godot, or harness environment failures. No integration or main ref changed.

### M2-2 B Morale reader acceptance update | 待共享基线验收 | 2026-12-06

- B's reader acceptance report is `docs/verification/m2-2-b-morale-read-as-20261206.md` in its worktree. It records focused `176 passed`, Morale selection `9/0/0`, and frozen `24/12/87/56/990` zero-difference selections on B's checkout.
- B verified historical qualification, cross-role/faction isolation, expiry/revocation, durable reopen, and generic checkpoint + tail equivalence. Production WebSocket session/actor binding on a shared route + reader composition remains unverified.
- Next B deliverable is an exact reproducible composite base/reader SHA plus the production-bound Morale route matrix on that same composition. Checkpoint-backed Pool projection is not currently an established requirement. A's route and focused composition evidence are recorded in H-A-543/H-A-544/H-A-546. M2-2/U7 remains open.


### H-A-558 | U9 Population empty Git configuration reproduction | 阻塞，待 Population/harness 文件归属 | 2026-12-07

- At A `533c814a00d7da810404495036deef434abd0f3a`, the two Population cold-ready/recovery nodes reproduced with `2 failed, 2 warnings in 12.73s`, exit 1. Python 3.12.2, SQLite 3.43.1, A import and F-only temp verified.
- A fresh synthetic-config probe establishes that full `os.environ.update(dict(os.environ))` leaves an empty Git value in Python while dropping it from the inherited native environment. Git transitions 0 to 128. Updating only actual Population overrides preserves Git exit 0. Explicit subprocess env=dict(os.environ) also preserves it. No inherited Git configuration values were logged or removed in the actual pytest run.
- Static source path is scripts/verification/verify_population_long_session_recovery.py lines 329, 620, 626, 685 and 747. The failing full-environment update sits between successful and failing source-identity reads. Proposed bounded repair is changed-only Population environment initialization, subject to the script owner's implementation and regression test.
- Evidence `docs/verification/u9-population-git-environment-a-20261207.md`. Raw reproduction `F:/paralls-verification/thread-a/u9-population-git-env-533c814a-20261207-01/`; minimal probe `F:/paralls-verification/thread-a/u9-population-env-minimal-533c814a-20261207-01/`.
- This script has unresolved ownership under BOUNDARIES, so AUTONOMY section two escalation applies. No Population/runtime source fix was made. Project lead or Population/harness owner must assign and verify it. Remaining A-owned work can proceed. Full backend and Harness all remain failed/incomplete under their separately recorded results. No new B reader input is needed.


### M2-3 arbitrary-reference source report discovery | 待门禁 | 2026-12-07

A is adding InformationAuthority.read_report_for_source using committed source bindings and the existing recipient delivery reader. Morale propagation filtering and Presence observation authority remain separate open work. Plan and authority boundaries are recorded in m2-3-siege-known-time-contract-20261204.md.

### M2-3 exact Morale source revision projection | 待门禁 | 2026-12-07

A adds optional source_revision to MoraleRefoldAuthority.projection_at under the existing known-time contract. Same-tick initialization and casualty updates must remain independently readable. Existing tick-only behavior and committed receipt validation are retained. This unit supplies B's projection input for delivery-aware reader selection.

### M2-3 source APIs recovery acceptance | 待门禁 | 2026-12-07

A is adding test-only SQLite checkpoint and nonempty-tail acceptance for source-report discovery plus exact Morale revision projection. Two checkpoint boundaries cover delivery before and after the checkpoint. Generic replay equality and reopened API behavior are separately asserted. Plan is recorded in m2-3-siege-known-time-contract-20261204.md. Pool checkpoint consumption and B principal propagation integration remain open.


### H-A-559 | M2-3 committed-source report discovery | 待门禁 | 2026-12-07

- Implementation ef2ca8bdee28e226845539bce43471ed57d8b0c8 plus required binding fix a2e7c8c0cf27682d970dfaa9e81d0957d10a0b40 add InformationAuthority.read_report_for_source. Both commits are required. Arbitrary report references, recipient isolation, delivery/expiry, source time and canonical candidate stream/revision are checked through the existing recipient reader. Reads write nothing.
- Exact a2e7c8c0 focused 41 passed, 2 warnings in 0.89s, exit 0. Registered 134 manifests / 906 selected-node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0. All 139 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import and F temp verified. HEAD/runtime/pack/selection diff checks passed.
- Adversarial candidate borrowing reproduced 2 failures before the fix. The initial ef2ca8bd matrix was stopped after 26 comparisons and is incomplete. Evidence docs/verification/m2-3-information-source-report-a-20261207.md. Raw corrected run F:/paralls-verification/thread-a/m23-source-report-committed-a2e7c8c0-20261207-01/.
- B may consume this source-discovery API under docs/verification/m2-3-siege-known-time-contract-20261204.md. Report source_revision/event_time identify the report stream/submission. Domain revision/event_time must come from the original source and matching domain projection. A next adds exact Morale source revision projection for same-tick histories. B principal propagation filtering remains pending. Presence observation authority and production publication trigger/recipient configuration remain open.
- U1/U3 static; U2/U4 verified in this matrix; U5 bounded no-write/reopen, complete R1/R2/R3 audit not repeated; U6 rg/AST plus 13 nodes, API-specific checkpoint-tail not run; U7 partial; U8 migration not performed; U9 focused/selections verified, current full/Harness not run; U10/U11 registered. Prior full/Harness failures H-A-552 and unassigned Population fix H-A-558 remain open. Long-history scan performance, deployment/live Unreal/full siege unverified. Independent transplant closure and actual revert not tested.

- H-A-561 records exact 7d60bf76 focused 61 passed, 2 warnings in 2.13s, 135 registered manifests / 917 selected-node executions and frozen 24/12/87/56/990, all problems=0 improvements=0 and 140 comparison exits 0. Evidence docs/verification/m2-3-source-recovery-a-20261207.md. Two checkpoint boundaries and nonempty tail are verified for durable source APIs and separately for generic replay. B principal propagation integration and Pool checkpoint consumption remain open.

### M2-3 source discovery scaling measurement | 已测量，后续归因 | 2026-12-07

- Measure existing source APIs at 1/16/64/256 normally published reports, memory and SQLite reopen, 25 samples after three warmups. Compare direct report lookup, exact-source discovery and other-recipient rejection, assert unchanged durable snapshot. No runtime/schema/Owner change. This measures helper costs and does not establish production GameplayReadAs or D6 budget acceptance. Evidence and reproducible runner will be recorded under docs/verification/.

- H-A-562 records two exit-0 measurements at source HEAD 5b62b713. At 256 reports/521 events, source p95 memory 36.770/36.634 ms and reopened SQLite 60.884/53.493 ms. Evidence docs/verification/m2-3-source-read-scaling-a-20261207.md with reproducible runner. Helper-only, formal D6 unverified. Runtime unchanged, no pytest/full/Harness run for this measurement unit. Next scoped work is bottleneck attribution before any optimization.

### M3-2 Information source-read profiling | 已归因，缓存实施未做 | 2026-12-07

- Follow measured 822f2cba with read-only cProfile on the owned 256-report SQLite history. Attribute source-discovery cost before deciding any runtime change. Preserve exact source/delivery/recipient checks.

- H-A-563 records exit-0 profiling at 822f2cba. Ten source calls trigger 2560 per-report validations and 5120 receipt reads. Recipient validation is about 91% of instrumented cumulative time, all read_events about 9% with nested timing overlap. Evidence docs/verification/m3-2-information-source-profile-a-20261207.md. Cache implementation, production D6 and broader acceptance remain open. No runtime change or pytest run.


### M3-2 Credential captured own-stream revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

A reproduced and corrected legacy issue/revoke races with real competing Credential commands. Current per-link v2 controls passed. Source and exact-commit evidence are recorded in docs/verification/m3-2-credential-own-stream-snapshot-a-20261207.md.

- H-A-569 records source `5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501`. Legacy issue/revoke now uses the captured Credential revision. Exact focused `228 passed, 6 warnings`, 139 registered manifests / 949 executions and frozen five `24/12/87/56/990`, all 144 comparisons zero problems/improvements. Full backend `5 failed, 11245 passed, 2 skipped, 2 xfailed`; signatures match prior evidence, current direct-parent attribution unexecuted. Harness all docs failed under H-A-552 and subsequent profiles were unexecuted. H-A-558 remains open. Evidence `docs/verification/m3-2-credential-own-stream-snapshot-a-20261207.md`. No additional B factual input required. U7 partial, U9 blocked. Automatic approval review rejected current owned temp cleanup at `F:/t/a-cs1207`, so it remains retained on F.

### M3-2 Information source candidate ordering | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Runtime `24f7e68ded917ff38d48207012a4c2b4a6b6774d`, parent `725bfe6da1d4eeb540da6137c75f8901b6d75992`. Per-call canonical delivery ordering reduces repeated validation while the complete recipient validator retains authority. Eight new real-store nodes cover fanout, lexical ties, expiry/revocation, historical queries, newly earlier delivery, damaged same-head receipt and snapshot equality. No persisted schema/Owner/FactType change.
- Exact focused `77 passed, 6 warnings in 6.47s`. Registered 140 manifests / 957 executions and frozen five `24/12/87/56/990` all problems=0 improvements=0. All 145 comparisons exit 0. Python 3.12.2, SQLite 3.43.1, correct A import, tracked source identity and protected refs verified.
- Full backend `6 failed, 11252 passed, 2 skipped, 2 xfailed, 245 warnings in 1693.62s`, exit 1. Five signatures match prior evidence and current direct-parent attribution for those five was unperformed. The additional Population capture PermissionError failed in this full run. Isolated current and direct parent probes both returned 1 passed / 2 warnings. Root cause remains unresolved and is escalated under H-A-558 plus this entry. The unowned Population collector was not changed. Harness all docs failed under H-A-552, later profiles unexecuted, Harness-owned cleanup passed. U9 stays blocked.
- Evidence `docs/verification/m3-2-information-source-ordering-a-20261207.md`, plan adjacent. Exact raw `F:/paralls-verification/thread-a/m32-information-ordering-committed-24f7e68d-20261207-01/`, attribution `m32-information-ordering-attribution-24f7e68d-20261207-01/`, precommit measurements `m32-information-ordering-20261207-01/`. Parent normal worktree removal returned 128 due to owned untracked pytest temp. Automatic approval review rejected subsequent owned cleanup before execution with reason blocked by policy. All current temps and the detached parent remain on F, alternative cleanup unexecuted. Earlier a-cs/a-ci cleanup rejections remain respected.
- Dirty helper measurements at 256 reports reduce p95 memory 37.2527 to 3.3270 ms and reopened SQLite 52.7478 to 11.0784 ms. Ten source reads invoke ten complete validators / twenty receipt reads. One-report and other-recipient rows show small regressions. Production D6 and end-to-end principal propagation remain unverified. Discovery remains scan-and-sort and invalid candidates can still repeat validation.
- U1/U2 static, U3 selected compatibility verified, U4 existing mechanism reused, U5 bounded regression verified, U6 static caller inventory and durable reopen verified, U7 partial, U8 unperformed, U9 blocked, U10 actual revert/transplant unexecuted, U11 eight registered/executed nodes. No additional B factual input needed for this source helper. B publication/delivery-aware principal propagation remain assigned to B. Pool checkpoint consumption, full U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open.

### M5-5 independent registry diagnostics | 定向与选集已验证，U9 失败 | 2026-12-07

- Baseline e2e482f5. Implement formal validator section 4.2 independent registry diagnostics after schema/hash rejection. Plan docs/verification/m5-5-independent-diagnostics-plan-a-20261207.md. Existing parser and atomic rejection contracts apply. Full structured reporting remains separate work.

- H-A-581 records source0e2a1ca6, focused187passed,147registered/1086executions plus frozen five,152zero-difference comparisons. Full3failed/11383passed and Harness13passed/1failed/66unexecuted. Direct parent reproduces the three nodes and Harness failure. Actual scoped rollback/reapply179/187passed. Full report/dependency folding/200limit remain separate M5-5 work. Evidence docs/verification/m5-5-independent-diagnostics-a-20261207.md.

### M5-5 diagnostic deduplication | 待门禁 | 2026-12-07

- Source `14e8321be9818c179709204bc5a7627491f25775` implements formal validator section 4.2 `(code, target)` deduplication in the existing loader rejection path. Evidence `docs/verification/m5-5-diagnostic-dedup-a-20261207.md`. Focused `192 passed, 2 warnings`, 148 manifests / 1,091 selected-node executions, frozen five `24/12/87/56/990`, all 153 comparisons `problems=0 improvements=0`. Parent attribution and isolated rollback/reapply completed. Full backend `3 failed, 11388 passed, 2 skipped, 2 xfailed, 257 warnings`; Harness `13 passed, embodied-task failed, 66 unexecuted`. M5-5 remains partial because phase sorting, dependency folding, structured report and 200-item cap are separate work. Current unit is ready for gate review, not a claim that the whole milestone passes.
- M5-5 phase-priority sorting | 已完成本单元，待门禁 | `fix(rule-pack): order diagnostics by validation phase` | 2026-12-07
  - Evidence: `docs/verification/m5-5-phase-order-a-20261207.md`
  - Focused 15 passed and validator 144 passed. Frozen selections `24/12/87/56/990` all `problems=0 improvements=0`.
  - This advances M5-5 only. Dependency folding, structured report, 200-item cap/counts, full U7/U9 remain open.

### M5-5 dependency folding | 待门禁 | 2026-12-07

- A completed the dependency-folding unit after phase ordering. The implementation records deterministic `suppressed` and `suppressed_codes`, folds only explicit non-actionable downstream diagnostics, and keeps independent FactType identity diagnostics visible beside unknown event-schema references.
- Focused tests: `162 passed, 1 warning`. Frozen selections `24/12/87/56/990` all have `problems=0 improvements=0`. Evidence: `docs/verification/m5-5-dependency-folding-a-20261207.md`.
- This unit does not complete M5-5. Structured reports, 200-item cap/counts, full U7/U9, integration transplant, deployment, live Unreal, and complete siege remain open. No new B input is needed.

### M5-5 structured report and 200-item cap | 待门禁 | 2026-12-07

- `RegistrationRejected.report()` now exposes formal structured report fields, suppression counts, and a deterministic 200-item visible cap while preserving `.violations` compatibility.
- Focused validator set: `165 passed, 1 warning`. Evidence: `docs/verification/m5-5-structured-report-a-20261207.md`.
- Exact commit `34b729d6d530b947be11b164002a3c277f3216c6` frozen five selections rerun at `F:/paralls-verification/thread-a/m55-structured-report-frozen-20261207-01/`: ownership/modifier/equipment/inventory/shared-replay `24/12/87/56`, all `problems=0 improvements=0`. Full backend, Harness all, U7/U9, integration transplant, deployment and live Unreal remain open. No new B input is required.

### Merged-state full backend regression | 2026-12-07

- A-tip `d6fecdfa89311b4b65eb00c67a0712cc903778c3` full backend command completed with `11396 passed, 3 failed, 2 skipped, 2 xfailed, 244 warnings`, exit 1.
- Evidence `docs/verification/full-backend-a-tip-d6fecdfa-20261207.md`; raw output under `F:/paralls-verification/thread-a/full-backend-current-d6fecdfa-20261207-01/`.
- Failures are the previously recorded external tokenizer dependency and Population/Harness environment-domain gaps. This does not change the exact-commit M5-5 slice result and does not establish U7/U9 or whole-migration completion.

### H-A-586 | B Morale reader handoff closure | 待共享基线验收 | 2026-12-07

- A 已提供 Morale 历史资格、source revision projection、生产 TCP/子进程绑定与 Pool checkpoint 消费。B 不需要新增 Organization 资格事实。
- B 的最小依赖闭包是 A 当前分支中 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`（兼容输入）、`b403ada96a870ba6b00a2bc6a0e4972ab095e07`（精确 Morale source revision）、`7d60bf766dbde51d9590a75c9d13fa5016d705d2`（checkpoint 恢复向量测试）和 `e6702a1424ac4926f039c3be178fb9215f5f0d6c`（Pool/Morale checkpoint 消费）。这些提交的独立移植闭包尚未由 A 复验，B 应在其共享基线核对实际父提交与依赖。
- B 需要交付组合验收，覆盖生产 WebSocket session/actor binding、delivery-aware principal propagation、Morale reader 对 Pool 完整事件流和 checkpoint+tail 的等价性、历史 granted/revoked/expired/unknown、跨角色/跨阵营隔离、SQLite 重开、重复读取与零写入拒绝，并提供最终组合 SHA、定向测试和冻结选择集证据。
- A 已验证通用 Pool checkpoint 恢复与 Morale source API 的非空 tail 路径。A 未验证 B 分支上的最终 reader 组合、实际 B 分支 session 绑定和完整 U7/U9。Presence 仍独立等待 Facility/Production breach 的权威来源与时间合同。

### H-A-587 | Morale dependency transplant audit | 已验证冲突，待共享基线处理 | 2026-12-07

- 在临时 detached worktree `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` 中按 `a94f98bb`、`b403ada9`、`7d60bf76`、`e6702a14` 顺序选择性 cherry-pick。首个提交成功生成临时提交 `aab34ecc`，第二个提交发生冲突后停止并回退，未修改 A、B 或 integration。
- 冲突文件为 `backend/app/gameplay/morale_refold_runtime.py`、`docs/v2-coordination/board.md` 和 `docs/verification/m2-3-siege-known-time-contract-20261204.md`，另新增 `test_morale_source_revision_read.py` 与选择集文件。原始状态保存在 `F:/paralls-verification/thread-a/morale-dependency-transplant-20261207-01/conflicts.txt`。
- 结论：四个 SHA 是功能相关依赖，但不能直接承诺脱离 A 其他迁移提交独立拣取。B 应在共享基线上按功能差异选择性整合，并对冲突解决后的组合 SHA 重新验证。A 不会改写 B 分支或 integration。

### H-A-588 | Presence A-tip focused rerun | 已验证窄路径，待门禁 | 2026-12-07

- A-tip focused command for Presence breach/passability and bound historical reads returned 6 passed, 22 deselected, 5 warnings in 3.16s, exit 0.
- Evidence: docs/verification/m2-2-presence-a-tip-rerun-20261207.md; raw output: F:/paralls-verification/thread-a/m22-2-presence-a-tip-rerun-20261207-01/.
- This confirms the existing narrow input path only. Complete Presence production routing, formal Gate values, M2-2/U7, U9, Harness, deployment and full siege remain open. No new B factual input is required for this rerun.

### H-A-589 | M3-2 Information source snapshot reuse | 定向已验证，整体待门禁 | 2026-12-07

- A-owned `InformationAuthority` now reuses the existing `StoreReadSnapshot` for source-report candidate discovery and visibility-revocation scans. Store/EventSchema/Owner and B files were untouched.
- Focused command returned `44 passed, 1 warning`, exit 0. Evidence: `docs/verification/m3-2-information-source-snapshot-a-20261207.md`; raw output: `F:/paralls-verification/thread-a/m32-information-snapshot-20261207-01/pytest3`.
- Registered/frozen selections, full backend, Harness all, production D6 budget, concurrent readers, 4096-event behavior and complete M2-2/U7 remain unverified. This is snapshot reuse only, not a durable result cache.

### H-A-590 | M2-3 current-tip closure check | 部分验证，待门禁 | 2026-12-07

- Current A HEAD `f51a3af4eeeb64fba38a10f095ff2bcc5d81029e` retains the M2-3 source-report, Morale source-revision and source-recovery implementations.
- Focused M2-3 suite returned `75 passed, 1 warning` under Python 3.12.2 (`D:\python\python.exe`), SQLite 3.43.1 and the A worktree import.
- Information source-report selection `13/0/0`, Morale source-revision selection `11/0/0`, and frozen Ownership/Modifier/Equipment/Inventory selections `24/12/87/56` all returned zero problems and improvements. Raw output: `F:/paralls-verification/thread-a/m23-current-tip-20261207-01/`.
- Shared-replay was started but the live runner produced no result after approximately 90 seconds and was stopped. It is unverified for this run.
- Evidence: `docs/verification/m2-3-current-tip-a-20261207.md`. B-owned session/actor binding and delivery-aware principal propagation, Pool full-stream consumption, complete U7/U9, production configuration, Presence direct authority, deployment and full siege remain open.

### H-A-591 | M2-3 Pool/Morale current-tip validation | 2026-12-07

- A current tip `f5a7b0d4` verified `test_pool_checkpoint.py`, `test_morale_refold_runtime.py`, `test_morale_read_as.py`, and `test_morale_websocket_read.py`: `42 passed, 5 warnings` in `8.06s` with Python 3.12.2, SQLite 3.43.1 and the current A import.
- Coverage includes Pool checkpoint splits, conflict rejection, SQLite reopen, non-empty tail folding, post-reopen writer idempotency, exact Decimal preservation, Morale refold, read-as and the existing WebSocket reader contract.
- Raw output: `F:/paralls-verification/thread-a/m2-3-pool-morale-current-20261207-01/`. Evidence: `docs/verification/m2-3-pool-morale-current-20261207.md`.
- This is bounded current-tip evidence. It does not establish B shared-baseline session/actor binding, delivery-aware principal propagation, complete Pool reader integration, full U7/U9, Presence production authority, Gate configuration or Architecture v2 completion. No new B factual input is required for this A-owned validation.

### H-A-592 | B Morale reader acceptance report | 待共享基线复核 | 2026-12-08

- B reports compatibility input `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, reader delivery `5d5f2566`, and documentation/evidence commit `8600f7f30b5cdaed94707ca2a6362a489633b5f0`. B reports `176 passed, 6 warnings`, Morale selection `9` with zero problems, and frozen selections `24/12/87/56/990` with zero problems/improvements.
- Reported coverage includes positive reads, cross-role/faction isolation, historical qualification, expiry/revocation, SQLite reopen, and generic checkpoint plus tail replay. A has not independently rerun this B branch composition.
- B still reports M2-2/U7 incomplete for production WebSocket session/actor binding, delivery-aware principal propagation, complete Pool event-stream consumption, checkpoint-backed Pool projection, full U9, Harness all, deployment, live Unreal and complete siege. B also reports its upstream was misconfigured and the commits were not pushed to the intended remote.
- No additional Organization qualification input is required from A for this Morale path. Presence remains independently blocked on Facility/Production breach authority, `event_time`, source revision and passability timing. This entry records B's report only and does not claim shared-baseline acceptance or Architecture v2 completion.

### H-A-593 | M1-5 current A-tip bounded verification | 已验证边界证据，待门禁 | 2026-12-08

- At A tip `bd0f8000`, the focused Process suite returned `95 passed, 2 warnings in 1.42s` under Python 3.12.2 and SQLite 3.43.1. The registered production Process selection returned `selected=39 problems=0 improvements=0`, and the registered temporal Process selection returned `selected=15 problems=0 improvements=0`.
- Evidence: `docs/verification/m1-5-current-a-tip-20261208.md`. Raw output: `F:/paralls-verification/thread-a/m1-5-current-a-tip-20261208-01/`.
- This is bounded A-tip evidence. M1-5 remains open for authoritative production tick/exit namespaces, scheduler ownership, catch-up/pause/handoff policy, durable scheduling, Pool settlement and remaining domain lifecycle adoption. Full backend, Harness all, deployment, live Unreal and complete siege were not run. No new B input is required for this verification.

### M3-1 OwnerCommitBuilder current A-tip verification | 已验证边界证据，待门禁 | 2026-12-08

- Current A tip `8f0f15df09cec3f4336e195702c55c9fa990cb0b` passed the focused suite with `59 passed, 2 warnings`.
- Registered selection returned `selected=7 problems=0 improvements=0`. The manifest uses `head: working-tree`, so this is current-tree evidence rather than an exact-commit slice claim.
- Evidence `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208.md`; raw output `F:/paralls-verification/thread-a/m3-1-current-a-tip-20261208-01/`.
- M3-1 remains subject to gate review. Full backend, Harness all, U7/U9, deployment, live Unreal, complete siege, production scheduling policy, Pool settlement and remaining lifecycle adoption remain open. No new B factual input is required.
### H-A-595 | M1-3 Pool current-tip bounded verification | 2026-12-08

- A tip `ec90764c1177571221c30e4ddcc95c8d7f6c4c17` ran the focused Pool, Pool checkpoint, Morale refold and Organization qualification suite with `81 passed, 1 warning` in 1.30s under Python 3.12.2, SQLite 3.43.1 and the A-worktree import.
- Registered `m1-3-pool.json` returned `selected=51 problems=0 improvements=0`; `m1-3-pool-checkpoint.json` returned `selected=17 problems=0 improvements=0`. Raw outputs are under `F:/paralls-verification/thread-a/m13-pool-current-tip-20261208-02/`, `m13-pool-selection-20261208-03/` and `m13-pool-checkpoint-selection-20261208-03/`.
- B does not need new Organization qualification input for Morale. B still needs a correct shared Morale composition SHA, production session/actor binding, delivery-aware principal propagation, complete Pool projection and checkpoint-tail evidence. Presence remains separately dependent on Facility/Production authority and timing.
- This bounded evidence does not complete M1-3, U7, U9 or Architecture v2. Full backend, Harness all, production D6 budget, automatic scheduling, deployment and live Unreal remain unverified.

### H-A-596 | M5-5 H1–H12 覆盖审计 | 部分验证，待门禁 | 2026-12-08

- A tip `c743a5ac30044894d4c828a2de3451698192e38c` 的规则包校验器定向套件返回 `165 passed, 1 warning`，退出码 0。Python 3.12.2、SQLite 3.43.1 和 A worktree 的 `app.__file__` 均已核验。
- H1–H6、H8–H10 由 validator 入口和定向测试覆盖。H7 需要 EventSchema/principal 提交路径证据，H11 需要 replay 的事件版本/upcaster 证据，H12 需要 EventStore 补偿追加路径证据，三者不由本轮 validator 单独证明。
- 证据：`docs/verification/m5-5-rule-coverage-a-20261208.md`。定向 pytest 原始输出：`F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-02/`；静态搜索清单：`F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-01/rg-evidence.log`。
- 原指定解释器 `D:/Temp/paralls-g0-py312/Scripts/python.exe` 不存在，使用 `D:/python/python.exe` 3.12.2。全量 backend、Harness all、U7/U9、integration 移植、部署、实时 Unreal 和完整 siege 未覆盖。
- B 的 Morale 报告仍待共享基线独立复验，不作为本单元 H11/H12 或 M5-5 完成证明。A 已在 `4fe19acb` 提交 Facility/Production Presence breach 来源、时间和生产 spawn reader 验收；完整 M2-2/U7 与其他 siege 门禁仍按各自记录跟踪。

### H-A-597 | 当前 Gate 内容与 B Morale 报告对账 | 已核对 A 记录，B 组合待复核 | 2026-12-08

- `gate-03` 内容数值已由项目负责人批准，并在 A 分支提交 `9a97a7282d80e94099009fafa14315900f92d444` 版本化为 `county_siege_facility@1.0.1` 与 `county_siege_morale_presence@1.0.3`。当前准确状态是内容已批准并版本化，部署加载及生产环境运行尚未验证。较早记录中的“生产 Gate 数值仍未配置”只描述当时状态，不代表当前代码状态。
- B 报告 Morale reader 提交 `5d5f2566`、验收记录 `8600f7f3`，报告聚焦测试 176 passed、Morale 选择集 9 项零问题，以及冻结五组选集 `24/12/87/56/990` 零差异。A 尚未在 B 的完整提交组合或共同基线上独立复验。B 报告的 WebSocket session/actor binding、delivery-aware principal 与 Pool checkpoint-tail 缺口，需与 A 已登记的生产绑定和 Pool checkpoint 消费路径按确切组合 SHA 逐项对账。
- 当前不需要 B 补 Organization qualification 输入。B 下一次交付应包含正确远端分支/upstream、完整提交 SHA 与父链，以及最终组合中上述生产绑定、principal 传播、Pool 全事件流和 checkpoint + tail 的验收证据。A 不据 B 的报告单独宣称 M2-2/U7 完成。
- 该对账只修正当前状态描述，不改变 M6-5、M2-2/U7、部署、实时 Unreal、完整 siege 或 Architecture v2 的门禁状态。

### H-A-598 | M5-5 H11/H12 replay 与补偿追加证据 | 定向已验证，待门禁 | 2026-12-08

- 在 A 源 HEAD `9098620a08ce3b4d316b5bf2fe8ff1211f03b1da`，replay/EventSchema registry 定向测试为 `24 passed, 1 warning`，Facility repair/compensation 定向测试为 `15 passed, 1 warning`，两项退出码均为 0。Python 3.12.2、SQLite 3.43.1 和 A worktree import 已核验。
- H11 覆盖通用未知版本拒绝、连续 upcaster、历史不变、schema digest 与 durable registry 恢复。H12 覆盖单一 Facility compensation append、幂等重复、拒绝零写入和 full/checkpoint-tail replay 等价。证据 `docs/verification/m5-5-h11-h12-a-20261208.md`，原始输出位于 `F:/paralls-verification/thread-a/m55-h11-replay-a-20261208-01/` 和 `F:/paralls-verification/thread-a/m55-h12-compensation-a-20261208-01/`。
- 这是机制级定向证据，不证明所有域事件均有版本迁移覆盖，也不证明全仓所有写入路径都无法删除历史事件。H7、M5-5 整体、U7/U9、全量 backend、Harness、integration 移植、部署和完整 siege 仍未由本单元验证。

### H-A-599 | B Morale reader 共享基线交付清单 | 待 B 交付 | 2026-12-08

- B 已报告 Morale reader 定向验收，但 A 尚未在共享基线复核完整组合。B 不再需要 Organization qualification 事实输入。
- B 下一次交付须提供正确远端/upstream、完整父链和最终组合 SHA，并在该组合上验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流读取、Pool checkpoint + tail 与全量重放等价、历史 granted/revoked/expired/unknown、跨角色/跨阵营隔离、SQLite 重开、重复读取及拒绝零写入。
- 证据须包含定向测试原始输出及冻结选择集 `24/12/87/56/990` 的 `selected/problems/improvements`。A 将按准确提交范围复核，不把 B 分支报告直接计入 M2-2/U7。
- Presence 权威来源与时间合同、M5-5 H7、部署与生产环境验证不属于 B 本项交付。

### H-A-600 | M5-5 H7 principal 强制边界审计 | 受存储核心边界阻塞 | 2026-12-08

- 静态检查确认 `EventSchemaRegistration` 只有 `event_type`、`schema_version`、`schema_digest`，没有允许提交的 principal 声明。注册表启用时，`GameplayEventStore.append_batch` 仅要求事件类型/版本登记，未基于 EventSchema 校验 transaction principal。
- Owner runtime 和 `OwnerCommitBuilder` 的固定 principal 可约束这些受控入口，不能证明直接调用 `append_batch` 的已登记事实事件均被授权。H7 的“只有 L3 principal 可提交事实事件”因此仍未动态证明。
- 正式边界将 `event_store.py`、`models.py` 列为存储核心，两线程不得修改。H7 若要求原始提交入口 fail-closed，需在共同协议/claim 中明确由谁修改 append 校验与持久注册合同，再进行实现。A 本次不绕过该边界。
- `event_schema_registry.py` 在 BOUNDARIES 中属于 A 独占，但仅扩展注册数据无法约束 `append_batch`。结论为仅静态、尚未实现、未运行新测试。

### H-A-601 | M5-5 H11/H12 current A-tip 复验 | 定向已验证，待门禁 | 2026-12-08

- 当前 A HEAD `2190b0fd1dd604a6f9cfd1acdea15a35c8dee86e`，Python 3.12.2、SQLite 3.43.1、A worktree import 已核验。replay/schema registry 与 Facility compensation 合并定向套件返回 `39 passed, 1 warning`，退出码 0。
- 证据：`docs/verification/m5-5-h11-h12-current-a-20261208.md`；原始输出：`F:/paralls-verification/thread-a/m55-current-h11-h12-20261208-01/pytest.log`。
- 这是 H11/H12 定向 current-tip 复验，不覆盖 H7、全域版本清单、全仓禁止删除语义、M5-5 整体、U7/U9、全量 backend、Harness all、部署、实时 Unreal 或完整 siege。

### H-A-602 | M5-5 current-tip registered and frozen selections | 2026-12-08

- Current A tip `e2eb345298438664809c03f57832ddc2042f612f` has seven registered M5-5 selection results `5/0/0`, `38/0/0`, `8/0/0`, `2/0/0`, `6/0/0`, `3/0/0`, `3/0/0` and frozen five results `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, `990/0/0`.
- Evidence `docs/verification/m5-5-current-tip-selections-20261208.md`; raw logs are under `F:/paralls-verification/thread-a/m55-current-tip-selections-20261208-02/` and `F:/paralls-verification/thread-a/m55-frozen-five-current-tip-20261208-01/`.
- This selection evidence does not close H7, complete M5-5, U7/U9, full backend, Harness all, deployment, live Unreal or complete siege. B Morale remains pending a reachable combined delivery SHA.
### H-A-581 | M2-2 Presence current A-tip verification | 定向与选集已验证，U7/U9 仍未完成 | 2026-12-08

- Source `26fb92ff81b798fa96f3c9f4841b5d03a43661f9`. Focused Presence/Facility/WebSocket/Morale production suite returned `136 passed, 25 warnings`, exit 0.
- Presence selections returned `29/0/0`, `1/0/0`, `112/0/0`, and `2/0/0`. Frozen ownership/modifier/equipment/inventory/shared-replay returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- Evidence `docs/verification/m2-2-presence-current-a-tip-20261208.md`; raw output `F:/paralls-verification/thread-a/presence-current-a-tip-20261208-01/`. Python 3.12.2, SQLite 3.43.1 and current A import verified.
- This is A-tip evidence. Full backend, Harness all, deployment, live Unreal, complete siege, complete U7/U9 and integration transplant remain unverified. B's Morale delivery still needs a reachable combined SHA and shared-baseline verification.

\n
### H-A-605 | B Morale reader delivery requirements refreshed | 待 B 组合验收 | 2026-12-08

- 远端核对确认 `5d5f25660303ea785dae9bed4e3d20786180b07e`（reader）及 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`（证据）可达，但仅位于 `thread-b/morale-read-as-20261203`，不在 A 当前 HEAD `247cc7cdb6f758dacfddc79eed4dedb7eca81a1f`，也不是可直接计入共享基线的最终组合。
- B 需要提供正确 upstream、完整父链和最终组合 SHA，并在该组合上重新验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流读取、checkpoint + tail 与全量重放等价、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、SQLite 重开、重复读取和拒绝/unknown 零写入。
- 验证交付需包含定向 pytest 原始输出及冻结选择集 `24/12/87/56/990` 的 `selected/problems/improvements`。A 不再需要 B 提供 Organization qualification 输入。Presence、M5-5 H7、部署和生产环境执行仍是独立事项。

### H-A-607 | B Morale reader next delivery contract | 待 B 组合交付 | 2026-12-08

- B 已报告 Morale reader 定向验收，但 A 当前不把该报告计入共享基线，因为 `5d5f2566`、`8600f7f3` 没有以最终组合引用发布，且 B 分支 upstream 指向错误。
- B 不需要再次提供 Organization qualification 输入。B 需要发布正确 upstream 下的完整父链和最终组合 SHA，并在同一组合上验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流读取、checkpoint + tail 与全量重放等价、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、SQLite 重开、重复读取、拒绝和 unknown 零写入。
- 交付必须包含定向 pytest 原始输出、冻结选择集 `24/12/87/56/990` 的 `selected/problems/improvements`，以及可从干净 checkout 重放的命令。A 收到后只做范围核对和共享基线复验，不拣取旧 Pool 提交 `89e9e5f7`。
- Presence 的 Facility/Production authority、`event_time`、source revision、Gateway/L5 证据与 M5-5 H7 存储核心归属仍是独立事项。此条不关闭 M2-2/U7 或 U9。

### H-A-608 | M1-3 Facility/Production Pool checkpoint consumers — 2026-12-08

- Code commit `e10de192` updates Facility integrity and layered gate initialization and signed-impact reads to use `PoolProjector.rebuild_from_store`, preserving checkpoint state and folding the tail.
- Detached exact-commit focused verification: `62 passed, 5 warnings`. Registered Pool checkpoint selection: `selected=18 problems=0 improvements=0`.
- Evidence: `docs/verification/m1-3-facility-pool-checkpoint-consumer-20261208.md`; raw selection output: `F:/paralls-verification/thread-a/m1-3-facility-pool-consumer-20261208-02/`.
- This closes the identified A-side Facility checkpoint-consumer gap only. Full M1-3, U7/U9, frozen cross-domain selections, production scheduling/D6 budget, deployment, live Unreal, and complete siege remain open. No new B input is required for this unit.

### H-A-609 | M2-2 A-tip compatibility rerun | 定向已验证，待共享基线验收 | 2026-12-08

- Current A tip `ecfabc1b` focused Morale/Presence/Pool/Organization/M6-5 composition returned `179 passed, 25 warnings`, exit 0. Evidence `docs/verification/m2-2-a-tip-compatibility-20261208.md`, raw `F:/paralls-verification/thread-a/morale-followup-20261208-01/pytest.log`.
- This is A-owned current-tree evidence only. B's reader report is still not a reachable final combined baseline. M2-2/U7, U9, full backend, Harness all, deployment, live Unreal, complete siege and integration transplant remain open.

### H-A-610 | M2-1 current-tip read-boundary refresh | 2026-12-08

- Scanned A tip `75ab6c8230b06aa7f78bf80b8552c9e9d77132ad` across 1,136 Python files. Found 12 bounded read candidates and no new principal-facing caller beyond the four existing `main.py` Information/Morale/Presence routes.
- Current-tip focused read contract tests returned `99 passed, 26 warnings`, exit `0`. Evidence: `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`; raw directory `F:/paralls-verification/thread-a/m21-read-boundary-refresh-20261208-01/`.
- The first command had a nonexistent test path and is recorded as a command error. The corrected run passed. M2-1 remains pending its broader project gate. No integration/main/B changes.

### H-A-612 | M2-4 Ownership checkpoint current-tip verification | 已验证选集，整体待门禁 | 2026-12-08

- Current A HEAD `039c025cb3fd7c9ee8a15910bc767abc97e6496e` was verified without runtime source changes. Focused checkpoint tests returned `40 passed, 2 warnings`, exit 0.
- Frozen Ownership and shared-replay selections returned `24/0/0` and `990/0/0`. Evidence `docs/verification/m2-4-ownership-checkpoint-current-a-tip-20261208.md`.
- This does not close full U7/U9, full backend, Harness all, deployment, live Unreal, complete siege, automatic checkpoint scheduling or production D6 budget. B Morale remains pending a reachable combined SHA and shared-baseline production composition evidence.

### H-A-613 | B Morale reader result reconciliation | B 报告已读，远端组合待发布 | 2026-12-08

- B reports local branch tip `8600f7f30b5cdaed94707ca2a6362a489633b5f0`, with dependency `89e9e5f7` and reader `5d5f2566`. A inspected B's evidence file and raw-output location. Reported results are `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen selections `24/12/87/56/990`, all zero differences.
- The commit chain is present in the local shared object database, but `8600f7f3` is not published on an origin B ref. The local B branch upstream points at A's branch and reports ahead 5/behind 333. The published B refs currently point to `e185cfa8` and `8e83b7c6`, neither of which is the reported final Morale composition. Treat the reported tests as B-owned evidence, pending clean-checkout reproduction from a correctly published ref.
- This slice leaves production Morale WebSocket/session binding, U9, Pool checkpoint-backed projection, full backend, Harness all, deployment, live Unreal and full siege uncovered. A's production route and checkpoint consumer have separate A-side evidence. M2-2/U7 remains open until the combined composition is reproducible.
### H-A-614 | M5-5 规则包诊断 current-tip 复验 | 定向已验证，整体门禁待处理 | 2026-12-08

- 当前 A HEAD `4072a3d5a6cdc8942bbc67c023fa24ce659ef57c`。Python `3.12.2`、SQLite `3.43.1` 和 A worktree 的 `app.__file__` 已核验。
- 规则包独立诊断、去重、依赖折叠、阶段排序和结构化报告定向套件返回 `21 passed, 1 warning`，退出码 `0`。证据：`docs/verification/m5-5-diagnostic-current-a-tip-20261208.md`。原始输出：`F:/paralls-verification/thread-a/m55-current-tip-rerun-20261208-02/pytest.log`。
- 本次只复验规则包诊断链路。M5-5 H7、M5-5 整体、U7/U9、全量 backend、Harness all、integration 移植、部署、实时 Unreal 和完整 siege 仍未验证。A 未修改 integration、main 或 B 分支。

### H-A-615 | M5-5 H7 principal fail-closed 共同边界升级 | 阻塞，待共同归属决定 | 2026-12-08

- 当前 A tip `db2706eb` 的静态审计确认 `EventSchemaRegistration` 没有允许提交的 principal，`GameplayEventStore.append_batch` 只校验 event type/version 登记。Owner runtime 与 `OwnerCommitBuilder` 的固定 principal 约束不能覆盖直接调用原始 append 入口的路径。
- 该项需要潜在修改共同存储核心 `backend/app/gameplay/event_store.py` 与 `backend/app/gameplay/models.py`，已登记 `C-A-003`。A 当前只提交升级记录，不绕过 BOUNDARIES 直接改代码。
- 需要合并执行者/双方明确实现归属和持久注册合同。获授权后再补 fail-closed 拒绝、零写入、重放与选择集证据。
- 已验证：静态文件与调用关系审计，见 H-A-600。未验证：实现、动态拒绝路径、全量/Harness、U7/U9。

### H-A-616 | B Morale reader clean-checkout 复验 | 组合可复现，M2-2/U7 待补生产路径 | 2026-12-08

- `origin/thread-b/morale-read-as-20261203` 当前指向 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`。A 在该 SHA 的 detached clean checkout 复跑九文件定向套件，结果 `176 passed, 5 warnings`，退出码 0。B 原报告为 6 warnings，测试结果与通过数一致。
- 冻结选集 Ownership/Modifier/Equipment/Inventory/shared-replay 分别为 `24/12/87/56/990`，全部 `problems=0 improvements=0`。
- 证据 `docs/verification/m2-2-b-morale-clean-checkout-20261208.md`，原始结果 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`。
- B ref 现已可达，修正关于最终 SHA 未发布的历史状态。该复验仍不关闭 M2-2/U7。Morale 生产 WebSocket session/actor binding、delivery-aware principal propagation 未验证，Pool projector 未消费 checkpoint。U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 也未运行。

### H-A-617 | M3-1 current A-tip targeted and selection recheck | 有界验证完成，整体待门禁 | 2026-12-08

- Source HEAD `504b6cda1d1ee1621835c879d87c554eb272e61c`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 位于当前 A worktree。
- OwnerCommitBuilder 定向套件 `64 passed, 2 warnings`，退出码 0。148 份登记选择集共 `selected=1092`，全部 `problems=0 improvements=0`。冻结五组选集为 ownership `24/0/0`、modifier `12/0/0`、equipment `87/0/0`、inventory `56/0/0`、shared-replay `990/0/0`。
- 证据 `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208-rerun.md`。原始输出位于 `F:/paralls-verification/thread-a/m31-current-504b6cda-20261208-03/`、`F:/paralls-verification/thread-a/m31-all-registered-504b6cda-20261208-01/`、`F:/paralls-verification/thread-a/m31-frozen-504b6cda-20261208-01/`。
- 这是定向和选择集证据，不关闭 M3-1 整体门禁、U7/U9、全量 backend、Harness all、部署、实时 Unreal 或完整 siege。H7 仍由 `C-A-003` 共同存储核心归属阻塞。M2-2/U7 也未由本次复验关闭。

### H-A-618 | M1-3 Pool 读取方与 checkpoint 清单 | 有界核对完成，整体待门禁 | 2026-12-08

- Source HEAD `e9525266518b0512df08a5984980c3ec769c7f7a`。四个状态读取模块已调用 checkpoint store adapter，GameplayReadAs 通过 Morale 历史 projection 间接使用该路径。来源事件校验、恢复义务、版本化 Reaction、schema/图投影与声明消费者均列入静态清单。
- 定向 `411 passed, 6 warnings`，补跑 Morale reader `14 passed, 2 warnings`。Pool 三组选集 `51/18/1` 与冻结五组 `24/12/87/56/990` 均为 `problems=0 improvements=0`。证据 `docs/verification/m1-3-pool-reader-checkpoint-inventory-20261208.md`，原始输出 `F:/paralls-verification/thread-a/m13-pool-reader-current-20261208-01/`。
- U6 仓库内静态核对有界完成，外部与动态读取仍未核实。当前 adapter 保留全流读取与 canonical prefix 校验。自动调度、生产预算、完整 U7/U9 和 G5 仍开放。
- B 后续需提供当前可获取的最终 reader ref，并验证生产 session/actor、principal 传播与 checkpoint-tail 组合。本轮实时 `ls-remote` 未返回 H-A-616 所述 `thread-b/morale-read-as-20261203`，历史定向证据继续绑定 `8600f7f3`。Organization 输入无需重做。
- 平台/领域后续需落实 Pool 生产调度归属、窗口标识、边界结算及速率内容。正式规范已列出输入变化、阈值、暂停、交接和版本切窗要求，具体调度合同仍待确定。

### M1-3 Pool integrate 输入 revision 接线 | 进行中（有界机制已完成） | 2026-12-08

- 完成 bounded interface delivery in A. `PoolAuthorityService.integrate` now accepts and persists external input and read revision vectors through existing OwnerCommitBuilder contracts.
- Evidence `docs/verification/m1-3-pool-integration-input-revisions-20261208.md`. Focused `24 passed, 2 warnings`; registered Pool `52/0/0`; frozen `24/12/87/56/990` all zero differences.
- M1-3 remains open. Production dispatcher, Owner/rate/cadence/window contract, automatic scheduling, U7/U9, full backend, Harness all, deployment, live Unreal and complete siege remain unverified.

### H-A-620 | M1-3 Pool integrate 输入 revision 最终门禁 | 有界验证完成，整体待门禁 | 2026-12-08

- 实现提交为 `8e69e0ee43900c9d711c78841bb6ff8ba029be83`，加强测试提交为 `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`。测试提交后定向复跑 `43 passed, 2 warnings`。
- 定向 Pool/checkpoint/Morale 为 `43 passed, 2 warnings`。148 份登记选择集共 `selected=1093 problems=0 improvements=0`。冻结五组选集为 `24/12/87/56/990`，全部零差异。
- 合并状态全量为 `11402 passed, 3 failed, 2 skipped, 2 xfailed, 245 warnings`，退出码 `1`。失败节点为 tokenizers 缺失、Population `resource_bounds` 缺失和嵌套 Git `GIT_CONFIG_VALUE_0` 配置错误。
- Harness all 的 `harness-embodied-task` 以 assertion 失败，其他已执行 profile 通过，清理通过，整体退出码 `1`。P-1 五类规则扫描零命中。
- 证据 `docs/verification/m1-3-pool-integration-input-revisions-20261208.md`，原始目录 `F:/paralls-verification/thread-a/m13-input-pins-gates-20261208-01/`。
- 这些全量结果属于含未提交加强测试的合并状态工作区。M1-3 生产 dispatcher、Owner/rate/cadence/window 合同、U7、部署、实时 Unreal、完整 siege 和共同存储 H7 仍未完成。未修改 integration、main 或 B。

### H-A-621 | M2-2 Morale current A-tip composition verification | bounded verification complete, U7/U9 remain open | 2026-12-08

- At A HEAD `a0c61a2290306b99ee5c73931749c6561ef91001`, Morale reader, component WebSocket, production spawn/loopback TCP, session context, Organization qualification, Pool and checkpoint focused tests returned `195 passed, 10 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- The read-as selection returned `34/0/0`, Pool checkpoint `18/0/0`, and frozen five selections `24/12/87/56/990`, all with zero problems and improvements. Evidence `docs/verification/m2-2-morale-a-current-tip-composition-20261208.md`; raw output `F:/paralls-verification/thread-a/m2-2-morale-a-current-tip-20261208-01/`.
- A current source verifies its production session/actor route and checkpoint-backed Morale projection. This is A-source evidence, not proof that B commit `5d5f2566` is in A history.
- Current `git ls-remote` found `thread-b/m2-2-morale-read-20261129` at `8e83b7c6` and did not find `thread-b/morale-read-as-20261203` at `8600f7f3`. H-A-616's earlier publication observation is superseded by this current query.
- U7 remains partial. U9, full backend, Harness all, deployment, live Unreal and complete siege remain unverified. No integration, main or B ref changed.

### H-A-622 | M1-3 Pool integrate revision scoped U10 rollback | 有界回退验证完成，M1-3 整体待门禁 | 2026-12-08

- Evidence: `docs/verification/m1-3-pool-u10-rollback-a-20261208.md`. Original outputs: `F:/paralls-verification/thread-a/m13-pool-u10-20261208-01/`; fresh A-tip rerun: `F:/paralls-verification/thread-a/m13-pool-u10-20261208-02/`.
- At `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`, focused Pool tests returned `24 passed, 2 warnings`. Scoped inverse patch for `backend/app/gameplay/pool_runtime.py` and `backend/tests/test_pool_runtime.py` returned `23 passed, 2 warnings`; reapplication returned `24 passed, 2 warnings`. A fresh run at current A tip `8ea76c4d16699c06a2758af84316b9e464bee8cd` returned `24 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- A full commit revert was attempted in the isolated checkout, conflicted in later-edited coordination documentation, and was aborted. The verified scope is the two code/test paths only. This does not prove a conflict-free full-commit revert or independent rollback of the documentation.
- U10 is verified for the implementation and test paths in this slice. U1-U9 and U11 were not assessed by this check. No registered/frozen selections, full backend, Harness all, integration transplant, deployment, live Unreal, or complete siege were run. M1-3 remains open for production dispatch, authorized Owner and rate, cadence/window contract, automatic scheduling, and broader gates. No integration, main, or B ref was changed.

### H-A-623 | M6-5 approved Gate content current-tip verification | 定向验证完成，部署与完整 siege 待验证 | 2026-12-08

- A source HEAD `aa45b88ba207ae2383b5f00bc450c1628a1e7c7a` resolves M6-5 package version `1.0.3` with Facility package `1.0.1` and Morale/Presence package `1.0.3`. The production profile test asserts integrity `0–100`, initial `100`, breach entry/exit `40/45`, and battering-ram impact `-20`.
- `backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_m6_5_siege_runtime.py` returned `71 passed, 6 warnings`, exit 0. Python `3.12.2`, SQLite `3.43.1`, A-worktree `app.__file__` verified. Evidence `docs/verification/m6-5-gate-content-a-current-tip-20261208.md`; raw output `F:/paralls-verification/thread-a/gate-content-a-current-tip-20261208-01/pytest.log`.
- The earlier open note that production Gate values were unconfigured is superseded for this source revision. This does not establish deployment, live Unreal input, complete siege, full backend, Harness all, U7/U9 or M1-3 scheduling acceptance. No runtime, pack, integration, main or B source was changed.

### H-A-624 | M1-3 current production scheduler boundary audit | 仅静态，域内容输入缺失 | 2026-12-08

- Source code tip `a0c61a2290306b99ee5c73931749c6561ef91001`; later A commits through `f14f7ade` changed docs only in `backend/` and `packs/`.
- Static `rg` searches find `PoolAuthorityService.integrate` only at its definition (`pool_runtime.py:538`), no production call site, no non-zero `rate_per_tick` in `packs/`, and no production caller for `temporal_process_work`. Current Pool content uses `integration: none`; the approved Gate profile is event-driven.
- Evidence `docs/verification/m1-3-production-scheduler-boundary-current-audit-20261208.md`. No tests or selections were run. This does not change M1-3 status or close U1–U10.
- Needed before a production schedule can be implemented: a domain time-varying Pool contract with FactType/Owner, rate source and units, authoritative interval, revision boundaries, and pause/handoff/version settlement rules. This input is not owned by B. No arbitrary rate or cadence was added.

### H-A-625 | M2-3 Morale delivery-known-time verification | 选择集通过，全量非绿 | 2026-12-08

- A working-tree source HEAD `fb14e04da3bdc566cd8a0bc9d70b5d5626915fff`; 149 registered manifests and five frozen selections all returned zero problems/improvements.
- Final focused Morale/WebSocket/Presence plus Information fixture run returned `131 passed, 10 warnings`, exit `0`.
- Full backend returned `2 failed, 11,404 passed, 2 skipped, 2 xfailed, 245 warnings`, exit `1`. Failures are the missing optional `tokenizers` package in the external calibration probe and Population `resource_bounds` assertion. No clean-parent attribution was run.
- Evidence `docs/verification/m2-3-morale-delivery-known-time-a-full-rerun-20261208.md`; raw output `F:/paralls-verification/thread-a/full-backend-morale-delivery-20261208-01/` and `F:/paralls-verification/thread-a/m23-morale-delivery-selections-20261208-03/`.
- M6-5 Gate content is versioned and its focused tests are verified per H-A-623. Deployment/full siege remain unverified.
- Delivery commit `659b94ef82f7918252aa14dd409964e5f5328ec7` is published on the A branch; integration, main and B refs were not updated.
