# B 交付在 A 主工作区的接续验证

## 基线与代码来源

- A 本地 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`，父 `f4857d21dd7d84080d820ce288735392ef6e1f2e`，upstream `origin/thread-a/ownership-bond-followup-20261121`。远端 A `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，本地落后 8 个提交。远端 integration `cd79102589670d64ac8d8b342dd91673c4d710e3`。远端通过 `git ls-remote` 重核。本地已有未暂存及未跟踪变更。
- **M3-3 public milling**。B `af68af743633e8bdd28ecc81da755215da462bd5`，父 `2ff39d86cc619dee2bf820805b21ee10c70a4e44`，可从远端 `thread-b/contract-r2-20261129` 的 `cd5e70e0265f64dc1531d95582ca00b30b5efd11` 到达。将辅助 A worktree 中已验证的 runtime 和公开 milling 测试差异经 `git apply --check` 应用到主工作区。完整验证两个已提交事件和事务身份后才返回重试结果，保留现有事件合同。与现有 R2 改动组合验证。
- **Information replay**。B 远端 `thread-b/information-replay-20261127` 位于 `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`。A 等价交付 `07db5404`、`400d4ff9`、`0c3173f2` 均已由 `git merge-base --is-ancestor` 确认在 A 本地 HEAD。复验 A 的 event_time 持久化、checkpoint + tail 和收件人读取，继续使用现有实现。B 父链见[对账记录](a-b-baseline-acceptance-reconciliation-20261209.md)。
- **Morale**。B reader `5d5f25660303ea785dae9bed4e3d20786180b07e` 的父为 `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`，其父为 `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`。B reader 远端 `thread-b/morale-read-as-20261203` 位于 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`。单独的 B checkpoint 测试 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2`，父 `2d22f87c10d2436d6649389232f4d93c18983d3b`，可从远端 `thread-b/read-as-a-current-20261209` 的 `8fa944451aa61a041f2d019654c2354cb8d9c862` 到达。原补丁与主工作区用例结构不一致。将 checkpoint 和 revision 2 向量移入 A 现有生产 ASGI WebSocket 历史/重开用例，增加 granted 正例并保留 revoked、expired、unknown 及单独的 TCP 用例。Morale reader/生产装配继续使用 A 当前实现。此轮新增覆盖为同一用例内的 ASGI WebSocket 历史资格和 checkpoint + tail，TCP 单独验证读取与重开。

## 验证范围

Python 3.12.2，SQLite 3.43.1，`PYTHONPATH` 和 `app.__file__` 均位于 A 主工作区。原始输出、环境、参考补丁及选集批次位于 `F:/paralls-verification/thread-a/a-unified-remaining-intake-20261210-01/`。所有当前结果对应未提交的 A 组合工作区。

| 范围 | 结果 | 原始输出 |
|---|---|---|
| Contract R2 / public milling 与 Information 四文件，合计十文件 | 109 passed, 6 warnings | `contract-information.log` |
| `test_morale_production_websocket.py` 和 `test_morale_read_as.py` | 21 passed, 10 warnings，退出 0 | `morale.log`，`morale-exit.txt` |

定向命令统一使用 `python -B -m pytest -q -p no:cacheprovider --basetemp <F 盘本轮目录>`。Contract 六文件为 `test_contract_runtime.py`、`test_inf2al_public_milling_session.py`、`test_inf2ae_facility_commissioning_review_contract.py`、`test_inf2ag_public_workshop_service_contract.py`、`test_inf3s_government_drought_assessment_contract.py`、`test_inf3t_municipal_drought_assessment_fulfillment.py`。Information 四文件为 `test_information_production_wiring.py`、`test_information_replay_checkpoint.py`、`test_p5_social_delivery.py`、`test_siege_information_runtime.py`。

分支提交级验证、本组合进入 integration 后的复验及基于 integration 的验收均待执行。全量 backend、Harness all、部署与完整守城流程未运行。工作区的增量尚无发布 SHA。

## 选择集与文档检查

使用冻结基线比较器 `docs/verification/absorb-main-3bf3418e/compare_selection.py`，每组批次和退出码保留在同一原始输出目录。结果按 selected / problems / improvements 记录。

| 选择集 | 结果 |
|---|---|
| siege_information | selected=28 problems=0 improvements=0 |
| m2-2-read-as-next-batch | selected=34 problems=0 improvements=0 |
| m3-3-contract-public-milling-fulfillment-replay | selected=3 problems=0 improvements=0 |
| ownership | selected=24 problems=0 improvements=0 |
| modifier | selected=12 problems=0 improvements=0 |
| equipment | selected=87 problems=0 improvements=0 |
| inventory | selected=56 problems=0 improvements=0 |
| shared-replay | selected=990 problems=0 improvements=0 |

public milling 的三节点清单来自 B 证据提交 `49dbf801`，已保留在 [A 主工作区清单](selection/m3-3-contract-public-milling-fulfillment-replay.json) 并复跑，结果 `selected=3 problems=0 improvements=0`，原始输出 `milling-a-manifest.log`。Morale 当前 34 节点清单与辅助工作区的 37 节点清单范围不同。

Harness `--profile docs` 为 `overall_docs_passed=True`、`overall_harness_passed=True`、`cleanup_status=passed`，退出 0，run ID `b63738b748074a429a9cbc6d17bafd08`。原始输出 `harness-docs.log`，证据目录 `harness-docs/`。

`git merge-base --is-ancestor` 确认 B reader 在远端 B 父链，在本地 A、远端 A 与 integration 父链均缺席。

## B Morale production TCP checkpoint-tail test intake

- Fresh remote refs were read with `git ls-remote`. B code test commit `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` has parent `2d22f87c10d2436d6649389232f4d93c18983d3b`; B documentation tip `8fa944451aa61a041f2d019654c2354cb8d9c862` has parent `78e1b5a17ca9deb02c0966fb7259bf5127e452d2`. The code commit changes only `backend/tests/test_morale_production_websocket.py`. The remote B ref was reachable, and the separate B worktree remained clean at `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`. A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` does not contain `78e1b5a1`; no B commit or B worktree was changed.
- A selectively adapted the TCP production-reader vector into its existing uncommitted `test_morale_production_websocket.py`. The case seeds a Pool checkpoint, appends a later source revision and delivered report, then verifies the checkpoint-plus-tail value and source revision vector through the production loopback TCP WebSocket after durable reopen. The existing A ASGI WebSocket checkpoint-tail case remains intact. This is a working-tree adaptation, not a cherry-pick or exact-commit verification.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were checked. The test file returned `6 passed, 10 warnings in 44.89s`, exit `0`. Original output is `F:/paralls-verification/thread-a/a-b-morale-tcp-checkpoint-tail-20261210-01/pytest.log`.
- The frozen M2-2 next-batch selection returned `selected=34 problems=0 improvements=0`; the M2-3 Morale delivery-known-time selection returned `selected=8 problems=0 improvements=0`. Raw batch logs and comparison artifacts are under `F:/paralls-verification/thread-a/a-b-morale-tcp-checkpoint-tail-20261210-01/selection/`.
- Evidence applies to the mixed, uncommitted A worktree. It does not verify an isolated A commit, a clean checkout of B's exact commit, integration, full backend, Harness all, deployment or complete siege. `origin/integration` remained `cd79102589670d64ac8d8b342dd91673c4d710e3` during this intake.

## 2026-12-10 Morale reader A-worktree verification refresh

B `origin/thread-b/read-as-a-current-20261209` is `8fa944451aa61a041f2d019654c2354cb8d9c862`. Its test-only checkpoint-tail commit `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` is not in A history. A's existing working-tree adaptation was rerun: the two Morale production WebSocket test files returned `21 passed, 10 warnings in 46.51s`, and the M2-2 selection returned `selected=34 problems=0 improvements=0`. The code behavior and vectors are represented in A's worktree, while B's exact commit remains a separate, unmerged test-source delivery. Raw output is `F:/paralls-verification/thread-a/a-unified-morale-b-intake-refresh-20261210-01/`; details are in H-A-659.

This is mixed A worktree evidence, not exact-commit, integration, full-backend, Harness-all or siege acceptance.

## A local branch and current worktree alignment

- Read-only `git ls-remote` confirms current remote A tip `8db04b050e647b19bd8dba01fd75ff3398ec6a21` and integration tip `cd79102589670d64ac8d8b342dd91673c4d710e3`. Local A HEAD is `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, the upstream is eight commits ahead, and local HEAD is an ancestor of remote A.
- The eight-commit range changes 39 paths. Thirty-one current file contents matched remote A. The other eight remote-added files were absent and have now been restored into A's worktree from the exact remote ref. Review found one more differing evidence file that lacked its P-1 scan summary, which has been restored from the remote record without changing the verification claim. The resulting worktree contains all 39 paths, with 32 exact remote blobs and 7 paths retaining local content. All 39 paths are represented by current modified or untracked worktree content. No existing content was overwritten, and no fast-forward, merge, rebase, cleanup or commit was performed.
- The current A branch therefore has not yet converged to its remote tip. Recommended next step is a path-by-path reconciliation that retains the current user worktree contents, followed by a separately authorized local fast-forward. Integration and main remain untouched.

### Per-path comparison against remote A tree

Comparison uses the normalized Git blob for each current working-tree file against the file at `origin/thread-a/ownership-bond-followup-20261121`. “Match” means content already exists in the current worktree, including untracked files. “Differs” means the current content needs review. The eight formerly absent paths were restored with `git restore --source=origin/thread-a/ownership-bond-followup-20261121 --worktree`; each normalized blob now matches the remote tree and each remains untracked. The Ownership EventSchema evidence file received its omitted P-1 scan summary, bringing its blob into exact alignment too.

| Worktree state | Paths |
|---|---|
| Match (32) | `backend/app/gameplay/credential_reference_chain.py`, `backend/app/gameplay/credential_runtime.py`, `backend/app/gameplay/land_right_runtime.py`, `backend/app/gameplay/m6_5_siege_runtime.py`, `backend/app/gameplay/ownership_bond_temporal_consumer.py`, `backend/app/gameplay/ownership_event_schema.py`, `backend/app/gameplay/ownership_runtime.py`, `backend/app/gameplay/read_as.py`, `backend/tests/test_adventure_basic_closure_evidence.py`, `backend/tests/test_credential_checkpoint.py`, `backend/tests/test_credential_reference_chain.py`, `backend/tests/test_credential_reference_rebuild.py`, `backend/tests/test_credential_runtime.py`, `backend/tests/test_credential_v2_land_right_revision_vector.py`, `backend/tests/test_m6_5_siege_runtime.py`, `backend/tests/test_owner_declaration_registry.py`, `backend/tests/test_ownership_bond_fact_type_stream.py`, `backend/tests/test_ownership_bond_lifecycle.py`, `backend/tests/test_ownership_bond_read_as.py`, `backend/tests/test_ownership_checkpoint.py`, `docs/verification/m1-1-ownership-declaration-gap-20261208.md`, `packs/ownership_bonds/fact_types/bonds.yaml`, `packs/ownership_bonds/pack.yaml`, `docs/superpowers/plans/2026-12-08-ownership-native-subdomain.md`, `docs/superpowers/specs/2026-12-08-ownership-native-subdomain-design.md`, `docs/verification/a-b-baseline-acceptance-reconciliation-20261208.md`, `docs/verification/m1-1-bond-formal-contract-audit-20261208.md`, `docs/verification/m1-1-bond-owner-declaration-20261208.md`, `docs/verification/m1-1-bond-scoped-facttype-read-as-20261208.md`, `docs/verification/ownership-native-subdomain-a-20261208.md`, `docs/verification/selection/m1-1-bond-owner-declaration.json`, `docs/verification/m1-1-ownership-event-schema-factory-20261208.md` |
| Differs (7) | `backend/app/gameplay/event_schema_registry.py`, `backend/app/gameplay/fact_type_registry.py`, `backend/app/gameplay/rule_pack_validator.py`, `backend/tests/test_credential_fact_type_registry.py`, `docs/v2-coordination/board.md`, `docs/v2-coordination/daily/2026-12-08-thread-a.md`, `docs/v2-coordination/handoff.md` |

## 2026-12-10 Review of the seven A worktree differences

The raw comparison is preserved in `F:/paralls-verification/thread-a/a-remote-worktree-seven-path-review-20261210-01/` (`refs.txt`, `numstat.txt`, `diff.txt`, `status.txt`). Current refs remain local A `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, remote A `8db04b050e647b19bd8dba01fd75ff3398ec6a21`, and integration `cd79102589670d64ac8d8b342dd91673c4d710e3`; local A remains eight commits behind and an ancestor of remote A.

| Path | Difference against remote A | Worktree purpose |
|---|---|---|
| `backend/app/gameplay/event_schema_registry.py` | Registers Machine pending/locked and ReferenceData schemas and factory modules | M1-6 and M4 selective intake |
| `backend/app/gameplay/fact_type_registry.py` | Allows explicitly declared reentrant terminal states | M1-6 generic Machine semantics |
| `backend/app/gameplay/rule_pack_validator.py` | Validates Machine state/transition declarations and preserves the exact legacy LifeState 1.0.0 package path | M1-6 and M4 compatibility |
| `backend/tests/test_credential_fact_type_registry.py` | Adds a Machine reentrant-terminal declaration regression | M1-6 |
| `docs/v2-coordination/board.md` | Current unified A task snapshot and verification entries | Activity ledger |
| `docs/v2-coordination/daily/2026-12-08-thread-a.md` | Adds later intake and verification notes | Historical daily log |
| `docs/v2-coordination/handoff.md` | Adds A/B intake, evidence, and current boundary notes | Handoff history |

The focused Machine evidence and the M4 current-worktree refresh cover the changed code areas. M4's nine-file suite returned `261 passed, 2 warnings`; LifeState selection returned `12/0/0` and current ReferenceData selection returned `16/0/0`. Machine's current worktree selection remains `23/0/0` per the six-primitive refresh. These are mixed-worktree results, not clean-checkout or exact-commit verification.

All seven differences are retained as purposeful current worktree changes. This review does not advance the A branch pointer. The eight-commit fast-forward remains pending separate explicit authorization because it changes the existing branch ref. Integration and main remain unchanged.
