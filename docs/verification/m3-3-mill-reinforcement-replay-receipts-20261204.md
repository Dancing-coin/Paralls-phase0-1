# M3-3 package-declared mill reinforcement replay receipt validation

日期：2026-12-04
代码提交：`1c981c30476f1c597f437662c95d45b7aad721db`

## 缺陷与修复

`ConstructionProductionAuthority.reinforce_mill_from_package` 的重复提交分支原来只比较首个事件的部分 payload、causation 和 correlation，然后返回幂等结果。损坏 `resulting_stream_revisions` 时，原实现仍报告 `committed=True`。现在该分支先通过共享 `replay_duplicate` 校验幂等记录、事务、事件向量与结果 revision map，再执行既有事件检查。损坏回执返回已有 `idempotency_key_reused` 错误。有效重复提交、mill reinforcement 规则和持久事件合同保持不变。

TDD RED 复现输出：`F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-red-20261204-01/red.log`。它显示伪造 revision map 仍被报告为 committed。精确提交验证环境：Python `3.12.2`，SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向 A 工作树 `backend`。环境日志：`F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-20261204-02/environment.log`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_infra_construction_mill_reinforcement.py
```

原始结果：`15 passed, 2 warnings in 0.25s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-20261204-02/focused.log`。

比较器使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py`，结果如下：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-mill-reinforcement-replay.json` | 2 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

所有比较日志和节点结果位于 `F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-20261204-02/`。

## 回退与未覆盖

代码和回归测试可用 `git revert 1c981c30476f1c597f437662c95d45b7aad721db` 独立回退。该提交未修改事件结构或存储核心。

本单元未运行全量 backend、全部登记选择集、Harness all、其它损坏回执字段或 durable reopen。最新已记录全量 backend 在较早代码 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复只关闭一个 M3-3 重放分支，M3-3 整体仍进行中。
