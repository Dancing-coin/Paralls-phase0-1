# M2-2 `read_as` 当前 A-tip 复验（2026-12-01）

## 基线与执行环境

- 分支 `thread-a/ownership-bond-followup-20261121`，被测代码 HEAD `ffce84c5b36775caad27dc93590406fd8a406473`。
- Python `3.12.2`，SQLite `3.43.1`。`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`，`PYTHONPATH` 指向该 A worktree 的 `backend`。
- Python 环境、pytest 临时目录、比较器输出和原始日志均在 F 盘。原始记录目录为 `F:\paralls-verification\thread-a\m2-2-read-as-contract-current-tip-ffce84c5-20261201-03\`。
- 工作树已有未跟踪 `Godot/`，本轮保留。复验后代码文件无改动。当前 tip 相对 `a6f1244de61fb01ec2dd51b0df0fa43737a64236` 的 `backend/` 与 `packs/` 差异为零，因此此前合同中的代码行和 AST 证据仍适用于此 tip。本轮重新运行了 `rg` 和限定 AST 扫描。

## 已验证

| 范围 | 执行 | 实际结果 |
|---|---|---|
| Information recipient-private `read_as` | `m2-2-information-recipient-read-contract.json`，7 节点冻结选择集比较 | `selected=7 problems=0 improvements=0`，exit 0 |
| Morale/Presence 当前 unavailable 边界 | `m2-2-read-as-next-batch.json`，5 节点冻结选择集比较 | `selected=5 problems=0 improvements=0`，exit 0 |
| 两组选择集去重后的定向测试 | 两个 JSON 的全部唯一节点，直接 `python -m pytest -p no:cacheprovider --basetemp <F盘目录> -q ...` | `10 passed, 6 warnings in 1.80s`，exit 0 |

环境、比较器标准输出、逐节点 `results.json`、pytest 汇总和退出码保存在原始记录目录。选择集与调用图证据如下：

- Information 选择集：`docs/verification/selection/m2-2-information-recipient-read-contract.json`。
- Morale/Presence 边界选择集：`docs/verification/selection/m2-2-read-as-next-batch.json`。
- 详细 FactType 合同、状态/错误结果矩阵、历史资格来源门槛、跨主体/历史时点/过期资格/replay 测试向量及生产接线说明：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。
- 当前 tip 的 `rg-current-tip.log` 和 `ast-current-tip.log` 在原始记录目录。扫描范围限定为 `backend/app` 和 `backend/tests` 的相关 Information、Morale、Presence、session clock、EventSchema 与 replay 符号，不覆盖外部文档、Unreal 客户端、动态插件和完整 siege。

## 静态调用关系

- `GameplayReadAs` 当前正向 reader map 只包含 Information 的 report 与 report knowledge。`read_as.py` 对 Morale/Presence 返回 `read_as_fact_type_reader_unavailable`。selector 声明不受支持时存在 `read_as_qualification_unavailable` 错误码，但没有通用历史资格重建 reader。
- Information 的生产与消费由 `InformationAuthority.publish_siege_report`、`read_report_for_recipient`、`read_knowledge_for_recipient` 和 `update_knowledge` 提供。事件为 `gameplay.information.siege_report_published@1` 与 `gameplay.information.knowledge_updated@1`，装配位于 M6-5；WebSocket 入口通过 session binding 获取 bound actor 和服务端 `_session_world_clock_tick()`。
- `fact:information:siege:report` 与 `fact:information:siege:report_knowledge` 是本轮唯一已验证的正向 FactType。Owner 为 Information，recipient-private scope/visibility 与 selector、schema 映射见上述完整合同。两个选择集覆盖主体隔离、历史 delivery/knowledge、撤销、session binding、服务端时间、持久重开和 checkpoint + tail。
- Information 的 `test_information_checkpoint_tail_replay_matches_durable_full_replay` 验证 checkpoint + tail 重建与完整 durable replay 一致。该 replay 结果不证明尚不存在的 Morale/Presence qualification reader。
- Morale casualty refold 消费 roster 和 LifeState 历史并写入 Pool。Organization 当前 `membership_delegation_recorded@1` 与 `organization_garrison_roster_at` 按 global sequence 折叠 roster。该流没有被证明包含可按 `as_of_tick` 重建的角色/阵营资格及有效时间区间。
- Presence 的 Facility/impact 与 passability 生产路径存在，但当前没有 subject-facing `GameplayReadAs` reader，也没有可用的历史资格 reader。有效时间缺失时必须保持 unknown。

## B 可直接执行的后续合同

本轮复验把 Information 两个 FactType 固定为现有正向合同基线。B 可直接运行上述两个选择集，复现 recipient-private 读取和 Morale/Presence unavailable 边界。选择集节点清单是本批最小已验证向量，尚未覆盖未来新增的正向资格 reader。

Morale 正向读取仍需 Organization Owner 登记并提供权威历史资格事实流及 EventSchema。该流须能按 `as_of_tick` 重建 subject、faction/role、资格状态、有效 tick 区间、source stream/revision、连续 revision、可验证 receipt 与 checkpoint/tail 边界。已有 delegation/roster 不满足此合同，不能推导资格。

Presence 正向读取仍需 Facility/Production 明确历史 breach/impact 有效时间、FactType、payload、source stream/revision，并由相关 Owner 明确 passability 与主体资格合同。缺失事件时间时结果必须 unknown。不可从当前 passability 值反推历史状态。

## 未覆盖与状态

- **已验证**：Information 两个 recipient-private FactType 的读取、会话绑定、authoritative clock、历史 delivery/knowledge、durable checkpoint + tail；Morale/Presence 当前 reader-unavailable 边界。对应本轮选择集为 `selected=7/5, problems=0, improvements=0`，唯一节点直接测试 `10 passed`。
- **仅静态**：Owner/FactType/scope/visibility/selector/EventSchema 矩阵；生产者、读取方、replay 参与者与未覆盖调用方盘点；Organization delegation/roster 对历史资格的限制。
- **仍待 Owner 输入**：Organization 历史 faction/role 资格事实流；Facility/Production 历史 breach/impact 时间和 source revision；Presence passability 与主体资格合同。
- **未运行**：冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege。没有验证 Morale/Presence 正向 reader、跨角色/跨阵营资格或过期资格的正向读取。

M2-2/U7 仍部分阻塞。本文件是 `ffce84c5` 当前 tip 的合同复验和调用关系证据，不代表 M2-2/U7 完成或全量回归通过。未修改 runtime、registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或既有 `Godot/`。
