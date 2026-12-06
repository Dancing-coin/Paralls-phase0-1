# M2-3 来源读取的持久重开与非空尾放验收

## 提交与范围

验收提交为 `7d60bf766dbde51d9590a75c9d13fa5016d705d2`，父提交为 `f6fa7018eeaf119b028e3fc8865a906fb361d3a0`。本单元增加两个参数化测试节点并登记选择集。运行时实现沿用来源发现 `ef2ca8bd`、必需绑定修复 `a2e7c8c0` 与精确 Morale revision `b403ada9`。架构、交互和数据流三图及传播合同见 [守城获知时间合同](m2-3-siege-known-time-contract-20261204.md)。

测试通过正常 Organization、Morale 和 Information 写入生成同 tick 的 Morale revision 1 与 2，数值分别为 100 和 75，领域事件时间均为 42。首份报告在产生 revision 2 前于 tick 43 发布，第二份于 tick 45 发布。报告引用分别为 `report:recovery-old` 与 `report:recovery-new`。checkpoint 边界分别位于首次送达之前和之后。后续 casualty 与第二次送达均在非空尾部。

SQLite 关闭重开后读取同一持久 checkpoint，比较通用 full replay 与 checkpoint + tail 的 state、source_revision_vector 和 applied_event_ids。随后通过来源报告 API 和精确 Morale 投影 API 验收 tick 42、44、45、60，核对获知时间 43/45、送达前与到期时无结果、其他接收者隔离、原始来源 revision/time/value/vector，以及读取前后持久快照相等。

来源 API 从持久事件和收据重建。通用 checkpoint 恢复另有独立断言。Pool 专用投影尚未实现直接消费 checkpoint。本单元未修改运行时、EventSchema、Owner 分类、生产命令或既有测试断言。新增验收的首次实际执行即通过，未产生 RED 记录。

## 环境与命令

精确提交运行根目录为 `F:/paralls-verification/thread-a/m23-source-recovery-committed-7d60bf76-20261207-01/`。`environment.json` 记录 Python 3.12.2、SQLite 3.43.1、A worktree 的 `backend/app/__init__.py` 与该目录下 F 盘临时路径。每次 pytest 或选择集比较前均设置 A/backend 的 PYTHONPATH 并执行 import 路径断言。TMPDIR、TEMP、TMP 在 Python 启动前指向已存在的 F 盘本轮目录。

```powershell
$repo = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121'
$python = 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe'
$run = 'F:\paralls-verification\thread-a\m23-source-recovery-committed-7d60bf76-20261207-01'
$env:PYTHONPATH = "$repo\backend"
$env:TMPDIR = "$run\temp"
$env:TEMP = $env:TMPDIR
$env:TMP = $env:TMPDIR
& $python "$run\run.py"
```

`run.py` 保留完整命令、导入校验和串行逐份比较顺序。定向命令使用五个文件 `test_morale_source_revision_read.py`、`test_information_source_report_read.py`、`test_siege_information_runtime.py`、`test_morale_refold_runtime.py` 和 `test_morale_read_as.py`，带 `-q --tb=short -p no:cacheprovider` 与独立 F 盘 basetemp。选择集使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A> --selection <manifest> --output <本轮唯一子目录>`，每份均有原始比较日志、pytest 输出和导入日志。

## 已验证

首次工作区定向为 `61 passed, 2 warnings in 2.18s`，退出 0。原始记录位于 `F:/paralls-verification/thread-a/m23-source-recovery-f6fa7018-20261207-01/`。这是增加验收后的工作区结果。

精确提交定向为 `61 passed, 2 warnings in 2.13s`，退出 0，见本轮 `focused.log` 与 `focused-exit.txt`。

135 份登记集共 917 次选中节点执行，冻结 ownership/modifier/equipment/inventory/shared-replay 分别为 24/12/87/56/990。140 份比较全部退出 0，全部 problems=0、improvements=0。上述节点数包含跨选集的重复执行。aggregate-summary.json、逐份原始日志与 orchestrator.log 保留完整数字。运行器结束时 HEAD 与 backend/packs/selection 内容一致，source-diff-after.log 为空，exit.txt 为 0。

## 仅静态

本轮 `rg-recovery-apis.log` 与 `ast-recovery-apis.json` 记录 Information、Morale 和新验收文件中的目标定义和调用，共 27 条 AST 记录。`information_runtime.py` 406 行定义来源报告读取，`morale_refold_runtime.py` 210 行定义领域历史投影，新测试在 `test_morale_source_revision_read.py` 86 行。该扫描范围限定上述三个文件，仓库外消费者与动态分发完整性未核实。

## B 可用输入

B 在已有 Organization/Morale/Information 基线上依次消费 `ef2ca8bd`、必需修复 `a2e7c8c0` 和 `b403ada9`，本单元 `7d60bf76` 提供两个长期回归节点。脱离现有基础依赖的独立 cherry-pick 闭包尚未验证。

主体 reader 先核对 `qualification_at`，再从已发生的 Morale 来源中查找该主体在查询时点实际收到的报告，向 `projection_at(..., source_revision=original.stream_revision)` 传入匹配的原领域 revision。数值、event_time 和来源向量取领域投影，known_time 与 freshness 取送达依据。`InformationReportView.source_revision/event_time` 属于报告流与报告提交。

A 的这两个来源接口无需 B 增加事实输入。B 的主体 GameplayReadAs 传播筛选与生产 session 组合仍待实施和验收。

## DoD 等级

| 项 | 等级与范围 |
|---|---|
| U1 | 仅静态，沿用既有 Owner 和分类 |
| U2 | 已验证有限范围，真实 Morale 与 Information 事实输入 |
| U3 | 仅静态，本单元无 schema 或 P-3 注册改动，完整图投影未覆盖 |
| U4 | 已验证，正常写入与既有来源读取组合 |
| U5 | 已验证有限范围，持久重开与读取零写入，完整 R1/R2/R3 审计未重跑 |
| U6 | 已验证两个 checkpoint 边界与非空尾放，另有定向 rg/AST 证据，Pool checkpoint 消费未做 |
| U7 | 部分，底层来源能力可用，B 主体传播 reader 接线未做 |
| U8 | 未做内容包或 Resolver 迁移 |
| U9 | 已验证定向及 140 份登记/冻结比较，全量 backend 与 Harness all 本单元未运行 |
| U10 | 合同、证据、board、handoff 与 daily 已登记 H-A-561 |
| U11 | 两个新增节点已登记到 m2-3-morale-source-revision.json |

## 未做与未覆盖

生产发布触发、收件人策略与签发配置，以及 Presence 直接观察权威输入尚未实施。本单元未实现 B 的主体 reader 或 Pool 专用 checkpoint 消费。长历史扫描性能、独立移植、实际 revert、完整后端、Harness all、部署、实时 Unreal 与完整 siege 未验证。H-A-552 的共享校验器失败和 H-A-558 的 Population 文件归属阻塞保留，既有全量/Harness 结果继续按原证据解释。

本单元可经 `git revert 7d60bf766dbde51d9590a75c9d13fa5016d705d2` 撤回测试及登记变更，实际回退尚未执行。M2-3、M2-2/U7/U9 和 Architecture v2 均保留未完成状态。
