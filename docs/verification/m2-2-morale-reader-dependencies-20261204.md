# M2-2 Morale 正向读取依赖验证

## 独立交付

| 请求 | 提交 | 交付状态 |
| --- | --- | --- |
| R-B-003 Organization 层级引用 | A 原始修复 `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b` | 独立交付 `9761ce2f836c134dd838a60f94ba70a301b10d4b`，已推至 `origin/thread-a/organization-qualification-ref-20261204`。其直接父提交是 `cd79102589670d64ac8d8b342dd91673c4d710e3`。 |
| R-B-002 Pool 初始化时间与 Morale 透传 | `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`、`4b2caed10e5edee433f2004cb55761eab4d56b9a`、`7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` | 已在 A 实现并通过下方组合验证。integration 仍缺 Pool runtime/schema、Morale runtime、OwnerCommitBuilder、Organization 守军名单读取及 GameplayReadAs，三笔补丁需要这些底座。 |

Organization 独立交付相对父提交只有 `organization_qualification_runtime.py` 与 `test_organization_qualification_runtime.py` 两个路径。此前已按该 SHA 隔离运行资格测试，`40 passed, 2 warnings`，包含层级引用持久重开和畸形引用拒绝。现有资格底座属于 `integration-2026-12-03`，具体合入提交见 H-A-375。独立修复待合并执行者推进。原始输出位于 `F:/paralls-verification/thread-a/orgqual-int-verify-20261204-01/`。

## A 与 B 的隔离组合

在 A `0c448e32077ad92653ae45566e382ca6d9f5ee25` 上隔离拣取本机 B reader `e2e79a32b46fef5b5c1932be63a56ba4fec889c9` 无冲突，组合 SHA 为 `9cbacbce7bb8bbc8019b64d772fa03db08f6c8b6`。B 可在这个 A 基线上重放自己的 reader 提交并继续验证。

Python 3.12.2、SQLite 3.43.1，`PYTHONPATH` 指向隔离检出的 backend，`app.__file__` 落在该检出内。使用 F 盘独立 TEMP/TMP 和 basetemp，从检出根目录执行下列 pytest 参数。

```text
-m pytest -q -p no:cacheprovider --basetemp <run>/pytest backend/tests/test_morale_read_as.py backend/tests/test_morale_refold_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py
72 passed, 2 warnings in 1.95s
```

独立探针在同一组合上使用真实的 `MoraleRefoldAuthority.initialize(event_time=5)` 和 `OrganizationQualificationAuthority.record`，向 SQLite 写入士气初始化与资格授予。固定 case 见下表。资格选择器为 `faction:zhaoling-garrison`，授予区间为 `[10, 30)`，查询使用 `authoritative_tick=30`。

| 已验证情形 | 结果 |
| --- | --- |
| 初始化时间和幂等 | 持久事件时间为 5。相同时间重试成功，换时间返回 `PoolError("idempotency_key_reused")`，零写入。 |
| 重开后有效资格 | `organization:garrison:east@1` 下，`character:garrison-reader` 以 `role:garrison-defender@1` 在 tick 10、29 读到 `100`，来源事件时间为 5。 |
| 未生效、过期和隔离 | tick 9、30 无事实。tick 10 换主体或换角色均无事实。快照在读取前后相同。 |

原始日志与探针脚本位于 `F:/paralls-verification/thread-a/m2-2-a-b-morale-20261204-01/`。初次探针用返回值判断变更时间的重试，实际接口抛出 PoolError。最终探针校验了具体错误码和零写入。

## 仍待验证

B 仍负责 reader 的跨阵营、真实伤亡后的正向 100→75、checkpoint + tail replay 和 U7 验证。此次组合未跑冻结选集、全量或 Harness all。生产 session binding、权威时钟装配、路由和 Gate 数值仍待各自工作项。Presence 继续等待其权威来源与时间合同。
