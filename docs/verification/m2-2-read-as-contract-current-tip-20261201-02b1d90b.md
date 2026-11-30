# M2-2 `read_as` 当前 A-tip 合同复验（2026-12-01）

## 基线与环境

- 分支 `thread-a/ownership-bond-followup-20261121`，复验代码基线 HEAD `02b1d90b4ed38353188f7f5e0d29029072e9b901`，复验前与 A 远端分支一致。
- Python `3.12.2`：`F:\codex-temp\thread-a-python312\Scripts\python.exe`；SQLite `3.43.1`。`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- 原始输出目录 `F:\paralls-verification\thread-a\m2-2-read-as-contract-20261201-06\`，包含环境、选择集比较器日志、pytest 输出、限定范围 `rg`/AST 扫描与退出码。验证产物均在 F 盘。
- 工作区既有未跟踪 `Godot/`，本轮未读取、修改或纳入交付。代码和 `packs/` 未修改。

## B 可执行合同

当前唯一已验证的正向 `read_as` 支持批次仍为 Information Owner 的两个 recipient-private FactType：

| FactType | Owner | scope | visibility / selector | EventSchema |
|---|---|---|---|---|
| `fact:information:siege:report` | Information | `{report_ref}` | `private`, `channel=report`, `permanent`；selector `recipient_of(subject)`，主体取自可信 session binding | `gameplay.information.siege_report_published@1`，v1 |
| `fact:information:siege:report_knowledge` | Information | `{report_event_id}` | `private`, `channel=report`, `permanent`；selector `recipient_of(subject)`，主体取自可信 session binding | `gameplay.information.knowledge_updated@1`，v1 |

完整可执行矩阵、候选筛选、拒绝与 unknown 结果码、历史时点与 replay 语义、最小测试向量和接线合同见 `m2-2-read-as-next-batch-contract-20261130.md`。本次复验沿用已登记选择集：`m2-2-information-recipient-read-contract.json`（7 节点）和 `m2-2-read-as-next-batch.json`（5 节点）。

Morale `fact:unit:garrison-east:morale` 的 Owner 为 Native Morale，scope `{organization_ref, role_ref}`，faction selector `faction:zhaoling-garrison`，schema `gameplay.pool@1`。其正向读取仍阻塞。Organization 尚未提供已登记的权威历史资格流及事件/schema、有效 tick 区间、状态、source stream/revision、连续 revision、receipt 和 checkpoint/tail 恢复合同。现有 `membership_delegation_recorded@1` 与 global-sequence roster 不能充当 `as_of_tick` faction/role 资格来源。

Presence `fact:place:gate-03:passability` 的 Owner 为 Presence，scope `{place_ref}`，faction selector `faction:zhaoling-garrison`，schema `place@v1`。正向读取仍阻塞。Facility/Production 的历史 breach/impact 有效时间和 source revision、Presence 主体资格与 passability 输入合同尚未齐备。缺少历史事件时间时必须保持 unknown，不能用当前通行状态回填历史。不得从 delegation/roster 推断资格，也未推断任何生产 Gate 参数或新增 Owner。

Information 的主体由 session binding 提供，WebSocket 读取入口使用服务端 `_session_world_clock_tick()`。recipient 无对应 report/knowledge 时返回空投影。读取不产生 gameplay 写入。历史 delivery/knowledge 按读取 tick 和持久来源重建；report visibility revocation 当前对任意读取 tick 隐藏该 report，不支持回看撤销前可见性。持久重开与 checkpoint + tail replay 由 Information replay 测试覆盖。未授权主体、非法输入、reader unavailable、资格缺失或未知、资格过期/撤销、历史资格无法唯一重建都应拒绝或 unavailable 且零写入，错误码与当前已实现边界详见完整合同。

## 当前 tip 验证结果

| 检查 | 命令/选择集 | 实际结果 |
|---|---|---|
| Information recipient-private 正向路径 | `compare_selection.py` + `m2-2-information-recipient-read-contract.json` | `selected=7 problems=0 improvements=0`，exit 0 |
| Morale/Presence unavailable 边界 | `compare_selection.py` + `m2-2-read-as-next-batch.json` | `selected=5 problems=0 improvements=0`，exit 0 |
| 两个选择集去重节点的直接 pytest | 从仓库根运行 `python -m pytest -v -p no:cacheprovider --basetemp <F盘临时目录> ...` | `10 passed, 6 warnings in 1.95s`，exit 0 |

Python 环境及导入路径原始输出见 `environment.log`；比较器汇总与退出码见 `information-selection.log`、`unavailable-boundary-selection.log` 及相应 `.exit-code.txt`；直接测试完整输出见 `pytest-retry.log`，退出码为 0。首次 pytest 尝试从 `backend` 工作目录解析仓库根相对节点路径，未收集预期节点；已调整为从仓库根使用同一 A worktree 的 `PYTHONPATH` 重跑。首次输出保存在 `pytest.log`，不作为通过证据。

## 调用方与生产/回放证据

- `rg-current-tip.log` 是当前 A tip 对 `backend/app` 与 `backend/tests` 相关符号的静态扫描。可见 `read_as.py` 的 Information reader map、Information producer/reader、M6-5 装配、session world clock、Organization delegation/roster、Morale refold 和 EventSchema 注册位置。
- `ast-current-tip.log` 限定扫描 `backend/app`、`backend/tests` 的 `GameplayReadAs` 构造、定义和调用。生产调用在 `backend/app/main.py:5582`、`:5630`；M6-5 构造位置在 `backend/app/gameplay/m6_5_siege_runtime.py:583`。测试调用位于 `test_m6_5_siege_runtime.py`、`test_siege_information_runtime.py`；session context 测试也构造 reader。
- 静态扫描确认 Information report/knowledge writer、recipient reader 与 checkpoint + tail replay 测试存在。Morale casualty refold 写 Pool，Organization delegation/roster 可按 global sequence 读取，但没有证明历史 faction/role 资格 reader。Presence breach/impact 与 passability 写入路径存在，当前没有主体 `GameplayReadAs` reader。
- `rg`/AST 是限定范围源码证据，不覆盖外部文档仓库、Unreal 客户端、动态插件或完整 siege。生产者/读取方之外的其他动态消费者仍未核实。

## 状态与未覆盖

- **已验证**：两个 Information recipient-private FactType 的主体隔离、session binding、authoritative clock、历史 delivery/knowledge、持久 replay 选择集；Morale/Presence 当前 `reader_unavailable` 边界。比较器为 `7/0/0` 和 `5/0/0`，合并去重 pytest 为 `10 passed`。
- **仅静态**：FactType/Owner/scope/visibility/selector/EventSchema 矩阵；生产者、读取方、回放参与者及未覆盖调用方的限定扫描；Organization 当前 delegation/roster 不构成历史资格流的判断。
- **仍待 Owner 输入**：Organization 历史 faction/role 资格事实流；Facility/Production 历史 breach/impact FactType、有效时间和 source revision；Presence passability 与主体资格合同。
- **未验证**：Morale/Presence 正向 reader、跨角色/跨阵营历史资格、过期/撤销资格的正向读取、资格 reader checkpoint + tail replay、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege。

M2-2/U7 仍阻塞。该复验没有实现新 reader，也不代表 M2-2 完成、全量回归通过或可合并。
