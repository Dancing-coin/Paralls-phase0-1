# A tip 全量 backend 回归证据

## 基线与环境

- worktree `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- branch `thread-a/ownership-bond-followup-20261121`
- HEAD `249fa0e46591ef17e82e72bc76e9abab3d97bd9e`
- Python `3.12.2`，解释器 `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite `3.43.1`
- `app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- 既存未跟踪项 `Godot/` 与 `backend/0` 未触碰

## 命令与原始输出

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest backend/tests -v
```

原始输出目录为 `F:\paralls-verification\thread-a\full-backend-current-tip-20261202-249fa0e4\`。

最终汇总为 `7 failed, 10964 passed, 2 skipped, 2 xfailed, 227 warnings in 1259.19s`，退出码为 1。

失败节点与原因如下。

- `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage`。环境缺少 `tokenizers`。
- `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract`。Godot 找不到 `CharacterMotor` 类型。
- `test_infra_activation_dehydration_expiry.py::test_dehydration_pending_rejects_changed_duplicate_without_activation_append`。损坏 receipt 现在返回 `owner_replay_transaction_mismatch`，旧断言仍期待 `idempotency_key_reused`。
- `test_infra_activation_overheated_expiry.py::test_overheated_pending_rejects_changed_pending_duplicate_without_activation_write`。同上。
- `test_population_cold_ready_gate.py::test_cold_ready`。输出报告缺少 `resource_bounds`。
- `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle`。子进程继承了无效的 `GIT_CONFIG_VALUE_0`，git 无法解析配置。
- `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`。Godot 找不到 `CharacterEmbodimentAssetRegistry` 类型。

## 结论

- 当前 A tip 全量回归为未通过，结果证明合并状态存在 7 个失败节点，不能归因于单个切片。
- 本次运行没有修改代码，也没有运行 Harness all、冻结选择集、生产 Gate、部署、实时 Unreal transport 或完整 siege。
- M2-2/U7 仍阻塞于 B-owned 正向 Morale/Presence `GameplayReadAs`、selector/session binding、跨角色和跨阵营历史读取、过期与 unknown、durable reopen、checkpoint + tail replay。
- M1-5 Process 仍缺正式 scheduler/tick/process-instance/settlement 合同。
