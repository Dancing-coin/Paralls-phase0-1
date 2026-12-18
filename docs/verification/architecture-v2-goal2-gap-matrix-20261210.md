# Architecture v2 目标二差距矩阵与工作区清单

日期：2026-12-11 更新。活动范围为 2026-11-22 迁移规格目标二；完成依据是 11 条成功标准和 M8。

**2026-12-14 更正：** 下文将 Transport 的 Owner/Process 分类以及整个 Inventory/Transport 边界笼统列为 D5 待裁定的表述已被活动账本 H-A-1243 更正。正式设计已列明 Inventory 与 Transport 的职责及其原语映射；具体事件映射和迁移仍需逐项落实。

## 基线与工作区保护

| 仓库 | 本地 HEAD / 分支 | upstream 或远端基线 | 工作区情况 |
|---|---|---|---|
| A 代码仓库 | `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` / `thread-a/ownership-bond-followup-20261121` | upstream `origin/thread-a/ownership-bond-followup-20261121`=`8db04b050e647b19bd8dba01fd75ff3398ec6a21`；本地落后 8；`origin/integration`=`cd79102589670d64ac8d8b342dd91673c4d710e3` | 最新 12-11 快照 08：51 个 tracked 修改、177 个 untracked 文件、228 个 expanded porcelain 路径、0 staged。逐项分类见 `F:/paralls-verification/thread-a/a-workspace-inventory-goal2-20261211-08/current-a-itemized-classification.csv`；02–07 快照作为历史保留。 |
| 正式文档仓库 | `527c0dfb770aa9a6ecf73567eac1af688aa277b2` / `main` | 当前 `origin/main`=`c6ecb0943641f08417e7fa5169fe3e10632dd23d`；本地领先 20 | 6 个 tracked 路径有改动，其中 4 个为用户指定目标一/二 spec 与 plan；另有 15 个 untracked 路径，合计 21 条 expanded porcelain 状态，0 staged。四份指定 diff、tracked/untracked 名称与分类归档见 `F:/paralls-verification/thread-a/a-workspace-inventory-goal2-20261211-02/`。其余两项 tracked 与 15 个 untracked 路径保留，未修改或清理。 |

A 最新 A 逐路径 porcelain 与 228 条逐项分类见 `F:/paralls-verification/thread-a/a-workspace-inventory-goal2-20261211-08/`；tracked diff、文档仓库清单和四份正式 spec/plan diff 的只读快照仍见 02 目录。02–07 中较早清单均作为历史保留。两处仓库没有 reset、移动分支指针、清理或覆盖文件。

### 已识别工作区类别

| 类别 | 路径或内容 | 处理状态 |
|---|---|---|
| 有意的目标二治理文档 | 文档仓库的 11-09/11-22 两份 spec 与 plan；A 的 `PROTOCOL.md`、`board.md`、`handoff.md` | 已读 diff；A 协作文件的原有改动保留。本轮仅追加本次 P-3 与 Production 闭包静态证据到审计、board、handoff、daily。 |
| 可识别的架构实施单元 | A tracked runtime/test 路径；Machine、ReferenceData、LifeState、Bond、Holdings 的 untracked runtime/test/pack 路径 | 关联既有审计和验证文件，归为已验证子单元或未完成工作，继续保留在工作区；尚未拆为可提交单元，不代表独立提交验证。 |
| 验证证据和选择清单 | `docs/verification/*.md` 与 `selection/*.json` | 作为未跟踪验收材料保留，按其原始 SHA/工作区标签解释。 |
| pytest 临时数据库与运行目录 | 名含 `pytest-temp`、`paralls-verification...` 的 A 未跟踪树 | 看起来是测试运行产物，但其进程归属、复用状态及可丢弃性未逐项确认。保留，未清理。 |
| Godot 用户数据 | `Godot/app_userdata/Paralls phase0 demo/logs/godot.log` | 属用户数据/运行日志候选，Architecture v2 归属未核实。保留。 |
| 可追溯的历史验证残留 | `backend/0`、`ta-ioa1207current/` | `backend/0` 内容指向已登记的 Organization qualification 验证退出码文件。`ta-ioa1207current/` 对应 M3-2 中已归因的 malformed `PYTEST_ADDOPTS --basetemp` 运行残留；测试为 `test_actual_capture_offline_links_original_windows_sources_and_commits`，相关 evidence 在 `docs/verification/m3-2-information-source-ordering-a-20261207.md` 和 `F:/paralls-verification/thread-a/m32-information-ordering-attribution-24f7e68d-20261207-01/`。capture 原始状态/SQLite 仍保留于 A worktree；没有逐文件比对已导出副本，因此未清理。 |
| 文档仓库其他改动 | `docs/architecture-v2/02-原语/...`、`docs/character-agent/plans/fast-thinking-chain-implementation.md`、G0 验证树、`DTempv2-memory-snapshot/`、`bonetreemetahuamn.md` | 不属于本次目标二治理文档组。G0 树是历史证据候选，D 盘目录与研究文档的来源/用途未核实。全部保留。 |

上述分类按路径、Git 状态和现有证据用途判断。未对每个临时数据库的可恢复价值做内容级审查，因此不能将其标成可安全删除。

02 快照曾将 209 个 A expanded status 路径和 21 个文档仓库路径逐项标记类别。03/04 快照分别将 A 更新为 221/224 条。当前 05 快照为 225 条，并继承旧路径分类，新增 Owner declaration/Pack FactType coverage 静态证据。退出 Pack 的 LifeState Resolver 文件已由 H-A-726 保留到 verification。文档仓库的 21 条状态仍是 02 快照，本轮未刷新。运行时/测试/Pack 路径类别表示所属候选单元和保留决定，不表示每个差异已逐行审阅或构成可独立提交单元。目前没有仅凭清单确认可独立提交的完整实施片。未核清临时产物、Godot 用户日志和历史 capture 均继续保留。

## 目标二 11 条成功标准

验证层级缩写：WT=A 混合未提交工作区；Commit=准确独立提交；Branch=干净分支组合；Integration=integration 合并后复验。当前大部分新代码只有 WT 证据。具体历史结果和原始日志仍以各证据文件记录为准。

| 标准 | 当前状态 | A 代码/证据 | 验证层级 | 剩余缺口与依赖 |
|---|---|---|---|---|
| 1 Owner 覆盖 | **未满足，当前 4/22 top-level declarations** | `docs/verification/a-owner-declaration-pack-coverage-20261211.md`；`fact_type_registry.py`；H-A-281/H-A-718/H-A-719/H-A-724/H-A-726/H-A-767；[事件字面量与写入候选扫描](a-owner-event-literal-scan-20261211.md)；[Information Owner composition](a-information-owner-composed-pack-20261211.md) | Owner/declaration/Pack 的静态 crosswalk；AST 同类 helper call-chain 静态细化；LifeState、Production 子域与 Information 组合 Pack 有界 WT 验证 | 当前 22 个正式 Owner ID 均在 code identity registry；4 个 top-level declarations（Ownership、Morale、LifeState、Information），18 个缺失；另有 native subdomains，不能替代 parent declarations。Information 当前仅在 A 混合工作区完成 Owner declaration 与 composed Pack admission。Production/Presence invariants、Organization qualification FactType declaration/production route 和部署加载仍未闭合。AST call-chain 分类的 51 条仍未逐项归属 Owner/FactType 或证实生产可达。 |
| 2 FactType 覆盖 | **未满足，完成索引第一轮** | `packs/**/fact_types/*.yaml`、`event_schema_registry.py`、FactType/graph registry tests；LifeState `life_state@v1` alias；Organization qualification P-3；H-A-724/H-A-726/H-A-767；[事件字面量扫描](a-owner-event-literal-scan-20261211.md)；[Inventory/Holdings 闭包](m1-2-inventory-holdings-production-closure-20261211.md) | 静态 YAML inventory、AST event/call-chain inventory；Bond 五事件 P-3、LifeState alias、Production package 1.0.3 子域装载、Organization outbox→graph 路径及 Information v2 parent-Package admission 为 A 混合 WT 验证 | Information 的 report、recipient-knowledge、dataset-status 三个既有 FactTypes 现由 `county_siege_information@2.0.0` 组合注册，保持 ReferenceData v1 schema/event 语义。Holdings 仍无 Pack FactType 或生产 authority 构造方。Production 子域仅在指定 package version 激活。Organization qualification 仍缺 L3 declaration/FactType Pack/production route。AST call-chain/event_specs 分类不是完整事件→Owner→schema→FactType 闭包。尚未全面核对历史 writer 的 scope/visibility、resolution order 与生产 P-3；Information v2 外部部署 manifest/hash 和 dataset GameplayReadAs 未验证。 |
| 3 原语单实现 | 部分机制已验证，未满足 | Bond U3–U7 有界证据；Holdings runtime/durable reopen `23 passed, 1 warning` 与选择 `26/0/0`（H-A-716，A 混合 WT）；Machine caller-input durable writer、Facility transitioned v2 + v1 dual-read `71 passed, 6 warnings`、M1-6 selection `36/0/0`（H-A-771）；[Machine evidence](a-machine-durable-writer-current-a-20261211.md)；六原语记录；[Inventory/Holdings 生产闭包](m1-2-inventory-holdings-production-closure-20261211.md) | A 混合 WT + 静态闭包 | Machine-specific checkpoint-tail rebuilding and checkpoint deletion/rebuild equivalence remain open; LifeState remains on its existing persisted events. Pool rate/单位/权威输入、Process settlement/scheduler 合同、Place occupancy/path revision、Holdings 与共同 `inventory_runtime.py` 接线仍未闭合。旧 Inventory 构造方和事件读取者仍在生产代码，Holdings/platform Inventory writer 尚未接入；首发命令族与旧库存 bootstrap/cutover 输入待负责人裁定。 |
| 4 L0 强制 | 部分有界验证，未满足 | `read_as.py`、`main.py`、Bond route、Morale/Presence 读取记录；Organization qualification graph-dispatch test | WT | Organization authority→outbox→in-memory bus→graph projector 路径已验证；production ASGI dispatcher 生命周期未验。所有迁移域读取边界清单、`known_time` 全面强制、epoch 栅栏至少一条生产流及 B4 设计/实现路径尚未逐条验收。 |
| 5 规则包 | 部分包/validator 验证，未满足 | `rule_pack_validator.py`、Lifecycle/Machine/Bond/ReferenceData packs、`county_siege_information@2.0.0`；H-A-767 | WT | Information v2→ReferenceData v1 parent composition、独立 v1/v2 hashes、Owner/model/command closure 有界验证。全部内容类型、parent hashing/migration/hot-load 与 H1–H12 分级仍需按完整合同验收；部署 manifest/hash pins、全包组合与域测试覆盖不足。 |
| 6 L5 | 部分机制或特定组合，未满足 | `contract_runtime.py`、`m6_5_siege_runtime.py` 与已有生产读取/守城测试 | WT | reaction/pipeline/workflow/play_pattern 注册、校验、执行以及 Demo 最小组合的统一验收仍缺；依赖多个域的权威事实输入和标准 1–5。 |
| 7 回放 R1–R3 | 多个局部路径有证据，整体未满足 | Bond、Morale、Process、Holdings 相关 replay/checkpoint 证据 | WT；少数 B 历史提交曾 clean-checkout 验证，未移入 A | 需按每个迁移域分别验证幂等 receipt/digest、R2 事务事件关联、删 checkpoint 后 R3 一致；A 当前无全域矩阵。 |
| 8 探针 | 部分探针记录，整体未满足 | `docs/verification` 中已存在若干 probe/evidence | WT/历史分支 | 每个迁移域冻结后的只加声明/规则包实验、代码改动行数和失败归因尚未收齐；不得拿选择集替代探针。 |
| 9 下游核查 | Bond U3–U6 当前调用者审计有界完成，整体未满足 | `m1-1-bond-u3-u6-consumer-audit-20261210.md`；Credential/LandRight/Adventure/Gift 等调用方 | WT | 其他迁移域的直接/间接读取者及专项测试清单、旧 archive/checkpoint 盘点仍缺。 |
| 10 基线与选择集 | **选择集与 docs profile 有界通过，全量未通过** | H-A-721/H-A-722/H-A-723/H-A-728/H-A-771；`docs/verification/a-selection-refresh-current-a-20261211.md`；`docs/verification/a-target2-full-backend-current-a-20261211.md`；M1-6 selection `36/0/0` | WT | A HEAD `794a83a0` 的登记 manifest 更新为 157 个 / 1,189 nodes；本轮 M1-6 selection `36/0/0`。冻结五组 `24/12/87/56/990` 均零差异。最新 docs profile 在 H-A-730 后复验六项全 proved，原始报告位于 `F:/paralls-verification/thread-a/a-goal2-doc-freshness-20261211-05/evidence/`。正确仓库根全量为 `17 failed, 11457 passed, 2 skipped, 2 xfailed, 245 warnings`，exit 1。14 个嵌套 Harness 证据节点与 outbox recovery 节点在短 F temp 根复验通过，长临时路径失败为环境敏感。Remaining: missing `tokenizers`; `test_cold_ready` reproducibly violates row/byte bounds (`397→461`, payload ratio `1.22735 > 1.1`). `GIT_CONFIG_*` was removed only from pytest child. Harness all, clean checkout, integration, M8 not verified. |
| 11 第二真相 | 未核实/未证明 | 现有 Graph、B0 和副本相关分析分散在历史文档 | 静态 | 需要按副本列出 Owner、保留/删除裁定，并证明删除私有副本可从 Owner 事实重建；M7 及项目负责人决策依赖未闭合。 |

### M8 综合验收

尚未开始可宣告的 M8 验收。A 当前缺 A1–A7、B1–B4 完整性能数据、目标二 11 条逐项产物索引、可接受的全量基线结果及第二真相重建证明。现有局部测试、选择集、B 历史验证和混合 A 工作区结果分别保留其原有范围，不能合并推断为 M8。

## 当前可继续的整体任务

继续以 registry 声明覆盖缺口为标准 1 的具体工作项。先从所有 runtime 实际写入事件与历史 packs 得到 Owner→FactType 闭包，再按已裁定的 Owner 分类补 declaration，不能仅把白名单名补成 declaration。并行补全 FactType 表的 scope/schema/visibility/事件注册映射。下一步核实 Godot 用户日志、各 pytest 临时树和文档仓库 memory snapshot 的来源/复用与证据副本状态；即使能归属为历史运行产物，也先保留数据。完成这些索引后，再按正式计划依赖推进标准 3–7 中不依赖缺失权威输入或共同边界裁定的单元。

## Owner 与当前 Pack FactType 第一轮静态索引

正式 Owner 来源为文档仓库 `docs/architecture-v2/04-Owner/01-Owner定义.md` 的原生/托管 Owner 表。代码 `REGISTERED_OWNER_IDS` 包含表中 22 个逻辑 Owner 名称，另包含历史兼容项 `Credential`。这只是名称登记。

| Owner 名称/范围 | 代码 declaration 状态 | 当前 Pack FactType 观察 | 第一轮结论 |
|---|---|---|---|
| Ownership | `stewarded` L3 declaration；`credential_reference` native subdomain | `fact:ownership:*:bonds`、旧 `fact:credential:*:link` (Ownership native subdomain) | 声明/两个包有测试；须继续映射所有旧 Ownership 写入者和细粒度事件边界。 |
| Morale | `native` L3 declaration | `fact:unit:garrison-east:morale`，在多个版本包中重复 | 声明和守城窄规则有专项测试；全域 Morale 尚未证明。 |
| Production | 无 declaration | `fact:facility:gate-03:{integrity,latch,latch-durability,durability}` | U1 缺口。 |
| Presence | 无 declaration | `fact:place:gate-03:passability`，多个版本包重复 | U1 缺口。 |
| Information | 无 declaration | `fact:information:siege:report`、`fact:information:siege:report_knowledge`、`fact:information:*:dataset_status` | U1 缺口；report/knowledge 的专项读取不替代 Owner L3 declaration。 |
| LifeState | 无 declaration | `fact:character:*:lifestate` | U1 缺口；其 YAML 未显式声明 `event_schema_ref`，同时构成 U2 核查项。 |
| Body | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Equipment | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Inventory | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | Holdings pack/runtime 及旧 Inventory 写入闭包尚待逐事件核验。 |
| Survival | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Status | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Transport | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | Process/运输历史写入闭包尚待核。 |
| Population | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | Population runtime 的事实语义与迁移范围尚待映射。 |
| Command | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 命令送达/接受是否为事实写入及其事件 Owner 尚待核。 |
| Organization | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | Qualification 与历史 roster 的事实 Owner/流合同需与现有 writer 全量核对。 |
| Government | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Economy | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Social | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Politics | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Territory | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Objective | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Campaign | 白名单有名，无 L3 declaration | 当前 pack inventory 未见该 owner_ref | 历史 runtime/持久事件 writes 尚待核。 |
| Credential | 仅作为历史兼容 registry ID；不是正式 v2 Owner declaration | 旧 `fact:credential:*:link` 由 Ownership 的 `credential_reference` subdomain 声明 | 按历史兼容处理，不能作为独立 Owner 完成计数。 |

当前 `packs/**/fact_types/*.yaml` 静态解析到 12 个 distinct FactType ID，跨 pack/version 有重复定义。ID 为：`fact:facility:gate-03:integrity`、`fact:facility:gate-03:latch`、`fact:facility:gate-03:latch-durability`、`fact:facility:gate-03:durability`、`fact:information:siege:report`、`fact:information:siege:report_knowledge`、`fact:information:*:dataset_status`、`fact:place:gate-03:passability`、`fact:unit:garrison-east:morale`、`fact:credential:*:link`、`fact:character:*:lifestate`、`fact:ownership:*:bonds`。这是当前 YAML 集合的静态清单，不含代码内 runtime facts、旧包以外持久事件、或各域历史 schema 的完整枚举。

| FactType ID | Owner | Primitive / identity | 可见性 selector | EventSchema | 当前静态观察 |
|---|---|---|---|---|---|
| `fact:facility:gate-03:integrity` | Production | pool / entity_ref | faction `faction:zhaoling-garrison` | `gameplay.pool@1` | 2 个版本包有定义；含 resolution order。 |
| `fact:facility:gate-03:latch` | Production | machine / entity_ref | faction `faction:zhaoling-garrison` | `gameplay.machine.transitioned@1` | 2 个版本包有定义；`state_set_ref=machine_def/gate_latch@1`。 |
| `fact:facility:gate-03:latch-durability` | Production | pool / entity_ref | faction `faction:zhaoling-garrison` | `gameplay.pool@1` | 2 个版本包有定义；含 resolution order。 |
| `fact:facility:gate-03:durability` | Production | pool / entity_ref | faction `faction:zhaoling-garrison` | `gameplay.pool@1` | 2 个版本包有定义。 |
| `fact:information:siege:report` | Information | machine / entity_ref | private `recipient_of(subject)` | `gameplay.information.siege_report_published@1` | 单包定义；`state_set_ref=machine_def/report@1`。 |
| `fact:information:siege:report_knowledge` | Information | machine / collection_ref | private `recipient_of(subject)` | `gameplay.information.knowledge_updated@1` | 单包定义；`state_set_ref=machine_def/report_knowledge@1`。 |
| `fact:information:*:dataset_status` | Information | machine / collection_ref | private `role:information_authority` | `reference_data_dataset_status_v1` | 单包定义；template wildcard scope，`state_set_ref=machine_def/dataset_status@1`。 |
| `fact:place:gate-03:passability` | Presence | place / entity_ref | faction `faction:zhaoling-garrison` | `place@v1` | 3 个版本包有定义；`place_kind=passability`。 |
| `fact:unit:garrison-east:morale` | Morale | pool / entity_ref | faction `faction:zhaoling-garrison` | `gameplay.pool@1` | 2 个版本包有定义；distribution/refold model `morale_refold@1`。 |
| `fact:credential:*:link` | Ownership subdomain | machine / entity_ref | private `role:credential_authority` | `credential_link_legacy_v1` | 单包 legacy identifier；不属于 Credential Owner。 |
| `fact:character:*:lifestate` | LifeState | machine / entity_ref | private，未提供 `learnable_by` | **缺失** | 单包定义；`state_set_ref=machine_def/life_state@1`。selector 与 schema 均需补齐或按已登记偏离处理。 |
| `fact:ownership:*:bonds` | Ownership | bond / collection_ref | private `bond_party` | `ownership.bond@1` | 单包定义；登记五种 Bond 类型。 |

所有这些行是 pack 声明态，不代表相应持久事件都经各自 schema 注册或有生产写入者。特别是 Facility transitioned v1 的 `{from,to}` 历史合同与通用 Machine v1 规格字段不同，已裁定通用 Machine 使用新版本并保留 Facility v1；该语义冲突仍需按 M1-6 replay 单独验收。

### 已发现的正式 FactType 例子冲突

文档仓库 `docs/architecture-v2/03-事实类型/01-FactType定义.md` 的县城示例将 `place:gate-03:passability` 记为 `machine` / `public`；目标二迁移规范的六原语包含独立 `place`，而当前守城 Pack YAML 声明 `primitive: place`、`visibility.class: faction` 并引用 `place@v1`。这是语义合同差异，不由本次静态索引自动改写。

建议解释：目标二六原语为迁移目标，旧示例视为目标一设计遗留；当前守城 FactType 暂沿用 Place/faction，并把差异登记为显式偏离，直到正式文档负责人统一示例。需项目负责人确认后，才能把它标成已裁定合同。

## Owner → 当前 Pack FactType 写入闭包第二轮静态审计

日期：2026-12-10。按 runtime 写入路径、payload FactType、stream ID、事件 schema 注册和现有读取代码逐项核对当前六个 Pack Owner。证据为静态源码/rg 检查，不代表每个事件都已动态提交、重放或可经 GameplayReadAs 读取。

| Pack Owner | 权威写入者与 principal | FactType / stream | 持久事件与 schema 注册 | 已发现读取者 | 状态与缺口 |
|---|---|---|---|---|---|
| Production | `FacilityIntegrityAuthority` 与 `FacilityGateLayeredAuthority`，principal `actor_gameplay.construction_production_domain`；守城调度在 `m6_5_siege_runtime.py` 调用 | `fact:facility:{gate}:integrity`、`durability`、`latch-durability`、`latch` | Pool 层使用 `gameplay.pool.*@1` / `gameplay.pool@1`；latch 使用 `gameplay.machine.transitioned@1` / `machine@v1`，Facility schema digest 为 `sha256:facility:machine-transitioned:v1`，payload 是 `{from,to}`。通用 Machine transitioned v2 独立注册 | `m6_5_siege_runtime.py` 的 impact/refold 流程、`impact_gate_obligation.py`、Facility replay reader；非主体 `GameplayReadAs` reader | 写入与 schema 映射已静态核对。Production L3 declaration 缺失；Latch v1 语义由 M1-6 版本化裁定保留。Pack 只列 Pool/Machine schema refs，仍需逐 FactType 核验完整不变量和 owner declaration。 |
| Information | `InformationAuthority` 的报告 publisher principal `authority:information:report-publisher`、knowledge principal `authority:information`；`ReferenceDataAuthority` principal `authority:reference_data` | `fact:information:siege:report`、`report_knowledge`、`fact:information:*:dataset_status` | 报告 `gameplay.information.siege_report_published@1`；knowledge `gameplay.information.knowledge_updated@1`；数据集 `gameplay.reference_data.dataset_registered/corrected/revoked@1`。ReferenceData schema alias `reference_data_dataset_status_v1` 映射三种事件 | 报告/knowledge 由 `InformationAuthority` 专用读方法及 `GameplayReadAs` 消费；ReferenceData 目前仅 `ReferenceDataAuthority.view_for(reader_scope="authority")`，未接入 `GameplayReadAs` | 三个生产来源、stream 和 schema alias 已静态核对。Information L3 declaration 缺失；ReferenceData 三生命周期事件都声明在同一 FactType alias 下，但事件到状态投影映射和私有授权边界需单独验收。 |
| Presence | `PlacePassabilityAuthority`，principal `population.presence_authority`；输入读取 Production Facility 事实 | `fact:place:gate-03:passability`，实体 stream 由 Place runtime 生成，评估确认另写 assessments stream | `gameplay.presence.place_passability_changed@1` 和 `gameplay.presence.place_passability_confirmed@1`，均在 `place@v1` schema 列表 | `GameplayReadAs` Presence 分支、`m6_5_siege_runtime.py` Gate breach 流程；Facility 输入由 Place authority 校验来源 | 两事件/schema 与写入入口已静态核对。Presence L3 declaration 缺失。正式旧示例 Machine/public 与当前目标二 Pack Place/faction 冲突仍待 H-A-681 裁定。 |
| Morale | `MoraleRefoldAuthority`，principal `actor_gameplay.morale_domain`；依赖 Organization roster/资格与 LifeState casualty 输入 | 当前守城 FactType `fact:unit:garrison-east:morale`，Pool runtime stream | 初始化与重算写 `gameplay.pool.initialized/adjusted@1`，schema `gameplay.pool@1`；模型 `morale_refold@1` | `GameplayReadAs` Morale 分支、Morale production WebSocket/ASGI 入口、Pool checkpoint refold | declaration 已有 WT 测试；只覆盖负责人批准的窄 roster 存活比例规则，未代表其他 Morale Owner 输入。 |
| LifeState | `CanonicalLifeStateAuthority`；初始存活由 Population Presence admission principal `authority:character:life-state:presence-admission`，死亡由 `authority:character:life-state` 写入 | `fact:character:{actor}:lifestate`；stream `gameplay:character:life:{actor}` | `gameplay.character.life_state_changed`，规范 writer schema v2；registry 同时保留 v1。现有 Pack `life_state.yaml` 没有 `event_schema_ref` | `morale_refold_runtime.py`、`m6_5_siege_runtime.py`、`combat_durable_adapter.py`、`canonical_combat_authority.py`、`soul_life_sources.py`、Population activation/presence paths | 写入者和主要 runtime 读取者已静态枚举；LifeState L3 declaration 和 Pack schema ref 缺失。读取边界包含战斗/恢复消费者，不等同主体 `GameplayReadAs` 已接通。 |
| Ownership | `OwnershipAuthorityService`，principal `actor_gameplay.ownership_domain`；Credential legacy writer 保留在 Ownership `credential_reference` subdomain | Bond 依 scope 生成 `fact:ownership:s-{scope}:bonds`；旧凭证链有 `fact:credential:*:link` | Bond 五种事件 `bond_granted/revoked/transferred/expired/superseded@1`，alias `ownership.bond@1`；Credential legacy `issued/revoked/superseded` 由 `credential_link_legacy_v1` 兼容 | `GameplayReadAs` Bond/private reader；credential reference chain、LandRight、Adventure closure、其他历史消费者见 Bond U3–U6 审计 | Ownership declaration 与 schema 已有 WT/局部证据；FactType scope/visibility、P-3、R2 和全 archive/checkpoint 仍以 M1-1 证据缺口为准。 |

### 本轮闭包依据与未覆盖

- Writer/schema 源：`facility_integrity_runtime.py`、`facility_gate_layered_runtime.py`、`facility_gate_event_schema.py`、`pool_event_schema.py`、`machine_event_schema.py`、`place_passability_runtime.py`、`place_event_schema.py`、`information_runtime.py`、`information_event_schema.py`、`reference_data_runtime.py`、`reference_data_event_schema.py`、`life_state_runtime.py`、`ownership_runtime.py`、`ownership_event_schema.py`、`event_schema_registry.py`。
- 读者源：`read_as.py` 的 `_INFORMATION_READS`、Morale/Presence/Bond 分支；`information_runtime.py` 的 report/knowledge 专用读；`ReferenceDataAuthority.view_for`；LifeState 的 Morale、siege、combat、soul-life 与 Population 消费者；Bond 的消费者以 `m1-1-bond-u3-u6-consumer-audit-20261210.md` 为专门清单。
- 当前有可追踪 Pack FactType 的六个 Owner 中，Production、Information、Presence、LifeState 缺 L3 declaration。组织资格当前作为 Morale 输入流，不因读取依赖自动归入 Morale Owner 的 writes。`ReferenceDataAuthority` 已有 runtime 和 schema，但当前 FactType→event→projection 闭环、`GameplayReadAs` 读取授权与 P-3 可见性端到端行为未验证。
- 本轮未运行测试，未改 runtime、Pack 或正式文档仓库。标准 1/2 状态仍为未满足。下一项独立工作可继续扩大到 Pack 之外的历史 Owner 写入流，不得把当前六项清单当成全部 Owner 闭包。

## Pack 外历史写入者与 Owner principal 候选初筛

日期：2026-12-10。对 `backend/app/gameplay`、`backend/app/services`、`backend/tests` 与当前 packs 扫描事件提交构造、owner fragment、principals 和 schema literal。原始 rg 提取输出在 `F:/paralls-verification/thread-a/a-owner-writer-closure-20261210-01/`，含 `writer-hits.txt`、`domain-principals.txt`、`owner-event-family-hits.txt` 与 `candidate-owner-writer-extract.txt`。这是候选索引，不是完整 AST 归属证明。

| 领域/候选 Owner | 可定位的写入代码与事件族 | 归属判断 |
|---|---|---|
| Body | `adventure_basic_reference.py:272,285` 写 `gameplay.body.injury_applied/recovered` 到 `gameplay:body:{actor}`；调用入口是 Phase 0 adventure scenario，底层 `_append_fixture_event` | 存在旧 fixture 事实写入；尚无证据证明它是生产 Body Owner-authorized writer。不得把 fixture 当成生产 Owner 覆盖。 |
| Inventory 与 Transport | `inventory_runtime.py`、`inventory_platform_runtime.py`、`inventory_condition_transport.py`、`embodied_custody_inventory_authority_service.py`；事件包含 item/lot/custody/reservation、condition、`transport_in_transit/delivered/lost/rejected`。condition/transport writer principal 为 `actor_gameplay.inventory_domain` | 当前 Transport 事实由 Inventory principal 持久化，但正式 Owner 表另列 Transport。Transport 是否归 Inventory 子域或独立 Owner 属正式分类问题，当前 runtime 不能代替 D5 裁定。也关系 M1-2 首批原子 transfer 范围。 |
| Equipment | `equipment_runtime.py` 的 `EquipmentAuthorityService` 使用 `actor_gameplay.equipment_domain`，同一交易同时写 `gameplay.inventory.item_equipped/unequipped` 与 `gameplay.equipment.activation_started/ended` | 明确跨 Inventory/Equipment stream 的事务写入；按单个 event prefix 自动分 Owner 会拆开同一命令，需以 writer fragments/正式分类逐事件定边界。 |
| Survival | `survival_runtime.py` 的 `SurvivalAuthority` principal `actor_gameplay.survival_domain`，并由 ecology consumer adapter 调用；事件族包含 `gameplay.survival.need_tick/state_applied/obligation_*` | principal 与正式 Survival 名称吻合，属于待补全 FactType/L3 的历史写入面。 |
| Production | `construction_production_runtime.py` 的 `ConstructionProductionAuthority` principal `actor_gameplay.construction_production_domain`；事件包含 construction jobs、facility lifecycle、production run、output certification、maintenance obligation。Facility Gate/Pool runtime 已列于上一节 | principal 可映射 Production 名称，但多个具体事实类型/包/消费者未纳入当前六个 pack FactType 清单。须逐事件扩充，不可只补一个宽泛 `writes`。 |
| Organization / Government | `organization_government_runtime.py` 两个 authority 分别使用 `actor_gameplay.organization_domain` 与 `actor_gameplay.government_domain`，写 lifecycle、membership delegation、operating period/commitment 及 policy、permit inspection、notice audit、tax/treasury 等事件 | principal/name 与正式 Owner 可对应；读取方、FactType/schema/跨域输出尚未逐事件核齐。Organization roster/qualification 的历史资格合同另有专项材料。 |
| Economy | `economy_runtime.py`、`econ1_economy_runtime.py`、commerce/financial/macro/market/platform modules 使用 `actor_gameplay.economy_domain` 或 `actor_gameplay.econ1_economy_domain`；事件范围含 ledger/account、tax、budget、market、wage、commerce/exchange 等 | 当前至少存在 Economy 主 principal 与历史 `econ1_economy` principal 两套写入面。其是否同一 Owner/versioned implementation 或多个 Owner 尚需按规范和迁移计划逐模块判定。 |
| Social / Information delivery | `p5/social_knowledge.py` principal `authority:p5:social` 写 knowledge、relationship、household、norm conflict、private projection、population signal；`p5/social_delivery.py` principal `authority:p5:social-delivery` 写 delivery recorded/expired。Information runtime 消费 delivery 并写 Information report/knowledge | Social 与 Information 之间是有明确 source/consumer 的跨 Owner 候选边界；delivery principal 的分类和生命周期读取方仍需逐事件列入 Owner 表。 |
| 额外 principal 候选 | 搜索命中 `actor_gameplay.contract_domain`、`debt_domain`、`gift_domain`、`fixed_offer_domain`、`fixed_offer_purchase_domain`、`skill_domain`、`land_right_transfer_domain`、`resource_domain` 及 `authority:reference_data`。代码分别见 `contract_runtime.py`、`debt_runtime.py`、`gift_runtime.py`、`fixed_offer_purchase.py`、`ability_runtime.py`、`land_right_runtime.py`、`resource_recovery.py`、`reference_data_runtime.py` | 这些模块存在持久事件写入或登记过的 owner principal，但不应仅凭字符串判成新增 Owner。需要把事件、stream、writer、实际消费者逐项映射到正式 22 Owner 或已批准的 subdomain；如存在正式清单外的独立领域，须由项目负责人按 D5 裁定。 |

### 扫描边界与待补工作

- 本轮命令搜索了提交 API、event_specs、owner principals 和事件族字面量，结果已导出到上述唯一 F 盘目录。搜索到的字符串包含读取断言、schema registry、fixture 与测试调用，因此每个命中都需回到写入函数验证；上表只列出能明确追到 writer 的样例。
- `gameplay.(politics|territory|objective|campaign).` 的字面事件族搜索在 `backend/app`、`backend/tests`、`packs` 未命中。此结果只代表这些前缀未被字面搜索发现，不证明对应 Owner 无事实，也不覆盖动态构造事件名、历史归档或外部仓库。
- `gameplay.organization`、`gameplay.government`、`gameplay.economy`、`gameplay.inventory`、`gameplay.construction_production` 等域事件数远大于当前 12 个 Pack FactType。下一步需结合 EventSchema registry 与每个 append 构造点做完整写事件清单，再检查对应 stream payload 的 identity/scope 和生产读者。Owner principal 的历史/别名登记与 D5 分类确认必须单独记录。
- 当前静态证据已足以阻止“把所有白名单名直接填入 declarations”这种做法，但不足以安全生成完整 declaration。没有运行测试；未改 runtime、Pack、schema 或正式文档仓库。

## Schema bundle、实际 append 与生产 store 装配静态交叉核对

日期：2026-12-10。对上一节候选中可直接读取 writer 的 Inventory/Transport、Equipment、Organization/Government/Social 做了 schema bundle 与运行时装配交叉核对。

| 写入范围 | Append / Owner fragment 证据 | schema 声明与 factory 装配 | 结论 |
|---|---|---|---|
| Inventory platform / Transport | `inventory_platform_runtime.py:168-277` 通过 `_commit`/`_commit_custody` 写 item、lot、container、custody、reservation、lot split/merge；`inventory_condition_transport.py:48-91` 用 `actor_gameplay.inventory_domain` 写 condition 与 transport lifecycle。Inventory platform stream 为 `gameplay:inventory:platform:<subject_ref>`，platform 写入可见性为 `project` | `_GENERAL_INVENTORY_PLATFORM_EVENTS` 在 `event_schema_registry.py:412-423` 声明 19 个类型，包含 item/lot/container/custody/reservation/condition/transport，但 `create_stormnight_event_schema_registry` 没有调用 `register_general_inventory_platform_event_schemas`。该 bundle 不含 Equipment 的 `item_equipped/item_unequipped`，也不含 `equipment.activation_started/ended` | Inventory/Transport writer 与 principal 可静态归为 Inventory 候选。central schema factory 未组合 bundle，FactType/L3 declaration 和 `inventory_runtime.py` 共同边界仍未闭合。首批 Holdings 原子转移范围不应自动扩展到 transport lifecycle。 |
| Equipment + Inventory atomic transition | `equipment_runtime.py:215-558` 在一批事件中跨 inventory/equipment/ability/modifier streams 写 equip/unequip、activation start/end 和能力/修饰器副作用；同事务幂等 principal 为 `actor_gameplay.equipment_domain`。`equipment_runtime.py:696-744` 的 `_append` 直接提交多流事务；Equipment projector 消费 activation start/end，Inventory projector 消费 item equipped/unequipped | `event_schema_registry.py:412-423` 的 Inventory bundle 没有 `item_equipped/item_unequipped`；没有发现 `equipment.activation_started/ended` 的 EventSchema bundle 或 central registration。`gameplay_schema_event_types()` 的扫描不能替代 EventSchema registration | Equipment 命令同时写 Inventory、Equipment、Ability、Modifier 事实，不能按 event prefix 自动拆 Owner。实际事件与 schema 覆盖缺口已静态核实，Equipment/Inventory 的 Owner fragment、FactType identity/scope/visibility、schema registration 和共同边界授权仍待 D5/负责人裁定。 |
| Organization / Government / Social platform | `organization_government_runtime.py` 中 Organization、Government authorities 使用各自 principal 写独立事件；`p5/social_knowledge.py` 使用 `authority:p5:social` 写 relationship、household、norm conflict、private projection、population signal | `_ORGANIZATION_GOVERNMENT_SOCIAL_PLATFORM_EVENTS` 在 `event_schema_registry.py:433-447` 列出 13 类事件；独立 `register_organization_government_social_platform_event_schemas` 有重复登记保护。Central factory 未调用该 bundle，但单独注册了 `gameplay.organization.membership_delegation_recorded@1` | 其余 12 类 OGS schema 虽有独立注册函数，尚未由 central factory 组合。声明存在不等于生产 EventSchema factory/持久 registry 已接线。仍需逐事件核 FactType identity/scope/visibility 与调用方。 |
| Social delivery → Information | `p5/social_delivery.py:22-24,140-184` 使用 principal `authority:p5:social-delivery` 持久 `delivery_recorded@2`；过期事件为 `delivery_expired@1`。Information runtime 读取已提交 delivery 后发布 report 和 recipient knowledge | `SOCIAL_DELIVERY_EVENT_SCHEMAS` 同时登记 recorded v1/v2 与 expired v1，central factory 调用其注册函数；factory 也调用 Information schema 注册函数，包含 report/knowledge 事件 | 当前 A writer v2、旧 v1 双版本和过期 v1 schema 均静态确认。schema bundle 与 central factory 已接线；`main.py` 的生产 Gameplay store 构造没有传入 registry，因而该入口未显示启用 EventSchema enforcement。生产读写端到端及 factory enforcement 仍未作本轮动态验证。 |
| main Gameplay EventStore | `main.py:1962-1965` 以 `DurableGameplayEventStore(path)` 或 `GameplayEventStore()` 建立 store | 这两个构造当前没有传入 `event_schema_registry`；未发现 `main.py` 另行装配通用 Architecture v2 registry | main store 的持久写入路径没有通过 EventSchema registry enforcement。由于旧事件兼容和其他 store 使用范围尚未逐调用点核清，当前只登记为生产接线缺口，不擅自强制改变 store。 |

### 本轮事实级别

- 已验证到源码静态关系：具体 append 函数、principal、event type、受影响 stream、可见 fragment，以及 schema bundle 声明/注册函数/central factory 调用关系。
- Schema 接线补核：A `create_stormnight_event_schema_registry()` 调用 Social Delivery、Information、Organization Qualification、Ownership、ReferenceData 等注册函数，但没有调用 `register_general_inventory_platform_event_schemas()` 或 `register_organization_government_social_platform_event_schemas()`；仅单独登记 Organization membership schema。A `main.py:1962-1965` 创建 `DurableGameplayEventStore` / `GameplayEventStore` 时未传 `event_schema_registry`。这表示该构造入口未显示启用可选 registry enforcement，不能据此宣称所有 gameplay stores 均未受约束。
- 本次修正依据 A 绝对路径静态读取：`backend/app/gameplay/event_schema_registry.py:433-483,525-579,626-633`、`backend/app/gameplay/p5/social_delivery.py:22-24,140-184`、`backend/app/gameplay/information_runtime.py` 与 `backend/app/main.py:1962-1965`。没有运行测试，未将静态检查记录为动态验证。
- Inventory/Equipment 逐事件闭包的原始 rg 输出在 `F:/paralls-verification/thread-a/a-owner-writer-closure-inventory-equipment-20261210-01/`。本轮静态核实了 Inventory platform 19 类 schema 声明、Inventory/Transport writer、Equipment 跨流事务、Inventory/Equipment projector 读取者和可见性差异。没有修改 runtime、Pack、schema、共同 Inventory boundary 或 `main.py`，也没有运行测试。
- 未验证：实际 registry 中事件集合的运行时快照、main store 持久写拒绝行为、所有非 Architecture v2 store、旧存档的 EventSchema 兼容，以及跨领域事务按 Owner 切分后的 replay。未运行测试。
- 直接影响目标二标准 1/2。不能只补 L3 declaration 的字符串列表，必须先确定事件级 Owner→FactType→EventSchema 闭包和生产 registry 装配；涉及共同 `event_store.py` 或 `main.py` 的生产强制改动须单独按边界授权/裁定。

## Production Owner 持久事件与 schema 闭包续核

日期：2026-12-10。依据 [Production 专项核对](a-production-owner-event-schema-closure-20261210.md)、静态提取 `F:/paralls-verification/thread-a/a-production-owner-closure-20261210-01/` 和 central factory 运行时构建 probe `F:/paralls-verification/thread-a/a-production-central-registry-probe-20261210-01/`。没有运行 pytest。

- 从 `ConstructionProductionProjector` 的事件常量和接受分支、`ConstructionProductionAuthority` 的实际 append/event_specs 写入点、`event_schema_registry.py` 的 schema tuple/注册函数交叉核对。粗略 `writer_literal_candidates` 含 command_type/method 标识，不作为持久事件缺 schema 证据。
- 确认的事件家族包括 construction job started/completed/failed@1、facility/run lifecycle、run_failed@1、maintenance obligation/state lifecycle、production output certification@1，以及 Production Process lifecycle。Projector 还消费 mill flour certification@1，但本轮检查的 schema tuples/helpers 未找到匹配 registration。具体 writer/projector/schema mapping 见专项记录和 `production-event-ast.txt`、`production-event-specs-sites.txt`。
- `register_construction_production_event_schemas` 聚合多个 Production schema registrars，也包括 Inventory 的 `gameplay.inventory.production_output_received@1`。运行时比较显示 opt-in bundle 有 27 个注册项，与 29 个 Projector/Process 类型重叠 25 项。bundle 额外登记 `maintenance_state_obligation_settled` 和 Inventory-owned `production_output_received@1`。整包不能直接视为 Production-only Owner 闭包。central factory 的 67 项 snapshot 中没有这 29 个事件类型，原始输出见 `F:/paralls-verification/thread-a/a-production-central-registry-probe-20261210-01/`。
- Projector 另接受 `facility_operationally_verified`、`facility_public_use_enabled`、`public_project_step_completed`。已检查的 registry tuple/helper 中没有对应 registration。粗略候选中的 `apply_maintenance_state`、`facility_lifecycle_transition` 等是 command/method 名，不是 persisted event 名。
- **静态与只读 registry probe：** 主要 append/projector/schema bundle 关系、central factory 67 项快照及 29 项全部缺失、opt-in bundle 的跨 Owner 成员。**待动态验证：** 带 registry 的 Production writes、历史 archive/checkpoint 读取、payload 到 FactType/scope/visibility、所有直接/间接 reader、Production store enforcement。**待负责人/域输入：** Production FactType 分区与四个 projector 事件 schema 的 Owner/版本/payload 合同、Inventory output custody 的 Owner 与原子事务边界、完整 Production L3 declaration。
- 实际引用检索显示 `public_project_step_completed` 被 `economy_runtime.py` 消费，`production_output_received@1` 被 `economy_runtime.py` 与 `inventory_runtime.py` 消费；这两个文件为共同边界。`facility_operationally_verified` 与 public-use 事件也由 `contract_runtime.py` 读取，maintenance/certification 有 governed contract/semantic reader。完整命令、输出与归档闭包尚未核完，不因源事件由 Production 写入就推定 Owner 归属。
- `DurableGameplayEventStore._load_database` 要求保存的 registry snapshot 与传入 registry 完全一致，不等时抛 `gameplay_snapshot_event_schema_registry_mismatch`（`event_store.py:1248-1252`）。central factory 登记变更可能影响使用该 registry 的持久库重开，接线前需对实际 store caller 和历史 snapshot 做兼容测试。production `main.py` store 当前未传该 registry，但不能外推到其他构造点。
- 本次未改 runtime、Pack、schema 或 store wiring，未运行 pytest。继续逐事件核对 factory/schema/FactType，不在跨 Owner 边界确认前接入整包或添加宽泛 declaration。

原始提取路径为 `F:/paralls-verification/thread-a/a-production-owner-closure-20261210-01/production-event-ast.txt`、`production-event-specs-sites.txt`、`production-event-schema-diff.txt`、`production-rg.txt`。

现有 `test_construction_job_event_schema.py` 与 `test_gameplay_event_schema_registry.py` 在 A worktree 合并定向 `28 passed, 2 warnings`，退出码 0。Python 3.12.2、SQLite 3.43.1、A-worktree `app.__file__` 同次运行已核验。原始日志与环境 `F:/paralls-verification/thread-a/a-production-schema-helper-tests-20261210-02/`。它们验证 opt-in schema helper、registration idempotence 和 central registry 的既有 Machine/Ownership/Pool 路径，不断言 Production bundle 已进入 central factory；因此该绿色结果不关闭上述 29-event central registration 缺口。

## LifeState P-3 图投影调用方补充验证

日期：2026-12-10。`backend/tests/test_life_state_case_death_caller.py` 在当前混合 A 工作区定向运行 `23 passed, 2 warnings`，退出码 `0`。原始日志为 `F:/paralls-verification/thread-a/a-lifestate-p3-route-20261210-01/pytest.log`。该结果补充 H-A-693 的 alias 定向 `177 passed, 2 warnings` 和 LifeState 选择集 `12/0/0`，不代表其他消费者授权、完整图可见性或 integration 验收。

## 本次 Bond P-3 更新

五种 Bond 生命周期事件在 `test_authority_graph_projection.py` 中均映射到 Ownership causal event；测试文件 `22 passed, 6 warnings`，选择集 `selected=5 problems=0 improvements=0`。这是 A 混合工作区的有限运行证据。详情见 [Bond U3–U6 消费者审计](m1-1-bond-u3-u6-consumer-audit-20261210.md#p-3-graph-dispatch-follow-up) 和 board/H-A-677。图可见性策略、独立提交、干净检出和 integration 均未由此证明。

## Inventory / Equipment 事件闭包续核

日期：2026-12-10。以下结论来自 A worktree 源码静态核对和已保存的 rg 输出，未运行测试。

| 写入面 | 写入事件、流与 revision/幂等 | 读取和 schema | 当前结论 |
|---|---|---|---|
| Inventory platform | `inventory_platform_runtime.py:137-183,188-277` 的 `_commit` / `_commit_custody` 使用 `actor_gameplay.inventory_domain`；单流 `gameplay:inventory:platform:<subject_ref>` 或 item/container 两流原子 custody batch；写入 visibility 为 `project`。事件含 item instantiate、lot/container、custody、reservation、lot split/merge。 | `InventoryPlatformProjector.rebuild` 从持久事件重建 items/lots/containers/custody/reservations 与 source revision vector（约 100-154）。schema 列表为 `event_schema_registry.py:412-423` 的 19 类，但该 bundle 未被 central factory 调用（factory 约 525-579）。 | Inventory 可登记为 Owner 候选写入面。尚无逐事件 FactType identity/scope 映射、L3 declaration 或 central factory 动态快照。与 M1-2 的 `inventory_runtime.py` 接线仍受共同边界约束。 |
| Transport lifecycle | `inventory_condition_transport.py:48-91` 由 `actor_gameplay.inventory_domain` 提交 condition 与 `transport_in_transit/delivered/lost/rejected`，经 atomic batch 按 stream revision 写入，visibility 为 `project`；对应 projector 读取该 lifecycle。 | Inventory platform schema bundle 列出 condition 与 transport 四类事件。Transport 在正式 Owner 表中单列，原语映射为 Process。 | 代码 principal 不能取代 D5 分类。Inventory/Transport 边界待裁定；把 transport lifecycle 移入 M1-2 首批原子 transfer 会超出已采纳的无跨 tick 在途范围。 |
| Equipment equip/unequip/swap | `equipment_runtime.py:215-558` 的命令以 `actor_gameplay.equipment_domain` 校验幂等并构造同一 transaction 的 Inventory `item_equipped/item_unequipped`、Equipment `activation_started/ended`，并可能写 Ability grant 与 Modifier source 事件。`_append`（约 696-744）同时检查 inventory/equipment/ability/modifier/body stream revisions，receipt 校验事件 visibility 为 `authority_only`。 | `EquipmentProjector` 只折叠 activation start/end（约 95-160）；InventoryProjector 折叠 item equipped/unequipped（`inventory_runtime.py:535-556`）。general Inventory schema 不含 equip 事件，未发现 Equipment schema bundle 或 central registration。 | 单命令跨多个 Owner/stream，当前事务提交没有可见的按 Owner 分片。正式 Owner 表将 Inventory、Equipment 分列，且对应投影不变量不同。事件 Owner fragment、FactType、scope/visibility 与可 replay 的原子合同须按 D5 和共同边界流程裁定后才能接线。 |
| Equipment container access | `EquipmentContainerAccessAuthority`（约 747-883）使用 `actor_gameplay.equipment_container_access`，读取 equipment 活跃状态与 revision 后，以单个 Inventory stream 写 `gameplay.inventory.item_moved`；visibility 为 `authority_only`。 | `InventoryProjector` 读取 item_moved；legacy event 只在 Stormnight registry 内以旧 digest 登记，未见 architecture-wide Inventory bundle 组合。Receipt 校验 event stream/type/visibility。 | principal 是 Equipment 子能力候选，持久化事实为 Inventory location 变化。不可仅按 principal 或 event prefix 把 Owner 归到单边，Inventory legacy schema 和可见性 closure 需单独核对。 |

### 静态检查和未覆盖范围

- 原始搜索输出：`F:/paralls-verification/thread-a/a-owner-writer-closure-inventory-equipment-20261210-01/writer-schema-rg.txt`、`event-schema-and-reader-rg.txt`、`findings.txt`。静态位置为 `equipment_runtime.py:95-160,215-558,616-650,696-744,747-883,925-940`、`inventory_runtime.py:535-556`、`inventory_platform_runtime.py:100-183`、`inventory_condition_transport.py:48-91`、`event_schema_registry.py:412-423,457-483,525-579`。
- 正式 Owner 对照来自只读文档仓库 `docs/architecture-v2/04-Owner/01-Owner定义.md` 的 Inventory/Equipment 分立定义和不变量，以及 `docs/architecture-v2/02-原语/03-承接映射.md:113-145` 的 Holdings 数量、Pool 质量拆分。Transport 映射为 Process 的候选，仍需 D5 结合事实和写入职责确认。
- 已静态确认 writer、principal、事件类型、streams、visibility、revision/read set、幂等 receipt 和直接 projector。未核完整动态 schema registry、持久 store enforcement、OwnerCommitBuilder/fragment、checkpoint 删除重建、所有间接/外部读者和旧 archive。rg 命中不等同闭包完成。
- 目标二标准 1/2 仍未满足。负责人确认归属前不改 `equipment_runtime.py`、共同 `inventory_runtime.py`、EventSchema bundles、`event_store.py` 或 `main.py`。下一步继续不依赖共同边界的 Owner writer 闭包，并集中提交 Inventory/Equipment 的 D5 候选给负责人裁定。

## M1-6 Machine 通用验收与领域实现分层

日期：2026-12-10。此处把通用 Machine 机制与 Gate/LifeState 的领域写入分开计数，避免领域端到端测试代替原语验收。

| 范围 | 已有实现和证据 | 验证范围 | 缺口与依赖 |
|---|---|---|---|
| 通用 Machine | `machine_runtime.py` 校验状态/合法边、条件三值、终态与声明的重入；true 决策产生 transitioned v2 draft，unknown 产生 pending v1，非重入终态产生 locked v1。新增纯 `replay_machine_events`，由调用方传入机器定义和权威初始态，折叠 transitioned@2、pending@1、locked@1；transition chain 不一致和 transitioned@1 明确拒绝。Machine schema 在 central registry 与 graph discovery 已接线。 | 本轮四文件组合 `98 passed, 6 warnings`；M1-6 选择集更新为 `27/0/0`；此前工作区定向 `213 passed, 1 warning`、六原语组合 `472 passed, 5 warnings`、Machine 与 registry `26 passed, 2 warnings` 均保留为历史范围。新原始结果见 `F:/paralls-verification/thread-a/a-machine-replay-20261210-01/pytest-combination-final.log` 与 `m1-6-selection.log`。均为 A 混合工作区，不是独立提交或 integration。 | 无通用领域 writer、持久 checkpoint/tail 消费或条件输入 revision 变化自动重评。纯 reducer 要求调用方供给初始态，但该初始态的 Owner 权威源和持久 stream/revision 对应仍未确定。新增领域写入前还需确认 condition/input FactType revision vector、authoritative tick 与命令 principal。 |
| Facility Gate | 继续使用 Facility `gameplay.machine.transitioned@1` `{from,to}` 既有历史语义，由 `FacilityGateLayeredAuthority`/Gate replay 消费；通用 transitioned v2 使用独立 schema version。 | v1/v2 SQLite 原始持久接纳 `1 passed, 2 warnings`；Registry + Facility Gate + Machine 组合 `56 passed, 6 warnings`。通用纯 reducer 对 v2 replay 另有本轮覆盖，明确拒绝 v1 payload。 | Gate 是 Production 领域实现，不能视为 Machine 通用 writer/checkpoint/revision-trigger 已完成。Facility v1 reader 的历史解释保持原样。 |
| LifeState | A 混合工作区将 LifeState 声明为 stewarded 且无 Resolver。Pack 状态边由 Machine definition 与通用 evaluator 表达；旧 Python adapter、持久 v1/v2 事件含义和 project visibility 保留。 | H-A-726：registry/Machine/Pack/EventSchema focused `210 passed, 2 warnings`；LifeState selection `13/0/0`；M5-3 migration `23/0/0`；shared-replay `990/0/0`。这是混合工作区验证，不是独立提交或 integration。 | 未完成 Machine 通用 durable writer/checkpoint-tail、LifeState 权威来源/revision、生产私有读取和现有消费者迁移。Owner declaration 的 domain/default scope/read/deny 字段是实现推断，需按权威 scope 与读权限合同核实。LifeState 域协议不替代 Machine generic 验收。详见 `docs/verification/a-lifestate-stewarded-machine-worktree-20261211.md`。 |

### Machine 下一步约束

- 正式迁移计划 M1-6 要求条件 revision 变化重评、持久事件及重放。本轮补齐纯事件折叠器并验证 v2 transitioned、pending、locked 与状态链拒绝；通用持久 writer、checkpoint/tail 和 revision-change 自动重评仍未完成。
- `replay_machine_events` 不指定状态来源，要求调用方提供 `initial_states` 和已校验机器定义。剩余合同包括各 FactType 的权威初始态来源、FactType 到 Owner stream 的映射、同流多 FactType 策略及 checkpoint source revision vector。领域 writer 还需领域 Owner 明确 condition/input revisions、authoritative tick 与 principal。
- LifeState/Gate 测试继续分栏，不宣称 M1-6 完成。当前 reducer 仅为 A 混合工作区验证，尚未在提交、干净分支或 integration 基线上复验。

## Survival Owner → FactType → EventSchema 静态闭包

日期：2026-12-10。静态审计详情及事件/调用方分类见 [Survival 闭包证据](a-survival-owner-facttype-closure-20261210.md)，原始 rg 输出在 F:/paralls-verification/thread-a/a-survival-owner-event-closure-20261210-01/。

已核实 survival_runtime.py 使用 actor_gameplay.survival_domain，主要流为 gameplay:survival:{actor_ref}；其持久事实覆盖 need tick、consumption accepted、state 与 obligation 多阶段生命周期。SurvivalProjector、ObligationLifecycleProjection、SemanticAuthority、EcologyTemporalConsumer、Population Continuity 和 Bakery reference/mirror 是直接投影、调度或读取路径。相关 lifecycle visibility/scope 使用 project。这仍是历史/runtime 级静态闭包，不代表标准 1/2 已通过。

代码仅将 Survival 名称列入 Owner allowlist，当前没有 Survival L3 declaration、Survival Pack FactType YAML 或 central EventSchema bundle。旧 backend/app/models/fact_type.py 的 survival_body 仅分类 obligation_settled 与 body_changed，不能代表当前 need/state 事件族的完整合同。

待补权威输入包括首批 FactType 边界与身份/scope/visibility/selector，need 单位/rate/版本来源及 authoritative tick 关系，Ecology/Population source revision 的稳定合同，生产调度和消费履约合同，以及 survival_body / body_changed 的历史存档范围。费率不由当前实现推定。仅静态检查，未运行测试或修改 runtime、schema、Pack。Owner declaration 与 FactType registry 的实际补齐仍依赖这些输入。

## M4-1 LifeState Owner/EventSchema 交接边界

H-A-692 的静态审计和只读 registry probe 见 [LifeState 基线差异](m4-1-lifestate-baseline-gap-a-20261210.md#2026-12-10-current-lifestate-ownereventschema-contract-recheck)。正式 Owner 定义将 LifeState 列为 stewarded，现有 A runtime 却仍持有来源核验和死亡确认写入，通用 Machine durable writer 未完成。当前 A registry factory 动态登记 life_state_changed v1/v2。H-A-693 已为 LifeState Pack 添加 `life_state@v1` 引用，将两个事件版本索引到同一 FactType；该引用与 schema factory 的定向验证通过，绑定混合 A 工作区。

LifeState Pack 声明 private/permanent，persisted event 现为 project visibility；Population、Morale、Combat、Equipment、Soul 等消费者读取该事件。selector 和逐消费者授权尚未闭合。负责人已确认按正式定义迁移为 stewarded。保持旧事件语义及读取范围直到消费者迁移，待通用 writer、来源/revision 合同及读取权限准备好后再迁移写入路径。

## 2026-12-10 LifeState schema alias 与工作区刷新

在 `event_schema_registry.py` 增加 `life_state@v1` alias，映射 `gameplay.character.life_state_changed` 的 schema v1 和 v2；LifeState FactType 明确引用此 alias。RED 测试因 `event_schema_ref` 为 `None` 失败。GREEN 定向命令覆盖 LifeState Pack、EventSchema registry 与规则包校验，`177 passed, 2 warnings`；LifeState 冻结选择集 `selected=12 problems=0 improvements=0`。Python 3.12.2、SQLite 3.43.1、`app.__file__` 均确认指向 A worktree。原始输出为 `F:/paralls-verification/thread-a/a-lifestate-event-schema-contract-20261210-01/`。初次 GREEN 前一个命令因 PowerShell `--basetemp` 参数形式错误未进入测试收集，修正参数后的上述结果才是有效验证。

结果只绑定 A 混合未提交工作区。全量 backend 结果另见 H-A-694，不将定向与选择集结果表述为全量通过。Harness、完整冻结五组选集、干净分支或 integration 未验证。此修复只闭合 LifeState Pack 的 EventSchema alias，不证明 Owner 覆盖、历史读取权限、Machine writer/replay 或 M4-1 完成。

同日工作区全路径快照见 `F:/paralls-verification/thread-a/a-workspace-inventory-goal2-20261210-06/`。A 为 44 tracked changed、159 untracked paths、0 staged；A 的 upstream 为 `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，落后 8 个提交，`origin/integration` 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。外部正式文档仓库为 6 tracked changed、15 untracked paths，HEAD `527c0dfb770aa9a6ecf73567eac1af688aa277b2`，`origin/main`=`c6ecb0943641f08417e7fa5169fe3e10632dd23d`，本地 ahead 20。用户指定的四份 spec/plan 差异和其他路径均保留。没有执行删除、移动、提交、推送、快进或 integration/main 变更。

### 2026-12-10 Production 事实身份与 stream 迁移边界

逐事件候选、读取证据、决策选项和原始代码位置见 [Production EventSchema 闭包续核](a-production-owner-event-schema-closure-20261210.md#2026-12-10-follow-up-event-identity-and-migration-boundary)。新增静态核对确认多个 Construction/Production 事件族共用 `gameplay:construction_production:{facility_ref}` 或 `gameplay:construction_production:plot:{plot_ref}` revision stream；formal EventSchema 要求 stream_id 即 FactType ID。Owner 表仅定义 Production/Facility 的 workshop state/integrity/latch，迁移规格 S-8 另将 facility acceptance 指向 Production/Facility、workshop/services 指向 Economy/Production。现有文档不足以裁定 event-to-FactType 闭包。

建议先取得 per-event Owner、FactType、primitive、scope/visibility、stream/revision、schema version 与 payload contract，再分片做 schema registry 接线。central factory 的注册快照是 Durable Store reopen 的精确相等合同，任何增量还需旧 snapshot reopen 兼容计划。此 follow-up 为静态；无代码改动或测试。目标二成功标准 1/2/3 仍未完成，等待 Production/Facility、Economy/Production 和 Inventory owner 的对应合同输入。

## Organization qualification FactType 静态闭包

静态证据与合同差异见 [Organization qualification closure](a-organization-qualification-facttype-closure-20261210.md)。正式 Owner 定义将 Organization 分类为 native；资格 writer 由 Organization principal 持久化，v1 EventSchema 已声明并进入 `create_stormnight_event_schema_registry`。schema discovery 会把该事件纳入 main 的 AuthorityGraphProjector typed subscription，但 committed `GameplayEvent` 到 AuthorityEvent bus 的生产转换仍未验证。

当前缺 Organization L3 declaration 和资格 FactType Pack。现 stream 是逐 organization/subject/selector 的 Gameplay stream，正式 EventSchema 却要求 `stream_id = FactType ID`。项目负责人已选择新 canonical FactType stream + cutover event + dual-history read。接下来核对正式 ID/字段与旧 receipt/checkpoint/time mapping，再实现声明和兼容双读。A 混合工作区新增 authority→transactional outbox→in-memory AuthorityEvent bus→graph projector 测试，GREEN `41 passed, 1 warning`；详细原始结果见 `a-organization-qualification-facttype-closure-20261210.md#2026-12-10-p-3-outbox-delivery-verification-and-migration-decision` 与 `F:/paralls-verification/thread-a/a-organization-qualification-outbox-20261210-01/`。标准 1/2/4/9 尚未关闭。

### 2026-12-11 outbox 回归、selection 与 scope ID 缺口

六文件组合复验 `133 passed, 24 warnings in 38.00s`，退出码 0；Organization qualification selection `selected=32 problems=0 improvements=0`。原始范围和输出见 H-A-700 及 `F:/paralls-verification/thread-a/organization-qualification-selection-20261211-01/`。这是 A 混合工作区验证，不是独立提交、干净 checkout 或 integration。

正式 FactType schema 规定 `fact:<domain>:<scope_id>:<name>`，scope ID 是紧凑实体/集合标识。现有分层组织 ref 没有已登记的紧凑 scope 映射。推荐一组织一个 `collection_ref` stream，payload 带 subject/selector，并按旧 key 记录冻结 head 后双读；负责人选择仍待回覆。具体 per-key logical revision、canonical stream revision、cutover precedence 和 receipt/checkpoint/effective-time legacy mapping 在实现前须以存档与现 reader 验证。目标二标准 1/2/4/9 仍开放。

### 2026-12-11 Organization qualification full-backend result and collection identity decision

H-A-701 ran the backend suite against the mixed A worktree and returned `3 failed, 11471 passed, 2 skipped, 2 xfailed, 244 warnings in 1271.03s`, exit `1`. Failures were missing Python `tokenizers`, Population cold-ready report missing `resource_bounds`, and recovery child inheriting empty `GIT_CONFIG_VALUE_0`. Exact evidence is in `a-organization-qualification-outbox-full-backend-20261211.md` and `F:/paralls-verification/thread-a/a-organization-qualification-outbox-full-20261211-01/`. This updates standard 10 only as a current mixed-worktree result. It is not a commit, branch or integration result.

The project lead selected one `collection_ref` stream per Organization, confirmed a domain-separated SHA-256 scope ID from the complete `organization_ref`, and confirmed canonical command `expected_revision` and payload `source_revision` use the collection stream revision. Per-key succession remains in `supersedes_event_id`; legacy v1 revisions and receipts retain their historical meaning. Same-key effective ticks remain strictly increasing, so `global_sequence` is append order only. Runtime cutover is blocked on the shared EventSchema snapshot compatibility ruling recorded in `a-organization-qualification-cutover-contract-followup-20261211.md`; an isolated reproduction failed old-database reopen with a registry superset. Organization qualification remains open for standards 1/2/4/9, including its missing L3 declaration, FactType Pack and production route.

#### 2026-12-11 canonical qualification cutover implementation status

The mixed A worktree now implements the approved EventSchema registry superset rule, canonical collection stream, per-key atomic cutover marker + v2 event, frozen legacy dual-read, and collection-stream CAS. A cutover batch also reads the legacy stream revision to reject a concurrent legacy append. The 8-file qualification/storage/Morale/Presence/production-WebSocket suite returned `166 passed, 23 warnings`, exit `0`, at `F:/paralls-verification/thread-a/a-organization-qualification-canonical-cutover-20261211-14/`. Whole-repository pytest collection stopped because `jsonschema` is absent in the script-test environment. Backend full-suite result is recorded in `a-organization-qualification-canonical-cutover-20261211.md` after completion. This remains mixed-worktree evidence. Owner declaration, FactType Pack/Resolver contract, production command route, checkpoint-consuming qualification reads, selection/Harness all, clean-checkout, integration and M8 remain open.

### 2026-12-11 M6-5 Gate content recheck

The old “production Gate values not configured” note is historical. The approved `gate-03` values are already versioned on A in `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3`, including bounds `0–100`, initial `100`, breach hysteresis `40/45`, and battering-ram impact `-20`. The approved commit is an ancestor of A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. Current mixed-worktree seven-file focused tests returned `287 passed, 5 warnings in 9.43s`, exit `0`. Evidence: `m6-5-versioned-gate-content-current-a-794a83a0-20261211.md` and `F:/paralls-verification/thread-a/gate-versioned-content-current-a-794a83a0-20261211-01/`.

This closes only the A-branch versioned content/value configuration check. The migration matrix standard 6 remains partial. Integration inclusion, production deployment loading, live Unreal transport, and complete siege remain unverified.

### Organization qualification data/caller scan

Static `rg` finds production `qualification_at` consumers only in `read_as.py` Morale and Presence branches. No application writer assembly for `OrganizationQualificationAuthority.record` was found; direct calls are tests. Durable reopen and checkpoint+tail tests exist, but the latter establishes generic replay equivalence and does not show `qualification_at` consumes a checkpoint. The A worktree's default `.runtime/siming-heavenly.gameplay.json` is absent and `PARALLS_HEAVENLY_GRAPH_PATH` is unset in this process. Alternate deployed stores and archives have not been inspected. Current workspace inventory is 211 expanded paths (47 tracked changes, 164 untracked, 0 staged), with two new evidence summaries retained.

## 2026-12-11 Owner event literal scan

For target-two standards 1 and 2, a first-pass Python AST scan of `backend/app/**/*.py` found 160 literal gameplay event-name candidates, 127 distinct names, and 58 source files. A second pass found 88 `event_type` keyword uses, 79 names, and 23 files with call-target context. These include persistence candidates, schema/model construction and read filters. The figures do not represent producer counts and do not establish Owner attribution. Pack Owner/FactType references were scanned separately, with reactions, impact profiles and ordering constraints excluded from declaration counts.

Raw outputs and limitations are in [Owner event-literal scan](a-owner-event-literal-scan-20261211.md) and `F:/paralls-verification/thread-a/a-owner-write-static-closure-20261211-01/`. Continue by inspecting actual authority commit calls and linking each event family to principal, stream/revision, EventSchema, Pack, readers and replay paths. Static only, no tests or runtime changes.

Workspace inventory 06 confirms that the event scan added one A-worktree path after snapshot 05. It contains 226 expanded paths. Snapshot 07 adds the Inventory/Holdings audit and records 227 expanded paths, 51 tracked modifications, 176 untracked files, 0 staged paths. All paths are individually classified; the new audit is retained static verification evidence. Current refs are recorded in `F:/paralls-verification/thread-a/a-workspace-inventory-goal2-20261211-07/snapshot.md`.

The AST call-context refinement recorded 88 literal `event_type` uses and the enclosing function/call target. Frequent targets include commit, append, settlement and batch helper names; these remain candidate call sites until the helper body is checked. No Owner or durable-write semantics are inferred from names. Detailed counts and raw rows are in the linked scan evidence folder.

The docs Harness profile was then run against this updated ledger. All six checks proved, `overall_docs_passed=True`, and Harness cleanup passed. Python `3.12.2`, A-worktree import and F-rooted TEMP/TMP/TMPDIR were verified. Evidence is `F:/paralls-verification/thread-a/a-owner-closure-docs-profile-20261211-02/evidence/`. This validates the documentation checks only.


## 2026-12-11 M1-6 candidate closure update

Generic Machine v2 durable writing remains open. LifeState has authoritative source streams and revisions but persists `gameplay.character.life_state_changed@2`; Facility Gate persists historical `gameplay.machine.transitioned@1`; Information and ReferenceData use owner-specific Machine FactType events. None can be reused as a generic Machine v2 writer without a versioned event migration and dual-read strategy. The current decision matrix and required tests are in `docs/verification/a-machine-first-domain-candidate-audit-20261211.md`. No generic writer or persisted-event change has been made.

## 2026-12-11 matrix freshness correction

The historical rows above are retained. Current-state corrections are:

- **Standard 2:** H-A-740 implemented the approved Organization canonical collection stream, SHA-256 scope ID, atomic per-key cutover marker plus v2 qualification event, legacy/canonical dual-read and collection CAS. Owner declaration, FactType Pack/Resolver contract and production command route remain open. The earlier wording that the legacy stream has not yet cut over describes the pre-H-A-740 design state and must not be read as current implementation status.
- **Standard 10:** The latest H-A-740 backend full run returned `11,464 passed, 17 failed, 2 skipped, 2 xfailed, 244 warnings`, exit `1`. H-A-741's focused additive-registry refresh returned `97 passed, 9 warnings`, exit `0`. These supersede earlier full-run numbers for current mixed-worktree evidence while preserving their original records.
- **M1-6:** Candidate-domain audits and migration decision options are current in `docs/verification/a-machine-first-domain-candidate-audit-20261211.md`; no generic Machine writer is implemented.

## 2026-12-11 Information Owner closure update — H-A-767

The current mixed A worktree now has four top-level Owner declarations out of 22, including native Information. Information v2 composes the existing ReferenceData v1 Pack, registers all three approved Resolver models and declares canonical dataset commands while preserving old runtime inputs and persisted events. Focused verification returned `294 passed, 5 warnings`; selections `siege_information 28/0/0`, `reference_data 16/0/0`, and `information_owner_closure 4/0/0`. Raw evidence is in `F:/paralls-verification/thread-a/a-information-owner-focused-20261211-01/`; implementation evidence is `a-information-owner-composed-pack-20261211.md`.

This closes only the Information declaration/Pack composition sub-unit at mixed-worktree scope. It does not establish deployed v2 selection or trusted hashes, a ReferenceData production Gateway/L5 writer route, dataset `GameplayReadAs`, clean-checkout/commit/integration validation, full backend, Harness all, or M8. The inventory snapshot in the opening section predates this unit and must not be interpreted as current file counts; the new evidence, selection and Pack paths remain uncommitted and preserved.

## 2026-12-11 A worktree status refresh — H-A-770

Current read-only refs are A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, upstream `origin/thread-a/ownership-bond-followup-20261121` at `8db04b050e647b19bd8dba01fd75ff3398ec6a21` (local A is 8 commits behind upstream), and `origin/integration` at `cd79102589670d64ac8d8b342dd91673c4d710e3`. Expanded `git status --porcelain=v1 -uall` contains 256 paths, with zero staged. The snapshot is `F:/paralls-verification/thread-a/a-workspace-status-refresh-20261211-01/`. It records status and refs only, not a new safety classification of every path. All existing edits remain in place.

## 2026-12-11 M1-6 current-state correction after H-A-771

The M1-6 section above is the 2026-12-10 snapshot. Its statements that no generic durable writer exists are superseded by H-A-771 and `docs/verification/a-machine-durable-writer-current-a-20261211.md`. Current A mixed-worktree evidence is `71 passed, 6 warnings`, M1-6 `36/0/0`, Facility Presence `112/0/0`, and M6-5 layered execution `29/0/0`. The caller-input generic Machine writer and Facility transitioned v2 dual-read are implemented and verified at worktree scope. Generic Machine checkpoint/tail consumption, checkpoint deletion/rebuild equivalence, revision-change automatic reevaluation, and LifeState event migration remain open. No clean-checkout, commit, integration, full-backend, Harness all, or M8 result is implied.

## 2026-12-11 Organization qualification current-state correction — H-A-776

Earlier rows retain their historical status. After approval of strictly additive EventSchema compatibility, the mixed A worktree now implements and verifies the canonical Organization qualification collection-stream cutover and dual-history reader. The runtime preserves v1 event meaning and receipts, writes the cutover marker plus a key's first v2 qualification atomically, and fails closed on inconsistent legacy/canonical history. `event_store.py` accepts an expanded schema registry only when every saved registration and digest remains unchanged, then persists the expanded registry on the first event append.

Current A-worktree evidence is `docs/verification/a-organization-qualification-additive-registry-cutover-20261211.md`: EventSchema registry module `22 passed`; Organization qualification module `43 passed`; expanded Organization selection `37 selected, 0 problems, 0 improvements`. This is dirty-worktree verification only. Organization top-level declaration, qualification FactType Pack, production command route, checkpoint/tail qualification reconstruction, clean-checkout/commit/integration verification, full backend, Harness `all`, and M8 remain open. The backend full-suite status remains the failed H-A-775 result.

H-A-777 adds explicit coverage that removing a saved EventSchema registration is rejected. The registry module now returns `23 passed`; the expanded Organization selection returns `38 selected, 0 problems, 0 improvements`. See the follow-up section in the same evidence record. All status and scope limitations above remain unchanged.

## 2026-12-11 Information Owner current-state refresh — H-A-780

The earlier H-A-767/H-A-772 Information focused result of `294 passed, 5 warnings` is retained as historical evidence. A fresh current mixed-worktree run returned `294 passed, 6 warnings`, with selections `siege_information 28/0/0`, `reference_data 16/0/0`, and `information_owner_closure 4/0/0`. Raw evidence is under `F:/paralls-verification/thread-a/a-information-owner-current-20261211-04/`; detailed scope is appended to `a-information-owner-composed-pack-20261211.md`.

This confirms the same composed Pack/Resolver paths only. Deployed v2 package selection and trusted hashes, ReferenceData production Gateway/L5 ingress, dataset `GameplayReadAs`, full backend, Harness `all`, clean checkout, integration and M8 remain unverified. The current backend full result remains the failed H-A-775 result.

## 2026-12-11 M1-6 checkpoint/tail current-state update — H-A-782

The mixed A worktree now verifies the generic Machine state projector over `ProjectionCheckpoint`, checkpoint + tail replay, durable reopen and invalid checkpoint/revision-gap rejection. Current results: focused `236 passed, 6 warnings`, M1-6 `43/0/0`, frozen shared-replay `990/0/0`. Full details are in `docs/verification/a-machine-checkpoint-tail-current-a-20261211.md`. Earlier rows are historical snapshots. LifeState event migration, authoritative initial-state/stream mappings and complete production adapter/consumer coverage remain open. No commit/integration, full backend, Harness all, or M8 is implied.

## 2026-12-11 Organization qualification checkpoint current-state update — H-A-784

Earlier rows are historical. `qualification_at()` now consumes the latest validated `organization-qualification@2` checkpoint and relevant tail. The checkpoint stores per-key history/cutover markers and canonical plus legacy revisions. Invalid checkpoint/tail returns `unknown`; no checkpoint uses the existing full-history reader. A focused suite returned `116 passed, 1 xfailed, 10 warnings` and the updated qualification selection returned `41/0/0`. Evidence: `docs/verification/a-organization-qualification-checkpoint-reader-20261211.md`. Production checkpoint scheduling, complete M2-2/U7, Owner/Pack closure, full backend, Harness all, clean checkout, integration and M8 remain open.

## Current-state correction — 2026-12-11 after H-A-787

This correction updates the present status without rewriting the earlier target-two snapshot rows.

- **Standard 3, primitive implementations:** generic Machine caller-input durable writing and `ProjectionCheckpoint` checkpoint+tail replay are verified in the mixed A worktree. Facility Gate uses `transitioned@2` and dual-reads its historical v1 payload. Evidence is H-A-771 and H-A-782. LifeState still writes `gameplay.character.life_state_changed@2`; its approved Machine v2 migration and all-consumer dual-read remain open. Pool authoritative rate/source contracts, Process scheduler/settlement, Place path/passability and production Holdings/Inventory integration remain open.
- **Standard 10, baseline and regression selections:** current ReferenceData signed-ingress focused tests returned `59 passed, 6 warnings`; the current ReferenceData and Information Owner closure selections returned `20/0/0` and `6/0/0`. The current docs Harness returned all six checks proved and cleanup passed. Evidence is H-A-787/H-A-788 and `docs/verification/a-reference-data-signed-production-ingress-20261211.md`.
- The latest full backend result remains the earlier mixed-worktree run `11488 passed, 3 failed, 2 skipped, 2 xfailed`, exit `1`, recorded in H-A-775. It was not rerun after H-A-786. Harness `all`, clean-checkout/integration verification and M8 remain unverified. No aggregate pass is inferred from the focused run or selections.

## Current-state correction — 2026-12-12 after H-A-790 through H-A-793

This correction supplements the dated snapshot above without rewriting its historical test totals. It reflects A's mixed working tree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; the evidence is not isolated-commit, clean-branch, or integration evidence.

| Standard | Current status | Current evidence and remaining gap |
|---|---|---|
| 1 Owner coverage | Not met | H-A-791 verifies Information's native declaration and composed Pack in the A worktree. The crosswalk still counts only 4 of 22 top-level declarations. Production/Presence invariants and the remaining Owner declarations and production closures are open. |
| 2 FactType coverage | Not met | H-A-791's Information report, recipient-knowledge and dataset-status facts are composed under Information v2 while ReferenceData v1 event semantics remain. Holdings, Organization qualification, full historical writer/scope/visibility mapping, deployed hashes and complete P-3 coverage remain open. |
| 3 Primitive implementation | Partial, not met | H-A-782 verifies generic Machine checkpoint + tail reconstruction; H-A-790 verifies initial-alive LifeState Machine v2 writes, legacy dual-read and selected consumer/replay paths. H-A-795 static audit found no production caller for confirmed-death adapter and no app writer for its terminal source. LifeState authoritative event-time input and revision-change reevaluation remain open. Pool rate/units/input authority, Process scheduler/settlement, Place path/occupancy and Holdings production integration remain open. |
| 4 L0 read boundaries | Partial, not met | H-A-793 freshly verifies the Bond private WebSocket route and actor/session checks. H-A-792 verifies signed ReferenceData route replay after durable-store reopen in one process. Complete read-boundary inventory, all-owner `known_time`, epoch-protected production flow and B4 remain open. |
| 5 Rule packs | Partial, not met | H-A-791 verifies the composed Information v2 Pack, its three adopted invariants and canonical `information.*` dataset commands with legacy runtime-input compatibility. Full M5 content-type, hashing/migration/hot-load, H1–H12 and deployed package-hash acceptance remain open. |
| 6 L5 | Partial, not met | H-A-790's LifeState consumer dispatch paths and H-A-791's Information composition are bounded evidence. Unified reaction/pipeline/workflow/play-pattern acceptance and the complete production siege composition remain open. |
| 7 R1–R3 replay | Partial, not met | H-A-790 covers selected LifeState legacy/Machine ordering, receipt replay and checkpoint-tail equivalence. H-A-792 covers exact signed-route replay after durable-store reopen. Domain-wide receipt/digest, R2 transaction linkage and checkpoint-deletion R3 equivalence remain incomplete. |
| 8 Probes | Partial, not met | Existing registered probes remain partial. H-A-793's five-node route selection is a regression selection, not a migration probe. Per-domain frozen probe evidence and failure attribution remain incomplete. |
| 9 Downstream audit | Partial, not met | H-A-790 expands LifeState consumer coverage across Population, Morale, Soul, Equipment, combat and world replay. Bond's U3–U6 audit remains bounded. Other Owner consumer/archive/checkpoint inventories remain incomplete. |
| 10 Baseline and selections | Not met | H-A-793 route tests returned `24 passed, 9 warnings`, route selection `5/0/0`; the fresh docs profile passed six checks. The latest full backend remains failed at `17 failed, 11,457 passed, 2 skipped, 2 xfailed`, exit `1`, per `a-target2-full-backend-current-a-20261211.md`. Missing `tokenizers` and the reproducible `test_cold_ready` resource bound remain. Harness `all`, clean checkout, integration and M8 remain unverified. |
| 11 Second truth | Unproven | H-A-790–H-A-793 add no repository-wide proof that private copies can be removed and rebuilt from their owning Owner facts. M7 second-truth inventory and decisions remain open. |

**M8 remains unaccepted.** These updates do not establish all eleven standards, a current full-backend pass, Harness `all`, clean checkout, integration, deployment, production Gate execution, or complete siege verification. Evidence links: H-A-790 in `a-lifestate-machine-reader-migration-20261211.md`; H-A-791 in `a-information-owner-ruling-followup-20261211.md`; H-A-792 in `a-reference-data-http-durable-reopen-20261211.md`; H-A-793 in `m1-1-bond-private-route-owner-exclusive-20261211.md`.

H-A-795 adds a static source-path limitation: current application source includes no production writer for the terminal case-death event and no call to the case-death LifeState adapter. This makes the LifeState tick-source decision insufficient on its own to complete production death transitions. The required authority/producer/source stream/revision/tick contract is recorded in `a-lifestate-production-source-audit-20261212.md` and awaits project-lead input.

## Current-state correction — 2026-12-12 after H-A-796 and H-A-797

These updates append current evidence without rewriting the preceding 2026-12-12 matrix snapshot. Both results concern the mixed A working tree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.

- **Standard 1, Owner coverage:** H-A-797 corrected the Holdings first-slice proposal to distinguish the Inventory logical Owner from the Holdings quantity/reservation primitive. The registry still has no Inventory declaration, and the test-only `owner:holdings` default has no production constructor under `backend/app`; standard 1 remains unmet. Static evidence is `m1-2-inventory-holdings-production-closure-20261211.md` and `a-holdings-inventory-first-slice-proposal-20261211.md`.
- **Standard 2, FactType coverage:** H-A-797 confirms no production Holdings FactType/package or route is established by the primitive tests. Canonical Inventory stream/scope/entity/unit and bootstrap/cutover remain open; standard 2 remains unmet.
- **Standard 3, primitive implementation:** H-A-797 records the Holdings identity gap. The existing atomic primitive evidence remains bounded; Inventory production construction and its common `inventory_runtime.py` integration remain open. No test/runtime changes were made.
- **Standard 4, read boundaries:** H-A-796 freshly verifies the existing Bond private route with `24 passed, 10 warnings` and selection `5/0/0`. This adds one bounded route check and does not close the complete read-boundary inventory or standard 4.
- **Standard 10, baseline and selections:** H-A-796's focused suite and route selection passed, and the documentation profile passed six checks with cleanup. The latest full backend remains failed at the H-A-775/H-A-794-recorded result `17 failed, 11,457 passed, 2 skipped, 2 xfailed`, exit `1`. No full backend or Harness `all` was run for H-A-796/H-A-797.

M8 remains unaccepted. H-A-796/H-A-797 do not change the completion status of the eleven standards. Exact scope and raw evidence are in their board entries, `docs/verification/m1-1-bond-private-route-owner-exclusive-20261211.md`, and `docs/verification/m1-2-inventory-holdings-production-closure-20261211.md`.

## Current S-1 correction — Combat Owner audit H-A-798 — 2026-12-12

- **Success standard 1, Owner declaration/classification:** Combat remains unclassified. The code audit found dedicated persisted faction relation, threat relation and encounter writers under `authority:combat:*`; the formal table still lists 22 Owners and S-1 explicitly requires a ruling. Static evidence favors a native Combat Owner for those facts, but no declaration was added. Waiting for project-lead classification.
- **Success standard 2, FactType/EventSchema coverage:** the production `create_stormnight_event_schema_registry()` runtime probe found six sampled canonical `gameplay.combat.*@1` event types unregistered. The sampled P5 `gameplay.conflict.*@1` events were registered. No P-3 graph projection test was run, so graph visibility remains unverified. This is a confirmed factory registration gap in the A worktree, not evidence that every historical Combat event has been enumerated.
- **Separation:** authenticated physics-contact receipts, `authority:embodied:street-combat-settlement`, P5 investigation/conflict events, and downstream LifeState/Presence/Production outcomes are recorded separately in `docs/verification/a-combat-owner-s1-static-audit-20261212.md`.
- **Verification range:** Python 3.12.2 runtime factory probe plus static scans in the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. No pytest, P-3 projection, full backend, Harness `all`, isolated commit, or integration run was performed for H-A-798.
- After the initial H-A-798 ledger/matrix update, docs Harness passed all six checks with `overall_docs_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/combat-owner-audit-docs-20261212-01/`. A fresh docs run follows the addition of this verification record.

## Current M1-3 correction — Pool contract audit H-A-799 — 2026-12-12

- **Standard 3, primitive implementation:** Pool reservation, value adjustment, bounded revisions, window-idempotency, and checkpoint/tail mechanisms have focused A-worktree test evidence (`97 passed, 6 warnings`) across Pool, Gate and Morale paths. Production time integration remains incomplete. The runtime multiplies a configured fixed `rate_per_tick` by `ticks`, while formal Pool specifies integration over a time-varying rate and closure at source-revision, threshold/zero, pause, handoff and version boundaries.
- **Standard 2, FactType/source contracts:** no production caller of `PoolAuthorityService.integrate` or non-zero Pool rate content was found. Current Facility/Morale packs use `integration: none`; rate unit, authoritative interval and input source Owner/revision are not supplied. Those facts remain unverified.
- **Required input:** owning domain supplies FactType, quantity/rate units, versioned rate source, authoritative interval, source stream/revision and zero/threshold schedule. Platform clock/epoch supplies pause/handoff boundary. Exact gaps and focused evidence are in `docs/verification/a-pool-time-integration-contract-audit-20261212.md`.
- **Scope:** no rate/cadence invented; no code change, full backend, Harness `all`, clean checkout, integration or M8 verification.
- The docs Harness profile passed all six checks after H-A-799, `overall_docs_passed=True`, cleanup passed, exit `0`; run `6b0597135e104db4a61ca20810d674cc`. Export `F:/paralls-verification/thread-a/pool-contract-audit-docs-20261212-01/`.

## Current Process correction — M1-5 H-A-800 — 2026-12-12

- **Standard 2, FactType/EventSchema coverage:** the seven existing Production Process v1 schemas are now registered by `create_stormnight_event_schema_registry()` and `gameplay_schema_event_types()` maps them to FactType domain `construction_production`. The regression test covers factory registration and domain mapping. A real committed Process event entering the graph projection is still unverified.
- **Standard 3, primitive implementation:** Process event schema factory registration is now present. The separate Process projector/Production adapter tests and additive registry compatibility tests passed in the current A worktree (`178 passed, 2 warnings`). This does not implement the generic scheduler contract.
- **Open M1-5 contracts:** authoritative tick namespace, cadence and catch-up budget/policy; pause/handoff receipt and revision fence; versioned exit-condition inputs; Pool settlement identity/receipt/units. Evidence is `a-process-scheduler-settlement-contract-proposal-20261211.md` and `a-m1-5-process-event-schema-factory-closure-20261212.md`.
- **Verification scope:** test-first RED and focused GREEN only. No graph projection runtime, full backend, Harness `all`, clean checkout, integration or M8 verification.

## Current baseline correction after full backend — 2026-12-12

- **Standard 10, baseline and selections:** the latest full backend run on the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` collected `11,522` tests and returned `11,495 passed, 23 failed, 2 skipped, 2 xfailed, 245 warnings` in `1614.42s`, exit `1`. This supersedes older full-suite numbers only as the latest observation for this exact worktree state. The failures are listed in H-A-800 and the raw log at `F:/paralls-verification/thread-a/process-schema-full-backend-20261212-01/pytest.log`.
- The failures are heterogeneous and no causal attribution to the H-A-800 diff has been established. Fourteen nested Harness evidence cases failed writing child temp reports beneath the deep run-specific temp path. This run does not establish whether they pass under a shorter temp root. Other failures include missing `tokenizers`, a recovery probe's `GIT_CONFIG_VALUE_0`, Combat visibility, cold-ready, Population recovery-context and Presence source-event errors.
- The run passed `test_ownership_bond_production_websocket_read_is_private_and_historical`, adding mixed-worktree evidence for the A-owned `main.py` route. It does not establish a clean-checkout or integration result.
- The docs profile was rerun after recording this update and passed all six checks, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/process-schema-docs-20261212-03/`; command log: `profiles/docs/1/command.log`; run id `5605855e9260414bb571dcad6b071430`.
- The full run's temporary files remain under its unique `pytest-temp/`. Cleanup was attempted after resolving the target and confirming it was contained in the run root; the command executor rejected recursive removal. At inspection the directory contained 8,781 files totaling about 0.97 GB. The raw pytest log and environment were preserved.
- M8 remains unaccepted. Harness `all`, clean checkout, integration, deployment and complete target-two acceptance remain outstanding.

## Current Process projection correction — H-A-801 — 2026-12-12

- **Standard 2/3 and U3:** Production Process schema declarations were present in the main factory, but `with_production_process()` did not create outbox entries for the typed events. The dispatcher publishes only outbox topics; therefore the existing exact-event subscriptions in A's main composition did not receive those Process events. Added project-visible exact-event-type authority-graph entries per event while preserving the prior business outbox.
- A regression test now commits Process start facts, dispatches them through the production A authority bus, and observes nodes in the shared Heavenly graph. Terminal coverage checks start/finish graph entries, original business outbox and retry idempotency. The final relevant suite returned `111 passed, 6 warnings`. Evidence and raw results are `docs/verification/a-m1-5-process-graph-projection-20261212.md` and `F:/paralls-verification/thread-a/process-graph-final-20261212-01/`.
- Final full backend after the test expectation update collected 11,523 tests and returned `11,506 passed, 13 failed, 2 skipped, 2 xfailed, 245 warnings`, exit `1`, in 1564.77s. No Process graph or outbox assertion failed. Remaining failures are missing `tokenizers`, Combat visibility, cold-ready `resource_bounds`, seven nested Embodied Harness temp file writes, two Presence source-event cases, and recovery probe `GIT_CONFIG_VALUE_0`. The shortened F temp root let earlier gameplay-foundation nested cases and three Population mixed tests pass. Full log/environment/exit are under `F:/paralls-verification/thread-a/process-graph-final-full-backend-20261212-01/`.
- Process scheduler/catch-up/tick, pause/handoff, versioned exit inputs and Pool settlement remain open. M1-5 and target two remain incomplete; Harness `all`, clean checkout, integration and M8 are unverified.
- The docs Harness profile after recording this correction passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`; export `F:/paralls-verification/thread-a/process-graph-docs-20261212-04/`, run id `e1ca29a39a244cca9b8f139e7d930c4c`.
- The seven Embodied nested Harness parameters from the full failure list pass when run alone with `--basetemp F:\pgrb` (`7 passed, 2 warnings`, exit `0`); raw output `F:/paralls-verification/thread-a/process-graph-short-temp-probe-20261212-01/`. This narrows those seven failures to the full-run temp path layout. The full backend remains non-passing.

## Current-state correction after H-A-802 — 2026-12-12

All statements below concern the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. They do not establish commit, clean-checkout or integration status.

- **Standard 3, primitives and consumers:** the Population/Presence production test now follows the approved LifeState Machine v2 canonical reader. The Presence ingress test returned `6 passed`; the combined 18-module LifeState and downstream set returned `270 passed, 1 xfailed`. This is bounded worktree evidence only.
- **Standard 9, downstream audit:** the two Presence test failures from the prior full run were stale legacy-format assertions and now pass through the Machine v2 canonical reader. The broad downstream audit remains partial.
- **Standard 10, baseline and selections:** a fresh backend run with short F-rooted `TEMP`/`TMP`/`TMPDIR` collected 11,523 and returned `11,515 passed, 4 failed, 2 skipped, 2 xfailed, 246 warnings`, exit `1`. The 14 nested Harness report cases pass in an isolated full-module run with the same short system temp. The recovery probe passes after removing inherited `GIT_CONFIG_*` only for that process. Remaining observed failures are missing local `tokenizers`, empty Combat target catalog, and cold-ready resource bounds (`sql_payload_byte_ratio=1.227365`, limit `1.1`), plus the full-run recovery-probe environment error. Exact result and raw paths are in `docs/verification/a-lifestate-presence-full-suite-followup-20261212.md`.
- **Combat classification:** H-A-798 remains pending. The current target visibility failure is not attributed to the LifeState test update and requires targeted Combat source/visibility tracing after Owner classification.
- **Cold-ready resource bound:** this failed again under a clean Git environment with both fixtures and replay oracles completing. The payload growth ratio exceeds its recorded allowance. Keep it open for a focused resource audit; do not change thresholds based on this run.

M8 remains unaccepted. Harness `all`, clean checkout, integration, deployment, and full target-two acceptance remain unverified.

## Current-state correction after H-A-803 — cold-ready startup read bound — 2026-12-12

- **Standard 3, primitive implementation and recovery consumers:** a mixed A-worktree call-stack probe traced history-proportional startup decoding to the M6-5 Presence-assessment obligation recovery scan. The reader now selects only the two registered assessment event types and merges them by `global_sequence`. Focused M6-5/Facility tests returned `74 passed, 6 warnings`; the cold-ready pytest returned `1 passed, 2 warnings`.
- **Standard 10, baseline and selections:** the same 24/40 diagnostic fixture now reports equal SQL row counts (`253/253`), equal model decode counts (`219/219`), payload bytes `145266/145242`, and byte ratio `0.999835`, passing the unchanged `1.1` resource bound. Its CLI exits `1` because population 2 is not the formal acceptance configuration; both replay oracles matched. The root-launched full backend returned `11,504 passed, 16 failed, 2 skipped, 2 xfailed`, exit `1`; `test_cold_ready` passed. Fourteen nested Harness evidence failures disappeared in a 40-test short-temp probe. A second full run with the short F-rooted temp directory is pending at `F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-short-temp-20261212-01/`.
- Exact implementation, test scope, and raw evidence are in `a-cold-ready-startup-resource-bound-20261212.md`. This is mixed-worktree verification only. It does not establish full backend, Harness `all`, clean checkout, integration, formal-scale resource acceptance, deployment, or M8.

## Current full-backend correction after H-A-804 — 2026-12-12

- Success standard 10, current backend baseline: the second root-launched run on the mixed A worktree with short F-rooted temp paths collected 11,523 and returned 11,518 passed, 2 failed, 2 skipped, 2 xfailed, 245 warnings, exit 1. It passes test_cold_ready; the 40-test nested Harness evidence module separately passes with 40 passed, 2 warnings. Raw logs are under F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-short-temp-20261212-01/ and F:/paralls-verification/thread-a/nested-harness-evidence-short-temp-20261212-01/.
- Remaining failures are the calibration test's missing optional local tokenizers package and the Combat private-source test's empty target_catalog. The latter remains pending Combat Owner/visibility work recorded in H-A-798. Neither is attributed to the cold-ready fix.
- The short-temp run resolves the earlier nested-temp-path failures for this run. The full backend still fails; Harness all, clean checkout, integration, deployment and M8 remain unverified. Detailed scope and environment are in a-cold-ready-startup-resource-bound-20261212.md.

## Current Combat and baseline correction after H-A-805 — 2026-12-12

- **Standard 3, primitive consumers:** Combat target resolution and current visibility now consume the canonical LifeState reader, which includes Machine v2 events. Focused Combat authority/production tests returned `20 passed, 6 warnings`; the full backend's Combat production visibility case also passed. Evidence is `a-combat-machine-v2-life-read-fix-20261212.md`.
- **Standard 9, downstream audit:** this closes the observed Machine-v2-versus-legacy-stream mismatch in the Combat target catalog. It does not close the cross-Owner consumer inventory or establish all Combat source/version combinations.
- **Standard 10, baseline and selections:** the latest full backend at mixed A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` collected `11,524` and returned `11,519 passed, 1 failed, 2 skipped, 2 xfailed, 245 warnings`, exit `1`. The remaining failure is the calibration test blocked by missing local `tokenizers`; raw log/environment/exit are under `F:/paralls-verification/thread-a/goal2-backend-post-combat-target-fix-20261212-01/`. This supersedes H-A-804 only as the latest observed mixed-worktree backend result.
- Combat Owner classification under H-A-798, Combat schema/FactType coverage, P-3 graph projection, clean checkout, integration, Harness `all`, deployment, and M8 remain open. The current full suite remains failed.

## Current state after H-A-806 — 2026-12-12

- `backend/app/main.py` is A-owned under the unified-thread boundary. Its Bond private-read WebSocket route remains present; current focused route/read/session checks returned `5 passed, 6 warnings`. No `main.py` edit was needed in this follow-up. Exact raw outputs are in `F:/paralls-verification/thread-a/bond-main-route-a-exclusive-20261212-01/`.
- The broader Harness `all` run with `F:\t` reached 13 passed profiles, failed `harness-embodied-task`, and left 66 profiles unexecuted; cleanup passed. Its 79 focused pytest cases passed, while the live Godot probe receives the intentional production denial for a client-selected participant list. This is not an independent M8 requirement in the formal plan.
- Formal M8 requires A1–A7/B1–B3 evidence, measured B1–B4 performance, full run and baseline refresh, plus evidence for target-two standards 1–11. The latest backend full run remains `11,519 passed, 1 failed, 2 skipped, 2 xfailed`, exit `1`, with the missing local `tokenizers` dependency. M8 is not accepted. Details are in `docs/verification/a-bond-main-exclusive-and-harness-all-20261212.md` and H-A-806 in the board.

## 2026-12-12 current-state correction — H-A-811 and H-A-812

This update is additive and preserves the 2026-12-10/11 snapshot above.

- **Standard 2, Information FactTypes:** the composed Information v2 Pack already registers report, recipient knowledge, and ReferenceData dataset status. The signed dataset lifecycle ingress is present at `/api/v2/information/reference-data-command`. It preserves the existing `reference_data.*` writer/event contract while accepting the canonical `information.*` Pack command names. Current A-worktree tests returned `59 passed, 6 warnings`; selections returned `reference_data 20/0/0` and `information-owner-closure 6/0/0`. Raw results are in `F:/paralls-verification/thread-a/reference-data-current-a-recheck-20261212-01/`.
- **Standard 4, read classification:** dataset status is Pack-declared private to `role:information_authority`. `ReferenceDataAuthority.view_for()` only accepts `reader_scope="authority"`, and the identified consumer `FrozenReferenceDatasetInput.validate_against()` uses that scope. `GameplayReadAs` intentionally contains report and recipient-knowledge mappings only. This does not authorize an actor-facing dataset read. The complete production read-call inventory is still being audited.
- **Standard 5, FactType invariant enforcement:** the current `rg` inventory finds `invariant_refs` YAML in 20 Pack FactType files. The compiled `FactType` model lacks the field and the loader does not resolve or reject the values. Some existing YAML IDs differ from stable Owner declarations. The fields are not evidence of validation. Schema-v2 cutover and canonical reference migration remain pending project-lead ruling, see H-A-810/H-A-812 and the linked M5-5 audit.
- **Standard 6, L5:** the signed dataset ingress calls the Information Owner directly and dispatches the scoped projection. It does not by itself prove a registered L5 reaction for dataset lifecycle commands.
- **Remaining acceptance:** all results above are mixed A-worktree evidence. No isolated commit, clean checkout, integration, deployment, full-backend pass, Harness `all`, or M8 completion is established.

## Current-state correction after H-A-814 — 2026-12-12

- **Standard 5, Pack schema and FactType invariants:** the project lead adopted the schema-v2 cutover recommendation. The A mixed worktree now accepts schema versions 1 and 2, validates complete primitive built-ins and same-Owner invariant references for each schema-v2 FactType, and retains schema-v1 inert-reference behavior. Focused tests returned `249 passed, 2 warnings`; seven M5-5 selections returned `71/0/0`. Evidence: `docs/verification/m5-5-schema-v2-invariant-reference-support-20261212.md`.
- **Standard 5 remains incomplete:** active Pack FactTypes have not been canonicalized or migrated, package/archive hash pins and `pack.migrated` have not been exercised, and Resolver purity, impact-cycle representation, H7 append-boundary enforcement and the full validator catalogue remain open.
- **Standard 10:** this change adds six nodes to the M5-5 FactType selection. The M5-5 seven-selection run is verified at 71 nodes. It does not refresh the overall frozen baseline, full-backend result, Harness `all`, clean-checkout, integration or M8 evidence.

## Current-state correction after H-A-815 — 2026-12-12

- **Standard 5, active FactType invariants:** A migrated the M6-5 Ownership Bond and Information/ReferenceData package identities to schema v2 while preserving their v1 package directories. The Bond FactType now resolves B1–B7 and the two registered Ownership invariants. The three Information FactTypes resolve M1–M5 and their canonical Information invariants. Package archive loading and in-memory `pack.migrated` replay around the cutover sequence are covered by focused tests.
- **Verification:** current mixed A-worktree focused suite returned `377 passed, 6 warnings`; seven M5-5 selections returned `71 selected, 0 problems, 0 improvements`. Raw logs and package hashes are in `docs/verification/m5-5-active-pack-schema-v2-cutover-20261212.md`.
- **Standard 5 remains incomplete:** Morale/Presence and Facility FactTypes remain unmigrated. Facility's `facility_integrity_breach_threshold@1` lacks a canonical registered Production invariant. Durable migration-event reopen, external deployment hashes, Resolver purity, impact-cycle representation, H7 append-boundary enforcement, and full M5-5 remain open. The local deployment manifest is absent.
- **Standard 10 and M8:** this was a bounded focused run. It does not update the full-backend failure record, frozen overall baseline, Harness `all`, clean-checkout, integration, deployment, or M8 status.


## 2026-12-12 M5-5 Morale/Presence package migration — H-A-818

- **Standard 5:** local M6-5 now selects schema-v2 `county_siege_morale_presence@1.0.4`; the Morale and Presence FactTypes carry canonical complete primitive invariants, and Morale carries its registered Owner invariant. The 1.0.3 package is retained for historical resolution.
- **Verification:** mixed A-worktree package/runtime tests `70 passed, 6 warnings`; the seven existing M5-5 selections returned `71/0/0`; the new migration selection returned `2/0/0`. Evidence and hashes: `m5-5-morale-presence-schema-v2-cutover-20261212.md`.
- **Open:** no durable migration-event reopen or deployment trust-pin verification. Facility's breach threshold invariant remains unregistered and unmigrated. Resolver purity, impact cycle representation, H7, complete M5-5, full backend after this change, clean checkout, integration and M8 remain open.


## 2026-12-12 M5-5 LifeState schema-v2 archive slice — H-A-820

- **Standard 5:** added a v2 LifeState package archive with the Machine built-ins and registered Owner invariant references. Version 1.0.0 retains schema-v1 interpretation and historical event mapping remains in the v2 package.
- **Verification:** LifeState rule-pack/package migration tests returned `28 passed, 2 warnings`; the new selection returned `1/0/0`. Evidence and hashes: `m5-5-lifestate-schema-v2-cutover-20261212.md`.
- **Scope limit:** the package has no production selector wiring. No production cutover, durable migration-event reopen, deployment hash, full backend after this change, clean checkout, integration or M8 verification is established.


## 2026-12-12 M5-5 combined selection refresh — H-A-822

After both schema-v2 package slices, all seven existing M5-5 selections and the two package-cutover selections were rerun on the same mixed A worktree: `74 selected, 0 problems, 0 improvements`, all nine commands exited `0`. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-20261212-01/`. This does not establish full backend, clean checkout, integration or M8.

## 2026-12-12 M5-5 final package-cutover selection refresh — H-A-824

The mixed A-worktree refresh after the LifeState legacy Machine v2 alias assertion returned `74 selected, 0 problems, 0 improvements` across all nine M5-5 selections. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-rerun-20261212-01/`. Full backend, Harness all, clean checkout, integration, deployment and M8 remain unverified.

### Final docs gate — H-A-825

After the final selection evidence, target-two matrices, board, handoff and daily updates, the docs Harness passed all six checks, cleanup passed, exit `0`; run ID `fe8d511bd6bd47828e0cd81c31727895`. F-rooted export: `F:/paralls-verification/thread-a/m55-combined-rerun-docs-f-rooted-20261212-03/`; CLI log: `F:/paralls-verification/thread-a/m55-combined-rerun-docs-f-rooted-cli-20261212-03.log`. Runtime temp root was explicitly `F:\t`.

## 2026-12-12 M5-5 Facility partial schema-v2 cutover — H-A-827

The active local M6-5 package chain now selects Morale/Presence 1.0.5 over Facility 1.0.2. Facility durability Pool, latch-durability Pool and latch Machine FactTypes use complete registered built-ins. The integrity FactType stays at schema v1 while its canonical Production threshold invariant is absent. Focused package/M6-5 tests returned `72 passed, 6 warnings`; all ten M5-5 selections returned `75/0/0`. See `m5-5-facility-partial-schema-v2-cutover-20261212.md`. Durable cutover reopen, deployment, integration, full backend, Harness `all`, and M8 remain open.

## 2026-12-12 M1-5 Process current mixed-worktree recheck — H-A-835

At mixed A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, the five-module Process/EventSchema/terminal-receipt/outbox/authority-graph suite returned `111 passed, 6 warnings`; the frozen M1-5 terminal-owner selection returned `7 selected, 0 problems, 0 improvements`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import identity were verified. Raw output: `F:/paralls-verification/thread-a/process-current-a-rerun-20261212-01/`.

This confirms only the existing bounded Process write/receipt/schema/graph paths in the mixed A worktree. M1-5 still lacks authoritative scheduler/tick namespace, cadence/catch-up and late-tick policy, pause/handoff receipt semantics, versioned exit-condition inputs, and Pool settlement request identity/unit/receipt contract. No rate or cadence is invented. Full backend, Harness `all`, clean checkout, integration, deployment, and M8 remain unverified. Details and prior Process graph evidence are in `a-m1-5-process-graph-projection-20261212.md` and `a-process-scheduler-settlement-contract-proposal-20261211.md`.

## 2026-12-12 M5-5 H7 principal-boundary audit — H-A-837

The formal H7 source is the Architecture v2 anti-pattern/hard-constraint document, not the validator-rule catalogue. Static source review confirms H7 is not enforced at every persisted append path. `GameplayEventStore.append_batch()` accepts an optional `authority_contexts` input used for existing authority-stream checks; it does not require an L3 capability per FactType event. `IdempotencyRecord.principal_ref` is caller-provided batch metadata. EventSchema registration records event type/version/digest, while FactType Owner declarations are maintained separately and are not append authorization. `OwnerCommitBuilder` is not universal because runtimes also submit direct batches.

An AST scan found 267 direct `.append_batch(...)` call sites in 92 `backend/app` files and zero syntax parse errors. This is a candidate inventory only, not a verified count of FactType writers. Receiver and event-family classification, tests/scripts, dynamic calls and external stores are still unenumerated. Raw scan: `F:/paralls-verification/thread-a/m55-h7-append-ast-20261212-01/ast-append-inventory.log`.

The recommended architecture is a mandatory, trusted L3 capability check at the common append boundary, bound to canonical Owner/FactType/EventSchema declarations, with staged inventory and migration of every legitimate producer before production enforcement. A caller-provided principal-string allowlist alone does not authenticate the submitter. Because the common boundary is `event_store.py` and producer coverage is incomplete, H7 implementation awaits the project-lead ruling and full append call-site inventory. Options and evidence are in `m5-5-h7-principal-boundary-decision-20261212.md`. No runtime changes or tests were made. M5-5/H7 remains incomplete; clean checkout, integration and M8 are unverified.

H-A-851 refined the receiver audit. A fresh direct-syntax AST scan again found 267 calls in 92 files with zero parse errors, and 13 direct append arguments contain `to_atomic_event_batch()`. The earlier 69-call SettlementPlan argument-shape bucket is heuristic because its alias map is not source/control-flow ordered, and is not a classified writer count. A separate source-ordered, function-local pass found literal event values at 82 sites, covering 78 distinct names, while leaving dynamic and helper paths unresolved. These are static candidates and do not establish canonical schema/Owner/FactType/reader/replay closure. Evidence and source hashes are in `m5-5-h7-receiver-type-audit-20261212.md` and `F:/paralls-verification/thread-a/m55-h7-direct-syntax-audit-20261212-01/`.

H-A-854 checked those 78 candidate names against 2,411 source/Pack/test files and 33 Pack FactType YAML records. The exact-name scan found 31 schema/registry-file hits and no Pack literal event names; this cannot be interpreted as missing FactType mapping because Pack `event_schema_ref` values identify schema families. The Pack-validator/Stormnight registry constructor yielded 74 entries and four exact candidate-name matches, but is not the production store registry. A `main.py` composition trace confirms A's application store is constructed without an EventSchema registry, and `append_batch` enforces registration only when one is present. H7 therefore remains open at both schema/capability enforcement and writer-family closure. See `m5-5-h7-receiver-type-audit-20261212.md` and the raw crosswalk under `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/`. A project-lead ruling on staged versus immediate common-boundary capability enforcement is pending.

## 2026-12-12 Presence production read-as current-state update — H-A-844

At A mixed-worktree HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, a fresh Presence production/read suite returned `35 passed, 24 warnings`, exit `0`. Four registered selections returned `1/0/0`, `29/0/0`, `112/0/0`, and `8/0/0` for Presence WebSocket route, Presence read-as, Facility/Presence source contract, and M6-5 Presence passability. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import identity were confirmed. Evidence: `docs/verification/a-presence-production-read-as-current-a-20261212.md`; raw logs under `F:/paralls-verification/thread-a/presence-read-as-current-a-20261212-01/` and `F:/paralls-verification/thread-a/presence-read-as-current-a-selections-20261212-01/`.

This strengthens bounded evidence for standards 2, 4 and 10. It does not close those standards or M2-2/U7. The complete read boundary/caller inventory, Presence Owner declaration and canonical invariant closure, full backend, Harness `all`, clean checkout, integration, deployment, live Unreal and M8 remain incomplete or unverified. No source code or refs changed.

The docs Harness passed all six checks after recording H-A-844. Run ID `592400584fa54b86a9541d4f140f924d`, exit `0`; export `F:/paralls-verification/thread-a/presence-read-as-docs-20261212-01/`. Documentation consistency only.

## 2026-12-12 H7 receiver type audit update

A static AST pass found 267 direct `append_batch` call expressions across 92 `backend/app` files with zero parse errors. Annotation-based inference identifies 241 `GameplayEventStore` receivers, four `GameplayEventStore | None` receivers, one direct subclass receiver, and 21 unresolved/unannotated receivers. Manual source review identified four forwarding append expressions across three adapter classes, two in-memory replay stores, and two `main.py` calls resolved to the application-composed gameplay store among the 21; the other 13 injected/composition-provided receivers still need caller tracing. These counts do not classify batch event families or establish the complete L3 FactType writer set. See `m5-5-h7-receiver-type-audit-20261212.md` and the raw CSV under `F:/paralls-verification/thread-a/m55-h7-receiver-type-audit-20261212-01/`. H7 remains incomplete pending full writer-family classification and the staged common-boundary capability ruling.

## 2026-12-12 H7 receiver provenance closure follow-up

The 21 expressions that the lightweight AST scanner could not type directly were followed through constructors, adapters, and A-owned application composition. The 4 optional receivers are guarded against `None` before append. This establishes static receiver provenance for the full 267-expression inventory, but not event-family classification. The next H7 increment must trace batch builders to persisted event specs and classify Owner, FactType, EventSchema, streams, and replay/read participants. Details and source locations are in `m5-5-h7-receiver-type-audit-20261212.md`.

## 2026-12-12 H7 append argument-shape scan

The 267 direct append calls in 92 `backend/app` files parse without errors. AST extraction finds direct literal event names at 53 calls. Argument shapes are 69 `SettlementPlan.to_atomic_event_batch`, 60 `build_atomic_event_batch`, 32 inline dictionaries without extracted literals, 32 fragment batch builders, 19 multi-stream builders, 8 local batch variables, 6 `_batch` helpers, 6 `OwnerCommitBuilder.build`, 5 model-copy calls, 4 `_build_batch` helpers, and 26 other wrappers/expressions. The 214 remaining literal extractions are unresolved helper/variable paths, not evidence that their event types are inherently unknown. This scan does not complete Owner/FactType/reader closure. Raw evidence: `F:/paralls-verification/thread-a/m55-h7-event-family-inventory-20261212-01/`.

## 2026-12-12 H7 candidate-family and Construction/Production trace — H-A-859/H-A-862

A grouped the 78 event-name candidates by prefix and inspected Construction/Production as the largest family. The family contains 16 literal candidates. Twelve have exact schema declaration hits in the opt-in construction/production schema bundle, but none is an exact member of `create_stormnight_event_schema_registry()`; that factory does not call `register_construction_production_event_schemas()`. Four names have no exact schema/registry-file hit in the bounded crosswalk: facility operational verification, facility public-use enablement, public project step completion, and work-completion evidence. `ConstructionProductionProjector` has replay branches for the family; Contract, Economy, Inventory, Ecology, Government/Organization, Population and replay modules also contain exact candidate hits.

This is source-level classification only. Literal hit presence is not a producer/reader classification, and the Stormnight factory result does not characterize every store. The app-composed store has no EventSchema registry and therefore no append-time registry-membership check in that composition. Production lacks a general Owner declaration; its only current declaration is the Gate `facility_impact` subdomain. Pack Gate FactTypes reference generic Pool/Machine schema families and do not bind these 16 event names individually. Do not infer a schema payload, Owner, stream, scope, visibility, or capability from the event prefix. Production authority input is still needed for event-to-FactType/identity/stream/scope/visibility/principal mappings, cross-owner transaction boundaries, and confirmation whether the four unmatched events remain persisted FactType events.

Evidence and complete candidate locations: `m5-5-h7-receiver-type-audit-20261212.md`, `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/event-crosswalk.csv`, and `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-20261212-01/runtime-registry-membership.txt`. Python/schema files were inspected in the mixed A worktree. No code/tests changed. H7 and Standard 5 remain incomplete pending full event-family closure, authoritative domain mapping, and the project-lead common-boundary capability ruling. This update does not claim append enforcement, clean-checkout, integration, full backend, Harness `all`, or M8 acceptance.

## 2026-12-12 H7 Organization/Government/Social source trace — H-A-864

The current mixed A worktree contains an Organization qualification v1/v2/cutover writer and dual-read projector. Its three EventSchemas are registered by the active Stormnight registry factory, but Organization still has no top-level Owner declaration or Pack FactType mapping. The distinct 13-event OGS platform bundle has a registration helper but is not included by that factory except for the separate legacy membership-delegation schema. OGS runtime/projector and Organization/Government/Social source paths identify writers and replay/read candidates, but do not establish canonical v2 Owner/FactType bindings. These are static findings only. Exact source trace and limits are in `m5-5-h7-receiver-type-audit-20261212.md`, section “Organization/Government/Social candidate family”.

Standards 1 and 2 remain incomplete. The next independent static closure is to map persisted event specs from the remaining literal candidates to existing FactType declarations and producer/replay participants, then separate legacy/control-plane events. Required domain inputs remain per-event canonical Owner, FactType, stream/identity, scope/visibility, authorized producer and cross-owner transaction mapping. The append capability enforcement approach at common-boundary `event_store.py` is still pending lead ruling. `main.py` is A-owned, and its existing application composition is included in the static evidence.

## 2026-12-12 H7 Information writer/read/replay closure — H-A-866

Information report and recipient-knowledge have concrete Owner → FactType → EventSchema → stream/visibility → writer/read/replay mappings and a fresh focused A-worktree run of six relevant files: `78 passed, 5 warnings`, exit `0`. The authority-only ReferenceData dataset-status lifecycle also maps to an Information FactType and three v1 events, with a signed-input writer and full/checkpoint-tail replay. Its FactType does not have a `GameplayReadAs` mapping. The application store still has no EventSchema registry, so the schema factory does not prove append-time registration enforcement.

This is bounded A mixed-worktree test evidence plus static source mapping. It advances Standards 1, 2, 4, 5 and 7 for the listed Information slices only. It does not satisfy the complete Owner/event-family closure, H7 trusted append capability, dataset `read_as`, full backend, Harness `all`, clean checkout, integration, deployment or M8. Exact source references and raw output are in `m5-5-h7-receiver-type-audit-20261212.md` and `F:/paralls-verification/thread-a/h7-information-crosswalk-20261212-01/`.

Candidate-count correction: the earlier 78-name H7 crosswalk predates the current Information/ReferenceData events. A preserved it and generated a separate 83-name candidate crosswalk, scanning 2,411 files and 33 Pack FactType records. The supplement adds the two Information events and three ReferenceData lifecycle events. It still does not constitute a complete append-site inventory. Details and raw hashes are in `m5-5-h7-receiver-type-audit-20261212.md` and `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261212-02/`.

## 2026-12-12 H7 Contract/Debt family update — H-A-871

Current A source tracing found seven persisted Contract/Debt-family event names omitted by the 89-name candidate crosswalk. The generic Contract and five simple-debt lifecycle events have production writer/projector/read evidence but no exact current EventSchema or FactType registry mapping, so canonical Owner classification remains unresolved. The OGS eligibility event is schema/domain declared but absent from the Stormnight factory, with production reader/replay closure open. Focused Contract/Debt tests returned `34 passed, 1 warning`; evidence and raw paths are recorded in `docs/verification/m5-5-h7-contract-debt-family-20261212.md`. This advances static family mapping and bounded worktree verification only. H7 capability enforcement, complete writer-family closure, clean-checkout/integration and M8 remain incomplete.

## 2026-12-12 H7 Economy candidate-family update — H-A-873

Seven Economy candidates in the current crosswalk now have bounded writer/reader/replay mapping and a focused `79 passed, 1 warning` suite. Current registry evidence shows only `account_credited` receives the explicit legacy P-3 domain mapping and `production_output_market_eligible@1` receives a schema-derived domain; that eligibility schema is absent from the Stormnight factory. Five candidates are currently unmapped. Additional dynamic Economy writers remain open. See `docs/verification/m5-5-h7-economy-family-20261212.md`. H7 remains incomplete pending canonical Owner/FactType mapping, full producer closure and trusted capability enforcement.

## 2026-12-12 H7 Economy source-literal surface — H-A-875

Four current Economy source files contain 92 unique `gameplay.economy.*` literals, including commands and dynamic prefixes, so the inventory is not a persisted-writer count. Registry joins identify 21 schema-declared literals, 22 FactType-domain mappings and zero exact registrations in the one probed Stormnight factory. Event-by-event persisted writer classification remains required. See `docs/verification/m5-5-h7-economy-family-20261212.md` and raw `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/`.

## 2026-12-13 H7 candidate inventory reconciliation — H-A-1009/H-A-1012

The H7 owner-input CSV now contains 127 unique event candidates. The count reconciles the earlier 89-name crosswalk, seven persisted Contract/Debt/OGS candidates found by H-A-871 but previously omitted from that CSV, and 31 additional Economy names needed to represent the complete 38-event Economy batch-candidate set. The Economy source-path audit added bounded call-chain evidence for all 12 candidates lacking governed-contract catalog entries. The Contract/Debt reconciliation adds source evidence for the seven omitted candidates and the three existing generic Contract rows.

This closes the known CSV coverage omissions from those bounded inventories. It does not prove completeness of the 267 AST append-site candidate set, classify every batch through event construction and helper paths, or establish canonical Owner/FactType/stream/scope/visibility/principal mappings. The H7 common append-boundary capability decision remains pending. Standards 1, 2, 7, 9 and 10 and M8 remain incomplete. Evidence: `m5-5-h7-economy-uncatalogued-candidate-source-audit-20261213.md`, `m5-5-h7-contract-debt-candidate-reconciliation-20261213.md`, and their H-A board entries.

## 2026-12-13 H7 Government source-contract evidence — H-A-1015

Five existing `contract-only` Government candidates now have bounded writer, append, governed-contract, scope, stream, receipt/replay and downstream-reader traces. The CSV rows preserve their existing evidence status, and canonical Owner, FactType, EventSchema, identity and producer-capability fields remain unset. Focused tests returned `30 passed, 1 warning`. This advances source-path classification only. It does not close the remaining candidate families, the 267 append-site inventory, shared EventStore capability enforcement or M8. Evidence: `m5-5-h7-government-candidate-source-contract-20261213.md` and H-A-1015/H-A-1016 in the A board.

## 2026-12-13 H7 governed-contract catalog reconciliation — H-A-1017

The expanded owner-input CSV contains 127 unique candidates, reconciling to 3 `canonical-evidence`, 75 `contract-only`, and 49 `unmapped` after joining all six current catalog partitions. The former 89-name crosswalk is a subset with counts 3/50/36. Reconciliation found zero status or contract-count mismatches, corrected 16 statuses and four contract counts, and adds bounded distinction between Government platform append APIs with no found production caller and branch-preview-only events. The 267 append-site closure, canonical mappings, shared EventStore capability ruling, integration and M8 remain open. See `m5-5-h7-governed-contract-coverage-reconciliation-20261213.md` and H-A-1017 in the A board.

## 2026-12-13 H7 sample bound-command append candidate — H-A-1018

The 267-call append inventory contains `farm.crop_frost_evaluated` through `FrostFarmAuthority.settle`, outside the earlier `gameplay.*` literal extraction. Static search found no `backend/app` caller. Its sample package declaration is not a canonical Owner/FactType/EventSchema mapping; registry probes show no exact Stormnight registration, FactType mapping, or governed contract. The owner-input CSV now contains 128 unique candidates, with 3 `canonical-evidence`, 75 `contract-only`, and 50 `unmapped`. The focused writer/replay tests returned 4 passed. This advances one sample path only and leaves the full 267-call closure and H7 enforcement open.

## 2026-12-13 H7 Ability writer candidates — H-A-1019

The owner-input CSV now contains 131 unique event names after adding `gameplay.ability.learned`, `gameplay.ability.grant_activated`, and `gameplay.ability.grant_revoked`. All three remain `unmapped` with no exact central EventSchema, Stormnight registration, governed contract, or Pack FactType mapping found. The `learned` API has no caller found under `backend/app`. Equipment production command composition can write the two grant events. Focused Ability/Equipment receipt and replay tests returned `81 passed, 5 warnings`. The append-site family closure, canonical mappings, common-boundary capability enforcement, and M8 remain open. Details: `m5-5-h7-ability-writer-candidate-trace-20261213.md`.

## 2026-12-13 H7 Economy residual literal reconciliation — H-A-1021

The 92-name Economy literal surface includes ten persisted event writers outside the prior 38-event batch scan. Their source and append paths now distinguish dynamic order submission, random anchor/result, public-project budget lifecycle, grain intake, tax obligation opening/payer binding, and wage obligation opening. Seven have exact governed contracts and three have none. The other 44 literals in the remainder are command identifiers, schema-helper-only event declarations, or dynamic prefixes. Their names alone do not establish persisted writes. The owner-input CSV now has 141 unique rows. Focused suites returned `107 passed, 5 warnings`. The 267-call append family, canonical mappings, common capability enforcement, and M8 remain open. Details: `m5-5-h7-economy-residual-literal-writer-reconciliation-20261213.md`.

## 2026-12-13 H7 obligation lifecycle writer candidates — H-A-1023

The closed obligation lifecycle registry contributed 18 event names absent from the current owner-input CSV. Source and append-path review found 16 current owner-side writer candidates, including Construction run start/maintenance, Ecology frost/drought, and Survival lifecycle events. Two Construction due terminal names occur in generic lifecycle metadata and coordinator admission logic without a Construction fragment producer or app caller. They remain excluded from the writer rows. Six-catalog reconciliation of the expanded 157-row CSV found zero status or distinct-contract-count mismatches. The new rows do not provide canonical mappings or close the 267-call inventory or shared append-boundary decision. Focused verification returned `109 passed, 1 warning`. Evidence: `m5-5-h7-obligation-lifecycle-writer-candidate-trace-20261213.md`.

## 2026-12-13 H7 parameterized Construction lifecycle writers — H-A-1026

H-A-1023's exact-literal scan missed the parameterized Construction settlement and cancellation fragment builders. The runtime APIs produce owner fragments, and current tests persist both events through the generic coordinator and Construction commit wrapper. No caller was found under `backend/app`. Both callable writer APIs are now represented as `unmapped` candidates with zero governed contracts, matching the inventory treatment of other writer APIs without app callers. The corrected CSV has 159 unique rows with 3/98/58 status counts and zero six-catalog reconciliation mismatches. Focused verification returned `100 passed, 1 warning`. This correction does not close the 267-call inventory or shared append-boundary decision.

## 2026-12-13 H7 obligation append-forwarding wrappers — H-A-1027

The current direct-syntax inventory contains five `commit_obligation_batch(batch)` EventStore forwarding rows. Source review recorded their local owner/stream scope, fragment/event equality, revision checks, catalog checks, and app callers. Their contract enforcement is inconsistent, and the principals carried by fragments/batches do not authenticate the invoking runtime at the common append boundary. Seven focused modules returned `100 passed, 1 warning`. This classifies five receiver paths but does not close the 267-call inventory or resolve the project-lead shared-boundary ruling. Evidence: `m5-5-h7-obligation-append-forwarding-wrappers-20261213.md`.
