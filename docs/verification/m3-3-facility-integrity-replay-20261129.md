# M3-3 Facility integrity replay receipt validation

日期：2026-11-29  
线程：A  
工作树：`F:/codex-temp/paralls-v2-thread-a-bond-20261121`  
基线：`7503a481db3f155623da8fd513ed0b8ef9e6607a`  
Python：`3.12.2`，SQLite：`3.43.1`  
`app.__file__`：`F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`

## 变更

`FacilityIntegrityAuthority.apply_signed_impact` 只用 `get_idempotency_record` 判断是否需要做新命令的 revision 预检。已提交命令交由 `PoolAuthorityService.adjust` 的共享 `replay_duplicate` 完成持久 receipt、transaction 和 committed event vector 校验。这样保留 stale revision 的既有 `facility_impact_revision_conflict` 语义，也拒绝损坏 Pool receipt 并保持零写入。

新增回归测试 `test_facility_retry_rejects_corrupt_pool_receipt_without_writing`，篡改 `resulting_stream_revisions` 后重试得到 `pool_replay_transaction_mismatch`，存储快照不变。

## 已验证

命令在当前 A worktree 根目录执行，并设置 `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`。

| 验证 | 原始结果 |
|---|---|
| `D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q backend/tests/test_siege_physical_input_runtime.py backend/tests/test_facility_gate_layered_runtime.py` | `41 passed, 6 warnings` |
| `compare_selection.py --selection ownership.json` | `selected=24 problems=0 improvements=0` |
| `compare_selection.py --selection modifier.json` | `selected=12 problems=0 improvements=0` |
| `compare_selection.py --selection equipment.json` | `selected=87 problems=0 improvements=0` |
| `compare_selection.py --selection inventory.json` | `selected=56 problems=0 improvements=0` |
| `compare_selection.py --selection shared-replay.json` | `selected=990 problems=0 improvements=0` |

选择集原始输出位于 `F:/paralls-verification/thread-a/m3-3-facility-integrity-replay-20261129-01/`。本轮没有运行全量 backend。

## 仅静态

- 该路径属于 A 已接线的 Facility/Presence input 路径。
- 仍存在的直接 `get_by_idempotency` 路径位于 B-owned、共同边界、存储核心或未分配 runtime，本次未修改。

## 未覆盖与状态

- M3-3 仓库范围收口仍依赖 B-owned、共同边界及未分配路径。
- 生产 Gate 数值、部署目标、实时 Unreal transport、完整 siege 和全量 backend 未验证。
- 本证据不表示 M3-3、M6-5 或 Architecture v2 已完成。
