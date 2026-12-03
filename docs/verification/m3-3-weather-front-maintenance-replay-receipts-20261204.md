# M3-3 weather-front construction maintenance replay receipt validation

日期：2026-12-04
代码提交：`4d24908ded9cd36bf0321e022361efa02a663547`

## 缺陷与修复

`ConstructionProductionAuthority.settle_canonical_weather_front_maintenance` 的重复提交路径原先在找不到 event 时仍可返回已有 receipt，找到时只比较 obligation 与天气传播对象，未核验事务或完整 receipt vector。伪造 `resulting_stream_revisions` 时返回 committed。修复先经共享 `replay_duplicate` 校验完整持久回执，再比对 obligation 和完整传播对象。无效结果继续使用 `idempotency_key_reused`。Ecology source 检查、事件字段及正常提交行为保持不变。

TDD RED 输出：`F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-red-20261204-01/red.log`。精确提交环境：Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A 工作树，`PYTHONPATH` 指向 A 的 `backend`。环境日志：`F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-20261204-02/environment.log`。

## 精确提交验证

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_infra_ecology_weather_front_construction_edge.py
```

原始结果：`12 passed, 2 warnings in 0.32s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-20261204-02/focused.log`。

`docs/verification/absorb-main-3bf3418e/compare_selection.py` 结果：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-weather-front-maintenance-replay.json` | 3 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

比较原始输出：`F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-20261204-02/`。

## 回退与未覆盖

该代码和测试可通过 `git revert 4d24908ded9cd36bf0321e022361efa02a663547` 独立回退。没有改变事件合同或存储核心。

本单元未运行全量 backend、全部登记选择集、Harness all、其它损坏回执字段或 durable reopen。最近记录的全量 backend 在较早 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复仅关闭一条 M3-3 路径，M3-3 整体仍进行中。
