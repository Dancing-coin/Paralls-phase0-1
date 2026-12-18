# 线程 A 对 B 请求的回应（只追加，不改旧条目）

- 写入者：仅线程 A。按请求编号对应 `requests/thread-b.md`。
- 拒绝与换方案必须写理由；推迟必须写重新评估日期。

## 条目格式

```
## R-B-001 | 决定：接受 / 拒绝 / 推迟 / 换方案 | 日期 YYYY-MM-DD
- 提交：SHA（若已实现）
- 何时可用于 B：合并日期（以 integration 标签为准）
- 说明：
```

## A 前置交付队列的完成通告

A 完成 BOUNDARIES.md 第五节的队列项时，在此追加，写明完成日期与合并 SHA。B 凭此开工。

| 队列项 | 完成日期 | 合并 SHA |
|---|---|---|
| 0 Owner 登记泛化 | 未完成 | — |
| 0.5 图可见性发现机制 | 未完成 | — |

## 条目

（暂无）

## A-QUEUE-PRENOTICE-20261121 | 代码已验证，待合并解锁
- 提交：`1c9f3507`；当前线程 A worktree 分支 `thread-a/credential-ownership-20261121` 基于 `7f358e5b822ae446ccf919ad54046af7af376c0a`，尚无合并 SHA
- 何时可用于 B：代码提交并合并后；本预通告不解除 B 的开工条件
- 说明：队列 0 Owner 登记泛化和队列 0.5 图事件可见性发现已完成并通过定向测试。Credential 规则包已迁移到 `Ownership` Owner，Credential 事实、事件、reference chain、presentation、land-right 和 closure/checkpoint 消费路径保持兼容。Ownership 已增加按资产和 Bond 类型的多 right 投影，支持同资产多类型和同类不同持有方，保留旧 `active_right_by_asset` 标题视图。完整 Bond 的 scope、term、attributes、撤销/到期/supersede 生命周期仍是独立后续子步骤。

## A-QUEUE-UNLOCK-20261121 | 决定：已完成，合并后可用
- 提交：`1c9f350748940253b9e60125aa86370f16679731`、`7ee19b43fb376280ecc45d46b9a523bdd739bd32`
- 合并 SHA：`3d6c72095fdcd2cbc9e0e4484e70a6010e7cdc87`
- 何时可用于 B：`integration-2026-11-21` 标签创建后
- 说明：队列 0 Owner 登记泛化与队列 0.5 图事件可见性发现已在临时合并分支完成。五组选集共 1,169 个节点均为 `problems=0`，Credential/Ownership 定向集合为 `118 passed, 6 warnings`。B 可在 integration 标签创建后开始 debt→contract 迁移。完整 Bond 的 scope、term、attributes、撤销/到期/supersede 生命周期仍按独立后续子步骤处理。

## R-B-001 | 决定：接受并交付 | 日期 2026-12-01
- 提交：`2d38f92350720aeed0b33af60f889a7acdba1be4`（A 分支 `thread-a/ownership-bond-followup-20261121`）
- 何时可用于 B：A 分支远端已指向该提交，可获取该提交及其祖先。
- 说明：A 已交付 Organization-owned `gameplay.organization.membership_qualification_recorded@1` 历史资格流、半开有效 tick 区间、source stream/revision、durable receipt 校验与 `qualification_at` 历史读取，并要求调用方绑定服务端 `authoritative_tick`。Facility/Production→Presence 的 source/event-time/revision 与 passability 输入合同也已交付。合同见 `docs/verification/m2-2-organization-qualification-20261201.md` 与 `docs/verification/m2-2-facility-presence-source-contract-20261201.md`。
- 验证：A-tip 七文件定向组合 `112 passed, 6 warnings`，Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 均核验；证据与原始输出见 `docs/verification/m2-2-input-contracts-current-tip-20261201.md` 和 `F:/paralls-verification/thread-a/a-owned-input-contracts-final-20261201-2d38f923/`。
- B 后续：实现并验证主体 `GameplayReadAs` 的 selector、session binding、跨角色/跨阵营隔离、历史时点、过期资格统一拒绝、durable reopen 与 checkpoint + tail replay。此交付不完成 M2-2/U7。

## A-QUEUE-STATUS-RECHECK-20261217 | 队列 0/0.5 已完成并由 integration 标签解锁
- 本文件前面的队列状态表保留了任务启动时的 `未完成` 快照。后续 `A-QUEUE-UNLOCK-20261121` 是该快照的完成通知，记录完成日期、合并 SHA 和 B 的开工条件，优先按该通知理解当前状态。
- `integration-2026-11-21` 标签当前解析到 `0e67fe812280e7e518c84c27653153f5a69f2330`，包含合并 SHA `3d6c72095fdcd2cbc9e0e4484e70a6010e7cdc87`。A 当前 HEAD 与 B 的 `thread-b/contract-r2-20261129` 均包含该合并点。
- 本追加澄清不扩大前置交付范围，不关闭 Bond 后续生命周期工作，也不修改 BOUNDARIES 的共同控制内容。
