# M1-2 Inventory / Holdings 生产接线闭包审计

日期：2026-12-11  
A worktree：`F:\codex-temp\paralls-v2-thread-a-bond-20261121`  
A HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Python：`3.12.2`；`app.__file__` 位于 A worktree。  
本记录只覆盖 A 当前混合工作区中的静态路径核对和既有 H-A-716 测试证据，不修改 runtime、Pack 或共同边界。

## 结论

Holdings 原语已经有持久写入、事件投影和 durable-reopen 的有界工作区验证。当前生产命令路径仍通过旧 `InventoryAuthorityService` 写 `gameplay.inventory.*`，而 `HoldingsAuthorityService` 与版本化 `InventoryPlatformAuthority` 没有从 `backend/app` 实例化。因而已有 Holdings 原语测试不能证明现存 Inventory 消费路径已迁移，也不能把旧 Inventory 事件直接视为 Holdings 权威写入。

生产接线涉及共同边界 `backend/app/gameplay/inventory_runtime.py` 和多个生产构造方/精确事件读取方。尚未获授权修改该共同边界，本轮仅记录缺口与候选步骤。

## 三条实现路径

| 路径 | 已观察到的实现 | 当前生产状态 |
|---|---|---|
| 旧 Inventory | `InventoryAuthorityService` 在 `inventory_runtime.py` 以 `gameplay:inventory:{actor_ref}` 为流，旧 projector 消费 `container_created`、`item_instantiated`、`item_moved`、reservation、commerce custody、production output 等旧事件。生产与集成调用方仍构造该服务。 | 已接入现有生产入口。不能在不盘点读者及事务边界的情况下替换事件写入。 |
| Inventory platform | `InventoryPlatformAuthority` 在 `inventory_platform_runtime.py` 写 `gameplay:inventory:platform:{subject_ref}` 的版本化事件，具有独立 projector 与 checkpoint 参数；继承的旧 mutators 被拒绝，另有若干显式 platform 写方法。 | `rg` 在 `backend/app` 未发现其实例化方；只在测试中构造。其事件流不能直接替代 Holdings 数量/预留流。 |
| Holdings | `HoldingsAuthorityService` 使用 `owner:holdings`，实现 lot、reservation、transfer、consume、split/merge 等事件写入，projector 汇总数量并跟踪 reservation。 | `backend/app` 未发现实例化方；当前只在 Holdings 测试中构造。生产命令尚未通过该服务提交。 |

## Schema 与 Pack 注册

- `create_stormnight_event_schema_registry()` 调用 `register_holdings_event_schemas`，所以 central factory 有登记 Holdings 事件 schema 的路径。
- platform Inventory 有 `register_general_inventory_platform_event_schemas`，但 central factory 未调用它。直接运行 central registry probe 的原始结果为：`gameplay.inventory.item_instantiated@1`、`lot_created@1`、`custody_recorded@1`、`condition_recorded@1` 均为 `event_schema_unregistered`；旧 `container_created`、`item_instantiated` 与 `gameplay.holdings.lot_created` 已登记。
- 当前 Pack 树静态扫描未发现 Inventory/Holdings FactType Pack。`governed_contract_catalog.py` 中的 Inventory 候选不能替代 Pack FactType 声明。
- `main.py` 的生产 Gameplay store 在当前读取点以 `GameplayEventStore()` 或 `DurableGameplayEventStore(...)` 构造，没有注入 EventSchema registry。即使 factory 增加注册，也还需独立验证 store enforcement 与持久 reopen 的 registry snapshot 兼容。

### Holdings 写入合同的静态对应

- `HoldingsAuthorityService` 默认 principal/Owner ref 为 `owner:holdings`（`holdings_runtime.py:373-398`）。写入事件以 `fact_type` 作为 `stream_id`，同一 stream 做 expected/read/pinned revision CAS，并通过 `OwnerCommitBuilder.build` 后调用 `store.append_batch`（`holdings_runtime.py:756-808`）。可见性固定为 `authority_only`。Projector 只接受匹配 definition.fact_type 的 stream 和连续 stream revision（`holdings_runtime.py:182-190`）。
- AST 对 `event_specs` 字面量和 `event_type=` 写入候选联合核对后，观测到的 Holdings 事件类型正好 10 个，与 `HOLDINGS_EVENT_TYPES` 的 10 个 schema 登记相等。包含动态 `event_type` 的 `consumed` 与 `lost` 通过同一 `_reduce_quantity` helper 提交。
- central registry factory 在 `event_schema_registry.py:532-549` 调用 `register_holdings_event_schemas`。该结果证明 schema 清单进入 factory，不证明持久 Gameplay store 已启用该 registry，也不证明对应 Pack FactType 或生产 route 存在。
- 代码中唯一找到的 `HoldingsAuthorityService` 构造点位于 `backend/tests/test_holdings_runtime.py` 与 `test_holdings_durable_reopen.py`；在 `backend/app` 没有构造方。`fact_type` 的格式、scope、Owner declaration、单位、权威初始化事实和旧 Inventory 数据 bootstrap 尚未映射到正式 Pack 合同。
- 本轮新增静态 `event_specs` 文字扫描，覆盖 46 个 literal pair、46 种事件、8 个文件，结果 `F:/paralls-verification/thread-a/a-owner-event-specs-scan-20261211-01/event-specs-literals.tsv`。它只看 keyword `event_specs` 中显式 literal tuple，不覆盖变量、动态事件名或其他写入 API。结合之前 88 条 `event_type=` 行仍不是仓库全量 producer 闭包。

## 生产构造方与已定位读取方

`rg` 的构造调用显示，除 `main.py` 外，`economy_runtime.py`、`phase4_commerce.py`、`adventure_basic_reference.py`、`bakery_reference_runtime.py`、Population 的 P5 runtime/reference 场景等仍直接创建旧 `InventoryAuthorityService`。这证明旧接口仍被生产代码路径引用，不代表每个路径都已在 live 部署执行。

已定位的跨模块消费者包括：

- `equipment_runtime.py` 精确读取 `item_equipped`、`item_unequipped`、`item_moved`。
- `population_continuity/inventory_owner_adapter.py` 消费 `production_output_received@1` 并按旧 `gameplay:inventory:{holder_ref}` 流读取 revision。
- `organization_government_runtime.py` 读取 grain/harvest 相关 Inventory 事件和旧 stream ID。
- `credential_reference_chain.py` 将旧 Inventory stream 纳入引用链。
- `EmbodiedCustodyInventoryAuthorityService` 读写旧 Inventory custody 事件和 actor stream。
- `inventory_runtime.py` 自身 projector 与多个 settlement/recovery 路径匹配旧事件类型。

这些是静态搜索得到的已定位集合，不是全量 reader 闭包。原始 `rg` 结果保存在本记录所列 F 盘审计目录中；完整消费者闭包还需扫描 archive、checkpoint、其他 package replay、scripts 与 harness probes。

## 不变量与边界

正式 Owner/FactType 文档规定 Holdings 负责数量，Pool 负责质量；Inventory Owner 不变式要求 `Σ reserved ≤ quantity` 和 `Σ contents ≤ capacity(container)`。负责人已裁定首批 Holding transfer 只覆盖同一原子提交内完成的转移，范围内 `in_transit=0`；接口暂保留 `reservation_ref` 与 `idempotency_key` 两个标识。该裁定不自动授权更改旧 Inventory 持久事件或它们的读取合同。

## 验证范围

### 已验证的混合工作区证据

H-A-716 已在 A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 加未提交工作区上运行 `test_holdings_runtime.py` 与 `test_holdings_durable_reopen.py`，结果 `23 passed, 1 warning`；Holdings 注册选择集 `selected=26 problems=0 improvements=0`。Python `3.12.2`、SQLite `3.43.1`、A-worktree import 已核实。原始输出位于 `F:/paralls-verification/thread-a/a-holdings-current-20261211-01/`。

本轮对同一当前混合 A 工作区重新执行上述两个文件，结果 `23 passed, 2 warnings in 0.54s`，exit `0`。Holdings 注册选择集使用 `docs/verification/selection/m1-2-holdings.json` 返回 `selected=26 problems=0 improvements=0`，exit `0`。Python `3.12.2`，`app.__file__` 指向 A worktree。原始日志与 pytest basetemp 位于 `F:/paralls-verification/thread-a/holdings-current-a-worktree-20261211-01/`；selection 输出位于 `F:/paralls-verification/thread-a/holdings-current-a-worktree-20261211-02/`。

这项证据验证 Holdings 原语测试和 SQLite durable reopen，不验证任何单个提交、干净 checkout、旧 Inventory caller 到 Holdings 的生产迁移、central platform schema 注册、全量 backend、Harness all 或 integration。

### 本轮静态核对

原始扫描及 registry probe 位于 `F:/paralls-verification/thread-a/a-m12-inventory-owner-closure-20261211-01/`，包括：

- `schema-factory-probe.log`：central registry 事件接受结果。
- `authority-construction-rg.txt`：生产/测试 authority 构造位置。
- `writer-schema-rg.txt`：事件类型与写入候选位置。
- `reader-composition-rg.txt`：旧 stream 与事件消费者候选位置。
- `schema-assembly-rg.txt`：factory 和注册函数装配位置。
- `pack-files.txt`：Pack 树候选文件列表。
- `environment.txt`：Python 版本与 A-worktree `PYTHONPATH`。

本轮没有运行 pytest 或 Harness。静态搜索结果不证明运行时被调用、事务原子性或读者完整性。

## Owner 与 primitive 身份核对 — 2026-12-12

正式 Owner 定义区分逻辑 Owner 与原语：Owner 表将 `Inventory / Resource` 映射到 `holdings + pool`，并明确示例 `fact:lot:wheat-07:quantity` 由 Holdings 承载、由 Inventory 写入；Inventory 的跨事实不变式包括 `Σ reserved ≤ quantity` 与容器容量约束。当前 A 提案中的 `Owner: Holdings` 不符合该定义，现已更正为 `Owner: Inventory`，并保留“数量与 reservation 由 Holdings primitive 承载，质量变化归 Pool”的已采纳边界。

当前 `HoldingsAuthorityService` 默认 principal/owner ref 为 `owner:holdings`，测试中的 FactType 为 `fact:inventory:store-01:holdings`。AST/`rg` 扫描仅在 tests 找到该 service 的构造点，`backend/app` 没有生产构造方。故该默认身份目前只证明原语测试写入路径，不能作为 Inventory Owner 生产闭包。生产接线仍需 Inventory authority 明确调用方/Owner 身份、canonical FactType/scope、实体映射、单位与旧库存 bootstrap/cutover；接线涉及共同边界 `inventory_runtime.py`，本轮未修改。

静态来源：文档仓库只读文件 `docs/architecture-v2/04-Owner/01-Owner定义.md` 的 Owner 分类表、`fact:lot:wheat-07:quantity → Inventory 写` 示例和 Inventory 不变式；A 源码 `backend/app/gameplay/holdings_runtime.py` 的 `_PRINCIPAL`, constructor identity overrides 与 stream CAS；`backend/tests/test_holdings_runtime.py` 和 `test_holdings_durable_reopen.py` 的构造点；`docs/verification/a-holdings-inventory-first-slice-proposal-20261211.md` 已改正的首片合同。此为静态核对，无 runtime/test 结果。

审计与账本更新后的 Harness `docs` profile 返回六项 `proved`、`overall_docs_passed=True`，`harness_cleanup=passed`，退出码 `0`。Python `3.12.2`，A-worktree import 和 F-rooted TEMP/TMP/TMPDIR 已确认。Harness run ID `be07c0dfafc24e919e4b9be821a98150`。完整导出位于 `F:/paralls-verification/thread-a/a-m12-inventory-owner-closure-docs-20261211-02/`，命令输出副本位于 `F:/paralls-verification/thread-a/a-m12-inventory-owner-closure-docs-20261211-02-output.txt`。这是文档检查，不验证 runtime。

在 H-A-735 静态细化后再次运行 docs profile，六项仍为 `proved`，`overall_docs_passed=True`、cleanup passed、exit `0`。Run ID `48044a445cf84ce7a2797ae3b9b21a3d`。证据 `F:/paralls-verification/thread-a/m12-holdings-closure-docs-20261211-01/`，输出 `F:/paralls-verification/thread-a/m12-holdings-closure-docs-20261211-01-output.txt`。此结果只覆盖文档 profile。

## 后续步骤与所需授权

推荐按下面顺序先以一个具体生产命令闭环作为 M1-2 首个迁移切片，再扩展调用方：

1. 负责人授权处理 `inventory_runtime.py` 共同边界和该切片的指定调用方/消费者。
2. 在该切片内定义 Holdings FactType、scope、schema 与来源 revision 的权威映射，明确旧存档和 checkpoint 如何继续由旧 projector 读取。
3. 保持旧 Inventory 历史只读兼容，停止该切片的新数量/预留事实写入旧真相；在一笔原子提交内维护数量、reservation 与同一命令涉及的 custody metadata，避免双写形成并行真相。
4. 迁移该切片的精确读者和 Pack 声明，验证旧历史重放、重复命令、revision 冲突零写、durable reopen、checkpoint + tail 与旧事件兼容。
5. 通过该切片选择集和冻结选择集后，再据调用图逐步扩大范围。

现有证据不足以安全选定第一个生产命令，也没有为旧全量 Inventory 库存数据给出 Holdings 初始化/cutover 事实合同。推荐先裁定一个具体首发命令族，并指定其 authority source、Owner/FactType、实体 ID、数量单位、revision/幂等字段、旧库存 bootstrap 位置和旧消费者迁移边界。未获该输入前保持待授权，不改 `inventory_runtime.py`、`main.py` 或旧事件语义。

## 本轮未覆盖

- Holdings 与 Pool 的跨原语数量/质量联合规则。
- Inventory 旧流到 Holdings canonical stream 的持久 cutover 与历史初始状态来源。
- 全部直接/间接读者、存档、checkpoint、Unreal 生产输入及 production Gateway/L5 接线。
- 干净提交、分支组合、integration、全量 backend、Harness all 与 M8。
