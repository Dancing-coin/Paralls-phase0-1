# M2-2 `read_as` 下一批合同与证据（2026-11-29）

## 范围与状态

本文件为线程 A 给线程 B 的下一批 `GameplayReadAs` 合同。它以当前已验证的 Information recipient-private 读取为基线，优先定义 Morale，记录 Presence 的阻塞状态。本文只定义可实施边界和验证向量，本轮没有修改运行时代码、EventSchema、FactType registry 或生产 Gate。

结论分三类。

- **已验证**：Information 的两个 recipient-private FactType、session binding、权威时钟上界、事件持久化与 checkpoint + tail replay 读取行为。
- **仅静态**：Morale 的 FactType、Pool EventSchema、组织 roster 的 global-sequence 重建、LifeState 输入和现有接线位置。
- **仍需负责人输入**：可用于 `read_as(as_of_tick)` 的 Organization 历史资格事实流，Presence 的权威 breach/impact 来源及其时间资格合同，生产 Gate 参数。

## 1. 当前基线：Information

| FactType | Owner | scope | visibility | selector | EventSchema | 当前状态 |
|---|---|---|---|---|---|---|
| `fact:information:siege:report` | `Information` | `{report_ref}` | `private`, delivery `actor:<recipient>` | `recipient_of(subject)` | `gameplay.information.siege_report_published@1` | 已验证生产 reader |
| `fact:information:siege:report_knowledge` | `Information` | `{report_event_id}` | `private`, delivery `actor:<recipient>` | `recipient_of(subject)` | `gameplay.information.knowledge_updated@1` | 已验证生产 reader |

Information reader 要求报告或知识事件的 `event_time <= as_of_tick`，delivery 的 `known_at_world_tick <= as_of_tick`，并校验 source stream、source revision、有效时间窗、过期和撤销。知识读取还校验 delivery 因果关系及完整 durable receipt。事件缺失、资格不满足或历史状态无法重建时返回空 projection，WebSocket 层将其映射为 `information_*_read_unavailable`。

## 2. 下一批 FactType 矩阵

| 优先级 | FactType | Owner | scope | visibility | selector | EventSchema | 生产来源 | read_as 状态 |
|---|---|---|---|---|---|---|---|---|
| 1 | `fact:unit:garrison-east:morale` | `Morale`（Native） | `{organization_ref, role_ref}` | `faction`, `learnable_by=[faction:zhaoling-garrison]`, channel `report`, permanent | `faction:zhaoling-garrison`，最终必须由历史资格 reader 证明 | `gameplay.pool@1`，具体为 `gameplay.pool.initialized` / `gameplay.pool.adjusted` 等 v1 | `MoraleRefoldAuthority`，输入为 Organization roster 与 LifeState death stream | **可定义，待资格时间合同后实现** |
| 2 | `fact:place:gate-03:passability` | `Presence` | `{place_ref}` | `faction`, `learnable_by=[faction:zhaoling-garrison]`, channel `direct`, permanent | `faction:zhaoling-garrison`，最终必须由历史资格 reader 证明 | `place@v1`，`gameplay.presence.place_passability_changed` / `...confirmed` v1 | Facility/Production breach 或 impact 提交后的 Presence 事实 | **阻塞，不得伪造来源** |

Morale 的 rule pack declaration 和 Owner registry 都已存在。Presence 的 rule pack declaration 与 Place schema 也已存在，但 A 当前没有足以证明该 FactType 的完整 breach 来源、source revision、effective tick 和 `read_as` reader 的生产合同，因此 B 不应实现 Presence reader 直到这些输入登记完成。

## 3. Morale 合同

### 3.1 读取输入

B 的 reader 接受：

```text
principal = character:<reader>
scope = {
  organization_ref: organization:<id>@<revision>,
  role_ref: role:<id>@<revision>
}
as_of_tick = non-negative world tick
fact_types = ["fact:unit:garrison-east:morale"]
```

返回一个 `ScopedProjection`，其中 `ScopedFact.value` 至少包含 Pool 当前值、organization/role scope、source revision vector、event time、known time、freshness 和 confidence。实际字段命名应复用 Pool projector 的现有 canonical value，不能引入第二套 morale state。

读取必须确认：

1. FactType owner 是 `Morale`，声明为 native，resolver 是 `morale_refold@1`，schema ref 为 `gameplay.pool@1`。
2. 查询主体属于请求的 faction selector。该判断只能使用登记的 Organization 历史资格事实流。
3. Pool 事件与其 durable transaction receipt、source revision vector 一致。
4. `event_time <= as_of_tick`，并且该 Pool 值在请求时点仍处于永久有效状态。
5. 若 `as_of_tick` 之前没有可重建的初始值或 refold 输入，返回 unknown，不写入、不猜测当前值。

### 3.2 事实生产与输入

当前 `MoraleRefoldAuthority.refold_after_casualty` 的已验证输入是：

- death event type `gameplay.character.life_state_changed`，schema v1/v2，visibility `project`。
- death stream `gameplay:character:life:<actor_ref>`，由 `authority:character:life-state` 持有事务。
- Organization roster 在 death 的 `global_sequence` 位置重建。
- roster 成员各自 LifeState stream 在同一 global sequence 位置重建。
- 四名成员中一人死亡时，`morale_refold@1` 计算 75，四人存活时为 100。
- Pool 写入使用 `gameplay.pool.adjusted`、model ref `morale_refold@1`、输入 revision vector 和 `event_time=death.event_time`。

这足以证明 Morale 的事件序列生产与回放输入，但不能证明角色在任意 `as_of_tick` 的 faction/role 资格，因为 Organization membership event 当前没有 `event_time` 或 effective world tick。

### 3.3 历史资格合同

B 需要 Organization 域提供以下新合同后才能把 Morale 接入通用 `read_as`：

```text
EventType: gameplay.organization.membership_qualification_recorded@1
Owner: Organization
visibility: project
stream: gameplay:organization:qualification:<organization_ref>
payload:
  organization_ref: organization:<id>@<revision>
  subject_ref: character:<id> | organization:<id>
  selector: faction:<id> | role:<id>
  qualification_state: active | suspended | revoked
  effective_from_tick: non-negative int
  effective_to_tick: positive int or null
  source_revision: positive int
  source_stream_id: non-empty string
```

事件必须由 Organization authority 持有 durable transaction，stream revision 连续，`source_revision` 与 stream revision 可核对，且 `effective_from_tick <= effective_to_tick`（开放区间允许 `null`）。`as_of_tick` 重建按 stream revision 顺序折叠，选择覆盖该 tick 的最新资格状态。缺事件、区间重叠、revision 不连续、receipt 不完整或状态为 `suspended`/`revoked` 时，资格结果为 unknown/denied，不能降级为当前 membership。

现有 `gameplay.organization.membership_delegation_recorded@1` 仅能按 `global_sequence` 重建 active roster。它没有 `event_time`/`effective_from_tick`，也没有完整 faction qualification 语义，因此只能作为 Morale casualty refold 的输入，不能作为本合同的 `read_as` 资格流。

## 4. Presence 候选与阻塞

`fact:place:gate-03:passability` 使用 `place@v1`。现有 Place schema 可注册 changed/confirmed 两类事件，Facility/Presence 输入路径也有 receipt validation，但尚未登记一条能回答以下问题的权威来源合同：

- 哪个 Facility/Production Owner 提交 gate breach/impact 事实。
- source stream、source revision 和 effective world tick 如何确定。
- faction selector 如何由历史资格流证明。
- `read_as` reader 从哪个持久事件折叠 passability。

在来源合同登记前，Presence 的 `read_as` 必须返回 `read_as_fact_type_reader_unavailable` 或上层 `presence_read_unavailable`。A 不构造 breach 事件、不设置生产 Gate 数值，也不把维修或测试事件升级为生产来源。

## 5. 结果与错误码

| 情形 | `read_as` 结果 | 建议错误码 |
|---|---|---|
| 输入结构非法 | 拒绝，零写入 | `read_as_input_invalid` |
| FactType 未注册 | 拒绝，零写入 | `read_as_fact_type_unknown` |
| 事件 schema 未注册或映射不一致 | 拒绝，零写入 | `read_as_fact_type_mapping_invalid` |
| 当前 reader 尚未提供 | 拒绝，零写入 | `read_as_fact_type_reader_unavailable` |
| visibility class/selector 不可证明 | 拒绝，零写入 | `read_as_qualification_unavailable` / `read_as_visibility_forbidden` |
| subject 明确不属于 selector | 空 projection或业务拒绝 | `read_as_visibility_forbidden` |
| 资格事实缺失、时间区间有洞或状态未知 | unknown，空 projection，零写入 | `read_as_qualification_unavailable` |
| `as_of_tick` 超过 authoritative clock | 拒绝，零写入 | `read_as_scope_invalid`，transport 层为 `information_*_read_unavailable` |
| Fact 已过期或被撤销 | 空 projection，零写入 | 业务 reader 返回 unavailable |
| durable receipt、revision vector 或 checkpoint 不一致 | 拒绝或空 projection，零写入 | reader-specific replay mismatch code |
| 重开后无法从 checkpoint + tail 得到同一 digest | 拒绝，零写入 | reader-specific replay mismatch code |

读取路径不提交 gameplay event。所有拒绝、unknown、过期和 replay mismatch 都必须零写入。

## 6. 跨主体、历史和重放行为

- **跨角色**：主体没有目标 `role_ref` 的有效资格时不返回 Morale。另一个角色的资格不能转移。
- **跨阵营**：不是 `faction:zhaoling-garrison` 的主体不返回 faction-private Morale 或 Presence。
- **历史时点**：按 `effective_from_tick/effective_to_tick` 重建资格，再按 source stream revision 和 Fact event time 过滤。当前仅有 global-sequence roster 的路径不能声称支持此项。
- **过期资格**：资格区间结束后读取返回 unavailable/unknown，即使当前主体重新加入也不能让旧 tick 读取成功。
- **持久重开**：关闭并重新打开 SQLite 后，reader 从 durable checkpoint（若有）加 tail replay，校验 stream revision、event ids 和 receipt，结果 digest 必须与连续读取一致。
- **checkpoint + tail replay**：checkpoint 截至 `checkpoint_global_sequence`，tail 只接受更大的 global sequence。缺 tail、重复 tail、revision 跳跃或 checkpoint receipt 不一致时返回 replay mismatch 且零写入。
- **重试**：同一 command/idempotency key 的完整 receipt 返回 duplicate replay。损坏、截断或 payload digest 不匹配的 receipt 必须拒绝，不能把查询当成成功。

## 7. 接线位置

- `GameplayReadAs.read_as`：`backend/app/gameplay/read_as.py:46-121`，当前 `_INFORMATION_READS` 只含两个 Information FactType。Morale reader 应扩展为 owner-specific reader dispatch，保留统一输入校验和 projection 结构。
- session binding：`backend/app/main.py:5562-5577` 与 `5610-5625` 检查 active binding、`allowed_actor_refs` 和 lease。
- authoritative clock：`backend/app/main.py:358-362` 的 `_session_world_clock_tick`，transport 拒绝未来 `as_of_tick`。
- runtime assembly：`backend/app/gameplay/m6_5_siege_runtime.py:575-587` 目前以 Information authority 构造 `GameplayReadAs`，需要注入 Morale reader 后再扩展。
- FactType registry：`backend/app/gameplay/fact_type_registry.py:66-84` 登记 Morale owner、writes/reads、resolver、command 和 default scope；声明 visibility 与 schema 的校验由 registry 现有路径完成。
- EventSchema registry：`backend/app/gameplay/event_schema_registry.py:291-335` 解析 `gameplay.pool@1`、`place@v1` 和 Information schema refs。
- Pool schema：`backend/app/gameplay/pool_event_schema.py:5-26`，所有 Pool 事件 v1。
- Place schema：`backend/app/gameplay/place_event_schema.py:10-31`，changed/confirmed 事件 v1。
- Information readers：`backend/app/gameplay/information_runtime.py:317-404` 与 `406-503`，是当前生产 reader 的合同样例。

## 8. `rg`/AST 证据

以下命令均在 A worktree、Python 3.12.2、`PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend` 环境执行。

```text
rg -n "_INFORMATION_READS|class GameplayReadAs|def read_as" backend/app/gameplay/read_as.py
17:_INFORMATION_READS = {
46:class GameplayReadAs:
53:    def read_as(

rg -n "refold_after_casualty|organization_garrison_roster_at|gameplay.character.life_state_changed" backend/app/gameplay/morale_refold_runtime.py
94:def refold_after_casualty(self, *, death_event_id: str) -> AppendBatchResult:
131:            snapshot = organization_garrison_roster_at(

rg -n "OrganizationMembershipDelegation|OrganizationGarrisonRosterSnapshot|organization_garrison_roster_at|membership_delegation_recorded" backend/app/gameplay/organization_government_social_platform_runtime.py
95:class OrganizationMembershipDelegationIntent(_Intent):
106:class OrganizationGarrisonRosterSnapshot(_OGSModel):
115:def organization_garrison_roster_at(
157:if event.event_type != "gameplay.organization.membership_delegation_recorded@1":

rg -n "gameplay.pool|gameplay.presence.place_passability|resolve_event_schema_ref" backend/app/gameplay/pool_event_schema.py backend/app/gameplay/place_event_schema.py backend/app/gameplay/event_schema_registry.py
5:POOL_EVENT_TYPES = (
14:POOL_EVENT_SCHEMAS = tuple(
10:PLACE_ASSESSMENT_CONFIRMED_EVENT = "gameplay.presence.place_passability_confirmed"
14:"gameplay.presence.place_passability_changed"
291:def resolve_event_schema_ref(schema_ref: object) -> tuple[tuple[str, int], ...]:

rg -n "_session_world_clock_tick|information_report_read|information_knowledge_read|GameplayReadAs" backend/app/main.py backend/app/gameplay/m6_5_siege_runtime.py
358:def _session_world_clock_tick() -> int | None:
5550:if envelope.message_type == "information_report_read":
5598:if envelope.message_type == "information_knowledge_read":
583:read_as=GameplayReadAs(authority=information, registry=information_pack.registry),
```

AST function inventory (Python 3.12.2):

```text
backend/app/gameplay/read_as.py: read_as:53
backend/app/gameplay/morale_refold_runtime.py: refold_after_casualty:94
backend/app/gameplay/organization_government_social_platform_runtime.py: organization_garrison_roster_at:115
backend/app/main.py: _session_world_clock_tick:358
```

## 9. B 可直接使用的最小测试向量

B 可先实现合同测试，待 Organization temporal qualification 交付后接入生产 reader。

| 向量 | 固定输入 | 预期 |
|---|---|---|
| M2-2-M1 | 四名 garrison 成员，四条 alive，Pool initialized=100 | Morale read 在有效 tick 返回 100，source owner `Morale` |
| M2-2-M2 | 同一 roster，一条 death event，event_time=11，Pool adjusted=75 | `as_of_tick=11` 返回 75，`as_of_tick=10` 不返回该 refold |
| M2-2-M3 | 主体没有 faction qualification | 空 projection或 `read_as_qualification_unavailable`，零写入 |
| M2-2-M4 | qualification 在 tick 20 生效，读取 tick 19/20 | 19 拒绝或 unknown，20 允许 |
| M2-2-M5 | qualification 在 tick 30 revoked，读取 tick 29/30 | 29 允许，30 unknown/拒绝 |
| M2-2-M6 | 四成员 roster 在 checkpoint，death/refold 在 tail | reopen + tail 结果 digest 等于连续 replay |
| M2-2-M7 | 跨 faction principal 读取 garrison Morale | rejected/unavailable，零写入 |
| M2-2-M8 | 截断 Pool receipt 或 source revision mismatch | replay mismatch，零写入 |
| M2-2-P1 | Presence source 未登记 | `read_as_fact_type_reader_unavailable`，零写入 |
| M2-2-I1 | Information report recipient-private read | 当前生产路径返回完整 view |
| M2-2-I2 | Information knowledge checkpoint + tail | reopen 结果与连续 replay 相同 |

建议 B 复用冻结选择集，并新增一个独立 M2-2 选择集：`m2-2-read-as-next-batch`。最低选择节点为 M2-2-M1..M2-2-M8、M2-2-P1、M2-2-I1..I2，共 11 个节点。冻结回归仍至少包含 ownership 24、modifier 12、equipment 87、inventory 56、shared-replay 990。当前这些选择集只能证明已有路径，不能替代资格源和 Presence writer 的专项验证。

## 10. 验证边界与非声明

本文件没有运行 pytest，也没有声称 Morale 或 Presence 已接入 `GameplayReadAs`。当前 A tip 全量为 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1，原始日志为 `F:/paralls-verification/thread-a/a-tip-full-backend-20261129-01/full.log`。该结果是合并状态全量，不是本合同或任何单个切片的通过证据。

本合同不声明 Architecture v2 完成、不声明 M2-2 完成、不声明生产 Gate 已配置、不声明 Presence 有可信 breach 来源，也不把现有 Organization delegation stream 当作完整历史资格合同。
