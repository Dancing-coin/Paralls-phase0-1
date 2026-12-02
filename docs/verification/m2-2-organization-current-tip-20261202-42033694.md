# M2-2 A-owned Organization qualification contract at current tip

日期 2026-12-02。本文把 A 已实现并重新验证的 Organization 历史资格输入整理为 B 可直接接线的 `read_as` 输入合同。Information report/knowledge recipient-private FactType 已由 B 交付，本文件只补足下一批仍缺的权威资格输入，不声称 M2-2/U7 完成。

## 1. 支持名单与优先级

| 优先级 | 输入 FactType / event | Owner | 状态 |
|---|---|---|---|
| P0 | `gameplay.organization.membership_qualification_recorded@1` | Organization / `actor_gameplay.organization_government_social_domain` | A 已实现并验证，可供 B 作为 role/faction 资格源 |
| P1 | `place:{gate_ref}:passability` 及 `gameplay.presence.place_passability_changed` | Population Presence | A 已有来源合同，主体 `read_as` 仍由 B 接线 |
| 参考 | Information report / recipient-private knowledge FactType | Information | B 已交付并验证，A 不重复接线 |

若 P0 的生产调用方没有登记守军名单来源，B 必须返回资格 `unknown`，不能把普通 membership/delegation/population roster 推断为守军资格。

## 2. P0 字段与读取合同

资格键为 `organization_ref`、`subject_ref`、`selector`，selector 仅接受 `role:<name>` 或 `faction:<name>`。记录字段包括 `qualification_state`（`granted`、`revoked`、`unknown`）、半开区间 `[effective_from_tick, effective_to_tick)`、`recorded_at_tick`、`source_stream_id`、`source_revision` 和 `supersedes_event_id`。

事件必须是 schema v1、visibility `project`、事件时间等于 `recorded_at_tick`，事件 stream 必须等于 `qualification_stream(...)`，revision 连续且 receipt/transaction 完整。每个资格键有独立 stream，不能跨 subject、organization、role 或 faction 借用结果。

## 3. `as_of_tick` 与历史重建

B 先由 session binding 提供主体，再从 authoritative clock 取得上界。`as_of_tick` 必须是非负整数且不超过 authoritative tick。调用 `qualification_at(store, ..., as_of_tick, authoritative_tick)`，按 `recorded_at_tick <= as_of_tick` 和有效区间重建最后一条合法记录。grant 返回 `allowed`，revoke 或已过期 grant 返回 `denied`，缺历史、断档、损坏 receipt、缺时间、schema/payload/revision 不一致或显式 unknown 返回 `unknown`。

组织资格的事件流、revision、有效 tick 和 receipt 都参与 checkpoint + tail replay。checkpoint 只保存已验证的历史前缀，tail 必须继续按 stream revision 和 `as_of_tick` 校验，不能把当前态投影回历史时点。

## 4. 结果与错误码

| 条件 | 读取结果 | 提交/生产行为 |
|---|---|---|
| 合法资格和来源 | `allowed` | B 可继续读取 |
| revoke、过期、selector 不匹配 | `denied` | 不得读取另一资格 stream |
| 无守军名单生产者、缺流、断档、损坏 receipt、未知状态 | `unknown`，建议映射 `read_as_qualification_unavailable` | 拒绝且零写入 |
| `as_of_tick > authoritative_tick` 或类型非法 | `unknown` | 拒绝且零写入 |
| 重复命令且 durable receipt 完整 | 原结果 `duplicate_replayed` | 不新增事件 |
| 同幂等键但命令或 receipt 不一致 | 错误 | 零写入 |

## 5. 跨主体和生命周期行为

跨角色、跨阵营和跨组织读取必须使用请求主体自己的 session binding 与对应资格键。历史时点按资格和 Presence 来源的事件时间交集判断。过期资格在区间右端点返回 `denied`。持久重开与 checkpoint + tail replay 必须和连续重放得到相同资格状态及 revision vector。缺资格或状态未知不能降级为 denied 或 allowed。

Presence 输入合同复用 `docs/verification/m2-2-facility-presence-source-contract-20261201.md`。其 breach、assessment、place passability 事件须携带 source event IDs、source/read stream revisions 和 event_time，缺来源时间或 pinned revision 不一致时为 `unknown`，不产生 Place 写入。

## 6. 读取方、生产者和回放证据

静态 `rg` 输出见 `F:/paralls-verification/thread-a/m2-2-organization-current-tip-20261202-42033694/rg-contract.log`。核心生产者为 `OrganizationQualificationAuthority.record`，读取方为 `qualification_at`，schema 为 `organization_qualification_event_schema.py`，回放参与者为 `_history`、`replay_duplicate` 与 `GameplayEventStore`。当前代码中 `qualification_at` 只有自身和对应测试调用，`record` 只有测试调用，未发现守军名单生产 writer。`GameplayReadAs`、session binding、authoritative clock 和 FactType registry 的 subject-facing 接线仍由 B 提供。

对 `GameplayReadAs`、Information report、Presence source 的名称匹配和调用枚举属于静态证据，不能替代运行时正向读取证明。

## 7. 接线位置

B 应在 `GameplayReadAs` 读取入口先解析 session binding 和 authoritative clock，再调用 `qualification_at`，随后读取 Information 或 Presence FactType。Information 的事件 schema/fact registry 继续使用现有生产注册入口。P0 资格事件 schema 位于 `backend/app/gameplay/organization_qualification_event_schema.py`，实现位于 `organization_qualification_runtime.py`。A 不修改共同存储核心或 B-owned reader。

## 8. 最小测试向量与选择集

1. tick 10 grant，tick 30 `effective_to_tick`，`as_of_tick=29` 为 `allowed`，`as_of_tick=30` 为 `denied`。
2. role 与 faction 使用不同 selector stream，跨 selector 读取不得共享资格。
3. 缺资格、显式 unknown、断档或损坏 receipt 返回 `unknown` 和 `read_as_qualification_unavailable`，零写入。
4. authoritative tick 小于请求 tick 返回 `unknown`，不读取未来事件。
5. durable close/reopen 后重建资格历史，结果与连续重放一致。
6. checkpoint 后追加一条 revoke，tail replay 在有效 `as_of_tick` 纳入 revoke，旧时点仍保留 grant。
7. Presence breach 无独立 assessment 时 Place stream revision 不变。

本轮 A-owned 定向命令实际结果为 `110 passed, 6 warnings`，原始输出为 `F:/paralls-verification/thread-a/m2-2-organization-current-tip-20261202-42033694/focused-correct.log`。环境为 Python 3.12.2、SQLite 3.43.1，`app.__file__` 位于当前 A worktree。

## 分级结论

- 已验证：P0 qualification runtime、Presence 输入合同相关测试、receipt/revision/unknown/零写入边界。
- 仅静态：生产守军名单调用方、B 的 `GameplayReadAs`、session binding、authoritative clock、FactType registry 的 subject-facing 组合接线。
- 仍需 B/负责人输入：登记守军名单生产者及其 source stream/revision，完成 Morale/Presence 正向读取、跨角色/跨阵营、过期、持久重开和 checkpoint + tail replay。生产 Gate 数值仍未配置，未修改 integration。:codex-annotation{index="1" id="17339661-cf3e-4ee5-9328-6b852ae4d71a}
