# A 主工作区组合全量 backend 验证

- 测试对象为本地 A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 加运行时已有未提交改动的组合工作区。结果属于该组合状态，不代表任一单独切片或 integration。
- 运行环境为 Python `3.12.2`、SQLite `3.43.1`。`PYTHONPATH` 指向 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__` 为该目录下 `backend\app\__init__.py`。`TEMP`、`TMP`、`TMPDIR` 与 pytest basetemp 均使用 `F:\pt\au1210b`。运行前设 `GIT_CONFIG_COUNT=0`，避免继承的无效环境配置干扰子进程。
- 命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short --basetemp F:\pt\au1210b backend/tests`。
- 结果：`2 failed, 11457 passed, 2 skipped, 2 xfailed, 245 warnings in 1756.39s`，退出码 `1`。

## 失败节点及直接父提交对照

| 节点 | 组合工作区结果 | A 父提交 `794a83a0` 对照 | 归因 |
|---|---|---|---|
| `backend/tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | 缺少 Python 包 `tokenizers`，`ModuleNotFoundError` | 同样缺包并失败 | 环境缺失，父提交已复现 |
| `backend/tests/test_population_cold_ready_gate.py::test_cold_ready` | `resource_bounds.passed == false` | `report["resource_bounds"]` 缺失并触发 `KeyError` | 父提交已复现同节点失败，失败阶段/错误形态不同；本轮组合未造成该节点通过，但是否由特定代码差异改变报告形状未单独归因 |

父提交对照在临时 detached worktree `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 上只运行上述两个节点，结果 `2 failed, 2 warnings in 21.44s`，退出码 `1`。父 worktree 的 `app.__file__` 指向自身 checkout。该诊断 worktree 与 pytest 临时目录本轮新建，清理命令被自动审批策略拒绝，因此目前仍保留；没有尝试其他删除路径。原始日志保存在下方证据目录。

## 原始证据

- `F:/paralls-verification/thread-a/a-unified-current-full-20261210-01/state.txt`
- `F:/paralls-verification/thread-a/a-unified-current-full-20261210-01/environment.log`
- `F:/paralls-verification/thread-a/a-unified-current-full-20261210-01/pytest.log`
- `F:/paralls-verification/thread-a/a-unified-current-full-20261210-01/exit.txt`
- `F:/paralls-verification/thread-a/a-unified-current-full-parent-failures-20261210-01/state.txt`
- `F:/paralls-verification/thread-a/a-unified-current-full-parent-failures-20261210-01/environment.log`
- `F:/paralls-verification/thread-a/a-unified-current-full-parent-failures-20261210-01/pytest.log`
- `F:/paralls-verification/thread-a/a-unified-current-full-parent-failures-20261210-01/exit.txt`

全量验证失败。Harness `all`、五组冻结选集、integration、部署、实时 Unreal 与完整 siege 本轮未运行。该结果只代表本次混合 A 工作区；没有修改 integration/main 或 B worktree/ref。
