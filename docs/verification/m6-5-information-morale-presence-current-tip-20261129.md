# M6-5 Information、Morale、Presence 当前 tip 复验

日期：2026-11-29

## 基线与环境

- A 分支：`thread-a/ownership-bond-followup-20261121`
- 提交：`6b97eeef`
- Python：3.12.2
- SQLite：3.43.1
- `app.__file__`：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- B 交付：`origin/thread-b/information-replay-20261127`，`e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`

## 选择性接入结论

B 的 `a61c93ad`、`a1719826`、`e185cfa8` 已重新抓取。A 当前历史已经包含等价的 Information `event_time`、checkpoint-tail replay 和 28 节点选集内容，并有额外 receipt-consistency 覆盖。没有合并整条 B 分支，也没有 cherry-pick B 提交。

## 已验证

环境变量 `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`，临时目录和输出均位于 F 盘。

定向命令覆盖 Information checkpoint/runtime/production wiring、Morale refold、Pool runtime、Facility layered runtime。结果为 `87 passed, 6 warnings`，退出码 0。

冻结选集使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py`。

| 选集 | selected | problems | improvements |
|---|---:|---:|---:|
| `siege_information.json` | 28 | 0 | 0 |
| `m1-3-pool.json` | 49 | 0 | 0 |

原始输出：`F:\\paralls-verification\\thread-a\\a-tip-information-morale-presence-20261129-01\\`。

## 仅静态或未覆盖

- 合并状态全量 backend 已运行，命令为 `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\\paralls-verification\\thread-a\\a-tip-full-backend-20261129-01\\pytest-temp backend/tests`。结果为 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1，原始输出位于 `F:\\paralls-verification\\thread-a\\a-tip-full-backend-20261129-01\\full.log`。
- 12 个失败为 `test_calibration_repair_contracts.py` 的固定预算校准、`test_character_task45_behavior.py` 的 Godot CharacterMotor、`test_population_cold_ready_gate.py` 的 cold-ready、7 个 `test_population_harness_evidence.py` 深层临时路径用例、`test_population_recovery_measurement.py` 的恢复探针和 `test_role_presentation_adapter_contract.py` 的 Task8 Godot 注册探针。它们不属于本次 Information/Morale/Presence/Pool 改动的定向路径。该结果证明的是当前合并状态全量，不能记作任何单个切片通过。
- 用短 F 盘临时根 `F:\\t` 复跑了相关 harness/recovery/calibration/cold-ready 用例，结果为 `59 passed, 3 failed, 2 warnings`。7 个深层临时路径 harness 用例全部通过，说明它们是长临时路径环境问题。剩余 3 个失败分别是外部 `tokenizers` 缺失、`GIT_CONFIG_VALUE_0` 注入配置错误和 cold-ready 报告缺少 `resource_bounds`。原始输出：`F:\\paralls-verification\\thread-a\\a-tip-full-failure-recheck-20261129-01\\recheck.log`。
- 生产 Gate 数值没有权威部署来源，`.env.example` 仅是演示配置。
- 部署目标、实时 Unreal transport、完整 siege run、`deadline_world_tick` 和外部客户端消费者未验证。
- M1-3 的 U1、外部 U6、U7、U9 以及生产调度仍未闭合。Pool 的 R3 证据是适用的 checkpoint-free full replay，不宣称物理 checkpoint 删除。

## 账本结论

M6-5 与 M1-3 继续保持进行中。此次复验没有新增生产功能，也没有修改 `integration` 或 `main`。
