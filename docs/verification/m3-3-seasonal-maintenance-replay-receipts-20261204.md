# M3-3 seasonal Ecology maintenance replay receipt validation

日期：2026-12-04
代码提交：`b06d44adfe9adbda01a313156a150a3a19a0c658`

## 缺陷与修复

`ConstructionProductionAuthority.settle_canonical_seasonal_maintenance` 原重复提交路径只核对目标事件与季节传播 payload 的部分字段，然后直接返回幂等结果。伪造 `resulting_stream_revisions` 时仍报告 committed。现先调用共享 `replay_duplicate` 核对幂等记录、事务、事件向量和完整结果 revision map，再执行原有 command、causation、correlation、run、obligation 与 Ecology process source 检查。回执错误维持 `idempotency_key_reused`，来源合同和持久事件结构不变。

TDD RED 原始输出：`F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-red-20261204-01/red.log`。精确提交的环境记录在 `F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-20261204-02/environment.log`，Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向 A 工作树 `backend`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_infra_ecology_process_lifecycle.py
```

原始结果：`11 passed, 2 warnings in 0.30s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-20261204-02/focused.log`。

冻结比较器 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 在精确提交的结果：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-seasonal-maintenance-replay.json` | 3 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

比较原始输出位于 `F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-20261204-02/`。

## 回退与未覆盖

代码和测试可用 `git revert b06d44adfe9adbda01a313156a150a3a19a0c658` 独立回退。没有改变持久事件合同或存储核心。

本单元未运行全量 backend、全部登记选择集、Harness all、其它损坏回执字段或 durable reopen。最近记录的全量 backend 在早前代码 tip 失败，参见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复只关闭一条 M3-3 回放路径，M3-3 整体仍进行中。
