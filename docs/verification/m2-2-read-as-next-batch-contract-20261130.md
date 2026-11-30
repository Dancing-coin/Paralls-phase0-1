# M2-2 `read_as` 下一批验证合同（2026-11-30）

## 范围与结论

本合同供线程 B 实现和验证 `GameplayReadAs` 的下一批读取路径。当前只有 Information report 和 knowledge 两个 recipient-private FactType 已接入生产 `GameplayReadAs`。Morale 是最接近可接入的候选，因为 A 已确认其 Morale Pool 写入流、Owner、EventSchema 和底层回放输入。Morale 的历史 faction/role 资格来源尚未建立，故本合同定义其读取边界和所需输入，不授权 B 用当前 roster 代替历史资格。Presence 缺 Facility/Production 的权威 breach/impact 来源，继续阻塞。

状态标记含义如下。

- **已验证** 表示当前 A worktree 有对应测试通过。
- **仅静态** 表示源码、规则包或调用关系可确认，没有对应主体读取测试。
- **待 Owner 输入** 表示事实流、字段或权威语义必须由相应域注册并提供。

## FactType 合同矩阵

| 优先级与状态 | FactType | Owner | scope | visibility | selector | EventSchema |
|---|---|---|---|---|---|---|
| 已验证基线 | `fact:information:siege:report` | Information | `{report_ref}` | `private`, `channel=report`, `permanent` | `recipient_of(subject)`，投递到 `actor:<recipient>` | `gameplay.information.siege_report_published@1` |
| 已验证基线 | `fact:information:siege:report_knowledge` | Information | `{report_event_id}` | `private`, `channel=report`, `permanent` | `recipient_of(subject)`，投递到 `actor:<recipient>` | `gameplay.information.knowledge_updated@1` |
| 下一候选，selector gated | `fact:unit:garrison-east:morale` | Morale，Native | `{organization_ref, role_ref}` | `faction`, `learnable_by=[faction:zhaoling-garrison]`, `channel=report`, `permanent` | `faction:zhaoling-garrison`，必须通过 Organization 历史资格事实流证明 | `gameplay.pool@1`，事件族 `gameplay.pool.initialized` 与 `gameplay.pool.adjusted`，均 v1 |
| 阻塞候选 | `fact:place:gate-03:passability` | Presence | `{place_ref}` | `faction`, `learnable_by=[faction:zhaoling-garrison]`, `channel=direct`, `permanent` | `faction:zhaoling-garrison`，必须通过历史资格事实流证明 | `place@v1`，`gameplay.presence.place_passability_changed` 与 `gameplay.presence.place_passability_confirmed`，均 v1 |

Morale 的可确认权威来源限于其 Pool 生产事实。现有 `MoraleRefoldAuthority.refold_after_casualty` 消费 Organization roster 与 LifeState death 输入，按死亡事件的 `global_sequence` 重建，并向 Morale Pool 提交结果。四名守军全部存活为 100，一人死亡后为 75，属于底层 Morale 生产和回放验证。它没有证明查询主体在任意 `as_of_tick` 具备 faction 或 role 资格。

## 历史资格事实合同门槛

当前 Organization delegation 写入使用 stream `gameplay:organization:{organization_ref}`、事件 `gameplay.organization.membership_delegation_recorded@1`，可见性为 `project`。payload 记录 organization、member、role 和 delegation state。stream revision 与 global sequence 可用于按事件位置重建 roster，现有 `organization_garrison_roster_at` 就是按 global sequence 读取该 roster。

这条现有流没有事件 `event_time`、`effective_from_tick` 或 `effective_to_tick`，也没有直接声明 faction qualification。它不能回答 `as_of_tick` 上的角色或阵营资格。合同禁止把它解释成时间资格流，也禁止用当前 membership 覆盖历史时点。

Organization Owner 必须登记并提供能重建历史资格的权威事实流后，Morale 的正向 selector 读取才可实现。其 schema 名称和 stream 命名由 Organization Owner 登记，本合同不预设一个尚未登记的事件类型。该交付至少需要以下数据和性质。

| 字段/性质 | 要求 |
|---|---|
| subject | 被授予资格的 `character:<id>` 或 `organization:<id>` |
| selector | 已登记的 `faction:<id>` 或 `role:<id>` |
| 状态 | 明确表达 active、suspended、revoked 或等价状态 |
| 有效时点 | `effective_from_tick` 与可空的 `effective_to_tick`，定义 tick 区间边界 |
| 来源定位 | source stream id 与 source revision |
| stream 完整性 | 连续 stream revision、可核验的 Owner transaction receipt |
| replay | checkpoint 截止位置与 tail 起始规则，可在持久重开后恢复同一资格状态 |
| unknown | 缺事件、区间缺口/重叠、revision 不连续、receipt 无效或无法解释的状态必须保持 unknown |

获得 Owner 登记的完整合同后，reader 按 `as_of_tick` 折叠该主体和 selector 的资格区间。只在目标 tick 上存在唯一、有效的资格状态时允许读取。当前 roster 位置、当前 faction 或当前 role 不可代替该重建。历史资格流的准确 Owner transaction principal、stream 语法、事件类型、字段名与区间端点语义均需 Organization Owner 明确登记后才可用于生产。

Presence 还需 Facility/Production Owner 交付已提交的 breach/impact 输入、FactType、EventSchema、payload、source stream/revision、effective tick，以及从该权威事实确定 passability 的规则。维修事件、测试夹具和报告文本不构成此来源。A 不定义生产 Gate 数值。

## 结果、拒绝与零写入

当前 `GameplayReadAs` 错误码以 `read_as.py` 为准。下表区分已实现的通用行为与资格 reader 接入后的合同要求。

| 情况 | 当前行为或所需行为 | 错误码/结果 | 写入 |
|---|---|---|---|
| 输入结构非法、重复 FactType 或主体格式错误 | 当前通用校验拒绝 | `read_as_input_invalid` | 零写入 |
| FactType 未注册 | 当前通用校验拒绝 | `read_as_fact_type_unknown` | 零写入 |
| schema 与 FactType 映射不一致 | 当前映射校验拒绝 | `read_as_fact_type_mapping_invalid` | 零写入 |
| reader 未接入 | 当前 Morale/Presence 结果 | `read_as_fact_type_reader_unavailable` | 零写入 |
| 已接入 reader，但资格历史不存在或无法确定 | B 的资格 reader 合同要求返回 unknown，不返回事实 | 建议沿用 `read_as_qualification_unavailable`；当前该码只用于不符合受支持 recipient selector 的声明，Morale reader 尚未接入 | 零写入 |
| 已确认主体不属于私有 recipient 或 faction selector | 合同要求拒绝泄露 | `read_as_visibility_forbidden` 或现有业务层 unavailable | 零写入 |
| 注册了暂不支持的 delay/distortion visibility 模型 | 当前通用校验拒绝 | `read_as_visibility_model_unavailable` | 零写入 |
| visibility 为 `secret` 或 `debug_only` | 当前通用校验拒绝 | `read_as_visibility_forbidden` | 零写入 |
| scope 与 FactType 所需 key 不匹配 | 当前通用校验拒绝 | `read_as_scope_invalid` | 零写入 |
| 请求 tick 超过 authoritative clock | Information WebSocket 入口当前拒绝。其他 selector 暂无通用生产 transport 合同 | Information `*_read_unavailable`；通用接入需复用权威时钟门禁 | 零写入 |
| 事实过期、撤销或资格在目标 tick 已结束 | 不返回该事实；资格 unknown 与明确不具资格需保留各自结果语义 | reader unavailable 或 qualification/visibility 错误 | 零写入 |
| receipt、revision、checkpoint 或 tail 不一致 | reader 拒绝该结果，不能返回部分投影 | reader-specific replay mismatch 或 unavailable | 零写入 |

读取命令不得提交 gameplay event。当前通用 `GameplayReadAs` 是同步投影读取。B 若新增 transport 入口，应沿用 session binding 的 actor scope 和 authoritative clock，拒绝客户端自行声明主体或未来 tick。

## 必须覆盖的行为向量

这些是 B 实现正向 Morale reader 时应达到的行为，不代表当前已有这些节点。

| 向量 | 输入 | 预期 |
|---|---|---|
| M1 | 四名登记守军均 alive，Morale Pool 值为 100，主体在目标 tick 有 faction 资格 | 返回 Morale=100，Owner 为 Morale，来源 revision 与 Pool 事件一致 |
| M2 | 一名守军在 tick 11 死亡，refold 为 75 | `as_of_tick=10` 不含该 refold，`as_of_tick=11` 返回 75 |
| M3 | 主体缺少历史 faction 资格事件 | unknown/`read_as_qualification_unavailable`，零写入 |
| M4 | 资格从 tick 20 生效 | tick 19 不允许，tick 20 按已登记区间端点语义允许 |
| M5 | 资格在 tick 30 到期或撤销 | tick 29 按有效状态读取，tick 30 不允许或 unknown，不能由当前重新加入改变旧时点结果 |
| M6 | 资格/roster 与 Morale 事件跨 checkpoint 和 tail | 重开后 checkpoint + tail 与连续 replay 的 digest、revision vector、applied event IDs 相同 |
| M7 | 另一 faction 的主体请求 `faction:zhaoling-garrison` | `read_as_visibility_forbidden` 或统一 unavailable，零写入且不泄露值 |
| M8 | Pool receipt 或资格 source revision 损坏/不匹配 | reader-specific replay mismatch/unavailable，零写入 |
| P1 | Presence 尚无已登记 breach/impact reader | 当前 `read_as_fact_type_reader_unavailable`，零写入 |
| I1 | 目标 actor 读取 Information report | 返回只投递给该 actor 且 delivery 已知时间不晚于 `as_of_tick` 的 report |
| I2 | Information knowledge 位于 checkpoint 后 tail | 持久重开后 checkpoint + tail 与 full replay 一致 |

跨角色和跨阵营读取都必须按被查询主体分别判定，不传播另一个主体的资格。资格有效期结束后的读取不能因当前资格恢复而成功。Morale 的历史值和资格都必须按同一 `as_of_tick` 分别重建并校验。任何拒绝、unknown 或 replay 不匹配都保持零写入。

## 生产接线位置与调用证据

以下位置根据当前源码确认。行号会随代码修改变化，B 修改前应重新运行命令核对。

| 位置 | 当前职责与限制 |
|---|---|
| `backend/app/gameplay/read_as.py:17,46,53` | `_INFORMATION_READS` 仅含两个 Information FactType。`GameplayReadAs.read_as` 做输入、registry、visibility、scope 校验，再调用 Information recipient reader。未知 reader 当前返回 `read_as_fact_type_reader_unavailable`。 |
| `backend/app/gameplay/information_runtime.py:317-503` | Information report 与 knowledge recipient reader，检查 `as_of_tick`、delivery 因果、source revision 和 durable receipt。 |
| `backend/app/main.py:358-362,5550-5642` | `_session_world_clock_tick` 与两个 Information WebSocket 读取入口。入口校验 active session binding、bound actor 和 lease，再使用服务端权威 tick。尚无通用 Morale `read_as` transport。 |
| `backend/app/gameplay/m6_5_siege_runtime.py:575-587` | M6-5 assembly 目前以 Information authority 构造 `GameplayReadAs`；Morale reader 尚未注入。 |
| `backend/app/gameplay/fact_type_registry.py:66-84` | Morale 已登记为 Native Owner，声明 Pool FactType 的 writes/reads/resolver/default scope。 |
| `backend/app/gameplay/event_schema_registry.py:291-335` | `gameplay.pool@1`、`place@v1` 与 Information schema ref 的解析/注册位置。 |
| `backend/app/gameplay/morale_refold_runtime.py:94,131` | casualty 后的 Morale refold，按 death 位置读取历史 roster 与 LifeState。 |
| `backend/app/gameplay/organization_government_runtime.py:7496-7538` | 当前 delegation 命令以 Organization Owner principal 向 `gameplay:organization:{organization_ref}` 写入 `membership_delegation_recorded@1`。 |
| `backend/app/gameplay/organization_government_social_platform_runtime.py:115-170` | `organization_garrison_roster_at` 按 global sequence 折叠 delegation stream，验证连续 stream revision 与 Owner receipt。它没有 `as_of_tick` 资格重建。 |
| `backend/app/gameplay/pool_event_schema.py:5-26` | Pool v1 事件 schema。 |
| `backend/app/gameplay/place_event_schema.py:10-31` | Place changed/confirmed schema。schema 存在不代表其 breach 输入已具备生产权威来源。 |

可复核的源码扫描命令和本轮原始匹配保存在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-03/source-scan.log`。扫描命令为：

```powershell
rg -n "class GameplayReadAs|_INFORMATION_READS|read_as_fact_type_reader_unavailable|read_as_qualification_unavailable|read_as_visibility_forbidden|def read_report_for_recipient|def read_knowledge_for_recipient|def _session_world_clock_tick|read_as=GameplayReadAs|siege_report_published@1|knowledge_updated@1|def refold_after_casualty|membership_delegation_recorded@1|def organization_garrison_roster_at" backend/app/gameplay/read_as.py backend/app/gameplay/information_runtime.py backend/app/main.py backend/app/gameplay/m6_5_siege_runtime.py backend/app/gameplay/event_schema_registry.py backend/app/gameplay/morale_refold_runtime.py backend/app/gameplay/organization_government_runtime.py backend/app/gameplay/organization_government_social_platform_runtime.py
```

关键匹配确认 `read_as.py:17` 的 reader map 仅登记 Information，`:81-87` 分别执行未接入 reader 和 selector 声明资格拒绝；`main.py:358` 提供 session world clock，`:5576`/`:5624` 是 Information 读取 transport 的时钟取值点；`m6_5_siege_runtime.py:583` 只以 Information authority 构造 `GameplayReadAs`。Organization 的 delegation 生产在 `organization_government_runtime.py:7496-7538`，其 roster 折叠在 `organization_government_social_platform_runtime.py:115-170`。本扫描是 rg 静态证据，不是完整跨仓库 AST 或外部消费者盘点。

生产者和回放参与者盘点如下。

- **已验证生产者**：Information report publisher、delivery 后的 knowledge updater；Morale casualty refold 写入 Pool。Morale 生产证据只支持底层 Pool 值，不支持主体 `read_as`。
- **已验证回放参与者**：Information durable checkpoint + tail replay；Morale Pool durable reopen/full replay。当前没有 Morale `read_as` checkpoint + tail reader。
- **历史资格现状**：Organization delegation writer 与 global-sequence roster reader 已确认，但均不是 `as_of_tick` faction/role qualification reader。
- **未覆盖调用方**：Morale 主体 `GameplayReadAs`、Morale 通用 transport、Presence 生产 breach writer 和主体 reader、Organization temporal qualification writer/reader、Morale 正向跨角色/跨阵营/历史资格测试、真实生产 Gate 数值、实时 Unreal transport、完整 siege。

## 当前可运行的最小验证选择集

现有选择集 `docs/verification/selection/m2-2-read-as-next-batch.json` 有 5 个节点，包含 Morale 和 Presence reader 未提供时的零写入拒绝边界、Morale Pool 包声明、Information `read_as` 与 Information checkpoint + tail replay。它是当前可运行的合同基线选择集，不覆盖 M1-M8 的正向资格语义。B 在 Organization 资格流到位后，应把 M3-M8 的实际测试节点加入该选择集，并在同一工作提交中更新其 head 和证据。

线程 B 应同时运行冻结回归选择 `ownership=24`、`modifier=12`、`equipment=87`、`inventory=56`、`shared-replay=990`。既有 M2-2 选择集和本轮实际执行证据见 `docs/verification/m2-2-read-as-next-batch-audit-20261130.md` 与 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-02/focused.log`。

## 本轮证据等级

- **已验证**：Python 3.12.2、SQLite 3.43.1；`app.__file__` 指向当前 A worktree；本轮定向选择集 5 项通过，原始输出为 `5 passed, 6 warnings in 1.51s`，退出码 0。日志为 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-03/focused.log`。
- **仅静态**：Owner/scope/visibility/selector/schema 矩阵、Organization delegation 的字段与事件位置、rg 调用位置、生产者/回放参与者和未覆盖调用方扫描。可复核匹配见 `source-scan.log`，本轮没有声称完成完整 AST 或外部仓库消费者扫描。
- **待 Owner 输入**：Organization 的历史 faction/role 资格事实流和区间语义；Facility/Production breach/impact 来源与 passability 输入合同；通用 Morale transport 的产品入口及生产 Gate 参数。
- **未运行**：冻结五组选集、全量 backend、Harness all、部署和真实 Unreal transport。

本合同不宣称 Morale 或 Presence 已接入 `GameplayReadAs`，不宣称 M2-2/U7 完成，不宣称全量回归通过或可合并。未修改 runtime、storage core、共同边界、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。
