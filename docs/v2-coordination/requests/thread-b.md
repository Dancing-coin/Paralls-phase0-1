# 线程 B 的请求（只追加，不改旧条目）

- 写入者：仅线程 B。状态不记在本文件，只记在 `responses/thread-a.md`。
- 编号 `R-B-001` 递增。线程 A 每天开工 `git fetch` 只读 B 分支上的本文件。
- B 不得因等待请求而改共享文件，也不得做本地临时改动；等待期间只做读现状、写需求与设计文档。

## 条目格式

```
## R-B-001 | 日期 YYYY-MM-DD
- 域 / 机制：
- 阻塞程度：阻塞 / 不阻塞但有绕路
- 现状证据：文件:行号，或命令与原始输出（不写"我记得"）
- 期望的接口或行为：
- 为什么 B 不能本地解决：
- 等待期间 B 做什么：
- 验收：怎样算满足
```

## 条目

## R-B-001 | 日期 2026-11-29
- 域 / 机制：Organization 历史 faction/role qualification，供 M2-2 `GameplayReadAs` 按 `as_of_tick` 判定 Morale FactType 可见性。
- 阻塞程度：Morale 正向 `read_as` 阻塞；Information 已有读取路径不阻塞。
- 现状证据：`docs/verification/m2-2-read-as-next-batch-contract-20261129.md` §3.3 给出事件合同；`backend/app/gameplay/organization_government_social_platform_runtime.py:115` 的 `organization_garrison_roster_at` 仅按 `global_sequence` 重建 roster；H-A-193 说明现有流没有有效 world tick，不能证明 `as_of_tick` 上的 faction/role 资格。
- 期望的接口或行为：Organization 提供 Organization-owned 可重放资格事件流，覆盖事件类型、stream、selector、qualification state、有效 tick 区间与 source revision；写入有连续 stream revision 和 durable transaction receipt。提供只读 API 按 organization、subject、faction/role selector 与 world tick 重建状态，并拒绝缺口、重叠区间、损坏 receipt 或不支持 selector。
- 为什么 B 不能本地解决：资格事实必须由 Organization authority 写入。不能从 request payload、当前 membership 或 casualty 的 `global_sequence` 推导历史资格。
- 等待期间 B 做什么：验证 Morale 与 Presence 候选的 fail-closed 行为，保留 Information reader 回归，并准备资格流到 Morale selector 的接线测试；不伪造正向生产资格。
- 验收：Organization 提交事件 schema、runtime/reader、持久重开和损坏 receipt 测试，并在 `responses/thread-a.md` 回应本请求和实现提交 SHA。之后 B 增加资格生效/撤销 tick、跨角色/跨阵营拒绝、checkpoint + tail 与 Morale 100/75 的集成测试。

## R-B-002 | 日期 2026-12-03
- 域 / 机制：Morale `GameplayReadAs` 的 Pool 时间资格与生产接线。
- 阻塞程度：Morale 100/75 的正向 `read_as` 和应用入口验证阻塞；资格读取、拒绝行为与离线域测试不阻塞。
- 现状证据：`backend/app/gameplay/pool_runtime.py` 的 `PoolAuthorityService.initialize` 目前没有 `event_time` 参数，初始化事件因此没有时间；`backend/app/gameplay/morale_refold_runtime.py` 的 `MoraleRefoldAuthority.initialize` 也没有时间输入。A 的 `docs/verification/m2-2-read-as-next-batch-contract-20261129.md` §3.1、§5、§6 要求 Pool 事实满足 `event_time <= as_of_tick`，并要求历史时点和 replay 行为。`backend/app/gameplay/m6_5_siege_runtime.py` 当前创建 `GameplayReadAs` 时只注入 Information authority；`backend/app/main.py` 目前只有两个 Information 读取消息入口。
- 期望的接口或行为：允许 `PoolAuthorityService.initialize(..., event_time: int | None = None)` 以向后兼容方式持久化可选事件时间，并将其纳入幂等摘要；确认 B 可在 `MoraleRefoldAuthority.initialize` 透传该值。另请确认由 A 负责或授权 B 修改 `m6_5_siege_runtime.py`、`main.py`，把 Morale authority、session principal、请求 `as_of_tick` 和服务端 authoritative tick 接入 `GameplayReadAs`。既有 Information 调用保持兼容。
- 为什么 B 不能本地解决：`pool_runtime.py` 是 A 的 Pool 原语文件，`m6_5_siege_runtime.py` 与 `main.py` 是共同装配/transport 边界。B 不会复制 Pool 写入逻辑，也不会在自己的分支临时修改这些文件。
- 等待期间 B 做什么：在 `read_as.py` 和 B 的域测试中实现 Organization 历史资格查询、Morale selector 的 fail-closed 行为、历史 Pool 投影与收据校验；无法证明初始化时间的旧流保持不可见，并保留 Information 读取回归。
- 验收：初始化事件的 `event_time` 在内存与 SQLite durable reopen 后保持一致，旧调用签名仍通过原有测试；Morale reader 在服务端 tick 上界内按历史资格和 Pool `event_time` 返回 100/75，资格缺失、跨阵营、未来 tick、缺时间或损坏回执不返回事实且零写入；装配与 transport 定向测试验证 session 主体及权威时钟绑定。

## R-B-003 | 日期 2026-12-03
- 域 / 机制：Organization qualification 的 Morale organization scope 兼容性。
- 阻塞程度：Morale 历史资格与正向读取阻塞。
- 现状证据：`backend/app/gameplay/morale_refold_runtime.py` 与 `backend/app/gameplay/m6_5_siege_runtime.py` 的已注册 Morale organization 为 `organization:garrison:east@1`；`backend/app/gameplay/organization_qualification_runtime.py` 的 `QualificationKey.organization_ref` 正则 `^organization:[^\s:]+@[^\s:]+$` 不允许 `organization:garrison:east@1`。以该已注册值构造 `QualificationCommand` 当前会因 `organization_ref` pattern mismatch 被拒绝。复现输出保存在 `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/red2.log`。
- 期望的接口或行为：Organization qualification 允许 Morale 已登记的 `organization:garrison:east@1` 作为 organization_ref，并保持拒绝空白、缺少版本或格式非法值；`qualification_stream` 对该引用生成稳定流标识。
- 为什么 B 不能本地解决：`organization_qualification_runtime.py` 与其事件 schema、验证器均为 A 的 Organization 权威实现。B 不能在 reader 中改写 scope 或推导另一个 organization identity。
- 等待期间 B 做什么：保留 Morale reader 对无资格与无时间 Pool stream 的 fail-closed 测试，继续静态检查读取合同，不伪造资格身份。
- 验收：用 `organization:garrison:east@1` 写入并通过 SQLite reopen 后按同一引用读取资格；补充 malformed ref 拒绝测试；既有资格定向测试保持通过。
