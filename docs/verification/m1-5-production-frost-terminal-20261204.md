# M1-5 Production @2 的 Frost 终态写入缺口

## 已验证

源提交 `a9f14bbdc47ca69c985c21ef2f550a4b5694fac4`。使用实际 Production @2 规则包激活、Production 启动入口和 Ecology 来源写入入口。两种 Frost 命令均在 `run.finish_tick` 结算，开始时共享 Process 状态为 active。每次探针使用独立的内存 EventStore。

| Production 入口 | 首次结算 | 精确重试 | 共享 Process 重建 |
|---|---|---|---|
| `settle_frost_due_finish` | committed，仅一条 `gameplay.construction_production.run_finished` | `duplicate_replayed`，原 receipt | `owner_replay_transaction_mismatch` |
| `settle_canonical_frost_due_finish` | committed，仅一条 `gameplay.construction_production.run_finished` | `duplicate_replayed`，原 receipt | `owner_replay_transaction_mismatch` |

从 A worktree 根执行 `D:/Temp/paralls-g0-py312/Scripts/python.exe F:/pv/ta/prod-frost-src01/probe.py`，`PYTHONPATH` 为本 worktree 的 backend 与测试夹具目录。Python 3.12.2、SQLite 3.43.1、`app.__file__` 位于该 worktree。探针预期并复现上述故障，退出 0。复现脚本和原始输出位于 `F:/pv/ta/prod-frost-src01/`。

## 仅静态

- `construction_production_runtime.py:5288` 和 `:5416` 构造各自的 Frost 结算批次，附上 Production projection outbox 后直接调用 EventStore。两条路径的重试校验都要求单条结果事件。
- `construction_production_runtime.py:6083` 的 `_append_run_batch` 是现有 @2 原子生命周期接线。该路径调用 `production_process_runtime.py:76` 的 batch adapter，后者重建批次时需要显式保留 Frost 的 outbox。应同时保持结果事件 ID、读取和 pin 的 revision，以及 source propagation。
- `production_process_runtime.py:148` 的重建按已提交的 @2 start 找到运行，同一运行的 finish 必须带完整终态向量。`settle_recipe_production_finish` 已通过正常接线，作为正向对照。
- `semantic_authority.py:1133` 和 `:1291` 也能构造同名结果事件。是否能选中已启用 @2 的运行尚未用实际入口验证。另有 Inventory、world obligations、投影器和 Harness 消费这个结果事件，合入前须检查事件计数及 receipt 向量使用方。搜索命令为 `rg -n 'gameplay\.construction_production\.run_finished' backend/app scripts --glob '*.py'`。

## 待裁定

按 AUTONOMY §二和 §四升级，探针需要改领域 writer。建议将两条 Frost 路径接入现有 Production @2 append/replay，单批提交原结果、`process_step_done` 和 `process_completed`，保留现有 outbox。历史 @1 继续使用原单事件回执。在决定如何处理已经持久化的 @2 单事件 Frost 终态前，应先核实是否存在此类实际存档。将这两条路径放行后，需要验证 @1 兼容、@2 SQLite 重开和 checkpoint + tail、Graph、读取 revision 和重复提交零写入。共享 semantic writer 另行确认适用性与边界。

本次只有复现与静态审计。修复、持久重开、选择集和完整验收均未执行。
