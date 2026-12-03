# M3-3 weather-front construction fanout replay receipt validation

日期：2026-12-04
代码提交：`fa8089abb80b8b694522453ebba06eeffefc1e1b`

## 缺陷与修复

`ConstructionProductionAuthority.settle_canonical_weather_front_maintenance_fanout` 的 duplicate 分支只检查两个 obligation 引用和天气传播 payload，然后直接返回索引中的结果。损坏 `resulting_stream_revisions` 时该分支仍可能报告 committed。现在先用共享 `replay_duplicate` 校验持久幂等记录、事务、命令、事件向量、事件身份、全局序列范围和完整 stream revision map，再验证两个目标 stream、project visibility、causation、correlation、run、obligation 与天气传播 payload。拒绝仍返回 `idempotency_key_reused`，不会写入。正常 fanout、来源检查和事件结构未改。

## 精确提交验证

在 detached worktree `F:/codex-temp/a-weather-fanout-verify-fa8089ab/` 对提交 `fa8089abb80b8b694522453ebba06eeffefc1e1b` 运行。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向该 detached worktree 的 `backend/app/__init__.py`，`PYTHONPATH` 指向同一 worktree 的 `backend`。

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_infra_ecology_weather_front_construction_fanout.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py
```

原始结果为 `73 passed, 2 warnings in 1.80s`，退出码 0。该组包含新增损坏回执拒绝测试，以及 B 报告的 Pool 初始化时间、层级 Organization 引用和 Morale 首次写入时间定向测试。日志为 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-03/focused.log`，环境日志在同目录 `environment.log`。

新增 fanout 选择集 `docs/verification/selection/m3-3-weather-front-construction-fanout-replay.json` 验证已有精确 duplicate、变更 duplicate、以及 checkpoint + tail replay 路径。冻结比较器结果为 `selected=2 problems=0 improvements=0`。摘要 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-05.log`，逐节点输出在同名目录。

冻结五组选集在精确代码提交运行，结果如下。

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

所有原始比较输出位于 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-03/`。

## 执行记录与范围

首次从 `backend/` 子目录运行时，测试收集因 `backend.tests` 导入路径失败，退出码 2。随后从 worktree 根目录运行通过。另一次选择集调用因预先创建了比较器要求为空的输出目录而退出，之后使用全新目录重跑并通过。两次原始记录分别保留在 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-01/` 与 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-04/`。

此代码与测试可独立回退：`git revert fa8089abb80b8b694522453ebba06eeffefc1e1b`。没有改持久事件合同、存储核心、integration 或 main。全量 backend、Harness all、全部登记选择集、其它损坏字段变体及 durable reopen 未在本单元运行。Construction/Production 仍未列入 BOUNDARIES 的正式文件归属，本次有限代码范围已记入 `docs/v2-coordination/comms/2026-12-04-thread-a.md`。本修复仅关闭一条 M3-3 replay 路径，M3-3 和 Architecture v2 均未完成。

推送前 P-1 扫描覆盖该代码提交与本次证据、选择集和协调文档的新增行，共五类凭证模式，结果为 `credential_pattern_hits=0`。原始输出为 `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-03/p1-scan.log`。
