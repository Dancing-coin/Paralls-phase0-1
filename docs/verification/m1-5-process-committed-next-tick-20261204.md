# M1-5 Process 调度读取已提交的下一 tick

提交 `76a81735d916cdd4bd789817f6782d8b3fc57d7f`。共享选择器现在只接受与已提交 `next_tick` 一致且到期的候选。恢复后候选缺少该 tick 时返回空，已经提交的时序步骤明确结束调度时也返回空。旧版 Process 仍可从 Owner 提供的候选按预算选择。此改动只在共享选择边界，事件、存档和 schema 保持原格式。

## 已验证

Python 3.12.2、SQLite 3.43.1，`PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`，`app.__file__` 落在 A worktree。TEMP、TMP、TMPDIR 和 basetemp 均置于 F 盘。

- 在父提交 `cb365611691d4e8f054d108b75474daa0f7d523a` 加入回归断言后运行 `python -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/proc-due-red01/pt backend/tests/test_process_runtime.py -k uses_committed_next_tick_after_replay`。三项均如预期失败。原选择器在同一批候选中选中已完成的 5 和尚未成为下一步的 9；缺少 8 或调度已耗尽仍选出候选。见 `F:/pv/ta/proc-due-red01/pytest.log`。
- 精确代码提交定向 `136 passed, 2 warnings in 2.78s`，退出 0。覆盖 Process、Production adapter、Pool、Status 与 Ecology 两处 temporal 读路径与 legacy 控制组。
- 登记 `m1-5-temporal-process.json` 选集 `selected=15 problems=0 improvements=0`。

```powershell
& D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/proc-due-gate01/pt backend/tests/test_process_runtime.py backend/tests/test_production_process_adapter.py backend/tests/test_pool_runtime.py backend/tests/test_status_temporal_consumer.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py
```

原始输出及各选择集比较结果位于 `F:/pv/ta/proc-due-gate01/`。

## 核实边界

U4 验证投影恢复后的到期选择和缺失候选，U9 记录当前门禁，U10/U11 记录证据与回归节点。U1–U3、U5–U8 本轮未复验。当前 `git grep -n temporal_process_work -- backend/app` 只有定义。领域调度器、Pool 正式结算调用、Status 策略的目标事实与每 tick 数量、第三族的 Owner 接入仍未完成，M1-5 继续开放。

冻结五组 ownership、modifier、equipment、inventory、shared-replay 分别为 24/12/87/56/990，全部 problems=0 improvements=0。

## 后端全量

从 A worktree 根执行：

```powershell
& D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/proc76full01/pt backend/tests
```

代码源为 `76a81735d916cdd4bd789817f6782d8b3fc57d7f`。环境和源码树记录见 `F:/pv/ta/proc76full01/environment.log`。退出记录为 `exit=1 same_source_trees=True`，原始日志为 `F:/pv/ta/proc76full01/full.log`。

结果为 `4 failed, 11120 passed, 2 skipped, 2 xfailed, 227 warnings in 1311.85s`。失败节点与 [上一轮全量](m1-5-process-tick-identity-20261204-d81a339c.md#verification) 的原始日志逐项一致。

- `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage`，缺少本机 `tokenizers`。
- `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract`，Godot 解析错误。
- `test_population_cold_ready_gate.py::test_cold_ready`，资源界限断言失败。24/40 个体样本的 SQL 行数为 394/458，payload 字节数为 277654/341017，decode 调用为 359/423。
- `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`，Godot 解析错误。

Harness all 待运行。Population 原始报告另存为 `F:/pv/ta/proc76full01/population-cold-ready-report.json`。执行环境拒绝了清理本轮独立 `pt` 目录的命令，该目录留在 F 盘。

## 全部登记选集

在 A 文档提交 `043c45da7f5f261ae0c7b05d676fe2b1984aabaf` 启动，退出时 HEAD 为仅新增文档的 `4f62ed8d84b9d75c8c6c5a33fb741a23a26c5c8a`。两次核对的 backend、packs 和 selection Git 树相同，并与代码提交 `76a81735d916cdd4bd789817f6782d8b3fc57d7f` 一致。Python 3.12.2、SQLite 3.43.1，从 A worktree backend 导入。

逐份串行执行：`python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection <manifest> --output <unique-output>`。全部 129 份，809 次选定节点执行，132 个分批结果文件。原始退出记录为 `manifests=129 failed=0 selected=809 problems=0 improvements=0 same_source_trees=True`，退出 0。原始日志与环境在 `F:/pv/ta/proc76-reg01/`。U9 的冻结与登记选集已验证，后端全量结果仍为退出 1。