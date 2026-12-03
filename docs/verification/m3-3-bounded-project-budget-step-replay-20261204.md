# M3-3 bounded project budget project-step replay receipt validation

日期：2026-12-04  
代码/测试提交：`6b6aab795c986be0a8dfaea494f9f108b9a7a25f`

## 缺陷与修复

`settle_bounded_project_budget_project_step` 原先只从第一个 committed event 检查 source 与 correlation 后直接返回 `get_by_idempotency` 的结果。伪造 `resulting_stream_revisions` 可随 duplicate 被报告为成功。现在重复路径先调用共享 `replay_duplicate`，并保留原来的 source、correlation 和 reused-key 检查。事件类型、payload 和正常提交语义未改变。

测试先行 RED 确认损坏回执会被接受，输出 `F:/paralls-verification/thread-a/m3-3-bounded-project-step-red-20261204-01/red.log`。提交后的精确代码测试使用 Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 指向 A worktree `backend`，`app.__file__` 指向该 worktree。三文件定向命令为：

```text
python -m pytest -q backend/tests/test_bounded_project_budget_family.py backend/tests/test_inf1ak_public_project_step_completion.py backend/tests/test_inf2af_public_project_budget_commitment.py
```

原始结果为 `24 passed, 2 warnings`，退出码 0。运行日志在 `F:/paralls-verification/thread-a/m3-3-bounded-project-step-committed-6b6aab79-20261204-01/focused.log`。

## 选择集

新增 `docs/verification/selection/m3-3-bounded-project-budget-step-replay.json`，登记损坏结果回执零写入回归与正常重放回归。精确代码提交上的比较结果为 `selected=2 problems=0 improvements=0`。

冻结选集使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 串行比较：Ownership `24/0/0`、Modifier `12/0/0`、Equipment `87/0/0`、Inventory `56/0/0`、shared-replay `990/0/0`。全部输出在 `F:/paralls-verification/thread-a/m3-3-bounded-project-step-committed-6b6aab79-20261204-01/`。

## 回退和未覆盖

代码/测试可用 `git revert 6b6aab795c986be0a8dfaea494f9f108b9a7a25f` 独立回退。该提交没有改持久事件结构、共享存储、共同禁区或其他 Owner。

本单元未运行全量 backend、全部 100+ 登记选择集或 Harness all。最近 A-tip 全量 backend 仍是先前记录的失败结果，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。未覆盖内容不表示已验证。该修复仅关闭 M3-3 中一个 Construction/Production retry branch，M3-3 整体仍进行中。
