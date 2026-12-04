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

冻结五组 ownership、modifier、equipment、inventory、shared-replay 分别为 24/12/87/56/990，全部 problems=0 improvements=0。全量在精确代码提交启动，终端会话 80399，日志 F:/pv/ta/proc76full01/full.log。其余登记选集待复跑。
