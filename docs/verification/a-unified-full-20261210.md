# A 主工作区组合全量 backend 验证

- 源码为本地 A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 及现有未提交改动，包含 Bond、Machine 和 B 选择性接入。运行前工作区记录在 `status-before.txt`。现场运行只计该组合。
- 环境确认 Python 3.12.2、SQLite 3.43.1、`app.__file__` 位于 A 主工作区。TEMP/TMP/TMPDIR 统一使用 F 盘短路径 `F:/pt/au1210a`，避免既有长路径归因中的干扰。
- 命令 `python -B -m pytest -q -p no:cacheprovider --tb=short --basetemp F:/pt/au1210a/p --junitxml <run>/junit.xml backend/tests`。
- 原始输出在 `F:/paralls-verification/thread-a/a-unified-full-20261210-01/`，包含 `environment.log`、实时 `pytest.log` 及完成时的 `exit.txt`、`junit.xml`、`status-after.txt`。
## 最终结果

退出 1。原始摘要为 `3 failed, 11449 passed, 2 skipped, 2 xfailed, 257 warnings in 1651.10s (0:27:31)`。该结果对应 M4 接入前的 A 工作区。

| 失败节点 | 原始错误 | 历史对照 |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | 缺少 tokenizers | 同节点及错误已记录于冻结基线 |
| `test_population_cold_ready_gate.py::test_cold_ready` | KeyError: resource_bounds | LifeState 历史门禁已在其父基线复现该节点的 KeyError |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | AssertionError，子进程缺 GIT_CONFIG_VALUE_0 | LifeState 历史门禁已在其父基线复现此错误 |

历史对照来自冻结基线 README 与 `810a46c1:docs/v2-coordination/daily/2026-11-23.md`。本轮未在同一环境重跑干净父基线。全量未通过，Harness all 未运行。
