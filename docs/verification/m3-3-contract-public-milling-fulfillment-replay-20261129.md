# M3-3 公共磨坊履约回执复验

- A 基线 `2ff39d86cc619dee2bf820805b21ee10c70a4e44`。
- B 代码提交 `af68af743633e8bdd28ecc81da755215da462bd5`，交接 H-B-011，回应 H-A-194。
- Python 3.12.2，SQLite 3.43.1。每次 pytest 前从 F 盘验证 worktree 根目录设置 `PYTHONPATH` 并核验 `app.__file__`。解释器沿用 `D:\Temp\paralls-g0-py312\Scripts\python.exe`，本轮测试临时路径和原始证据在 F 盘。

## 回执合同

`backend/app/gameplay/contract_runtime.py:829` 在返回 `duplicate_replayed` 前调用共享 `replay_duplicate`，核对原事务、两条有序事件引用、事件类型、全局序号和返回的流版本。随后用已提交完成事件上的请求摘要核对本次履约意图。正常重试返回原回执，变更意图仍报 `public_milling_fulfillment_idempotency_key_reused`。

`backend/tests/test_inf2al_public_milling_session.py:155` 覆盖第二条事件缺失和误指现有事件，分别得到 `public_milling_fulfillment_replay_event_missing` 和 `public_milling_fulfillment_replay_transaction_mismatch`。两例均比较拒绝前后的完整快照。该修复限于公共磨坊履约回执，事件类型、schema 和写入合同沿用原定义。

## 验证

原始输出目录为 `F:/paralls-verification/thread-b/contract-r2-20261129-01/`。

| 检查 | 结果 | 日志 |
| --- | --- | --- |
| 原实现加新回归 | 2 failed，均因受损回执仍返回 `duplicate_replayed` | `red.log` |
| Contract、公共磨坊下游与相邻合同路径定向测试 | 49 passed，2 warnings，退出 0 | `focused.log` |
| 本单元登记选集 | selected=3 problems=0 improvements=0 | `contract.log` |
| 冻结五组选集 | Ownership 24、Modifier 12、Equipment 87、Inventory 56、shared-replay 990，各组均为 problems=0、improvements=0 | `ownership.log`、`modifier.log`、`equipment.log`、`inventory.log`、`shared-replay.log` |
| 独立 SQLite 重开探针 | 正常回执重放成功。更换第二个持久事件引用后，重试返回缺失错误，完整快照一致 | `durable-reopen.log` |

SQLite 探针首轮将压缩存储的结果当成普通 JSON 交给 `json_set`，在构造夹具时失败。修正后把模型序列化结果作为 SQLite 参数写入隔离数据库，再重开验证。首轮日志保留在 `durable-reopen-first.log`。

全量 backend 和 Harness all 本轮未运行。M3-3 仍在推进，本切片待门禁。
