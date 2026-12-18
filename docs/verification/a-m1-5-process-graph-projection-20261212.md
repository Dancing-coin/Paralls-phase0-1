# M1-5 Process EventSchema 到 authority graph 投影接线 — 2026-12-12

## 范围与来源

验证对象是 A 混合未提交工作区，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。本项承接 H-A-800 的 Production Process EventSchema factory 登记。正式协作协议 P-3 要求未登记事件不得静默绕过图投影，目标二迁移规格 U3 要求 schema 在图可见的注册表中且 P-3 断言通过。

`with_production_process()` 在 Production Owner 的原子事务中加入 `process_started`、`process_step_done`、`process_completed` 等持久事实。A 的主装配仅订阅 `FACT_TYPE_REGISTRY.event_types()` 中的精确事件类型，`GameplayOutboxDispatcher` 则以 outbox `topic` 作为总线事件类型。此前该事务只保留业务 outbox，不为已提交的 Process 事件建立精确事件类型的 authority-graph outbox。EventSchema 虽已注册，dispatcher 仍没有可供主装配派发的这些 Process 事件。

运行探针复现了该缺口：Process start 成功提交 `run_started`、`process_started@1`、`process_step_done@1` 三个事件，但事务没有对应 outbox 条目。新增回归测试随后通过 A 的生产 `main.authority_event_bus` 和实际 Heavenly graph 确认这些来源事件此前没有图节点。RED 原始输出位于 `F:\paralls-verification\thread-a\process-graph-red-20261212-01\`。

## 实现

`backend/app/gameplay/production_process_runtime.py` 的 `with_production_process()` 现在为本原子事务的每条已提交事件添加独立的 authority-graph outbox 项。`topic` 使用持久事件的精确 `event_type`，`audience` 使用该 Process schema 的 `project` 可见性，投影 envelope 指明 `actor_gameplay.construction_production_domain` Owner、Gameplay source 和 replayable durability。原有业务 outbox 仍单独保留，避免改变它的投递 topic 或载荷。

回归测试验证了 start 和 terminal finish 两个事务的 Process 事实通过真实 dispatcher、A 的主总线订阅及共享 Heavenly graph 生成节点。terminal receipt 测试分别断言六个 authority-graph 条目与原有单个业务 outbox，并检查事件 ID 和事务重放的幂等性。

## 验证

- RED 命令 `python -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\process-graph-red-20261212-01\pytest-temp backend/tests/test_production_process_adapter.py::test_committed_process_events_are_dispatched_to_the_authority_graph` 返回 `1 failed, 2 warnings`。失败断言看到图来源集合为空，预期集合有三个事件 ID。Python `3.12.2`，`PYTHONPATH` 指向 A `backend`。
- 最终定向命令运行 `test_production_process_adapter.py`、`test_production_process_event_schema_factory.py`、`test_m1_5_process_terminal_owner_receipts.py`、`test_gameplay_outbox_refresh.py` 和 `test_authority_graph_projection.py`，结果 `111 passed, 6 warnings in 8.80s`，退出 `0`。这包含通过 A 实际主装配进行的图投影测试，也覆盖原业务 outbox、Process 生命周期、outbox 重放和 authority graph 既有合同。原始结果在 `F:\paralls-verification\thread-a\process-graph-final-20261212-01\`。
- 在更新 terminal outbox 断言之后的最终全量后端运行收集 `11,523` 项，结果 `11,506 passed, 13 failed, 2 skipped, 2 xfailed, 245 warnings in 1564.77s`，pytest exit `1`。原始日志为 `F:\paralls-verification\thread-a\process-graph-final-full-backend-20261212-01\pytest.log`，环境 `environment.log`，退出记录 `exit.txt`。M1-5 Process graph、Process lifecycle 和 outbox 兼容测试均通过；最终失败列表没有 Process 投影或旧 outbox 断言。
- 最终全量的 13 项失败包括缺少 `tokenizers`、Combat visibility 解包错误、cold-ready `resource_bounds` 键缺失、七个 Embodied Harness 嵌套临时报告写入失败、两个 Presence source-event 用例，以及恢复探针的 `GIT_CONFIG_VALUE_0` 错误。相较前次 23 项失败，短路径临时根使此前失败的 gameplay-foundation 嵌套报告和三项 Population mixed 验证通过，但 Embodied 目录仍有七项深层 temp 文件写入失败。当前不推断这些剩余失败与本代码改动存在因果关系。
- 对这七个 Embodied 嵌套参数另以 `--basetemp F:\pgrb` 单独复跑，结果 `7 passed, 2 warnings in 3.85s`，exit `0`。原始日志和 exit 在 `F:\paralls-verification\thread-a\process-graph-short-temp-probe-20261212-01\`。这证明这些特定失败受完整套件临时路径布局影响，单独短 basetemp 下可通过，但不能替代最终全量失败结果。
- 全量日志记录期间使用 Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 和 `app.__file__` 指向 A worktree。pytest basetemp 为 `F:\paralls-verification\thread-a\pgr-pt-20261212-01`，系统 temp 根为 `F:\paralls-verification\thread-a\pgr-tmp-20261212-01`。文档 Harness 与本证据更新后的结果另记于 A 的目标二矩阵和 Harness 导出。

## 状态与未覆盖

当前代码与测试只在混合 A 工作区验证，未提交、未作 clean checkout、未合入 integration。M1-5 的图投影接线缺口已由此工作区改动闭合。Process scheduler/tick/catch-up authority、pause/handoff、版本化 exit-condition 输入和 Pool settlement 合同仍待权威来源；M1-5 整体及目标二 U3 仍须按完整单元验收。最终全量后端未通过，13 项剩余失败按上述原始证据记录；Harness `all`、integration、部署和 M8 未验证。

更新 board、handoff、daily 与目标二矩阵后，docs Harness profile 六项全部通过，`overall_docs_passed=True`、`overall_harness_passed=True`、cleanup passed、exit `0`。Export `F:\paralls-verification\thread-a\process-graph-docs-20261212-04\`，Harness run id `e1ca29a39a244cca9b8f139e7d930c4c`。

## 2026-12-12 current A-worktree recheck

At A mixed-worktree HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, reran the Process adapter, EventSchema factory, terminal Owner receipts, outbox refresh, and authority graph projection modules. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved inside A. Result: `111 passed, 6 warnings in 9.12s`, exit `0`. Raw logs: `F:/paralls-verification/thread-a/process-current-a-rerun-20261212-01/environment.log` and `pytest.log`.

The frozen `m1-5-process-terminal-owner.json` selection returned `selected=7 problems=0 improvements=0`, exit `0`; raw output is in `F:/paralls-verification/thread-a/process-current-a-rerun-20261212-01/m1-5-process-terminal-owner/` and exit code in `selection-exit.txt`.

This is a fresh mixed-worktree recheck of the existing Process schema registration, production authority-graph outbox, Owner routing, replay, and terminal receipt behavior. It does not establish isolated-commit, clean-checkout, or integration behavior. M1-5 remains open for authoritative scheduler/tick namespace, cadence/catch-up and late-tick policy, pause/handoff receipts, versioned exit-condition inputs, and Pool settlement identity/units/receipt. Those require the scheduler/platform, owning domain, and Pool contracts listed in `a-process-scheduler-settlement-contract-proposal-20261211.md`; no rate or cadence was inferred.

Full backend currently has a recorded failing run and was not rerun here. Harness `all`, clean checkout, integration, deployment, and M8 remain unverified.
