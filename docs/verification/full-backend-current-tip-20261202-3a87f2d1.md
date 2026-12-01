# A tip 全量 backend 回归证据

## 基线与环境

- worktree `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- branch `thread-a/ownership-bond-followup-20261121`
- 代码基线 `3a87f2d16b1316044ffc203e1909055f73a61ff3`
- 全量命令执行时的代码状态与该提交相同，后续只有文档提交
- Python `3.12.2`，解释器 `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite `3.43.1`
- `app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`

## 命令与原始输出

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest backend/tests -v
```

原始输出目录为 `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-20261202-063853\`，其中 `environment.txt`、`full.log` 和 `temp` 均保留。

最终汇总为 `5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings in 1321.29s`，退出码为 1。

失败节点与原因如下。

- `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage`。环境缺少可选 `tokenizers` 包。
- `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract`。Godot 解析不到 `CharacterMotor` 类型。
- `test_population_cold_ready_gate.py::test_cold_ready`。恢复报告缺少 `resource_bounds` 字段。
- `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle`。子进程继承无效的 `GIT_CONFIG_VALUE_0`，git 无法解析配置。
- `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`。Godot 解析不到 `CharacterEmbodimentAssetRegistry` 类型。

## D 盘临时目录处理

本次运行的 pytest `tmp_path` 使用了 `D:\codex-temp\user-temp\pytest-of-User\pytest-7488`。该目录含普通目录和重解析点，且与其他测试运行共享父目录。当前没有足够证据把全部内容安全归为本轮，因此没有删除或搬移，避免触碰其他任务的临时数据。全量命令本身的验证归档已写入 F 盘上述原始输出目录。

## 结论

- 这是当前合并工作区的全量证据，结果未通过，不能归因于任何单个切片。
- 本次运行没有修改生产代码，也没有运行 Harness all、冻结选择集、生产 Gate、部署、实时 Unreal transport 或完整 siege。
- M2-2/U7 仍等待 B-owned 正向 Morale/Presence `GameplayReadAs`、selector/session binding、跨角色和跨阵营历史读取、过期与 unknown、durable reopen、checkpoint + tail replay。
- M1-5 Process 仍缺正式 scheduler/tick/process-instance/settlement 合同。
