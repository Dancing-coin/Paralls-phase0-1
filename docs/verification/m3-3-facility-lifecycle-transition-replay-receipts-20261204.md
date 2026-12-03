# M3-3 facility lifecycle transition replay receipt validation

日期：2026-12-04
代码提交：`27613be4a864b3bd165ef1984666ecf0be2a588a`

## 缺陷与修复

`ConstructionProductionAuthority.settle_facility_lifecycle_transition` 重复提交分支原来只匹配一个事件的 `family_ref`、causation 和 correlation，未核对事务、持久化事件向量或结果 revision map。伪造 `resulting_stream_revisions` 时仍返回 `committed=True`。现改为先调用共享 `replay_duplicate` 校验持久回执，再保留原有 family、causation、correlation 约束。无效回执继续返回 `idempotency_key_reused`。生命周期合同与正常事件语义没有改变。

TDD RED 原始输出：`F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-red-20261204-01/red.log`。精确提交验证环境记录于 `F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-20261204-02/environment.log`，Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向 A 工作树 `backend`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_facility_lifecycle_transition_family.py
```

结果：`12 passed, 2 warnings in 0.26s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-20261204-02/focused.log`。

比较器 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 在精确提交上得到以下结果：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-facility-lifecycle-transition-replay.json` | 3 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

原始日志和节点结果位于 `F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-20261204-02/`。

## 回退与未覆盖

代码和测试可通过 `git revert 27613be4a864b3bd165ef1984666ecf0be2a588a` 独立回退。该提交未改持久事件类型、payload 或存储核心。

本单元未运行全量 backend、全部登记选择集、Harness all、其它损坏回执字段或 durable reopen。最近已记录全量 backend 在较早代码 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复只覆盖一个 M3-3 重放分支，M3-3 整体仍在进行。
