# M3-3 recipe production start replay validation order

日期：2026-12-04
代码提交：`9df65ab1434e66dc044c9c3756a94a07883e6fd6`

## 缺陷与修复

`settle_recipe_production_start` 的 duplicate 分支原先先按 `AppendBatchResult.committed_event_ids` 读取事件，再调用 `_validated_run_replay`。回执引用缺失的 event ID 时，`KeyError` 会逸出，未返回现有拒绝结果。现在先验证完整回执，再只使用已验证结果中的 event ID 读取事件。损坏回执由共享 validator 拒绝，错误码为 `owner_replay_event_missing`，不写入事件。

TDD RED 在缺失 event ID 的索引回执上复现了 `KeyError: 'event:missing'`。原始输出 `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-order-20261204-red-01/red.log`。

## 精确提交验证

在 detached worktree `F:/codex-temp/a-recipe-start-replay-verify-9df65ab1/` 对代码提交 `9df65ab1434e66dc044c9c3756a94a07883e6fd6` 运行。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于该 worktree 的 `backend/app/__init__.py`，`PYTHONPATH` 指向其 `backend`。

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_recipe_production_construction.py backend/tests/test_construction_production_run_receipts.py backend/tests/test_construction_production_start.py backend/tests/test_construction_production_finish.py
```

结果为 `63 passed, 2 warnings in 1.59s`，退出码 0。原始日志和环境记录位于 `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-20261204-02/`。

新增选择集 `docs/verification/selection/m3-3-recipe-production-start-replay-order.json` 返回 `selected=2 problems=0 improvements=0`。冻结五组选集结果如下。

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

选择集原始结果均位于 `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-20261204-02/`。

## 边界与未覆盖

此代码与测试可独立回退：`git revert 9df65ab1434e66dc044c9c3756a94a07883e6fd6`。没有改变事件合同或存储核心。Construction/Production 仍未列入 BOUNDARIES 的正式文件归属，此具体方法已在 `docs/v2-coordination/comms/2026-12-04-thread-a.md` 申报。全量 backend、Harness all、其它损坏回执字段、完整 package Process 生命周期验证未在本单元运行。M3-3 与 M1-5 均仍未完成。

推送前 P-1 扫描覆盖代码提交和本次文档新增行的五类凭证模式，结果为 `credential_pattern_hits=0`。原始输出为 `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-20261204-02/p1-scan-final.log`。
