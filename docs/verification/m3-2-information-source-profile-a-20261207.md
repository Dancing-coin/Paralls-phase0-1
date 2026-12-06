# M3-2 Information 来源发现函数级归因

## 基线与方法

源码 HEAD `822f2cba8390baef15d92a48f6abc43c0f240bd9`，其父状态的两轮历史增长测量见 [M2-3 测量](m2-3-source-read-scaling-a-20261207.md)。本单元在原有读 API 上运行 cProfile，沿用前一单元正常 writer 生成的 256 报告、521 事件 SQLite 历史。数据库关闭后重开，三个调用各运行十次。所有正向结果均检查 report_ref、recipient、known_time 和 freshness，其他接收者均须返回 None。读取前后完整持久快照和 HEAD 均保持相等。

Python 3.12.2，SQLite 3.43.1，A/backend 导入已断言。启动前 TMPDIR/TEMP/TMP 均指向已存在的 F 盘本轮 temp 目录。原始完整脚本、环境、profile.log、三份 pstats、profile-summary.json 和 exit.txt 位于 `F:/paralls-verification/thread-a/m23-source-read-profile-20261207-01/`，进程 exit 0。

复跑时先用上一单元的 `measure_information_source_reads.py` 生成数据库，再将本轮 raw `run.py` 中的 run 和数据库路径改为对应的新 F 盘目录。脚本、十次调用次数和环境均已保留。这份 profiling 脚本留在证据根目录，仓库仅增加证据与协调记录。

## 已验证结果

| 路径 | 次数 | cProfile 累计秒 | Python 调用数 |
|---|---:|---:|---:|
| report_ref | 10 | 0.0017677 | 1647 |
| source_discovery | 10 | 0.5846073 | 595639 |
| other_recipient | 10 | 0.0175666 | 20629 |

来源发现路径的主要累计时间如下。累计时间包含子调用，表内各行存在嵌套，不能相加。

| 函数 | 调用数 | 累计秒 |
|---|---:|---:|
| read_report_for_recipient | 2560 | 0.5319008 |
| _models | 15380 | 0.4951099 |
| get_transaction | 5120 | 0.2905587 |
| model_validate_json | 12810 | 0.1917288 |
| read_stream | 7680 | 0.1673953 |
| read_events | 2570 | 0.0526590 |

逐报告读取校验占总计约 91.0%。每次来源发现处理 256 份同源同接收者报告，十次共触发 2,560 次逐报告校验及 5,120 次事务收据读取。直接 report_ref 的十次读取总计约 0.00177 秒，来源发现约 0.58461 秒。这是仪器化累计耗时，不能作为非仪器化 p95。

## 仅静态解释与优化边界

当前 `read_report_for_source` 需要找出实际送达、仍有效且绑定精确原始来源的最早报告。`read_report_for_recipient` 验证 canonical stream、schema、principal 收据、送达事件与 revision、时间区间、过期及撤销。最终比较 `(known_time, report_ref)`。相关交互、架构及数据流图见 [获知时间合同](m2-3-siege-known-time-contract-20261204.md)。

M3-2 正式计划要求以 head 为键复用 `StoreReadSnapshot`，逐域测量后再改。该类当前仅复用事件元组。profile 中来源发现的所有 read_events 累计为约 0.05266 秒，即约 9.0%，且包含子调用。仅消除这些调用仍会留下逐报告 stream 与收据验证成本。这个比例是本夹具的局部归因，尚未验证真实缓存收益。

后续可在 Information 自有文件中评估同 head 下的事件快照采用。若扩展到收据或验证结果缓存，须先明确可失效的权威状态、历史 tick、撤销/过期、持久重开以及损坏数据的拒绝行为，并加等价性与失效验证。当前没有证据支持修改共享 EventStore，也没有实现任何新缓存或提前返回路径。

B 在组合 reader 时仍应保留原始来源 revision 与实际获知时点。逐个历史 revision 调用此接口的总体开销尚未测量。本轮未实现 B reader，亦未验证其调用频率。现有 source API 的使用无需 B 补充事实输入。

## DoD 与剩余项

| 项 | 等级与范围 |
|---|---|
| U1 | 仅静态，沿用 Owner 分类 |
| U2 | 已验证有限范围，读取正常持久事实 |
| U3 | 仅静态，无 schema 或图注册变更 |
| U4 | 已验证三个 helper 各十次调用 |
| U5 | 已验证读前后快照相等、SQLite 重开，完整回滚审计未重跑 |
| U6 | 仅静态沿用既有 replay 合同，本轮未跑 checkpoint + tail |
| U7 | 部分，recipient 结果已断言，主体传播/session 集成未覆盖 |
| U8 | 未做内容或存档迁移 |
| U9 | 已验证 profiling 与输出断言，pytest、登记/冻结选集、全量和 Harness all 未运行 |
| U10 | 证据、board、handoff H-A-563 与 daily 已记录 |
| U11 | 未新增域迁移或 pytest 节点，选择集未改 |

本单元完成来源 helper 的有界归因。M3-2 缓存推广、M2-3 传播推广、完整 U7/U9 和 Architecture v2 仍未完成。生产 D6、冷启动、并发、4096 事件和混合历史、部署、实时 Unreal、完整 siege 未覆盖。H-A-552/H-A-558 既有归属阻塞保留。本单元无需新的业务规则裁定。实际 revert 和独立移植未执行。
