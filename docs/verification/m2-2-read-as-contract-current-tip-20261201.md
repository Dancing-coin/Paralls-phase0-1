# M2-2 `read_as` 合同复验 | 2026-12-01

## 基线与环境

- A 分支 `thread-a/ownership-bond-followup-20261121`，被测 HEAD `6f1834f3bb3e90d7681be00e79055e843ee71d08`。
- Python `3.12.2`，SQLite `3.43.1`。`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- 测试运行器记录 `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`。测试前后 HEAD 与源码哈希一致。工作区原有未跟踪 `Godot/` 保留。
- 原始日志、逐批 JUnit、机器结果、退出码、环境和扫描记录位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-02/`。

## 本轮验证

Information recipient-private 选择集为 `selected=7 problems=0 improvements=0`，比较器退出码 0，定向 pytest 为 `7 passed, 6 warnings, exit 0`。Morale/Presence unavailable 边界选择集为 `selected=5 problems=0 improvements=0`，比较器退出码 0，定向 pytest 为 `5 passed, 6 warnings, exit 0`。

Information 节点覆盖已登记 FactType projection、recipient-private report、delivery window 与历史 tick、revocation、knowledge 因果链、session-bound actor 与 authoritative world clock、durable checkpoint + tail replay。Morale/Presence 节点覆盖现有 Pool/refold 装配和两项 reader-unavailable 拒绝，并复核 Information 基线不回归。

两组比较器使用 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 和 `docs/verification/selection/m2-2-read-as-next-batch.json`，冻结基线工具为 `docs/verification/absorb-main-3bf3418e/compare_selection.py`。原始摘要为：

```text
python=3.12.2
sqlite=3.43.1
app=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py
selected=7 problems=0 improvements=0
======================== 7 passed, 6 warnings in 1.76s ========================
selected=5 problems=0 improvements=0
======================== 5 passed, 6 warnings in 1.41s ========================
```

## 限定范围调用证据

扫描只读 `backend/app`、`backend/tests` 中的 Python 源码及当前规则包/注册代码，不代表全仓调用图，也未扫描外部文档仓库、运行时动态装配或 Unreal 客户端。原始 `rg` 与 Python AST 输出保存在上述 F 盘验证目录的 `rg-scan.log`、`ast-scan.log`，AST 扫描脚本为 `scan_symbols.py`，退出码 0。

- 读取入口：`backend/app/gameplay/read_as.py:46,53` 定义 `GameplayReadAs`/`read_as`。目前正向映射仅覆盖 Information，见 `read_as.py:17,80-104`。Morale/Presence 未接 reader，`backend/tests/test_m6_5_siege_runtime.py:146,153` 验证 unavailable。
- Information 生产与读取：`information_runtime.py:149,317,406,540` 分别对应 report 发布、report recipient read、knowledge recipient read、knowledge 更新。M6-5 调用 publication 的路径位于 `m6_5_siege_runtime.py:261,265`。生产入口与回放/查询消费者也由 AST 扫描命中。
- EventSchema：`event_schema_registry.py:313-317` 注册 `gameplay.information.siege_report_published@1` 与 `gameplay.information.knowledge_updated@1`。
- 主体与时钟接线：`main.py:358` 提供 session world clock，`main.py:5582,5630` 调用 `read_as`。Information WebSocket 绑定行为由 `test_websocket_connection_context.py` 对应选择集节点验证。
- Morale 权威生产和 Organization roster：`morale_refold_runtime.py:94,131` 消费 casualty 与 `organization_garrison_roster_at`；Organization roster 重建位于 `organization_government_social_platform_runtime.py:115,157`，其事件注册/写入在 `:363`、`organization_government_runtime.py:7496-7538`。这些事件按 global sequence 重建，扫描未发现能证明 faction/role `as_of_tick` 资格的完整来源。
- 持久回放：`backend/tests/test_information_replay_checkpoint.py:111` 验证 Information durable checkpoint + tail replay。其他全仓回放函数仅由较宽 AST 词项命中，不能据此声称属于 `read_as` 消费者。

## B 可复跑合同

执行合同与最小业务向量仍以 [`m2-2-read-as-next-batch-contract-20261130.md`](m2-2-read-as-next-batch-contract-20261130.md) 为准。B 可先运行两个现成选择集：

1. `m2-2-information-recipient-read-contract.json`，7 节点，验证两个 Information recipient-private FactType、session binding、authoritative clock、历史读取和 checkpoint + tail replay。
2. `m2-2-read-as-next-batch.json`，5 节点，验证 Morale/Presence 继续拒绝读取且不引入不可信事实，同时保持 Information 与 replay 边界。

在得到历史资格事实合同前，Morale 正向向量 M1-M8 只能作为待实现验收规格，不能运行成通过的读取合同。Morale 需要 Organization Owner 登记按 `as_of_tick` 可重建的资格事件、状态/有效区间、stream revision 和 Owner receipt。Presence 需要 Facility/Production 提供 breach/impact 有效时间、source stream/revision 与历史 passability 输入合同，并由 Presence Owner 明确主体资格及 reader。不得从 delegation/roster、当前阵营、可缺失的 impact 时间或 Gate 参数推断资格与历史结果。

## 状态

- **已验证**：以上两组选集和定向测试，及其明确覆盖的 Information 读取与 Morale/Presence unavailable 边界。
- **仅静态**：FactType/Owner/scope/visibility/selector/EventSchema 矩阵，有限 `rg`/AST 生产者、读取者、回放路径盘点，Organization delegation/roster 对历史资格的缺口。
- **待输入/未覆盖**：Organization 历史 faction/role qualification stream；Facility/Production breach/impact 历史时点和 revision 合同；Morale/Presence 正向 `read_as` reader；资格变更在 checkpoint + tail 下的重建；跨角色/跨阵营/过期资格正向读取；冻结五组选集、全量 backend、Harness all、生产 Gate 参数、部署、实时 Unreal transport 和完整 siege。

M2-2/U7 仍阻塞。本轮只形成验证合同和证据，没有实现新的正向 reader。
