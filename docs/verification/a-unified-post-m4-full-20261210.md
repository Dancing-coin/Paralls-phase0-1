# A 主工作区 M4 接入后 backend 全量复验

## 当前 A 混合工作区的长临时路径运行

- 测试对象为 A local HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 与当前未提交工作区组合。运行前后 HEAD 相同。Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 和 `app.__file__` 指向 A worktree。
- 命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short --basetemp F:\paralls-verification\thread-a\a-unified-post-m4-full-20261210-01\pytest-temp backend/tests`。`TEMP`、`TMP`、`TMPDIR` 与 basetemp 都指向该长 F 盘运行目录，`GIT_CONFIG_COUNT=0`。
- 结果为 `9 failed, 11452 passed, 2 skipped, 2 xfailed, 245 warnings in 1605.43s`，退出码 `1`。两项非路径失败为 calibration 缺少 `tokenizers`，以及 Population `test_cold_ready` 的 `resource_bounds.passed` 为 false。另 7 项均为 `test_nested_gameplay_evidence` 参数在写入嵌套 report 路径时 `FileNotFoundError`。
- 原始证据：`F:/paralls-verification/thread-a/a-unified-post-m4-full-20261210-01/`，含环境、HEAD、前后状态、pytest 原始日志与退出码。

## nested evidence 临时路径归因

- 单独重跑 `backend/tests/test_population_harness_evidence.py::test_nested_gameplay_evidence` 的全部 14 参数，`TEMP`、`TMP`、`TMPDIR` 和 pytest basetemp 改为短路径 `F:\pt\a12210b`，结果 `14 passed, 2 warnings in 12.91s`，退出码 `0`。测试代码与工作区未变。
- 因长路径运行的 7 个失败参数均包含在这 14 个通过参数中，差异归因为临时根路径长度/嵌套深度。Windows 精确路径长度阈值未测量。原始结果 `F:/paralls-verification/thread-a/a-unified-post-m4-full-20261210-01/short-path-recheck/`。

## 短临时路径下的全量与父提交对照

- 在同一 A 混合工作区以短 `TEMP`、`TMP`、`TMPDIR` 与 pytest basetemp `F:\pt\a12210bfull` 重跑全量。Python `3.12.2`、SQLite `3.43.1`，A worktree import 已核验。结果为 `2 failed, 11459 passed, 2 skipped, 2 xfailed, 245 warnings in 1653.59s`，退出码 `1`。运行前后 HEAD 与 Git status 快照一致。
- 两项失败仍为缺少 `tokenizers` 与 Population `test_cold_ready` 的 `resource_bounds.passed == false`。A HEAD 前后均为 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。原始输出 `F:/paralls-verification/thread-a/a-unified-post-m4-full-short-temp-20261210-01/`。
- 使用现存精确父提交 worktree `F:\codex-temp\a-full-parent-verify-794a83`，以短路径运行相同两个节点，结果同为 `2 failed, 2 warnings in 38.56s`。其中 `tokenizers` 同样缺失，`test_cold_ready` 同样报告 `resource_bounds.passed == false`。父 worktree 的 `app.__file__` 指向其自身 backend。原始输出 `F:/paralls-verification/thread-a/a-unified-post-m4-full-short-temp-20261210-01/parent-compare/`。
- 先前 H-A-651 记录的父提交对照中 `test_cold_ready` 是 `resource_bounds` 键缺失；本次新鲜父提交运行复现为键存在但 `passed` 为 false。两次失败形态不一致，差异原因未核实。当前两节点均可在父提交与混合工作区复现，不能据此宣称全量通过。

## 状态

- 当前 M4 接入后的短路径 backend 全量为失败，失败集为父提交可复现的两项。长路径额外七项由短路径独立复验通过所归因为临时路径环境问题。
- 全量结果绑定混合未提交 A 工作区。未运行 Harness all、integration、部署、实时 Unreal 或完整 siege；未清理其他既有诊断 worktree/临时目录；未提交、未推送、未改 B、integration 或 main。
- 曾尝试清理本轮新建的 pytest 临时目录 `F:\pt\a12210b`、`F:\pt\a12210bfull`、`F:\pt\a12210bparent` 与 `F:\paralls-verification\thread-a\a-unified-post-m4-full-20261210-01\pytest-temp`。自动审批策略在执行前拒绝递归删除；未删除任何内容，未重试。四个目录保留。
