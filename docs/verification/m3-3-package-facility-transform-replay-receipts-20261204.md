# M3-3 package-declared facility transform replay receipt validation

日期：2026-12-04
代码提交：`2b1524d006888287e7aa5967825f0053c5794c5a`

## 缺陷与修复

`ConstructionProductionAuthority.transform_facility_from_package` 的重复提交分支原来只比较首个事件的部分 payload、causation 和 correlation，然后直接返回幂等结果。它没有验证持久事务和完整结果回执。损坏 `resulting_stream_revisions` 时，原实现仍报告 `committed=True`。现在该路径先通过共享 `replay_duplicate` 校验记录、事务、事件向量和结果 revision map，再执行原有事件字段检查。无效回执返回既有 `idempotency_key_reused` 错误。普通事件结构、转换规则和有效重复提交行为未改。

TDD RED 原始输出：`F:/paralls-verification/thread-a/m3-3-facility-package-transform-replay-red-20261204-01/red.log`。它显示损坏 revision map 仍返回 committed。精确提交上的验证环境记录在 `F:/paralls-verification/thread-a/m3-3-package-facility-transform-replay-20261204-01/environment.log`，Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向该工作树 `backend`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_infra_construction_facility_package_transform.py
```

结果：`15 passed, 2 warnings in 0.27s`，退出码 0。原始日志：`F:/paralls-verification/thread-a/m3-3-package-facility-transform-replay-20261204-01/focused.log`。

比较器使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py`，以提交 `2b1524d006888287e7aa5967825f0053c5794c5a` 运行。结果如下：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-package-facility-transform-replay.json` | 3 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

比较原始输出：`F:/paralls-verification/thread-a/m3-3-package-facility-transform-replay-20261204-01/`。

## 回退与未覆盖

代码和测试可用 `git revert 2b1524d006888287e7aa5967825f0053c5794c5a` 独立回退。该提交没有修改持久事件结构或存储核心。

本单元未运行全量 backend、所有登记选择集、Harness all、其它损坏回执字段或 durable reopen。最新已记录全量 backend 在较早代码 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复只关闭 M3-3 一个回放分支，M3-3 整体仍进行中。
