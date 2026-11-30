# M2-2 `read_as` A-tip 验证（2026-12-01）

## 基线与环境

- 被测分支为 `thread-a/ownership-bond-followup-20261121`，源码基线 HEAD `a6f1244de61fb01ec2dd51b0df0fa43737a64236`。
- Python `3.12.2`，SQLite `3.43.1`。`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- `PYTHONPATH` 指向该 A worktree 的 `backend`。`TEMP`、`TMP`、pytest basetemp、比较输出与静态扫描均位于 `F:\paralls-verification\thread-a\m2-2-read-as-contract-current-tip-20261201-03\`。
- 当前工作树原有未跟踪 `Godot/` 目录保留。本次测试前后 HEAD 均为上述 SHA。

## 本轮已验证

| 范围 | 命令/选择集 | 结果 |
|---|---|---|
| Information recipient-private `read_as` | `m2-2-information-recipient-read-contract.json`，7 个冻结节点 | `selected=7 problems=0 improvements=0`，比较器退出码 0 |
| Morale/Presence unavailable 边界 | `m2-2-read-as-next-batch.json`，5 个冻结节点 | `selected=5 problems=0 improvements=0`，比较器退出码 0 |
| Information durable checkpoint + tail | `backend/tests/test_information_replay_checkpoint.py::test_information_checkpoint_tail_replay_matches_durable_full_replay` | `1 passed, 2 warnings, exit 0` |

选择集测试节点结果保存在对应 `information-selection/batch-0000/results.json` 与 `unavailable-boundary-selection/batch-0000/results.json`。原始控制台摘要、逐批 pytest 日志、机器结果和退出码均保存在上述验证目录。此处复验当前 A tip，不代表完整 M2-2/U7 完成。

## 调用关系证据

当前源码范围的 `rg` 命令输出在 `rg-scan.log`，AST 定义与调用名扫描输出在 `ast-scan.log`。AST 脚本为同目录的 `scan_symbols.py`。扫描范围限定为 `backend/app`、`backend/tests` 中与本合同相关的 reader、producer、装配、资格输入和 replay 参与者，不覆盖外部文档仓库、Unreal 客户端、运行时动态插件或完整 siege。

- `read_as.py:17,46-94` 显示正向 map 只有两个 Information FactType；Morale 与 Presence 因无 reader 返回 `read_as_fact_type_reader_unavailable`。selector 声明不受支持时通用码为 `read_as_qualification_unavailable`，但目前尚无历史资格重建实现。
- `information_runtime.py:149,317,406,540` 分别定位 report producer、report reader、knowledge reader 与 knowledge producer。`m6_5_siege_runtime.py:261-265,534,559,583` 显示报告发布、knowledge reaction、`GameplayReadAs` 装配位置。
- `main.py:358,5550-5642` 显示服务端 session world clock、Information WebSocket 读取入口，以及入口以 bound actor 调用 `read_as` 的位置。当前未发现 Morale/Presence subject-facing transport 调用。
- `event_schema_registry.py:291-339` 解析 schema ref；Information schema 在 `information_event_schema.py` 声明，Pool 和 Place schema ref 在 registry 中映射。Morale Owner 声明见 `fact_type_registry.py:67-84`。
- `morale_refold_runtime.py:94-153` 及 `organization_government_social_platform_runtime.py:115-188` 显示 Morale 生产消费 casualty 位置的 roster 与 LifeState 历史，Organization roster 按 `global_sequence` 折叠 `membership_delegation_recorded@1`。该流没有被证明为 `as_of_tick` faction/role 资格流。
- `test_information_replay_checkpoint.py:111-169` 验证 durable checkpoint + tail 与 full replay 的一致性。它验证 Information 回放消费者，不验证尚未实现的资格状态 reader。

## 仅静态与待输入

FactType 的 Owner、scope、visibility、selector、EventSchema 矩阵、候选排序、错误语义与 B 测试向量见 [`m2-2-read-as-next-batch-contract-20261130.md`](m2-2-read-as-next-batch-contract-20261130.md)。该合同把 Information `report` 与 `report_knowledge` 列为当前唯一正向支持项，并覆盖允许/拒绝、主体隔离、历史 tick、过期资格、持久重开与 checkpoint + tail 的行为约束。

- Morale 正向 `read_as` 仍需 Organization Owner 登记权威资格 Owner/FactType/EventSchema 与生产事实流。需能按 `as_of_tick` 重建 subject、faction/role、资格状态与有效区间，并给出 source stream/revision、连续 revision、transaction receipt 和 checkpoint + tail 边界。现有 delegation/roster 不能替代。
- Presence 正向读取仍需 Facility/Production 提供 breach/impact 的历史有效时点与 source stream/revision，并由 Presence/相关 Owner 明确 passability FactType、subject selector 与历史资格合同。缺少 `event_time` 时结果必须 unknown。
- 当前 Gate 生产参数、未接入的 Morale/Presence reader、资格历史 checkpoint + tail、跨角色/跨阵营正向读取、过期资格正向读取、冻结五组选集、全量 backend、Harness all、部署、实时 Unreal transport 和完整 siege 未验证。

M2-2/U7 仍为部分阻塞。B 可立即重跑以上两组选集并实现依赖已登记权威资格源的后续 reader；在上述 Owner 输入到位前，不得开放 Morale/Presence 正向读取或推断 Gate 数值。

## 本轮 fresh pytest 复核（2026-12-01）

- 在同一 A HEAD `a6f1244de61fb01ec2dd51b0df0fa43737a64236` 使用 Python `3.12.2`、SQLite `3.43.1` 重新执行 Information 7 个冻结节点，结果为 `7 passed, 6 warnings, exit 0`；Morale/Presence unavailable 边界 5 个冻结节点为 `5 passed, 6 warnings, exit 0`。
- 执行前核验 `app.__file__` 为 `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`。`PYTHONPATH` 指向当前 A worktree 的 `backend`，pytest 临时目录、TEMP/TMP、JUnit 和原始日志均位于 `F:\\paralls-verification\\thread-a\\m2-2-read-as-contract-20261201-04\\`。
- 新一轮 pytest 重跑未调用 selection comparator。`selected=7/5 problems=0 improvements=0` 的 comparator 结果来自同一 HEAD 的 `20261201-03` 记录，见前文及对应 raw output。当前复核未运行全量 backend、Harness all、冻结五组选集或生产环境路径。
