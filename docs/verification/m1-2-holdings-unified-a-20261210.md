# M1-2 Holdings 在 A 主工作区的验证

A 源码为本地 HEAD 794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5 与当前未提交改动的组合，含远端 8db04b05 的 backend/packs 差异。环境记录确认 Python 3.12.2、SQLite 3.43.1，app 从该工作区 backend 导入。

## 已验证

- `python -m pytest -q -p no:cacheprovider --basetemp <run>/p backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py` 返回 24 passed, 2 warnings，退出 0。
- `compare_selection.py --repo . --selection docs/verification/selection/m1-2-holdings.json --output <run>/holdings` 返回 selected=24 problems=0 improvements=0，退出 0。
- 固定向量包含可用量与预留量分区、转移与拆并守恒、单位与规格不匹配拒绝、旧 v1 批次读取、checkpoint 前后回放一致，以及 Inventory 归属的只读权限为 authority_only 的样例 FactType 和 sum 声明加载。历史批次质量可读，数量聚合不使用质量值。
- 原始日志在 `F:/paralls-verification/thread-a/a-unified-holdings-20261210-01/`，包含 environment.log、focused.log 和 selection.log。

## 静态核对与待输入

- `HoldingsAuthorityService` 在 runtime 中定义，目前没有生产构造方。现行 Inventory 的 InventoryItem 和 InventoryReservation 使用整数数量，InventoryContainer 还维护重量、体积和槽位容量。现行 move、reserve_item、consume_reservation 和 release_reservation 是共同边界内的生产入口。
- Inventory Owner 需要确认现有 item_id、definition_id、container_id 到批次和 FactType 标识的映射，整数数量到登记单位和规格的映射，以及 reservation_ref、in-transit 和三类容器容量的迁移口径。质量 Pool 的领域 Owner 需提供同批次的 FactType、单位、来源流和 revision，供消费方关联。
- 推荐由 Inventory Owner 继续承担生产写权，先确定历史重建和旧 writer 停写栅栏，再由同一提交边界更新数量及预留。需要负责人确认共同文件归属和验收范围。生产规则包、Resolver、生产迁移、全量、Harness all 与 integration 仍待验。

## 生产切换输入与验收预期

以下是静态核对和生产切换候选。正式规格 H1–H5 与详细 EventSchema §4.3 是字段和不变量依据。

| 输入 | 当前代码证据及可复用行为 | 负责人需提供或确认 |
|---|---|---|
| 批次、物品与容器身份 | Inventory 的 `InventoryItem` 在 `inventory_runtime.py:180` 记录 `item_id`、`definition_id`、整数总量与保留量。Holdings 的 `HoldingsLot` 在 `holdings_runtime.py:56` 记录 lot/item/container 和可用量，另计预留。迁移固定向量需验证旧总量等于新可用量加预留量。 | Inventory Owner 确认 actor/容器与出入库的身份范围，提供 item/definition/container 到 lot/item/container/FactType 的映射，附单位、规格、来源 stream/revision 和 source event ID。 |
| 预留与运输中数量 | `InventoryReservation` 保留工作单、班次和上下文引用。Holdings 已验证预留随库存转移。当前投影只汇总可用量与预留量，正式 H1 还包含在途量。 | Inventory/运输事实负责人明确是否存在跨 tick 的在途事实。若存在，提供出发、交接、到达或取消的有效 tick、stream/revision、数量和单位，以及对应的持有方和幂等身份。到达重试不得再次增加目标库存。若首批仅支持原子转移，由域负责人确认没有在途区间，并将验收范围限定为该场景。 |
| 容量 | `InventoryContainer` 在 `inventory_runtime.py:222` 分别保存重量、体积与槽位上限，并有载物对象及内容重量传播字段。Holdings 在 `holdings_runtime.py:327` 校验单一声明数量容量，计算包含预留。 | Inventory Owner 确定三类约束由现有权威如何保持，并提供单位换算、容器层级规则和触发校验的 revision。所有启用的容量约束均须在同一次生产提交中通过。 |
| 批次质量 | 正式 §三将同批次质量归 Pool。Holdings 保留旧 v1 事件质量字段的可读性，数量投影仅计算库存和预留。 | 质量域 Owner 给出 `lot_ref` 对应的 Pool FactType、单位、版本、权威流/revision 与缺失质量时的读取结果。 |
| 切换与重试 | Inventory 正常调用已有 actor 范围幂等键及持久 receipt。Holdings 自身已有相同请求的重试和拒绝零写入测试。 | Inventory Owner 与共同边界负责人确定每个流的最后旧 writer revision、历史重建方式和旧 receipt 查找路径。用精确重试、旧键变参、旧历史与新事件连续重放、持久重开和旧入口停写来验收。 |

推荐先定一个原子转移的 Inventory 首批范围和精确切换点，将有真实在途区间的类型留给有完整运输合同的下一批。若首次生产验收就要求在途，输入齐备后再切换。当前两个方案都需共同文件授权，A 可在该决定前继续使用已有 Holdings 固定向量验证原语。

## 2026-12-10 持久重开补验

这是当前 A 工作区在原有 24 节点验证后的追加验证，源码仍是 HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 与未提交改动的组合。未创建提交。

- 环境：Python `3.12.2`、SQLite `3.43.1`、`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`；`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。pytest 临时目录及输出位于 F 盘。
- 定向命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-m12-unified-durable-20261210-02\pytest-temp backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_holdings_durable_reopen.py`。
- 定向结果：`25 passed, 2 warnings in 0.73s`，退出码 `0`。新增覆盖 SQLite 持久重开后用原幂等请求重放既有 receipt。
- 选择集命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-2-holdings.json --output F:\paralls-verification\thread-a\a-m12-unified-durable-20261210-02\holdings`。
- 工作区当前注册选择集结果：`selected=25 problems=0 improvements=0`，退出 `0`。该本地 manifest 相对 A HEAD 有未提交改动，描述已增加 durable idempotency，测试列表新增 durable reopen 节点；其 `head=88d1903f19f18a1869f3b0a0e4d905bd4f6507e1` 未同步更新。比较器不验证 `head`，因此该结果按当前混合工作区和当前修改版 manifest 解释。
- 为保持冻结选择集口径，另从 `git show HEAD:docs/verification/selection/m1-2-holdings.json` 读取只读 manifest 到验证输出目录，比较结果为 `selected=24 problems=0 improvements=0`，退出 `0`。实际执行仍使用当前 A 混合未提交工作区，不是 detached HEAD 的提交验证。
- 两种选择集的命令输出位于 `F:/paralls-verification/thread-a/a-unified-six-primitives-refresh-20261210-01/m1-2-selection.log` 与 `m1-2-head-selection.log`。
- 原始输出：`F:/paralls-verification/thread-a/a-m12-unified-durable-20261210-02/environment.log`、`focused.log`、`selection.log`。这是当前混合 A 工作区组合验证，不是单个提交、干净检出或 integration 验收。

## 正式合同待裁定：在途量

六原语规格 H1 将在途计入总量恒等式，H2 要求预留与转移原子；详细 EventSchema §4.3 只定义 `holdings.transferred`，没有出发、交接、到达或取消事件。当前 Holdings projector 也不持有 `in_transit` 状态。因而无法从已有事件合同确定 `in_transit` 如何产生、由谁持有、如何结算或如何与目标侧重复到达幂等化。

建议首批仅覆盖原子 `holdings.transferred` 且不存在跨 tick 在途区间的场景，`in_transit` 在该范围恒为零。若 Inventory/Transport 域实际存在跨 tick 在途，则应由负责人确认是否新增版本化的在途生命周期事件合同，并指定 Owner、有效 tick、stream/revision、数量单位、持有方和幂等键。裁定前不更改持久事件语义，也不实现未定义的在途状态。

## Inventory Owner declaration 缺口（静态）

正式 Owner 定义将 Inventory 列为 `stewarded`（文档仓库 `docs/architecture-v2/04-Owner/01-Owner定义.md:49`）。跨事实不变式目录给出 `inv_reserved_le_quantity`、`inv_container_capacity`、`inv_quality_range`、`inv_transfer_conserves`（`docs/architecture-v2/04-Owner/02-跨事实不变式.md:138-141`）；Owner 示例指出 quantity 与 reserved 由 Inventory 写并由同一 Owner 校验。代码 `REGISTERED_OWNER_IDS` 已包含 Inventory（`fact_type_registry.py:12`），但 `REGISTERED_OWNER_DECLARATIONS` 当前只有 Ownership 和 Morale（`:74-107`）。现有 Owner declaration validator 要求显式 `writes`、`denies`、`invariants`、`reads`、`default_scope`、`host`，并验证声明写集冲突（`:368-448`）。

此项为正式文档与代码登记差异的静态核对，没有实现或运行专项测试。可确认的候选输入为 stewarded 分类、Inventory 的 quantity/reserved/quality FactType 与上述不变式 ID。实现前仍需负责人确定完整写集和邻域 `denies`、读取集、默认 scope、host、命令归属，以及这些不变式在提交路径上的实际执行合同。Pool 负责质量值变化，Inventory 不取得质量写权；此 Owner 分类不改变 Holding/Pool 原语边界。


## 2026-12-10 未声明容量回归向量

正式六原语规格 H4 将容量约束限定为“若声明”。新增 `test_undeclared_capacity_does_not_limit_holdings_quantity`，以 `HoldingsDefinition(capacity=None)` 创建两个同一 fact type 的批次，确认总量可达到 15 且 revision 连续到 2。首次执行即通过，未发现 runtime 缺陷或修改 runtime 代码。

- 定向命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-m12-undeclared-capacity-verify-20261210-01\pytest-temp backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_holdings_durable_reopen.py`。
- 结果：`26 passed, 2 warnings in 0.75s`，退出码 `0`。Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 与 `app.__file__` 指向 A worktree。
- 当前修改版 M1-2 选择清单新增该测试后结果为 `selected=26 problems=0 improvements=0`，退出码 `0`。该清单有未提交修改，`head` 仍是历史值。另从 A HEAD 读取的 24 节点清单是冻结预期口径，但仍在当前混合工作区执行。两者都不是单提交或 integration 验收。
- 原始输出位于 `F:/paralls-verification/thread-a/a-m12-undeclared-capacity-verify-20261210-01/`。此前新增单节点测试的首次执行也通过，输出位于 `F:/paralls-verification/thread-a/a-m12-undeclared-capacity-red-20261210-01/pytest-red.log`，名称中的 `red` 是当时目录名，不是失败证据。

## 2026-12-10 选择清单基线标签校正

- 清单包含当前 A 工作区的 durable reopen 与未声明容量向量，故将 `head` 校正为 `working-tree:794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+m1-2-durable-reopen+undeclared-capacity`。H-A-658 与 H-A-660 保留为历史观测，没有改写。
- 使用 Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 与 `app.__file__` 指向 A worktree，重跑当前清单结果为 `selected=26 problems=0 improvements=0`，退出码 `0`。
- 命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-2-holdings.json --output F:\paralls-verification\thread-a\a-m12-manifest-head-refresh-20261210-01\holdings`。
- 原始输出位于 `F:/paralls-verification/thread-a/a-m12-manifest-head-refresh-20261210-01/`。验证对象为混合未提交 A 工作区，不代表单提交或 integration。

## 2026-12-10 正式 reserve 幂等键与运行时接口差异

- 正式六原语规格 §三将 `reservation_ref` 指定为 `reserve(lot_ref, amount)` 的幂等键。当前 `HoldingsAuthorityService.reserve` 在 `backend/app/gameplay/holdings_runtime.py:441` 同时接收 `reservation_ref` 与独立 `idempotency_key`，写入 receipt 时使用后者；投影器另行按 reservation_ref 检查重复预留。
- 当前 EventStore 幂等身份按 `(principal_ref, idempotency_key)` 索引，见 `backend/app/gameplay/event_store.py:220,962`，没有 FactType stream 维度。若直接将 reservation_ref 作为唯一 store key，需确认它在该 principal 的所有流与所有命令中全局唯一，并定义既有双键 receipt 的重试兼容；现有代码和规则包没有给出这些约束。
- 静态 `rg` 扫描 A 的 `backend/app` 与 `packs` 未发现 HoldingsAuthorityService 的生产构造或 `reserve` 生产调用。现有验证只覆盖测试调用方。
- 建议在明确键作用域与兼容合同前保留当前双标识接口，不修改运行时和持久事件；先将差异登记为待裁定。另一可行方案是要求 reservation_ref 在 principal 范围全局唯一，并让它成为 Reserve 的 store 幂等键，同时为现存独立 idempotency_key receipt 明确兼容策略。
- 本项为正式文档和实现的静态合同差异核对，未运行测试，未改 runtime。原始规格为文档仓库只读文件 `docs/architecture-v2/02-原语/02-六原语规格.md` §三，幂等存储证据为 A 工作区上述行号。

## 2026-12-10 负责人裁定接续

- 首批转移范围已采纳为无跨 tick 在途的原子转移，范围内 `in_transit=0`。这确认了首批验证边界，不建立运输生命周期事件。若真实 Inventory/Transport 输入存在跨 tick 在途，需由对应 Owner 提供出发、交接、到达/取消事件名与版本、Owner/stream、有效 tick、source revision、数量单位、持有方、幂等键及旧事件重建策略，再另行扩展。
- reserve 暂保留 `reservation_ref` 与 `idempotency_key` 双标识接口。尚未确定 `reservation_ref` 是否在 principal 全域唯一，也未定义历史独立 idempotency receipt 的迁移或重试策略。因此本轮不改已持久的 receipt 或 API。
- 裁定不解除生产 Inventory 接线输入：Inventory Owner 仍需给出 item/definition/container 到 lot/FactType 的映射、数量单位和规格、三类容量约束及 revision、最后旧 writer revision、历史重建和旧 receipt 查找路径；Pool Owner 需给出 lot 质量 FactType、单位、权威流/revision 与缺失质量读取语义。`inventory_runtime.py` 仍是共同边界，不因裁定而改动。
- 当前 runtime/FactType/durable reopen 与工作区 M1-2 选择集结果仍按前述相应验证记录解释，裁定仅更新合同状态，不代表生产迁移或 U1–U11 完成。

## 2026-12-10 负责人裁定后当前工作区复验

- 在当前 A 混合未提交工作区重跑 `backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_holdings_durable_reopen.py`，结果 `26 passed, 2 warnings in 0.62s`，退出码 `0`。
- M1-2 工作区修改版选择集通过冻结比较器，结果 `selected=26 problems=0 improvements=0`，退出码 `0`。该 manifest 当前记录 A 工作区测试集合，使用其当前 `working-tree` 基线标签，不代表提交或 integration。
- Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。pytest 临时目录与日志位于 `F:/paralls-verification/thread-a/a-holdings-post-ruling-refresh-20261210-01/`。
- 定向命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-holdings-post-ruling-refresh-20261210-01\pytest-temp backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_holdings_durable_reopen.py`。选择集命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-2-holdings.json --output F:\paralls-verification\thread-a\a-holdings-post-ruling-refresh-20261210-01\holdings-selection`。
- 结果只证明当前 A 工作区 Holdings runtime、FactType 与 durable reopen 固定合同。`inventory_runtime.py` 生产切换及 Owner declaration 仍等待 Inventory/Pool 的权威输入和共同边界协调。
