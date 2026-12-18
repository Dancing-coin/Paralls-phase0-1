# A/B 基线与验收对账

- 核对日期：2026-12-09
- 范围：Architecture v2 线程 A 的分支、integration、线程 B 的 Morale reader 与 Information replay 交付记录；后续增补精确复验 A tip `8db04b05` 的 Bond scoped FactType
- 证据原则：ref 对账初始记录只采信可达 SHA、父链、提交绑定的验证记录和现存原始日志；后续 Bond 复验在 detached worktree `8db04b05` 运行。未运行 Harness 或 integration 复验。
- 原始 ref 对账输出：`F:/paralls-verification/thread-a/baseline-reconciliation-20261209-01/reconciliation-session.txt` 与 `cross-checks.txt`。Bond 精确 tip 复验：`F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/`

## 当前 refs 与核对开始时的工作区

| 对象 | SHA、父提交与状态 | 可达性和检出情况 |
|---|---|---|
| A 本地 checkout | `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`，父 `f4857d21dd7d84080d820ce288735392ef6e1f2e`，分支 `thread-a/ownership-bond-followup-20261121`，upstream `origin/thread-a/ownership-bond-followup-20261121` | 相对 upstream 落后 8 个提交。工作区含已修改的 `board.md`、`handoff.md`、`daily/2026-12-08-thread-a.md` 和多项未跟踪路径。状态原文见原始核对日志。未清理或覆盖这些现存改动。 |
| A 远端分支 | `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，父 `7811c49f3790aab2e4a3ff944cac6c5dc043ea71` | fresh `git ls-remote` 可达。最近 8 个提交从本地 `794a83a0` 依次延伸到该 tip。 |
| integration | `cd79102589670d64ac8d8b342dd91673c4d710e3`，父 `95b649f7dde982b19d386670f46384e7ce378c78` | fresh `git ls-remote` 可达。 |
| B Morale reader 分支 | `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`，父 `15ff464bc2b44b15129d8b75d65f1d398347d7f3` | fresh `git ls-remote` 可达。该分支保留 reader 源码 tip `8600f7f3`，`8600f7f3..2c28721d` 的 `backend` 与 `packs` 差异为空。 |
| B 在 A 源码上的独立复验分支 | `2d22f87c10d2436d6649389232f4d93c18983d3b`，父 `8db04b050e647b19bd8dba01fd75ff3398ec6a21` | fresh `git ls-remote` 可达。该提交只增加验证文档与协调记录，所测源码是 A 的 `8db04b05`。 |
| B Information 分支 | `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`，父 `a1719826dab56621de89174c5ee981166e2f07db` | fresh `git ls-remote` 可达。当前 ancestry 检查显示它不是 A 远端分支或 integration 的祖先。 |
| main | `a1e5da7693bc4027abfdaed16a443e0d72d735fa` | 只读查询。未修改。 |

## 交付与父链

| 交付与所属方 | 实现、依赖及验证提交（SHA 与父提交） | 当前代码 ref 与干净检出 | 依赖及下一步起点 |
|---|---|---|---|
| M6-5 versioned Facility Gate content，A 交付 | 内容实现 `9a97a7282d80e94099009fafa14315900f92d444`，父 `4849cb15eb30ef3a3293cee36b8a7ee23f132831`；验证源码 tip `aa45b88ba207ae2383b5f00bc450c1628a1e7c7a`，父 `581156a9b190c7c28371f43adf35f2c23ecaa92d`。`9a97a728` 是 `aa45b88` 祖先。 | 两 SHA 均可从 A 当前远端分支干净检出。`9a97a728` 与 `aa45b88` 均不是当前 integration `cd79102589670d64ac8d8b342dd91673c4d710e3` 的祖先。验证仅绑定 A 源码 `aa45b88`。 | 这提供 versioned Gate profile，数值为 integrity `0–100`、initial `100`、breach entry/exit `40/45`、ram impact `-20`。Presence 的读者和完整 siege 仍需各自验证。B 或 integration 后续验证应从各自新组合 SHA 开始，不能把 A 分支结果直接移作共同基线。 |
| Organization 历史资格输入，A 交付并进入 integration | integration 候选链为 `f3c59c8ab52f7a7be534a97088a06bb210a87d2c`，父 `810a46c1249918c09b42fa1fe0c12d7d784579d2`；`a1e835d9db546ff8f7834bd6237556ba4fa6109a`，父 `f3c59c8ab52f7a7be534a97088a06bb210a87d2c`；`ee5eef2bd51088c0f08c5b66d0e0394d5c9f1d50`，父 `a1e835d9db546ff8f7834bd6237556ba4fa6109a`；`95b649f7dde982b19d386670f46384e7ce378c78`，父 `ee5eef2bd51088c0f08c5b66d0e0394d5c9f1d50`。当前 integration `cd79102589670d64ac8d8b342dd91673c4d710e3` 以 `95b649f7dde982b19d386670f46384e7ce378c78` 为父。A 原始交付 SHA `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` 的父为 `8e83b7c63a135cf274e00d0220a9f05a802b39ed`，位于 `origin/thread-a/morale-b-direct-child-20261206`。 | 候选链可从 integration ref 干净检出。原始 `a94f98bb` 仍可从其独立 A ref 到达，但不是当前 A 或 integration 的祖先。B 以 `89e9e5f7` 进行代码等价接入，未继承 `a94f98bb` 的 SHA。 | Morale reader 使用资格历史输入。B 若继续自身 reader 代码，从 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` 开始。针对已共享的资格输入或 integration 行为，从 `cd79102589670d64ac8d8b342dd91673c4d710e3` 开始。 |
| Morale 兼容依赖，B 实现 | `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`，父 `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`。A 原兼容提交 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` 是另一条历史。 | `89e9e5f7` 是 B Morale ref `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` 的祖先，可从 B 远端干净检出。不是 A 远端或 integration 的祖先。B 的 `compatibility-diff.log` 记录 Pool runtime/tests、Organization runtime/schema 无差异，Organization tests 仅空行不同。 | 属 B reader 依赖闭包。它与 A 的兼容提交代码等价不代表 SHA 或父链相同。合并执行者需要核对当前 integration 已有接口后确定移植范围。 |
| Morale `GameplayReadAs` reader，B 实现 | `5d5f25660303ea785dae9bed4e3d20786180b07e`，父 `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`。精确测试代码与验收记录提交 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`，父 `5d5f25660303ea785dae9bed4e3d20786180b07e`。后续 B 记录 `15ff464bc2b44b15129d8b75d65f1d398347d7f3`，父 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`；当前 B 对账文档 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`，父 `15ff464bc2b44b15129d8b75d65f1d398347d7f3`。 | reader 与依赖均可从 fresh B ref `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` 到达，且 `8600f7f3` 到 `2c28721d` 的 `backend`、`packs` 差异为空。reader `5d5f2566`、依赖 `89e9e5f7`、测试 tip `8600f7f3` 均不是 A 远端或 integration 的祖先。integration 当前树也没有 `morale_refold_runtime.py` 或 `test_morale_read_as.py`。 | B 后续 reader 源码工作从 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` 开始。共同 integration 行为验证从 `cd79102589670d64ac8d8b342dd91673c4d710e3` 开始，并需要合并执行者形成明确组合 SHA。 |
| A 对 B Morale reader 的精确源码复验 | A 验证记录 `H-A-616` 绑定 B 源码 SHA `8600f7f30b5cdaed94707ca2a6362a489633b5f0`。A 记录提交的父链不等于 B reader 父链。 | A 曾在 `8600f7f3` detached clean checkout 运行。原始证据在 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`。 | 这是 A 对 B reader 的有限独立复验，不表示 B reader 已进入 A 或 integration。 |
| B 在 A 当前源码上的独立复验 | `2d22f87c10d2436d6649389232f4d93c18983d3b`，父 `8db04b050e647b19bd8dba01fd75ff3398ec6a21`。 | B 在 A 的 `8db04b05` 上创建干净 worktree，提交 `2d22f87c` 只记录该次结果。B reader `5d5f25660303ea785dae9bed4e3d20786180b07e` 不在其父链。 | 该结果是 A 源码的 B 侧复验，不是 B reader 源码验收，也不是 integration 验证。 |
| Information 持久化与 checkpoint-tail，B 交付 | `a61c93ad650c45de49c472461e28904e50181159`，父 `99c7be5f5b290e82f4f2f4d70ea0ac40d7499851`；`a1719826dab56621de89174c5ee981166e2f07db`，父 `a61c93ad650c45de49c472461e28904e50181159`；`e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`，父 `a1719826dab56621de89174c5ee981166e2f07db`。 | B ref 可达。fresh ancestry 检查不支持旧对账记录中“e185cfa8 是 A 远端祖先”的表述。当前仅核实 SHA 可达性，未在本轮做代码补丁等价审计。 | 若要在 integration 声称该 B 交付已消费，需要合并执行者核对代码路径与候选 SHA。仅以 B 交付继续时从 `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` 开始。 |
| Information 的 A 等价提交与复验 | A 的 receipt 校验 `33a1c38ac8f209721f57195955a5391d3ff7ccda`，父 `01d1865ac94dc7cb7b347c6482fc923883f1adc1`；event_time 等价提交 `07db5404121977fcbc076e559692d3ea75f20f54`，父 `33a1c38ac8f209721f57195955a5391d3ff7ccda`；checkpoint-tail 测试提交 `400d4ff9fec01f9f2e5fa1634c7d6ec1f0405740`，父 `07db5404121977fcbc076e559692d3ea75f20f54`；selection 提交 `0c3173f27a591fae49c4925b76491237a65433ef`，父 `400d4ff9fec01f9f2e5fa1634c7d6ec1f0405740`。A 验证源码 tip `66bb91166871fb323197bf7a27016d73ddf1aa52`，父 `a47dacd0386d458cd37b7f1d3a22bed326079c55`。 | 上述 A 提交均可从当前 A 远端 ref 到达，均不是 integration 的祖先。A handoff 与验证文档记录 `07db5404`/`400d4ff9` 对应 B event_time 和 checkpoint-tail 变化，`0c3173f2` 对应选择集内容。测试结果绑定 A tip `66bb9116`，不绑定 B SHA `e185cfa8`。 | B 的交付在 A 有效等价实现与测试覆盖，但提交父链不同。若需共同基线验收，仍从 `cd79102589670d64ac8d8b342dd91673c4d710e3` 单独检查 integration。 |

## 验证与状态

| 交付 | 对应源码状态与准确结果 | 全量、Harness 与状态标签 |
|---|---|---|
| M6-5 versioned Facility Gate content | 按 `docs/verification/m6-5-gate-content-a-current-tip-20261208.md` 记录的精确命令，在 A 源码 tip `aa45b88ba207ae2383b5f00bc450c1628a1e7c7a` 上运行 `backend/tests/test_facility_gate_layered_runtime.py` 与 `backend/tests/test_m6_5_siege_runtime.py`，结果 `71 passed, 6 warnings`，退出码 0；Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。原始输出 `F:/paralls-verification/thread-a/gate-content-a-current-tip-20261208-01/pytest.log`。没有运行选择集、全量 backend 或 Harness all。部署、live Unreal input、完整 siege、U7/U9 均未验证。**分支已验证：是，限源码 tip `aa45b88` 和上述两个测试文件。已进入 integration 并复验：否。对方已基于该基线验收：未核实。** |
| A M1-1 Bond latest-tip bounded verification | A exact source `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，父 `7811c49f3790aab2e4a3ff944cac6c5dc043ea71`。focused set: Bond FactType/read/lifecycle, Ownership, EventSchema, Credential consumers, LandRight and M6-5, `372 passed, 6 warnings`, exit 0. Original output `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/focused.log`. Environment: Python `3.12.2`, SQLite `3.43.1`, app path inside detached A checkout. | Exact source only. Bond expiry / Ownership / shared-replay frozen selections: `12/0/0`, `24/0/0`, `990/0/0`. Newly broadened M1-1 U11 selection includes 22 nodes and returned `selected=22 problems=0 improvements=0`. No full backend, all registered selections or Harness all. Evidence raw outputs under the same directory. **分支已验证：是，限精确 A source tip `8db04b05` 与上述 focused/selection scope。已进入 integration 并复验：否。对方已基于该基线验收：B-specific Morale reader 不在该源码中，未核实。** |
| A M1-1 Bond scoped FactType | H-A-637 的源码为 `61f6a3c8c994e8b33dd16ba431317b0ab14bde4a`。精确 focused suite 为 `262 passed, 5 warnings`，Bond 子集 `224 passed, 5 warnings`；Bond expiry / Ownership / shared-replay 选择集为 `12/0/0`、`24/0/0`、`990/0/0`。证据 `origin/thread-a/ownership-bond-followup-20261121:docs/verification/m1-1-bond-scoped-facttype-read-as-20261208.md`，原始目录 `F:/paralls-verification/thread-a/bond-published-61f6a3c8-20261208-04/` 及其选择集目录。 | 全量 backend、Harness all、U9 未验证。**分支已验证：是，限源码 tip `61f6a3c8`。已进入 integration 并复验：否。对方已基于该基线验收：未核实。** A 远端后续 tip `8db04b05` 的独立复验见表中下一行。 |
| Organization qualification integration 候选 | integration 证据记录 `94 passed, 2 warnings`，Organization selection `33/0/0`，冻结 selection Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990`，均零问题、零改进。证据 `origin/integration:docs/verification/organization-qualification-integration-20261203.md`，原始输出 `F:/paralls-verification/merge/organization-qualification-20261203/`。 | 全量 backend 与 Harness all 未运行。**分支已验证：是。已进入 integration 并复验：是，限上述候选与测试范围。对方已基于该基线验收：未核实。** B reader 在其分支使用了代码等价接入，但没有在 `cd791025` 上验收该集成候选。 |
| B Morale reader | B 精确源码 `8600f7f3` 的聚焦套件为 `176 passed, 6 warnings`，退出码 0。Morale selection `9/0/0`。冻结五组 `24/12/87/56/990` 均 `problems=0 improvements=0`。原始 B 输出 `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/focused-post-abort.log` 与同目录 `selection-morale-reader.log`、`selection-ownership.log`、`selection-modifier.log`、`selection-equipment.log`、`selection-inventory.log`、`selection-shared-replay.log`。A detached clean checkout 在同一 SHA 上为 `176 passed, 5 warnings`，冻结五组同样零差异，见 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`。 | B 报告未运行本交付的全量 backend 或 Harness all。**分支已验证：是，精确源码为 `8600f7f3`。已进入 integration 并复验：否。对方已基于该基线验收：A 对同一精确 SHA 做过有界复验。** A 与 B warning 数分别为 5 与 6，二者原始日志都保留，不合并成单一数字。 |
| B 在 A `8db04b05` 源码上的独立复验 | B 定向七文件为 `151 passed, 10 warnings in 45.45s`，退出码 0。read-as 选择 `34/0/0`，Presence 选择 `29/0/0`。原始日志 `F:/paralls-verification/thread-b/read-as-a-8db04b05-20261209-02/focused.log`、`m2-2-read-as-next-batch.log`、`m2-2-presence-read-as.log`。结果绑定 A 源码 `8db04b05`，不含 B reader `5d5f2566`。 | 冻结五组选集、全量 backend、Harness all 均未运行。**分支已验证：是，限 A 源码的 B 侧定向与两项选择集。已进入 integration 并复验：否。对方已基于该基线验收：B 已独立复验 A 源码，正式共同合入验收未核实。** |
| A 旧 Morale 组合记录 | H-A-627/H-A-628 的源码为 `482969adb1dbd97e5ba209b49f0edbd5f1194201`，不是当前 A 远端 tip。记录的定向结果 `75 passed, 10 warnings`，A read-as selection `34/0/0`，B 节点 ID 在 A 定义上 `9/0/0`，冻结五组零差异。证据 `docs/verification/m2-2-morale-current-a-tip-482969ad-20261208.md`，原始目录 `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`。 | 全量 backend 与 Harness all 未运行。**分支已验证：是，限 SHA `482969ad`。已进入 integration 并复验：否。对方已基于该基线验收：B 后续的 A-tip 复验使用更新源码 `8db04b05`，但不含 B reader。** |
| B Information | B 交付证据为 `24 passed, 6 warnings`，Information selection `selected=26 problems=0 improvements=0`。全量 backend 为 `10,769 passed, 22 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1。证据 `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/docs/verification/information-replay-20261127/evidence.md`，原始日志在 `F:/paralls-verification/thread-b/information-replay-20261127-a99c7b/`。该 evidence 将结果绑定到 B delivery worktree，没有精确记录单个已提交源码 SHA。 | 全量失败不影响 focused 与 selection 的独立结果，但不能报告全量通过。A 的等价实现另在 `66bb91166871fb323197bf7a27016d73ddf1aa52` 验证为 `32 passed, 6 warnings`，`siege_information 26/0/0`，冻结五组均零差异，原始输出 `F:/paralls-verification/thread-a/information-b-delivery-current-20261128-01/`。该 A 验证没有重跑全量 backend 或 Harness all。B 交付没有全量五组选择集。**分支已验证：B 交付存在有界测试结果，单个源码 SHA 未核实；A 等价实现已在上述 tip 验证。已进入 integration 并复验：否。对方已基于该基线验收：限 A 等价实现，非 B 提交 ancestry。** |

11. A 远端 tip `8db04b05` 已在 detached clean checkout 完成 Bond bounded rerun：`372 passed, 6 warnings`；Bond expiry/Ownership/shared-replay 为 `12/0/0`、`24/0/0`、`990/0/0`。原 U11 Bond selection 初始只覆盖 12 个节点。本次新增 10 个经 collection 确认的 Owner declaration、scope mapping、Bond package/private selector、legacy replay、subject/target historical read、expiry 和 durable reopen 节点，22 项选择集 `problems=0 improvements=0`。复验分支的 U11 selection 文件将随本单元证据一并纳入 A-owned branch change。该验证不覆盖全量、Harness、integration，也不解决 Bond 高层 transfer 方向与详细 EventSchema 的冲突。原始日志 `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/`。

## 已发现的记录脱节

1. A coordination checkout 仍停在 `794a83a0`，而 fresh remote A tip 已到 `8db04b05`。本地现有文档状态不能代表远端当前 tip。A 远端比该本地 checkout 多出的 8 个提交及完整工作区状态保存在原始核对日志。
2. 2026-12-08 的既有 A/B reconciliation `F:/codex-temp/thread-b-read-as-a-current-20261209/docs/verification/a-b-baseline-acceptance-reconciliation-20261208.md` 以 A tip `7a9ebd22` 为快照，并把 B Information SHA `e185cfa8` 记为 A 远端祖先。当前 ancestry 检查返回 1，SHA 级父链声明不成立。A 远端确实包含等价提交 `07db5404`、`400d4ff9`、`0c3173f2`，并有 A 源码 tip `66bb9116` 的聚焦与 selection 证据。应区分“不含 B 原 SHA”和“没有对应代码”。这些 A 等价提交均不在 integration 祖先链中，integration 复验仍未核实。
3. H-A-616 的 `8600f7f3` 与 B 当前 Morale ref tip `2c28721d` 是不同角色的 SHA。前者是已测源码，后者是包含该源码且只有后续文档变化的当前 B tip。不得把 `2c28721d` 写成测试实际执行 SHA。
4. H-A-628 的 `482969ad` 组合和 `9/0/0` node-ID replay 都运行在 A 的测试定义上，不能证明 B 的 `5d5f2566` 已在 A 中。新的 B 记录同样明确其 A-source 测试提交 `2d22f87c` 的父链直接从 `8db04b05` 开始，且 B reader 不在该父链。
5. B Morale 精确源码的 B focused run 为 6 warnings，A exact-source clean-checkout 为 5 warnings。通过数均为 176，warning 数按各自原始输出记载。另一个 B A-source checkout 的 `151 passed, 10 warnings` 属于 A SHA `8db04b05`，不能与 B reader 结果混为一项。
6. B Information 的 `10,769 passed, 22 failed` 属于 Information replay worktree，不能记入 Morale reader 或 integration 的全量结果。Morale reader 与 A 当前源码复验的全量 backend 和 Harness all 都未运行。
7. 当前 integration `cd791025` 不含 B Morale reader 的祖先链，且其 tree 中未发现 Morale reader runtime/test 文件。尚无 integration 组合复验记录。
8. A 的旧记录同时存在“B reader 尚未由 A 独立复验”和 H-A-616 精确 checkout 已复验的表述。二者是不同记录时点或验证范围。当前状态只采信 H-A-616 绑定 `8600f7f3` 的原始测试输出，不把后续 U7 缺口改写成 reader 基础测试未验证。
9. M6-5 Gate 数值状态已由 H-A-623 及对应证据更新：A 内容提交 `9a97a728` 位于测试源码 tip `aa45b88` 的父链内，精确 A tip 的 focused tests 为 `71 passed, 6 warnings`。fresh ancestry 检查确认这两个 SHA 都未进入 integration `cd791025`。因此“生产 Gate 数值仍未配置”对 A 的该源码版本已过时，但部署与完整 siege 仍未验证。原始日志与远端 refs 快照分别见 `F:/paralls-verification/thread-a/gate-content-a-current-tip-20261208-01/pytest.log`、`F:/paralls-verification/thread-a/baseline-reconciliation-20261209-01/final-ls-remote.txt`。

12. 当前 A 远端 Bond 代码 tip 为 `8db04b05`，H-A-637 的通过结果绑定前一源码 tip `61f6a3c8`。后续精确 tip `8db04b05` 已另行完成 Bond bounded rerun，详见第 11 条。B 在同一 A tip 上的 `151 passed` 是 Morale/Presence 定向集合，不替代 Bond 验证。

以上新核对不会改写 H-A-616、H-A-618、H-A-621、H-A-627、H-A-628 或 2026-12-08 对账记录。旧条目保留为当时观测。下一位合并执行者可从 integration SHA `cd79102589670d64ac8d8b342dd91673c4d710e3` 开始审查 Morale reader 依赖闭包。B 的 reader 分支后续开发从 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` 开始。A 当前源码基线供 B 复验时从 `8db04b050e647b19bd8dba01fd75ff3398ec6a21` 开始，但它不包含 B reader。

## 2026-12-10 补记

M3-3 Contract R2 已按代码差异接入 A 本地未提交工作区。B 交付父链、远端可达性、测试日志及 A 组合验证范围见 [R2 接入证据](m3-3-contract-r2-selective-a-intake-20261210.md)。该结果属于 A 工作区定向与选集验证，integration 组合仍待复验。

## 2026-12-10 A 主工作区接续

本次远端 refs 与 A 本地 HEAD 的重核结果、public milling 补丁、Information A 等价实现与 Morale 追加测试的当前验收均见 [A 主工作区接续证据](a-unified-b-delivery-intake-20261210.md)。此前记录仍适用于其对应的提交或工作区。B reader 的远端与父链判断不因 A 工作区采用新测试向量改变。

M4-1 LifeState 的 B 交付已进入 integration，A 当前组合缺少其专用包和图投递。SHA、测试归属、可移植范围及 A 的 receipt 依赖见 [LifeState 基线差异](m4-1-lifestate-baseline-gap-a-20261210.md)。

## LifeState 与 ReferenceData 接入预检

- **M4-1 LifeState**。按当前 A 文件重新生成了 8 路径工作补丁。两处 LifeState writer 增加与 B 原交付一致的原子 outbox，保留 A 的 receipt 查验；新增领域包、图投影用例与 Population outbox 断言。Python 编译检查与 git apply --check 通过。原始预检及补丁位于 F:/paralls-verification/thread-a/m4-1-lifestate-intake-preflight-20261210-01/。待全量结束后应用、复验。详细父链见 [LifeState 对账](m4-1-lifestate-baseline-gap-a-20261210.md)。
- **M4 ReferenceData 声明**。B 代码 e8c1365116c57eef8aadd05e053f6036a0068ae6，父 810a46c1249918c09b42fa1fe0c12d7d784579d2，可从远端 thread-b/reference-data-20261123 的 25674219ae951efcb5915c8293bf0c1a30196b85 干净检出。该提交在当前本地 A、远端 A 与 integration 父链中均缺席。单元七路径补丁预检通过，含包、声明、专项测试和冻结选择集，未应用。B 原始定向日志为 58 passed, 2 warnings，单元选集 15/0/0，分别见 F:/paralls-verification/thread-b/reference-data-20261123-targeted-run01/pytest.log 与 F:/paralls-verification/thread-b/reference-data-20261123-g5-run01/reference_data.log。全量与 Harness all 未核实，A 及 integration 验收待验证。P-3 只覆盖自动发现与同名事件的图投影，生产 writer 到图的持久投递仍待核对。接入以 e8c13651 为最小来源，无需合并同分支已处理的 Information 差异。

### M4 隔离复验与依赖修正

保持全量使用的 A 源码稳定，在 F 盘独立副本中复制 A 当前 backend、packs 及测试所需的角色 profile 数据，应用两个候选补丁。首次复制缺角色 profile，在 pytest 收集前退出 4。补齐数据后，原补丁组合运行六文件为 2 failed, 55 passed, 1 xfailed；两个失败均为包的 EventSchema 引用校验。

- LifeState 采用已有交付 5872b12b 的精确兼容条件，限原 life_state 1.0.0 包、原 FactType、原 Owner 且没有 event_schema_ref 的情况。连同 LifeState writer、回放、Population 接入和公共 registry/validator 测试得到 218 passed, 1 xfailed, 2 warnings，退出 0。
- ReferenceData 保留原包的 schema 引用，补充该引用到现有 dataset 三种事件的 v1 注册及 factory 装配。无需放宽 loader，也不改变现有持久 payload 或 authority_only 策略。包、许可写入与投影测试及 registry/validator 共 189 passed, 2 warnings，退出 0。现有 outbox topic 是 world.reference_data.scoped_projection，尚无新增证据证明三个持久写入均以各自 canonical 事件名到达图。
- 直接按 B 两个登记清单点名运行共 27 个节点，结果为 27 passed, 2 warnings，退出 0。原始输出为同目录 m4-pinned-nodes.log。冻结五选集和主工作区接入后复验另行记录。
- 隔离副本、原始结果和对主工作区的依赖补丁保存在 F:/paralls-verification/thread-a/m4-intake-isolated-20261210-01/。上述结果只计隔离副本，A 主工作区应用及复跑仍待原全量退出。

### M4 A 主工作区接入

全量进程退出后，在 A 本地 HEAD 794a83a0 的未提交组合上应用 18 路径补丁，含 LifeState 精确旧包兼容与 ReferenceData 三项 v1 schema 注册。补丁和隔离结果见上一节。A 主工作区九文件定向为 247 passed, 1 xfailed, 2 warnings，退出 0，覆盖两个包、LifeState 写入/投递/回放、Population admission、ReferenceData admission、schema/validator 及 Morale reader。环境和原始结果在 F:/paralls-verification/thread-a/m4-main-intake-20261210-01/。无提交。接入后全量、Harness all、integration 复验、生产 Resolver、私有读取，以及 ReferenceData 三种持久事件的直接图投递待验。

LifeState 与 ReferenceData 单元选集分别为 12/0/0 与 15/0/0。五组冻结选集为 24/12/87/56/990 节点，每组均为零问题、零改善，全部退出 0。文档 Harness 通过，run ID 9220d0148ad744f5aaaca04d97c7affd。原始输出与退出码均在上述 A 主工作区运行目录。

### ReferenceData 持久写入与图投递边界

在 A 当前未提交组合上，用生产 EventSchema factory 打开 SQLite，实际调用 register、correct、revoke，关闭重开后核对 v1 事件 ID、revision 1/2/3 和 authority_only。dispatcher 三次投递均使用 world.reference_data.scoped_projection，订阅 canonical 类型的探针收到零帧，重复 dispatch 为零。定向 15 passed、2 warnings，扩展单元选集 16/0/0，均退出 0。原始输出 F:/paralls-verification/thread-a/m4-reference-data-routing-20261210-01/。

当前生产订阅按 gameplay.* canonical 类型注册（main.py:2377–2388）。dispatcher 把 outbox topic 作为事件类型，附原事件完整 committed_payload（dispatcher.py:100–139）；图投影器保留该帧 payload，并标 siming_internal。ReferenceData 正常写入保持 authority_only（reference_data_runtime.py:118–137），owner 的 view_for 另有限定。因此改现有 topic 或直接订阅 scoped topic 都需要明确跨边界读取范围。

建议保留现有 authority_only 写入和 scoped outbox，通过明确授权的消费方投影经负责人批准的最小生命周期字段。需要确认消费者 principal、可公开字段、图 scope、历史读取和重放策略。另一方案是保持仅 Owner 查询，继续将生产图投递标为未覆盖。测试仅覆盖本地 durable dispatcher，现有跨角色授权与端到端生产接线待裁定。

## 2026-12-10 A 当前工作区复验刷新

- 九个定向文件：`test_life_state_case_death_caller.py`、`test_life_state_replay_participant.py`、`test_life_state_rule_pack.py`、`test_population_activation_sources.py`、`test_infra_reference_data_license_admission.py`、`test_reference_data_pack.py`、`test_gameplay_event_schema_registry.py`、`test_owner_declaration_registry.py`、`test_rule_pack_validator.py`。结果 `261 passed, 2 warnings in 11.94s`，退出码 `0`。
- Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH` 和 `app.__file__` 均指向 A worktree。LifeState selection `selected=12 problems=0 improvements=0`；当前 ReferenceData selection `selected=16 problems=0 improvements=0`。三项执行均退出码 `0`。
- 原始日志和逐组结果位于 `F:/paralls-verification/thread-a/a-unified-m4-refresh-20261210-01/`。这是混合未提交 A 工作区组合，不代表单提交、干净检出或 integration。
- ReferenceData 生产 EventSchema factory + SQLite 持久重开 + scoped dispatcher 的既有探针仍未观察到 canonical gameplay event 帧。该结论与本轮 16 节点选择集分开，生产图投递及其可见性仍待合同裁定。

## 2026-12-10 B Morale reader ref refresh

只读核对当前 A worktree、B worktree、远端 refs 与 B 已保留的原始日志，未执行 fetch、未修改 B。A local HEAD 为 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`，A upstream ref 为 `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，`origin/integration` 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。B worktree `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127` 分支 `thread-b/morale-read-as-20261203` 干净，HEAD 与远端均为 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`。

| 交付 | 所属方与 SHA/父链 | 源码 ref 和验证 | 当前状态 |
|---|---|---|---|
| Morale 历史输入依赖 | B 的 `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`，父 `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` | B 当前 ref 可达；A worktree 已含可比对的 `PoolAuthorityService.initialize(event_time=...)` 和组织引用兼容。B 原始验证和 A 侧依赖输入复验保留在对应验证目录。 | B 分支代码已验证；A 当前源码具备等价依赖，不是 B SHA 的祖先合入 |
| Morale reader | B 的 `5d5f25660303ea785dae9bed4e3d20786180b07e`，父 `89e9e5f7` | B 当前 ref 可达；精确源码测试 tip `8600f7f30b5cdaed94707ca2a6362a489633b5f0` 后接文档 commits `15ff464b`、`2c28721d`。两次文档推进的 `backend/` 和 `packs/` 相对 `8600f7f3` 无差异。B focused 为 `176 passed, 6 warnings`，Morale 选择集 `9/0/0`，冻结五组 `24/12/87/56/990` 零差异。原始日志在 `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/`。A H-A-616 在 `8600f7f3` detached clean checkout 为 `176 passed, 5 warnings`，冻结五组零差异，见 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`。 | 分支已验证，测试精确绑定 `8600f7f3`；A 曾在同一 SHA 独立复验 |
| A 当前 Morale 接线 | A worktree `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 加未提交工作区 | A `m6_5_siege_runtime.py` 的 `GameplayReadAs` composition 包含 Morale、Presence、Ownership registry 与 Ownership store。B `5d5f2566` 只添加 Morale registry/reader 接线。A 混合工作区十文件组合 `182 passed, 10 warnings`，M2-2/M2-3 选择集 `34/0/0`、`8/0/0`。 | A 侧有界等价覆盖已验证；B reader SHA 不在 A HEAD 父链，不登记为选择性代码合入 |

当前 `origin/integration` 不包含 B reader 的父链，树中没有 `morale_refold_runtime.py`、`read_as.py` 或 `test_morale_read_as.py`，integration 复验未发生。全量 backend、Harness all、U9、部署和完整 siege 也未由这批 Morale reader 结果覆盖。A 对 B 功能的等价实现及测试向量已在当前工作区，因此不把 B 的四文件旧基线补丁覆盖到 A，避免丢失 A 当前更广的 Presence/Ownership composition。B 分支和 worktree 原样保留。
