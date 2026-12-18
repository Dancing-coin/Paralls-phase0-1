# A 工作区全量 Backend 复验：Machine pure replay 接入后

日期：2026-12-10

## 基线与命令

- A worktree：`F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch：`thread-a/ownership-bond-followup-20261121`
- HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。本次代码未提交，结果绑定混合未提交工作区。
- Python：`3.12.2`，pytest `9.1.1`。`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。`TEMP` 与 `TMP` 指向 F 盘本次 evidence root。
- 命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -v -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-replay-full-backend-20261210-01\pytest-temp backend/tests`
- 全量 backend 结果：`3 failed, 11470 passed, 2 skipped, 2 xfailed, 245 warnings in 1286.43s (0:21:26)`，退出码 `1`。全量本身未通过。
- 完整原始输出：`F:\paralls-verification\thread-a\a-machine-replay-full-backend-20261210-01\pytest-full.log`。环境与退出码分别在同目录 `python-version.log`、`import-path.log`、`exit.txt`。

## 三个失败及复核

| 节点 | 全量诊断 | 分类与复核 |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | 官方 tokenizer 文件存在，但构造 `LayaSystemOneProvider` 时 `ModuleNotFoundError: No module named 'tokenizers'`。 | Python 环境缺少该依赖，既有全量记录同样将其标为环境失败。原始 traceback 在全量日志中。未安装依赖或改动该域。 |
| `test_population_cold_ready_gate.py::test_cold_ready` | 子命令生成报告，但 `report["resource_bounds"]["passed"]` 为 `false`。SQL rows 为 24→397、40→461；原始完整 payload 在单节点诊断日志。 | 与 12-10 较早全量结果中的 cold-ready failure family 一致；本轮单独复跑仍失败，`resource_bounds` 存在但 `passed=false`。单节点日志：`F:\paralls-verification\thread-a\a-machine-replay-full-backend-20261210-01\pytest-failure-diagnostic.log`。 |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | 子进程 Git 报 `missing config value GIT_CONFIG_VALUE_0`，导致 `git rev-parse HEAD` 退出 128。 | 默认全量进程环境失败；清除继承的 `GIT_CONFIG_*` 后，和 cold-ready 一起单独运行时 recovery 节点通过。证明失败由环境变量触发，不把它记作稳定代码回归。诊断命令输出同上。 |

## Machine 定向结果

- 新的纯 replay reducer 定向组合：Machine、GamePlay EventSchema registry、Facility Gate 和 graph projection 四文件，`98 passed, 6 warnings in 3.69s`，退出码 0。
- M1-6 selection 已增加 4 个 replay case，`selected=27 problems=0 improvements=0`，退出码 0。原始 comparison 输出：`F:\paralls-verification\thread-a\a-machine-replay-20261210-01\m1-6-selection.log`。
- 两项结果都绑定 A 混合未提交工作区。全量失败数量不改变 selection 的零差异结论；selection 也不替代全量 backend 结果。

## 未运行或未证明

本轮未运行 Harness all、M8 验收、独立提交/干净检出或 integration 复验。通用 Machine writer、checkpoint/tail replay、自动 revision-change 重评和领域初始态来源仍未完成。全量三项失败不因 Machine 定向通过而消失；没有修复这三个外域失败。
