# M3-3 reinforced mill decommission replay receipt validation

日期：2026-12-04
代码提交：`f2ed3118e0de555200a50e48186eb5b728bd9fee`

## 缺陷与修复

`ConstructionProductionAuthority.decommission_reinforced_mill` 的重复提交分支仅比较事件类型、设施和来源事件引用、causation 与 correlation，未验证持久事务和完整结果回执。损坏 `resulting_stream_revisions` 时，原实现仍返回 `committed=True`。修复使用共享 `replay_duplicate` 校验幂等记录、事务、事件向量和结果 revision map，再执行已有事件字段校验。错误仍映射到 `idempotency_key_reused`，不改变 decommission 生命周期合同、持久事件或正常提交行为。

TDD RED 输出：`F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-red-20261204-01/red.log`。精确提交环境记录在 `F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-20261204-02/environment.log`，Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向 A 工作树的 `backend`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_infra_construction_mill_decommission.py
```

原始结果：`15 passed, 2 warnings in 0.34s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-20261204-02/focused.log`。

`docs/verification/absorb-main-3bf3418e/compare_selection.py` 比较结果：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-mill-decommission-replay.json` | 2 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

所有比较输出位于 `F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-20261204-02/`。

## 回退与未覆盖

代码和回归测试可用 `git revert f2ed3118e0de555200a50e48186eb5b728bd9fee` 独立回退。该提交没有改事件 schema 或存储核心。

本单元未运行全量 backend、全部登记选择集、Harness all、其它损坏回执字段或 durable reopen。最近已记录全量 backend 在较早代码 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。本提交仅关闭一个 M3-3 重放分支，M3-3 整体仍进行中。
