# M2-3 来源发现 helper 历史增长测量

## 范围与基线

本单元是现有读取路径的测量，源码 HEAD 为 `5b62b713f7fb2b9edb3d0ade0857c7ae28a3dff8`。新增可复跑测量脚本，修正账本中 Presence 历史资格的陈旧状态。既有交互、模块和数据流三图见 [获知时间合同](m2-3-siege-known-time-contract-20261204.md)。

使用现有测试夹具的正常 Organization、LifeState、Morale 和 Information writer 生成事实。每种存储依次发布 1、16、64、256 份报告，同一接收者、同一原始 Morale 来源，报告名为 bench-0000 至 bench-0255。原始来源 tick 5，报告发布/获知 tick 12，有效区间 [10,60)，查询 tick 15。事件总数依次为 11、41、137、521。SQLite 在每个规模测量前关闭重开。

每个规模先预热三次，再测量 25 次，交替调用顺序。比较直接 report_ref、精确 source_event_id 发现和其他接收者拒绝。正向结果必须为首份报告、原接收者、known_time 12 和 freshness 3，其他接收者必须返回 None。每个规模读取前后的完整持久快照必须相等，运行结束 HEAD 必须与起点相等。p95 为排序后的 nearest-rank 第 24 个样本。

## 已验证结果

下表单位为毫秒，每格为首轮 / 可复跑脚本复验。两个进程均 exit 0，断言均满足。

| 存储 | 报告数 | 事件数 | 直接报告 p95 | 来源发现 p95 | 其他接收者 p95 |
|---|---:|---:|---:|---:|---:|
| memory | 1 | 11 | 0.100 / 0.101 | 0.113 / 0.117 | 0.017 / 0.017 |
| memory | 16 | 41 | 0.103 / 0.103 | 1.896 / 1.664 | 0.066 / 0.063 |
| memory | 64 | 137 | 0.164 / 0.114 | 7.781 / 6.876 | 0.280 / 0.207 |
| memory | 256 | 521 | 0.203 / 0.180 | 36.770 / 36.634 | 1.122 / 0.975 |
| sqlite | 1 | 11 | 0.159 / 0.144 | 0.184 / 0.185 | 0.039 / 0.040 |
| sqlite | 16 | 41 | 0.145 / 0.138 | 2.407 / 1.668 | 0.158 / 0.131 |
| sqlite | 64 | 137 | 0.099 / 0.154 | 6.129 / 6.770 | 0.319 / 0.409 |
| sqlite | 256 | 521 | 0.214 / 0.226 | 60.884 / 53.493 | 3.110 / 3.346 |

首轮原始输出、完整样本、环境和脚本位于 `F:/paralls-verification/thread-a/m23-source-read-scaling-20261207-01/`。复验的环境、完整样本和 exit.txt 位于 `F:/paralls-verification/thread-a/m23-source-read-scaling-rerun-20261207-01/`。Python 3.12.2，SQLite 3.43.1，Windows 11，A/backend 导入路径正确。两轮 Python 启动前的 TMPDIR/TEMP/TMP 均使用已存在的首轮 F 盘 temp 目录，SQLite 数据库各在本轮 output/temp 下。

## 复跑命令

以下 output 必须使用尚不存在的目录。脚本保留正常写入、SQLite 重开、全部读取结果断言和快照断言。它依赖当前仓库的三个测试夹具，未复制 writer 实现。

```powershell
$repo = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121'
$python = 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe'
$env:PYTHONPATH = "$repo\backend"
$env:TEMP = 'F:\paralls-verification\thread-a\m23-source-read-scaling-20261207-01\temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& $python "$repo\docs\verification\measure_information_source_reads.py" --output 'F:\paralls-verification\thread-a\m23-source-read-scaling-rerun-20261207-01'
```

## 仅静态解释与后续

`InformationAuthority.read_report_for_source` 枚举报告事件，精确匹配接收者与来源后逐一调用 `read_report_for_recipient`，最终按 `(known_time, report_ref)` 取最小值。后者逐份验证报告、送达、收据和撤销。两轮结果显示本夹具下同源报告 fanout 增加伴随来源发现耗时增长。具体函数耗时归因需后续 profiling，当前尚不能确定主要开销来自撤销扫描、反序列化还是收据验证。

M3-2 后续优化必须保留 canonical report stream、精确 source revision、真实送达、撤销、到期和最早可见获知时间语义。现有输出不得用报告名或首个候选替代权威检查。

本轮 helper 工作负载与 D6 的生产读取、对照路径和事件规模不同，未执行正式 D6 预算验收。两轮各 25 样本仅覆盖同源同接收者扇出，未测混合无关历史、4096 事件、冷启动、并发、TCP/session 延迟或时间侧信道。生产发布配置和 Presence 观察依据仍需各自合同。

## DoD 等级与未覆盖

| 项 | 等级与范围 |
|---|---|
| U1 | 仅静态，沿用现有 Owner 与分类 |
| U2 | 已验证有限范围，正常事实输入和三类读取输出 |
| U3 | 仅静态，未做 EventSchema 或 P-3 变更 |
| U4 | 已验证 helper 正常调用，未覆盖生产 session 组合 |
| U5 | 已验证读取快照相等和 SQLite 重开，完整 R1/R2/R3 审计未重跑 |
| U6 | 未新增回放测试，上一单元 checkpoint + tail 证据单独记录 |
| U7 | 部分，底层 recipient 拒绝已测，B 主体传播集成未覆盖 |
| U8 | 未做包迁移 |
| U9 | 已验证两轮测量与语法编译，本单元未运行 pytest、登记/冻结选集、全量或 Harness all |
| U10 | 本证据、board、handoff H-A-562 与 daily 已登记 |
| U11 | 未新增迁移单元或 pytest 节点，选择集沿用既有登记 |

当前运行时与既有测试未修改。本轮证据不能替代上一单元 7d60bf76 的精确提交验证。完整 U7/U9、部署、实时 Unreal 和完整 siege 仍未覆盖。H-A-552/H-A-558 的共享或归属未定失败继续保留。需要负责人或对应维护者处理这些既有归属阻塞，本测量本身无需新增业务裁定。实际 revert 和独立移植未执行。
