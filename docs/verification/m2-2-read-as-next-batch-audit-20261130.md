# M2-2 `read_as` 下一批合同审计（2026-11-30）

## 审计边界

- Worktree：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch：`thread-a/ownership-bond-followup-20261121`
- HEAD：`a51857622b458b7d3c0415d50ee89d7f410707da`
- Python：`3.12.2`，解释器 `D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite：`3.43.1`
- `app.__file__`：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- 本轮只补合同审计与协作记录，没有修改 runtime、EventSchema、FactType registry、storage core、`integration`、`main` 或用户已有 `Godot/`。

审计基于 `m2-2-read-as-next-batch-contract-20261129.md`、`m2-2-read-as-next-batch-vector-map-20261129.md` 和 A/B 当前交接记录。M2-2 与 U7 仍未完成。

## 已验证路径

Information 是当前唯一确认接入生产 `GameplayReadAs` 的下一批候选路径。

| FactType | Owner | scope | visibility / selector | EventSchema | 证据状态 |
|---|---|---|---|---|---|
| `fact:information:siege:report` | Information | `{report_ref}` | `private`, delivery `actor:<recipient>`，按 `recipient_of(subject)` | `gameplay.information.siege_report_published@1` | 已验证生产 reader、session binding、authoritative clock |
| `fact:information:siege:report_knowledge` | Information | `{report_event_id}` | `private`, delivery `actor:<recipient>`，按 `recipient_of(subject)` | `gameplay.information.knowledge_updated@1` | 已验证生产 reader、delivery 因果、durable receipt、checkpoint + tail replay |

Information 读取要求事件时间和 delivery `known_at_world_tick` 不超过 `as_of_tick`，校验 source stream、source revision、有效时间窗、撤销和持久 receipt。事件或资格不能重建时返回空 projection，transport 层映射到 `information_*_read_unavailable`，并且不写入。

## 下一批候选及当前门槛

### Morale

- FactType：`fact:unit:garrison-east:morale`
- Owner：`Morale`，当前 registry 分类为 Native
- scope：`{organization_ref, role_ref}`
- visibility：`faction`，`learnable_by=[faction:zhaoling-garrison]`，channel `report`，permanent
- selector：`faction:zhaoling-garrison`，读取主体必须通过历史资格事实流证明
- EventSchema：`gameplay.pool@1`，事件族 `gameplay.pool.initialized` / `gameplay.pool.adjusted`
- resolver：`morale_refold@1`

底层 Morale 已验证四名守军全部存活为 100，一人死亡后为 75，死亡事件使用 `gameplay.character.life_state_changed` 并按死亡位置重建 roster 与 LifeState。该证据只证明 Pool 生产与回放输入，不证明通用 `read_as(as_of_tick)` 主体资格。

Organization 当前 `membership_delegation_recorded@1` 仅有 `global_sequence`，缺少 `event_time`、`effective_from_tick`、`effective_to_tick`、完整 faction/role qualification、source revision 和可核对的 durable receipt。因此不能猜测它是历史资格源，也不能把当前 membership 降级为历史读取资格。

B 可直接实现的资格输入合同如下。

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

Stream revision 必须连续，source revision 必须可核对，事件要有持久 transaction receipt。`as_of_tick` 按 stream revision 顺序折叠，取覆盖该 tick 的最新状态。缺事件、区间有洞或重叠、revision 不连续、receipt 不完整、状态为 `suspended` 或 `revoked` 时，资格结果为 unknown 或 denied，不能使用当前 roster 代替。

### Presence

- 候选 FactType：`fact:place:gate-03:passability`
- Owner：Presence
- scope：`{place_ref}`
- visibility：`faction`，`learnable_by=[faction:zhaoling-garrison]`，channel `direct`，permanent
- selector：`faction:zhaoling-garrison`，仍需历史资格证明
- EventSchema：`place@v1`，`gameplay.presence.place_passability_changed` / `gameplay.presence.place_passability_confirmed`

当前没有已登记的 Facility/Production breach 或 impact 权威来源、source revision、effective tick、selector 资格合同或生产 `read_as` reader。维修事件和测试事件不能升级为生产来源。直到来源合同登记，Presence 必须返回 `read_as_fact_type_reader_unavailable` 或上层 `presence_read_unavailable`，零写入。

## 结果合同

| 条件 | 结果 | 错误码 / 行为 |
|---|---|---|
| 输入结构非法 | 拒绝，零写入 | `read_as_input_invalid` |
| FactType 或 schema 未注册 | 拒绝，零写入 | `read_as_fact_type_unknown` / `read_as_fact_type_mapping_invalid` |
| reader 未提供 | 拒绝，零写入 | `read_as_fact_type_reader_unavailable` |
| visibility 或 selector 无法证明 | 拒绝，零写入 | `read_as_qualification_unavailable` / `read_as_visibility_forbidden` |
| 主体明确不属于 selector | 空 projection 或业务拒绝 | `read_as_visibility_forbidden` |
| 资格缺失、时间有洞、状态未知 | unknown，空 projection，零写入 | `read_as_qualification_unavailable` |
| `as_of_tick` 超过 authoritative clock | 拒绝，零写入 | `read_as_scope_invalid` |
| 资格过期或撤销 | 空 projection，零写入 | reader-specific unavailable |
| checkpoint、tail、receipt 或 revision 不一致 | 拒绝，零写入 | reader-specific replay mismatch |

跨角色资格不能转移到另一个角色，跨阵营主体不能读取 `zhaoling-garrison` 的 Morale 或 Presence。资格在历史 tick 结束后，旧 tick 读取仍按旧区间判断，当前重新加入不能改写历史。持久重开必须从 durable checkpoint 加 tail replay，tail 只接受更大的 global sequence，结果 digest 与连续 replay 相同。重复命令返回完整 receipt，损坏或截断 receipt 拒绝且不写入。

## 读取方、生产者与回放证据

以下是 A worktree 的静态 `rg` / AST 证据。它们用于定位接线和边界，不把未实现路径当作已验证能力。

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
10:PLACE_ASSESSMENT_CONFIRMED_EVENT = "gameplay.presence.place_passability_confirmed"
14:"gameplay.presence.place_passability_changed"
291:def resolve_event_schema_ref(schema_ref: object) -> tuple[tuple[str, int], ...]:

rg -n "_session_world_clock_tick|information_report_read|information_knowledge_read|GameplayReadAs" backend/app/main.py backend/app/gameplay/m6_5_siege_runtime.py
358:def _session_world_clock_tick() -> int | None:
5550:if envelope.message_type == "information_report_read":
5598:if envelope.message_type == "information_knowledge_read":
583:read_as=GameplayReadAs(authority=information, registry=information_pack.registry),
```

AST function inventory confirms `read_as` at `read_as.py:53`, Morale `refold_after_casualty` at `morale_refold_runtime.py:94`, Organization roster reconstruction at `organization_government_social_platform_runtime.py:115`, and authoritative clock at `main.py:358`.

生产者是 Information report/knowledge publishers和 Morale Pool casualty refold。回放参与者是 Information durable checkpoint/tail reader 和 Morale Pool rebuild。未覆盖调用方包括 Morale 的主体 `GameplayReadAs` reader、Presence production writer/reader、Organization temporal qualification producer、生产 Gate 参数、Unreal transport 和完整 siege。

## 接线位置与 B 输入

- `GameplayReadAs.read_as`：`backend/app/gameplay/read_as.py:46-121`，当前 `_INFORMATION_READS` 只有两个 Information FactType，Morale 需要 owner-specific dispatch。
- session binding：`backend/app/main.py:5562-5577`、`5610-5625`，检查 active binding、`allowed_actor_refs` 和 lease。
- authoritative clock：`backend/app/main.py:358-362`，transport 拒绝未来 `as_of_tick`。
- M6-5 assembly：`backend/app/gameplay/m6_5_siege_runtime.py:575-587`，当前只注入 Information authority。
- FactType registry：`backend/app/gameplay/fact_type_registry.py:66-84`，声明 Owner、reads/writes、resolver、command 和默认 scope。
- EventSchema registry：`backend/app/gameplay/event_schema_registry.py:291-335`，解析 Pool、Place 和 Information schema refs。

B 需要先获得 Organization 的 temporal qualification writer/reader 和可回放输入，至少包括上述事件类型、effective tick 区间、状态、source stream/revision、连续 revision、durable receipt、checkpoint + tail 规则和缺失/未知语义。Presence 还需要 Facility/Production 提供已提交 breach/impact 事实、FactType、payload、source stream/revision、effective tick、来源 Owner 及 passability 输入合同。A 不提供生产 Gate 数值，不虚构任何来源。

## 最小向量与当前状态

| 向量 | 预期 | 当前状态 |
|---|---|---|
| M2-2-M1 | 四人 alive，Morale=100 | 底层已验证 |
| M2-2-M2 | tick 11 death 后=75，tick 10 不含 refold | 底层已验证，reader 未覆盖 |
| M2-2-M3 | 缺 faction qualification 返回 unknown/拒绝，零写入 | 未覆盖，等 Organization |
| M2-2-M4 | qualification tick 20 生效，19/20 分界 | 未覆盖，等 Organization |
| M2-2-M5 | tick 30 revoked，29 允许、30 unknown/拒绝 | 未覆盖，等 Organization |
| M2-2-M6 | checkpoint + tail reopen digest 等于连续 replay | 仅底层 Pool reopen |
| M2-2-M7 | 跨 faction rejected/unavailable，零写入 | 未覆盖 |
| M2-2-M8 | receipt/revision 损坏为 replay mismatch，零写入 | 仅底层写入拒绝 |
| M2-2-P1 | Presence 无来源为 reader unavailable，零写入 | B 已验证阻塞边界 |
| M2-2-I1 | Information recipient-private read | 已验证生产路径 |
| M2-2-I2 | Information checkpoint + tail reopen | 已验证生产路径 |

底层定向测试为 `100 passed, 6 warnings`。B 的 Morale 阻塞边界组合为 `110 passed, 6 warnings`，Morale 选择集 `5/0/0`。A-tip 合并状态全量为 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1，原始日志 `F:/paralls-verification/thread-a/a-tip-full-backend-20261129-01/full.log`。全量结果只描述合并状态，不归属于单个合同或切片。

## 结论等级

- **已验证**：Information 两个 recipient-private reader、session binding、authoritative clock、持久事件与 checkpoint + tail；Morale 底层 100→75 refold、Pool receipt/reopen；Presence 缺 reader 时的阻塞边界。
- **仅静态**：FactType/Owner/scope/visibility/selector 矩阵、Morale 与 Presence schema 接线、Organization 现有 delegation roster 的能力边界、读取方/生产者/回放参与者扫描。
- **未覆盖或阻塞**：Organization temporal qualification、Morale 主体 `GameplayReadAs` 正向读取、Presence breach 权威来源和 reader、跨角色/跨阵营历史读取、生产 Gate 数值、完整 M2-2/U7、全量绿色回归、生产部署和 Unreal transport。

## 负责人输入

- 项目负责人选择 Morale Owner 分类为 Native，以符合当前代码中的 Resolver 定位。FactType registry 已将 Morale 登记为 Native，Formation 仍为 stewarded。该选择明确 Owner 分类，不提供 Organization 历史资格事实流，也不解除 Morale `read_as` 的资格门槛。

本审计不声明 M2-2、U7、Bond、ownership 或 Architecture v2 完成，也不声明可以合并。`integration`、`main`、外部文档仓库和 `Godot/` 均未修改。
