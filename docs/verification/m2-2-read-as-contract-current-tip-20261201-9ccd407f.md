# M2-2 `read_as` 合同当前 tip 复验（2026-12-01）

## 基线与环境

- 分支 `thread-a/ownership-bond-followup-20261121`，复验前 HEAD `9ccd407f3d21d73d2354866f61a1fa3e0d57f386`，与 `origin/thread-a/ownership-bond-followup-20261121` 一致。
- Python `3.12.2` 来自 `F:\codex-temp\thread-a-python312\Scripts\python.exe`，SQLite `3.43.1`。测试前 `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- `TMP`、`TEMP`、比较器结果、pytest 输出均在 `F:\paralls-verification\thread-a\m2-2-current-tip-20261201-05\`。本轮未使用 D 盘 Python 环境。
- 当前 tip 相对先前 M2-2 AST 扫描 tip `ffce84c5b36775caad27dc93590406fd8a406473` 的 `backend/` 与 `packs/` 差异为空，因此该 AST 扫描覆盖的 M2-2 源文件未变化。当前 tip 的定向 `rg` 扫描重新执行。

## 已验证

| 检查 | 命令/选择集 | 原始结果 |
|---|---|---|
| Information recipient-private 路径 | `compare_selection.py` + `m2-2-information-recipient-read-contract.json` | `selected=7 problems=0 improvements=0`，exit 0 |
| Morale/Presence unavailable 边界 | `compare_selection.py` + `m2-2-read-as-next-batch.json` | `selected=5 problems=0 improvements=0`，exit 0 |
| 两组去重定向测试 | 从两个选择集读取唯一 pytest 节点，`python -m pytest -v -p no:cacheprovider` | `10 passed, 6 warnings in 1.84s`，exit 0 |

## 静态证据与合同状态

- 当前 tip `rg` 输出：`F:\paralls-verification\thread-a\m2-2-current-tip-20261201-05\rg-current-tip.log`。它确认 `GameplayReadAs` reader map、Information report/knowledge reader、M6-5 装配、session world clock、Organization delegation/roster、Morale refold、EventSchema 和 checkpoint-tail 测试的位置。
- M2-2 AST 定义/调用扫描：`F:\paralls-verification\thread-a\m2-2-read-as-contract-current-tip-ffce84c5-20261201-03\ast-current-tip.log`。由于上述扫描范围的 `backend/` 与 `packs/` 文件在 `ffce84c5` 后无变化，该 AST 结果仍适用于当前 tip。扫描范围仅为 `backend/app`、`backend/tests` 的相关静态符号，不覆盖外部文档、Unreal 客户端、动态插件及完整 siege。
- 完整可执行合同、FactType 矩阵、Owner/scope/visibility/selector/EventSchema、资格重建门槛、结果码、历史/跨主体/replay 向量及 B 的验证入口见 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。
- 选择集比较器输出、逐节点结果、pytest 原始输出和环境记录位于 `F:\paralls-verification\thread-a\m2-2-current-tip-20261201-05\`。

## 当前结论

- **已验证**：Information `fact:information:siege:report` 与 `fact:information:siege:report_knowledge` recipient-private 读取、绑定主体与 authoritative clock、历史 delivery/knowledge、持久 checkpoint + tail replay；Morale/Presence 当前 reader-unavailable 边界。
- **仅静态**：Owner 与 FactType 声明矩阵、生产者/读取方/回放参与者及未覆盖调用方盘点、Organization delegation/roster 不构成历史 faction/role 资格流的判断。
- **仍待 Owner 输入**：Organization 登记并提供可按 `as_of_tick` 重建的历史 faction/role 资格流、事件/schema、有效区间、source stream/revision、receipt 和 checkpoint/tail 合同；Facility/Production 的历史 breach/impact FactType、schema、payload、有效时间及 source revision；Presence passability 与主体资格合同。
- **未运行**：冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege。没有验证 Morale/Presence 正向 reader 或跨角色/跨阵营/过期资格的正向读取。

因此本合同仍只给 Information 两个 FactType 开放正向验收，Morale/Presence 保持阻塞，M2-2/U7 未完成。本次未改 runtime、FactType registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。
