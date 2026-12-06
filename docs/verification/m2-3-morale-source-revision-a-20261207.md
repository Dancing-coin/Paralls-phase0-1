# M2-3 Morale 精确来源 revision 证据

## 范围与提交

实现提交为 `b403ada96a870ba6b00a2bc6a0e4972ab095e07f`。本单元补齐 A 的 Morale 历史投影输入，供 B 实施按报告送达选择来源的 GameplayReadAs。接口与三个配套图见 [守城获知时间合同](m2-3-siege-known-time-contract-20261204.md)。

`MoraleRefoldAuthority.projection_at(fact_type, *, organization_ref, role_ref, as_of_tick, source_revision=None)` 新增可选正整数 revision。省略参数沿用 tick-only 行为。指定时重建精确事件前缀，该 revision 必须存在且在查询 tick 前生效。非法输入抛出 PoolError，错误码 `morale_read_revision_invalid`。目标缺失或未来返回 None。领域事务、收据、时间顺序、事件类型、输入 revision 及投影器校验沿用现有路径。读取零写入。

返回的 projection.source_revision 与 source_revision_vector 中本 FactType 的 revision 对应原 Morale 来源。event_time 为该领域 revision 的事件时间。InformationReportView.source_revision 与 event_time 分别属于报告流和报告提交时点，known_time/freshness 才用于传播时间。

## 环境与命令

Python 为 `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`，版本 3.12.2，SQLite 3.43.1。每次 pytest 或选集比较前设置 A/backend 的 PYTHONPATH 并验证 app.__file__。TMPDIR、TEMP、TMP 在 Python 启动前指向已存在的 F 盘本轮目录。

```powershell
python -m pytest -q backend/tests/test_morale_source_revision_read.py backend/tests/test_information_source_report_read.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py backend/tests/test_siege_information_runtime.py -p no:cacheprovider --basetemp=<F盘独立目录>
python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A-worktree> --selection <manifest> --output <F盘独立目录>
```

逐份命令、导入核验与原始结果在 `F:/paralls-verification/thread-a/m23-morale-revision-committed-b403ada9-20261207-01/`。

## RED/GREEN 与夹具修正

RED 的 9 个节点因接口缺少 source_revision 参数失败，9 failed、2 warnings，退出 1。首次 GREEN 得到 1 failed、58 passed、2 warnings。失败的组合夹具先提交 revision 2，再首次发布 revision 1，正常写入路径返回 information_report_source_stale。按已有发布合同改为先发布旧版，再产生同 tick 后续来源，第二次 GREEN 为 59 passed、2 warnings in 2.07s，退出 0。原有测试断言未修改。

上述过程在 `F:/paralls-verification/thread-a/m23-morale-exact-revision-af7ae45c-20261207-01/`，包含 red.log、green.log 和 green-02.log 及各退出码。

新增 9 节点覆盖同 tick 初始化 100 和 casualty 后 75 的独立读取、None 旧调用、SQLite 持久重开、非法 0/-1/bool/float/string revision、目标缺失和未来、提交收据缺失、报告先送达旧版而新版未送达，以及快照零写入。该组合测试通过两个领域 API 组装结果。

## 精确提交验证

在精确提交 b403ada96a870ba6b00a2bc6a0e4972ab095e07f 上，定向测试为 59 passed、2 warnings in 1.96s，退出 0。135 份登记集共 915 次选中节点执行，冻结 ownership/modifier/equipment/inventory/shared-replay 为 24/12/87/56/990。140 份比较全部退出 0，全部 problems=0、improvements=0。aggregate-summary.json、focused.log、逐份比较日志及 orchestrator.log 保留原始结果。运行器最终确认 HEAD 与 backend/packs/selection 内容保持同一版本，source-diff-after.log 为空。完整后端与 Harness all 本单元未运行。

## 仅静态证据

`rg-all-morale-source-readers.log` 与 `ast-all-morale-source-readers.json` 覆盖 backend/app、backend/tests 与 scripts。AST 扫描 2242 个 Python 文件，无解析错误，定位 19 个同名候选调用，名称匹配的候选仍需依据调用归属解释。`ast-morale-source-readers.json` 给出目标定义及调用关键字。MoraleRefoldAuthority.projection_at 定义在 morale_refold_runtime.py 210 行。read_as.py 180 行现有调用仅传 tick，Morale 分支仍将 known_time 设为领域 event_time，传播接线待 B 实施。动态分发和仓库外调用完整性未核实。

## B 所需输入与接入顺序

1. 消费来源发现实现 `ef2ca8bdee28e226845539bce43471ed57d8b0c8` 及必需修复 `a2e7c8c0cf27682d970dfaa9e81d0957d10a0b40`，再消费本单元 `b403ada96a870ba6b00a2bc6a0e4972ab095e07f`。该集合假设 B 基线已有 Morale/Information/Organization 基础能力，脱离这些既有依赖的独立移植未验证。
2. 先按 qualification_at 检查查询 tick 的历史资格，再按 Morale stream revision 逆序检查已发生来源。向 read_report_for_source 传原事件 ID、主体和 as_of_tick。
3. 第一条有有效送达依据的来源决定可披露 revision。向 projection_at 传该原事件 stream_revision，核对返回 revision 与来源一致。领域时间与数值取投影，获知时间与 freshness 取报告视图。
4. B 复用本页登记集与既有双报告向量补自身 reader 测试，覆盖同 tick 多 revision、跨角色/阵营、资格未知/撤销/到期、持久重开、生产 session 和权威时钟。

本单元供给的 A 接口无需 B 增加事实输入。B 仍负责主体传播筛选与组合 reader 的实现和验收。

## 未做与未覆盖

- 未做 GameplayReadAs 的 Morale 传播筛选，当前生产 reader 的 known_time 仍需接线。
- 未做 Pool 专用 checkpoint 消费。现有通用 checkpoint + tail 证据与本单元精确前缀读取分别记录。
- 本 API 专项 checkpoint + tail、长历史性能、当前提交完整后端、Harness all、部署、实时 Unreal 与完整 siege 未验证。
- 生产发布触发、收件人策略和签发配置仍未实施。Presence direct 观察权威依据仍缺。
- H-A-552 与 H-A-558 的共同校验器及 Population 文件归属阻塞保留，原全量/Harness 失败结果继续有效。

## DoD 等级

| 项 | 范围与等级 |
|---|---|
| U1 | 仅静态，沿用 Morale Native Owner 与分类 |
| U2 | 已验证，既有 Morale Pool FactType，无新增声明 |
| U3 | 仅静态，本单元无 EventSchema 或 P-3 变更 |
| U4 | 已验证，复用现有事务、收据和 Pool 投影器 |
| U5 | 已验证有限范围，非法/未知读取零写入，SQLite 重开，完整 R1/R2/R3 审计未重跑 |
| U6 | rg/AST 及 9 个新节点，API 专项 checkpoint + tail 未验证 |
| U7 | 部分，精确来源能力已验证，主体传播接线未做 |
| U8 | 未做内容包或 Resolver 迁移 |
| U9 | 定向及 140 份登记/冻结比较已验证，全量/Harness 未运行 |
| U10 | 合同和分级证据已登记 |
| U11 | 9 个节点已加入长期登记选集 |

可在依赖方评估引用后用 git revert b403ada96a870ba6b00a2bc6a0e4972ab095e07f 回退。实际 revert 与独立 cherry-pick 未执行。
