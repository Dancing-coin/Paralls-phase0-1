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
