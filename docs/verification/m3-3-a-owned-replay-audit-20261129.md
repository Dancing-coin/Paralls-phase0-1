# M3-3 A-owned replay path audit

日期：2026-11-29`r`n线程：A`r`n工作树：`F:/codex-temp/paralls-v2-thread-a-bond-20261121``r`n提交基线：`afe0204e``r`n
## 结论

本次审计覆盖 A 当前负责或已明确接线的 replay 读取路径。已检查的 A-owned 路径均使用共享 `replay_duplicate` 校验持久 transaction receipt 和 committed event vector，再进行域语义判断。审计没有发现需要在 A 边界内继续修改的手工 duplicate-success 路径。

这是一份静态审计与现有回归证据汇总。它不关闭仓库范围的 M3-3，也不证明生产 Gate、部署、Unreal transport 或完整 siege 已验证。

## 审计范围与结果

| 文件 | 观察到的路径 | 结果 | 证据 |
|---|---|---|---|
| `backend/app/gameplay/owner_runtime_base.py` | `replay_duplicate` 共享实现 | 通过 | 对 transaction、事件数量、事件存在性和结果摘要执行统一校验 |
| `backend/app/gameplay/credential_runtime.py` | Credential duplicate/replay | 通过 | 调用 `replay_duplicate`，保留 v1/v3 读取兼容 |
| `backend/app/gameplay/ownership_runtime.py` | Ownership/Bond duplicate/replay | 通过 | 新旧 ownership 路径均在域语义检查前验证 durable receipt |
| `backend/app/gameplay/land_right_runtime.py` | LandRight duplicate/replay | 通过 | 读取方通过共享 helper 校验 receipt |
| `backend/app/gameplay/pool_runtime.py` | Pool/Morale duplicate/replay | 通过 | casualty/refold 路径使用共享 helper |
| `backend/app/gameplay/information_runtime.py` | report delivery、knowledge read-chain | 通过 | 报告来源和收件人知识读取均拒绝损坏 receipt |
| `backend/app/gameplay/place_passability_runtime.py` | Place state/source replay | 通过 | Place 状态、Facility source 和 Presence source 均校验完整 receipt |
| `backend/app/gameplay/siege_physical_input_runtime.py` | Gate impact、Facility source、Presence input | 通过 | v1/v2 source receipt 和 obligation rebuild 均走共享 helper |
| `backend/app/gameplay/canonical_combat_authority.py` | Combat faction、Threat、Encounter | 通过 | 当前回归已覆盖损坏 digest、缺失 event 和计数不一致 |
| `backend/app/gameplay/organization_government_runtime.py` | Organization replay entries | 通过（已审计路径） | 已修复或验证的 marker、batch、settlement、promotion、activity 和 weather paths 使用共享 helper |
| `backend/app/gameplay/soul_life_sources.py` | LifeState source reader | 静态及专项回归已覆盖 | 当前文件不属于 A/B 明确独占边界，现有修复通过既有提交保留 |

## 剩余直接读取与归属

审计日志仍可见 `get_by_idempotency` 的直接调用。它们不自动等同于缺陷，需按文件边界处理。

| 路径 | 当前归属 | 本轮处理 |
|---|---|---|
| `backend/app/gameplay/contract_runtime.py` | B-owned | 未修改，转交 B 继续审计 |
| `backend/app/gameplay/economy_runtime.py` | 共同边界 | 未修改，禁止在线程 A 自行改动 |
| `backend/app/gameplay/inventory_runtime.py` | 共同边界 | 未修改，禁止在线程 A 自行改动 |
| `backend/app/gameplay/event_store.py`、`models.py` | 存储核心/共同禁区 | 未修改 |
| 未分配的第四波 runtime | 归属未定 | 未修改，需先登记归属 |

## 验证证据

- 原始静态审计输出：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-audit-20261129.log`。当前 tip 重跑输出：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-audit-20261129-rerun.log`。
- A-owned 近期专项回归已记录于各单元证据文件。Threat/Encounter 当前专项为 `41 passed, 10883 deselected, 6 warnings`。冻结 Ownership、Modifier、Equipment、Inventory、shared-replay 选择分别为 `24/12/87/56/990`，均为 `problems=0 improvements=0`。
- Python：`3.12.2`。SQLite：`3.43.1`。导入路径应指向当前 A worktree 的 `backend/app`。
- 全量 backend 未作为本审计的通过依据。当前全量仍有既有失败，不能写成通过。

## 状态

- M3-3：进行中。A-owned 已审计路径达到静态收口，仓库范围仍受 B-owned、共同边界和未分配路径限制。
- M6-5：进行中。生产 Gate 数值、部署目标、实时 Unreal transport、完整 siege 仍未验证。
- `integration` 和 `main`：本轮未修改。
