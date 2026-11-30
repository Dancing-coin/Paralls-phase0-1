# M2-2 `read_as` 合同当前 A-tip 复验（2026-11-30）

## 基线与命令

- A worktree：`F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- 分支：`thread-a/ownership-bond-followup-20261121`
- 验证前后 HEAD：`53e25d53b9fcde3ddd9d580587bc6792349c5bd9`
- Python：`3.12.2`；SQLite：`3.43.1`
- `app.__file__`：`F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- 临时目录与原始输出均写入 `F:/paralls-verification/thread-a/m2-2-read-as-contract-final-20261130-01/`。运行前设置 `PYTHONPATH` 为当前 A worktree 的 `backend/`，`TEMP` 和 `TMP` 均指向该 F 盘目录。
- 已确认相对 Information 选择集代码基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe`，当前 `backend/` 与 `packs/` 无差异。

使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 分别执行：

```powershell
& D:\Temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 `
  --selection docs/verification/selection/m2-2-information-recipient-read-contract.json `
  --output F:\paralls-verification\thread-a\m2-2-read-as-contract-final-20261130-01\information-selection

& D:\Temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 `
  --selection docs/verification/selection/m2-2-read-as-next-batch.json `
  --output F:\paralls-verification\thread-a\m2-2-read-as-contract-final-20261130-01\boundary-selection
```

## 结果

| 选择集 | selected | problems | improvements | 定向 pytest | 结论 |
|---|---:|---:|---:|---|---|
| Information recipient-private 合同 | 7 | 0 | 0 | 7 passed, 6 warnings, exit 0 | 已验证 |
| Morale/Presence unavailable 边界 | 5 | 0 | 0 | 5 passed, 6 warnings, exit 0 | 已验证 |

Information 选择集覆盖 report/report_knowledge 的 recipient 隔离、历史 delivery/knowledge tick、撤销、session binding、服务端 authoritative clock 与 checkpoint + tail replay。边界集确认当前 Morale 与 Presence reader 仍 unavailable，并保留 Morale Pool/refold 及 Information replay 基线。边界结果不表示 Morale 或 Presence 正向 `read_as` 已实现。

环境、两组原始日志、比较结果 JSON、逐项输出与本次源码扫描位于：

`F:/paralls-verification/thread-a/m2-2-read-as-contract-final-20261130-01/`

## 源码调用证据

`source-scan.log` 是本次在 A worktree 重新生成的限定 `rg` 与 Python AST 输出。它确认 `GameplayReadAs` 的生产 reader map 当前只登记 Information；Information report 和 knowledge reader、两个 WebSocket 读取入口、session world clock、Morale refold 与 Organization roster 查询的定义和调用点均可由对应行号复核。扫描同时确认 Morale Pool/refold 与 Facility/Presence 是生产者和回放参与者，但没有 Morale/Presence subject-facing `read_as` reader。扫描范围限于列出的 gameplay runtime、assembly、transport 和测试文件，不构成全仓库消费者普查。

## 已验证、静态与未覆盖

- **已验证**：上述两组选择集、Python/SQLite 版本、当前 worktree import 路径，以及运行前后 HEAD 一致。
- **仅静态**：FactType Owner/scope/visibility/selector/EventSchema 矩阵；Organization 当前 delegation 与 global-sequence roster 不能提供 `as_of_tick` faction/role qualification 的边界；生产者、reader、replay participant 与未覆盖调用方分类。
- **待域 Owner 输入**：Morale 正向 reader 仍需 Organization 登记可按 `as_of_tick` 重建的权威资格流，并给出资格状态、有效 tick 区间、source stream/revision、Owner receipt 与 checkpoint + tail 恢复合同。Presence 仍需 Facility/Production 提供可历史重建的 breach/impact 有效时间与 source revision，并由 Presence 确认 passability 输入语义。不得把当前 roster 或无时间事件解释成历史资格/状态。
- **未运行**：Ownership/Modifier/Equipment/Inventory/shared-replay 冻结五组选集、全量 backend、Harness all、生产 Gate 参数验证、部署、实时 Unreal transport 和完整 siege。

M2-2/U7 保持阻塞。该复验只固定 B 可直接复跑的 Information 正向批次与 Morale/Presence 拒绝边界。

## A-tip 复验增补（2026-11-30，独立运行）

- 验证前后 HEAD：`8db0c3cab52d2ea57716f110edb30821617eded1`。Python `3.12.2`、SQLite `3.43.1`；`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。相对选择集基线的 `backend/` 与 `packs/` 差异为 0。
- Information 选择集 `selected=7 problems=0 improvements=0`，定向 pytest `7 passed, 6 warnings, exit 0`。Morale/Presence unavailable 边界选择集 `selected=5 problems=0 improvements=0`，定向 pytest `5 passed, 6 warnings, exit 0`。
- 本次选择集比较器及 pytest 命令、参数、逐项结果与原始输出保存在 `F:/paralls-verification/thread-a/m2-2-read-as-next-batch-current-tip-20261130-01/`。源码扫描记录为其中的 `rg-scan.log` 与 `ast-scan.log`，范围限于 A worktree 的 gameplay 源码、测试与规则包。
- 已验证：当前 Information recipient-private 两个 FactType 的读取、session binding、服务端 authoritative clock、历史 delivery/knowledge 与 checkpoint + tail replay；Morale/Presence 当前 unavailable reader 的零写入边界。
- 仅静态：Owner/scope/visibility/selector/EventSchema 矩阵；所列生产者、读取方、回放参与者与未覆盖调用方；Organization delegation/roster 不能证明任意 `as_of_tick` faction/role 资格的边界。扫描不覆盖外部文档消费者、动态装配、Unreal 客户端或完整 siege。
- 待输入：Organization Owner 登记的历史资格事实流与状态/有效 tick/source revision/receipt/checkpoint-tail 合同；Facility/Production 的历史 breach/impact 时间与 source revision；Presence Owner 的 passability 与主体资格合同。生产 Gate 数值未配置。
- 未运行：冻结五组选集、全量 backend、Harness all、部署、真实 Unreal transport、完整 siege。M2-2/U7 仍阻塞。此结果只描述本次 A-tip，不替代或回写此前 HEAD 的结果。
