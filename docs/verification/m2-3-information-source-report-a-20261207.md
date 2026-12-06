# M2-3 来源报告发现证据

## 范围与精确提交

本单元提供 A 所有的 InformationAuthority.read_report_for_source，使用已提交来源定位任意 report_ref 的收件人报告。对应合同为 [守城主体获知时间验收](m2-3-siege-known-time-contract-20261204.md)，该页包含架构图、时序图与数据流图。

- 实现提交 `ef2ca8bdee28e226845539bce43471ed57d8b0c8`。
- 来源绑定修复提交 `a2e7c8c0cf27682d970dfaa9e81d0957d10a0b40`。交付须包含这两个顺序提交。
- 精确提交验证以 a2e7c8c0 为准。139 份比较已完成，退出码均为 0，源码及 HEAD 检查无变化。

新增接口在读取时校验原来源的 ID、stream、revision、causation，候选报告须位于规范报告流，并与既有收件人 reader 验证的报告 revision 相同。后者继续校验报告事务、收件人私有性、送达及有效窗口。原来源时间必须存在且不晚于获知时间。多个有效报告按 known_time、report_ref 选择最早项。读取不写入。

## 环境与命令

Python 为 F:/codex-temp/paralls-g0-py312/Scripts/python.exe，版本 3.12.2。SQLite 3.43.1。每次 pytest 或选集比较前设置 PYTHONPATH 指向本 A worktree 的 backend 并验证 app.__file__。TMPDIR、TEMP、TMP 均在 Python 启动前指向 F 盘本轮目录。

聚焦命令

```powershell
python -m pytest backend/tests/test_information_source_report_read.py backend/tests/test_siege_information_runtime.py backend/tests/test_morale_refold_runtime.py -q --tb=short -p no:cacheprovider --basetemp=<本轮 F 盘独立目录>
```

选集比较命令对每份登记与冻结 manifest 串行执行

```powershell
python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A-worktree> --selection <manifest> --output <本轮 F 盘独立目录>
```

脚本 run.py、完整命令参数、环境与逐份原始输出均保存在 F:/paralls-verification/thread-a/m23-source-report-committed-a2e7c8c0-20261207-01/。

## 缺陷与 RED/GREEN

首次实现通过原 11 节点，但新增对抗探针发现来源混淆。伪造候选可在另一个 stream 或规范报告 stream 的后续 revision 中，借用另一来源合法报告的 report_ref。候选匹配来源 B 后，旧收件人 reader 实际验证并返回来源 A 的首份报告，导致错误关联。

- 外部探针为 2 failed，退出 1。
- 入库回归 candidate-repository-red.log 为 2 failed、11 deselected、2 warnings，退出 1。
- 修复后的 candidate-green.log 为 41 passed、2 warnings，退出 0。
- 精确修复提交聚焦 focused.log 为 41 passed、2 warnings，退出 0。

RED/GREEN 原始目录为 F:/paralls-verification/thread-a/m23-source-report-de3d67fe-20261207-01/。首次提交 ef2ca8bd 的选集运行在确认缺陷后主动停止，其 stopped.json 记录完成数量与停止原因。该次已完成 26 份比较后停止，矩阵未完成。

## 验证结果

精确提交 a2e7c8c0 的聚焦结果为 41 passed、2 warnings in 0.89s，退出 0。134 份登记选集共 906 次选中节点执行，problems=0、improvements=0。冻结 ownership/modifier/equipment/inventory/shared-replay 分别为 24/12/87/56/990，均 problems=0、improvements=0。全部 139 份比较退出 0，环境和提交/源码一致性检查通过。新增来源报告专项集为 13/0/0。新增登记集 m2-3-information-source-report.json 包含 13 个节点。覆盖任意报告引用、历史送达、接收者隔离、到期、多报告选择、SQLite 重开、缺少来源时间、未来来源、非法输入、无来源或送达、候选借用和读取零写入。

## 静态检查

rg-source-readers.log 与 ast-source-readers.json 枚举 Information 发布与读取、来源发现、Morale 历史投影、GameplayReadAs 与守城发布装配。来源发现位于 information_runtime.py 406–441 行，仅复用已验证收件人 reader。GameplayReadAs 的 Morale 和 Presence 分支当前仍将 known_time 赋为 event_time。该结论为精确提交源码静态结果。

报告视图的 source_revision 是报告流 revision，event_time 是报告提交 tick。B 接入 Morale 时，领域 source_revision 和 event_time 应从原来源及匹配领域投影取得。获知时间和 freshness 使用本接口返回值。

## 未做与未覆盖

- 未做 Morale GameplayReadAs 传播筛选与精确来源 revision 投影入口。现有 projection_at 仅按 tick 选取，待补同 tick 多 revision 的精确投影合同与测试。
- 未做生产签发触发、收件人选择和部署签发配置。已有签名发布与服务端时钟路径可复用。
- 未做 Presence direct 观察事实输入，主体观察依据仍缺。
- 长历史扫描性能、当前提交后端全量、Harness all、实时 Unreal 与完整 siege 未验证。
- 既有完整后端与 Harness 失败保留原证据及归属。H-A-552 与 H-A-558 仍待对应文件负责人处理。

## DoD 等级

| 项 | 本单元等级与范围 |
|---|---|
| U1 | 仅静态，复用已登记 Information Owner，分类裁定未改 |
| U2 | 已验证，返回既有 Information report FactType；无新增事实类型 |
| U3 | 仅静态，复用原 EventSchema；本轮独立 P-3 枚举未做 |
| U4 | 已验证，复用既有收件人 reader 与已提交事务/送达验证 |
| U5 | 已验证本矩阵读取零写入和重开；完整 R1/R2/R3 审计未重复 |
| U6 | 静态 rg/AST 清单与 13 节点专项测试；本 API checkpoint+tail 专项未做 |
| U7 | 局部验证，来源发现可用；领域主体 reader 传播筛选未做 |
| U8 | 本轮规则包与 Resolver 迁移未做，复用原报告发布路径 |
| U9 | 聚焦和 139 份选集比较已验证；当前全量和 Harness 未验证 |
| U10 | 改动文件、精确提交、原始输出与未覆盖项登记 |
| U11 | 新增 13 节点登记集，精确提交矩阵已执行 |

## 改动文件

| 路径 | 作用 |
|---|---|
| backend/app/gameplay/information_runtime.py | 新增来源发现与规范报告候选身份绑定 |
| backend/tests/test_information_source_report_read.py | 13 节点来源发现专项回归 |
| docs/verification/selection/m2-3-information-source-report.json | 永久登记本单元节点 |
| docs/verification/m2-3-siege-known-time-contract-20261204.md | 实施计划、三图与 B 的接入字段合同 |
| docs/verification/m2-3-information-source-report-a-20261207.md | 本证据 |
| docs/v2-coordination/board.md | 单元状态与后续 A/B 分工 |
| docs/v2-coordination/handoff.md | 精确提交与交付限制 |
| docs/v2-coordination/daily/2026-12-07-thread-a.md | 当日 DoD 和验证深度 |

回退静态建议按逆序 revert 修复与实现提交。未实际执行回退，任意旧基线的独立移植依赖闭包未验证。
