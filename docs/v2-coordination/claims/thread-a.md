# 线程 A 的基线失败节点合同登记（只追加）

- 写入者：仅线程 A。规则见 PROTOCOL.md P-2：修改任何基线失败节点的合同前，必须先在此登记并推到自己的分支，之后才能提交实际改动。
- 基线失败节点指 `docs/verification/absorb-main-3bf3418e/README.md`「失败集合」表中的 22 个节点。

## 条目格式

```
## C-A-001 | 日期 YYYY-MM-DD
- 节点：
- 当前失败原因：
- 拟改方向：代码向测试 / 测试向代码 / 其他
- 依据：提交号或文档
- 涉及文件：
- 对方是否已登记同一节点：是 / 否 / 未核实
```

## 条目

## C-A-001 | 日期 2026-12-02

- 节点 `test_closed_generic_family_contracts.py` 的闭合名单和分类断言，以及本单元先前改动的 recipe 测试。
- 当前原因为工作区扩展既有 `recipe_production@1` 事件合同，全量新增失败，父提交该节点 1 passed。这些节点不属于冻结 22 个失败节点，仍预先登记合同范围。
- 负责人已明确授权独立版本合同及必要的 family/descriptor 接线。恢复既有 @1 事件名单与测试，只向闭合名单增加 `recipe_production@2`，保留逐项合同一致性断言。
- 涉及 `closed_generic_gameplay_families.py`、`governed_contract_catalog.py`、`patch_runtime.py`、Construction 入口、本域测试。共享存储与经济/库存模块仍按边界执行。
- 对方是否登记同一节点，未核实。本项由 A 实施，新增版本不改变已有持久事件类型。

## C-A-002 | 日期 2026-12-03

- 节点为 closed generic family Harness、harvest-to-custody genericity gate、Construction/Government descriptor 快照。17720946 全量和定向均复现三项失败。它们均不在冻结失败节点清单。
- 负责人授权的独立版本合同需要这三处 family/descriptor 验证接线。保留 12 项 foundation 矩阵及原有证据门槛，显式报告未计入 foundation 认证的后续版本。目录快照保留既有断言，@2 由独立合同断言覆盖。
- 范围为 closed_generic_gameplay_families.py、verify_closed_generic_gameplay_families.py、对应 Harness/descriptor 断言及 Production 单元选集。Harvest 域代码和测试无需修改。对方登记状态未核实。

## C-A-003 | 日期 2026-12-08

- 节点：M5-5 H7 principal fail-closed 提交边界。
- 当前失败原因：`EventSchemaRegistration` 只保存 `event_type`、`schema_version`、`schema_digest`，`GameplayEventStore.append_batch` 只检查事件类型和版本登记，不能证明直接调用原始提交入口的事实事件必须由已登记 L3 principal 提交。
- 拟改方向：其他。先登记共同存储核心归属请求，再由获授权方设计并实现持久注册合同、append 校验和拒绝零写入测试。A 不在本条目后直接修改 `event_store.py` 或 `models.py`。
- 依据：H-A-600、`docs/v2-coordination/BOUNDARIES.md` 共同禁区条款；当前 A tip `db2706eb`。
- 涉及文件：潜在实现范围为 `backend/app/gameplay/event_store.py`、`backend/app/gameplay/models.py`、`backend/app/gameplay/event_schema_registry.py` 及其测试，当前仅登记，不修改代码。
- 对方是否登记同一节点：未核实。
