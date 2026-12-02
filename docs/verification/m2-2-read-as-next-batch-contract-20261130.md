# M2-2 `read_as` 下一批验证合同（2026-11-30）

> 状态更正（2026-12-02）：下文把 Organization 历史资格流列为待 Owner 输入，这是当时代码基线的状态。A 后续已交付资格合同。当前状态和未覆盖的生产组装点见 [Organization qualification contract status](m2-2-organization-qualification-contract-status-20261202.md)。

## 范围与结论

本合同供线程 B 实现和验证 `GameplayReadAs` 的下一批读取路径。可立即执行的支持名单是 Information Owner 的 report 与 report_knowledge 两个 recipient-private FactType，它们已接入生产 `GameplayReadAs`，本合同将其作为当前基线固定为可复跑验收向量。除此之外，目前没有新的 Owner FactType 同时具备已确认的权威事实源、主体历史资格源和已接入 reader。Morale 的 Pool 写入流、Owner、EventSchema 和底层回放输入已确认，但缺少可按 `as_of_tick` 重建查询主体 faction/role 资格的 Organization 事实流。Presence 的 Facility breach/impact 与 Presence passability 生产路径已有代码和底层 receipt 验证，但相关事件时间允许缺失，且没有主体 reader 或 faction 历史资格流。因此 Morale 和 Presence 均不得作为正向 `read_as` 读取开放。B 可先用 Information 选择集验证当前合约，再在权威资格输入到位后实现 Morale；Presence 需补齐时间与资格合同后再评估。

状态标记含义如下。

- **已验证** 表示当前 A worktree 有对应测试通过。
- **仅静态** 表示源码、规则包或调用关系可确认，没有对应主体读取测试。
- **待 Owner 输入** 表示事实流、字段或权威语义必须由相应域注册并提供。

## FactType 合同矩阵

| 优先级与状态 | FactType | Owner | scope | visibility | selector | EventSchema |
|---|---|---|---|---|---|---|
| 本批支持，已接入 | `fact:information:siege:report` | Information | API scope `{report_ref}`；持久流按 `actor:<recipient>` 与 `report_ref` 定位 | `private`, `channel=report`, `permanent`；持久事件 visibility 为 `actor:<recipient>` | `recipient_of(subject)`，recipient 必须来自可信主体绑定 | `gameplay.information.siege_report_published@1`，schema v1 |
| 本批支持，已接入 | `fact:information:siege:report_knowledge` | Information | API scope `{report_event_id}`；持久流按 `actor:<recipient>` 与 report event 定位 | `private`, `channel=report`, `permanent`；持久事件 visibility 为 `actor:<recipient>` | `recipient_of(subject)`，recipient 必须来自可信主体绑定 | `gameplay.information.knowledge_updated@1`，schema v1 |
| 后续候选，selector gated | `fact:unit:garrison-east:morale` | Morale，Native | `{organization_ref, role_ref}` | `faction`, `learnable_by=[faction:zhaoling-garrison]`, `channel=report`, `permanent` | `faction:zhaoling-garrison`，必须通过 Organization 历史资格事实流证明 | `gameplay.pool@1`，事件族 `gameplay.pool.initialized` 与 `gameplay.pool.adjusted`，均 v1 |
| 阻塞候选 | `fact:place:gate-03:passability` | Presence | `{place_ref}`（运行时 scope 对应 `gate-03`） | `faction`, `learnable_by=[faction:zhaoling-garrison]`, `channel=direct`, `permanent` | `faction:zhaoling-garrison`，必须通过历史资格事实流证明 | `place@v1`，`gameplay.presence.place_passability_changed` 与 `gameplay.presence.place_passability_confirmed`，均 v1 |

### 候选筛选与本批支持范围

本合同的“支持名单”表示当前能正向读取并由选择集验收的 FactType，不表示下一项新 reader 已实现。当前没有额外的正向 FactType 能满足权威来源、主体资格和 `as_of_tick` 历史重建三项条件。B 可立即执行 Information 两项的可复跑验收；新的 selector reader 仍需等待其事实输入到位。

| 筛选顺序 | FactType | Owner / 可见性 / selector / schema | 权威来源与资格事实检查 | 决定 |
|---|---|---|---|---|
| 当前可执行基线 | `fact:information:siege:report`、`fact:information:siege:report_knowledge` | Information；`private`；`recipient_of(subject)`；分别为 `gameplay.information.siege_report_published@1`、`gameplay.information.knowledge_updated@1` | 两类事件均由 Information 生产并有 recipient-private reader。可信 session actor 提供主体身份，不依赖 faction/role 资格流 | 支持，运行 Information 7 节点选择集 |
| 下一优先候选 | `fact:unit:garrison-east:morale` | Morale，Native；`faction`；`faction:zhaoling-garrison`；`gameplay.pool@1` | Morale Pool 写入与 casualty refold 已验证。Organization 只有 `membership_delegation_recorded@1` 的 global-sequence delegation/roster 历史，没有 `as_of_tick` faction/role 资格来源 | 阻塞正向读取，运行 unavailable 边界，不推定资格来源 |
| 后续候选 | `fact:place:gate-03:passability` | Presence；`faction`；`faction:zhaoling-garrison`；`place@v1` | Presence changed/confirmed 生产事件存在，但 Facility/Presence source 时间可缺失；未发现主体 reader 或历史 faction 资格来源 | 阻塞正向读取，保留 unavailable 边界 |
| 后续候选 | `fact:facility:gate-03:integrity`、`fact:facility:gate-03:durability`、`fact:facility:gate-03:latch-durability`、`fact:facility:gate-03:latch` | Production；`faction`；`faction:zhaoling-garrison`；分别引用 `gameplay.pool@1` 或 `gameplay.machine.transitioned@1` | 包中已登记 FactType 与对应生产事件 schema。目标主体的 faction 历史资格流与这些 FactType 的 subject-facing reader 均未接入，当前合同不把它们开放为可读事实 | 阻塞，待历史资格与 reader 合同 |
| 排除于本批 | `fact:credential:*:link` | Ownership；`private`；`role:credential_authority`；`credential_link_legacy_v1` | 当前规则包仍保留 legacy FactType 声明，现行 credential→Ownership Bond 迁移不等同于此 legacy FactType 的生产事件流。代码中也没有 `role:credential_authority` 的历史资格事实来源或该 FactType 的 `GameplayReadAs` reader | 不纳入本批。不得以旧包声明推导当前权威读取来源 |

候选筛选由当前 A worktree 的规则包 `fact_types/*.yaml`、`read_as.py` reader map、各域生产 runtime/schema 和 Organization delegation/roster 实现交叉核对。上述阻塞决定为静态审计结果。若后续 Owner 注册新的资格事实流，必须先核实其 schema、事件时间、revision 与 receipt，再更新合同和选择集。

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

Presence 的权威生产路径已存在。Facility integrity 会在 `fact:facility:{gate_ref}:integrity` 上由 Facility principal 提交 `gameplay.pool.threshold_crossed@1` breach 事件。M6-5 将可信事件交给 Presence，Presence 可基于签名的 impact/assessment 输入和 pinned source revisions 提交 `gameplay.presence.place_passability_changed@1`，状态不变时提交 `gameplay.presence.place_passability_confirmed@1`。事件 schema 已注册为 `place@v1`。这证明生产输入与写入路径存在，但不构成 subject-facing `read_as` reader。Facility impact 与 Presence assessment 时间均允许缺失；如果历史读取需要 `as_of_tick`，缺少时间的事件必须返回 unknown/unavailable，不能以当前状态代替历史状态。Gate profile 的生产参数及运行部署不由本合同推定。Presence 的阻塞为 faction selector 的历史主体资格事实流及主体 reader。

## 结果、拒绝与零写入

当前 `GameplayReadAs` 错误码以 `read_as.py` 为准。`GameplayReadAs` 本身接收调用方提供的 principal 与 tick，不负责建立 session binding 或读取 clock。已接入的 WebSocket Information transport 在调用前验证绑定主体与服务端 tick。下表区分已实现行为与其他 selector reader 接入后的合同要求。

| 情况 | 当前行为或所需行为 | 错误码/结果 | 写入 |
|---|---|---|---|
| 输入结构非法、重复 FactType 或主体格式错误 | 当前通用校验拒绝 | `read_as_input_invalid` | 零写入 |
| FactType 未注册 | 当前通用校验拒绝 | `read_as_fact_type_unknown` | 零写入 |
| schema 与 FactType 映射不一致 | 当前映射校验拒绝 | `read_as_fact_type_mapping_invalid` | 零写入 |
| reader 未接入 | 当前 Morale/Presence 结果 | `read_as_fact_type_reader_unavailable` | 零写入 |
| 已接入 reader，但资格历史不存在或无法确定 | 本合同要求返回 unknown，不返回事实 | 建议沿用 `read_as_qualification_unavailable`；当前该码用于 selector/visibility 声明不受支持，不代表已实现资格重建 | 零写入 |
| 当前 Information reader 未找到属于该主体的 report/knowledge | 返回空 projection，不泄露事实值；WebSocket 入口从已绑定 actor 派生主体 | 读取 API 空结果；无 gameplay 写入 | 零写入 |
| 未来 faction/role reader 已确认主体不具资格，或资格在目标 tick 已过期/撤销 | 返回统一 unavailable，不区分事实不存在、资格缺失、未知或无权，避免泄露事实存在性或资格状态 | `read_as_qualification_unavailable` | 零写入 |
| 注册了暂不支持的 delay/distortion visibility 模型 | 当前通用校验拒绝 | `read_as_visibility_model_unavailable` | 零写入 |
| visibility 为 `secret` 或 `debug_only` | 当前通用校验拒绝 | `read_as_visibility_forbidden` | 零写入 |
| scope 与 FactType 所需 key 不匹配 | 当前通用校验拒绝 | `read_as_scope_invalid` | 零写入 |
| 请求 tick 超过 authoritative clock，或 session/actor binding 无效 | 当前 Information WebSocket 入口拒绝；其他 selector 暂无通用生产 transport 合同 | `information_report_read_unavailable` / `information_knowledge_read_unavailable`；通用接入须复用服务端 clock 与 bound actor | 零写入 |
| Information delivery 不在半开有效区间，已记录 expired，或 report 有 visibility revocation | 返回空 projection；当前 revocation reader 对任意读取 tick 都隐藏 report，没有有效时间字段支持回溯撤销前状态 | `GameplayReadAs` 空 projection；WebSocket 包装为读取结果，不泄露拒绝原因 | 零写入 |
| receipt、revision、checkpoint 或 tail 不一致 | reader 拒绝该结果，不能返回部分投影 | reader-specific replay mismatch 或 unavailable | 零写入 |

读取命令不得提交 gameplay event。当前通用 `GameplayReadAs` 是同步投影读取。B 若新增 transport 入口，应沿用 session binding 的 actor scope 和 authoritative clock，拒绝客户端自行声明主体或未来 tick。

## 必须覆盖的行为向量

M 向量是未来 B 实现正向 Morale reader 时的行为，不代表当前已有这些节点。I 向量是本轮可直接运行的 Information 合同基线。

| 向量 | 输入 | 预期 |
|---|---|---|
| M1 | 四名登记守军均 alive，Morale Pool 值为 100，主体在目标 tick 有 faction 资格 | 返回 Morale=100，Owner 为 Morale，来源 revision 与 Pool 事件一致 |
| M2 | 一名守军在 tick 11 死亡，refold 为 75 | `as_of_tick=10` 不含该 refold，`as_of_tick=11` 返回 75 |
| M3 | 主体缺少历史 faction 资格事件 | unknown/`read_as_qualification_unavailable`，零写入 |
| M4 | 资格从 tick 20 生效 | tick 19 不允许，tick 20 按已登记区间端点语义允许 |
| M5 | 资格在 tick 30 到期或撤销 | tick 29 按有效状态读取，tick 30 返回 `read_as_qualification_unavailable`，不能由当前重新加入改变旧时点结果 |
| M6 | 资格/roster 与 Morale 事件跨 checkpoint 和 tail | 重开后 checkpoint + tail 与连续 replay 的 digest、revision vector、applied event IDs 相同 |
| M7 | 另一 faction 的主体请求 `faction:zhaoling-garrison` | `read_as_qualification_unavailable`，零写入且不泄露值或资格状态 |
| M8 | Pool receipt 或资格 source revision 损坏/不匹配 | reader-specific replay mismatch/unavailable，零写入 |
| P1 | Presence 已提交 Facility breach/impact，主体有目标 tick 的 faction 资格且所有来源时间可重建 | 合同目标为返回对应历史 passability；当前 reader 与资格来源未接入，执行应为 `read_as_fact_type_reader_unavailable`，零写入 |
| P2 | Presence breach/assessment 的 `event_time` 缺失 | `as_of_tick` 投影保持 unknown/空 projection，零写入，不得将当前状态回填为历史值 |
| I1 | 目标 actor 读取 Information report | 返回只投递给该 actor 且 delivery 已知时间不晚于 `as_of_tick` 的 report |
| I2 | Information knowledge 位于 checkpoint 后 tail | 持久重开后 checkpoint + tail 与 full replay 一致 |
| I3 | 另一个 actor 请求相同 report 或 knowledge scope | 以另一个 actor 为 bound principal 调用时返回空 projection；transport 忽略/拒绝客户端伪造 actor；不写入 |
| I4 | report、delivery 或 knowledge 的 `event_time` / `known_at_world_tick` 晚于请求 tick | 历史 projection 不含该事实；不得用当前 projection 回填 |
| I5 | report 已有 visibility revocation 后读取 | 不返回 report；现有撤销事件没有有效 tick，合同不声称可按历史 `as_of_tick` 重建撤销前状态 |
| I6 | 同一 Information 数据在 durable checkpoint + tail 与 full replay 间重建 | 返回相同事实、revision 和 applied event IDs；receipt 或 revision 不匹配时拒绝且零写入 |

Information recipient-private 路径不使用 role/faction selector。主体身份由 session binding 的 actor scope 提供。跨角色/跨阵营向量对 Morale/Presence 仍是阻塞候选的验收要求，不可将其误记为 Information 当前已实现能力。

跨角色和跨阵营读取都必须按被查询主体分别判定，不传播另一个主体的资格。资格有效期结束后的读取不能因当前资格恢复而成功。Morale 的历史值和资格都必须按同一 `as_of_tick` 分别重建并校验。任何拒绝、unknown 或 replay 不匹配都保持零写入。

## 生产接线位置与调用证据

以下位置根据当前源码确认。行号会随代码修改变化，B 修改前应重新运行命令核对。

| 位置 | 当前职责与限制 |
|---|---|
| `backend/app/gameplay/read_as.py:17,46,53,81-121` | `_INFORMATION_READS` 仅含两个 Information FactType。`GameplayReadAs.read_as` 做输入、registry、visibility、scope 校验，再调用 Information recipient reader。未知 reader 当前返回 `read_as_fact_type_reader_unavailable`。 |
| `backend/app/gameplay/information_runtime.py:317-503` | Information report 与 knowledge recipient reader，检查 `as_of_tick`、delivery 因果、source revision 和 durable receipt。 |
| `backend/app/main.py:358-362,5550-5642` | `_session_world_clock_tick` 与两个 Information WebSocket 读取入口。入口校验 active session binding、bound actor 和 lease，再使用服务端权威 tick；当前包装器把读取失败折叠为对应 `*_read_unavailable`。尚无通用 Morale `read_as` transport。 |
| `backend/app/gameplay/m6_5_siege_runtime.py:575-587` | M6-5 assembly 目前以 Information authority 构造 `GameplayReadAs`；Morale reader 尚未注入。 |
| `backend/app/gameplay/fact_type_registry.py:66-84` | Morale 已登记为 Native Owner，声明 Pool FactType 的 writes/reads/resolver/default scope。 |
| `backend/app/gameplay/event_schema_registry.py:291-335` | `gameplay.pool@1`、`place@v1` 与 Information schema ref 的解析/注册位置。 |
| `backend/app/gameplay/morale_refold_runtime.py:94,131` | casualty 后的 Morale refold，按 death 位置读取历史 roster 与 LifeState。 |
| `backend/app/gameplay/organization_government_runtime.py:7496-7538` | 当前 delegation 命令以 Organization Owner principal 向 `gameplay:organization:{organization_ref}` 写入 `membership_delegation_recorded@1`。 |
| `backend/app/gameplay/organization_government_social_platform_runtime.py:115-170` | `organization_garrison_roster_at` 按 global sequence 折叠 delegation stream，验证连续 stream revision 与 Owner receipt。它没有 `as_of_tick` 资格重建。 |
| `backend/app/gameplay/pool_event_schema.py:5-26` | Pool v1 事件 schema。 |
| `backend/app/gameplay/place_event_schema.py:10-31` | `place@v1` 注册 Presence changed/confirmed schema；Facility breach 和 Presence assessment 的生产链路见 `m6_5_siege_runtime.py` 与 `place_passability_runtime.py`。 |

可复核的源码扫描命令和原始匹配保存在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/source-scan.log`。下列 rg 命令输出该文件中的 reader/producer/schema 和测试匹配：

```powershell
rg -n "class GameplayReadAs|_INFORMATION_READS|read_as_fact_type_reader_unavailable|read_as_qualification_unavailable|read_as_visibility_forbidden|def read_report_for_recipient|def read_knowledge_for_recipient|def _session_world_clock_tick|read_as=GameplayReadAs|siege_report_published@1|knowledge_updated@1|def refold_after_casualty|membership_delegation_recorded@1|def organization_garrison_roster_at" backend/app/gameplay/read_as.py backend/app/gameplay/information_runtime.py backend/app/main.py backend/app/gameplay/m6_5_siege_runtime.py backend/app/gameplay/event_schema_registry.py backend/app/gameplay/morale_refold_runtime.py backend/app/gameplay/organization_government_runtime.py backend/app/gameplay/organization_government_social_platform_runtime.py
```

关键匹配确认 `read_as.py:17` 的 reader map 仅登记 Information，`:81-87` 分别执行未接入 reader 和 selector 声明资格拒绝；`main.py:358` 提供 session world clock，两个 Information transport 从绑定 context 取得主体与 clock；`m6_5_siege_runtime.py:583` 只以 Information authority 构造 `GameplayReadAs`。Organization 的 delegation 生产在 `organization_government_runtime.py:7496-7538`，其 roster 折叠在 `organization_government_social_platform_runtime.py:115-170`。对 `backend/app` 与 `backend/tests` 进行的限定 AST 符号扫描及命中输出保存在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/ast-scan.log`。rg/AST 均为代码仓库内静态证据，不是外部消费者盘点。

生产者和回放参与者盘点如下。

- **已验证生产者**：Information report publisher、delivery 后的 knowledge updater；Morale casualty refold 写入 Pool；Facility integrity breach producer 和 Presence passability assessment producer。Morale/Presence 生产证据不支持主体 `read_as`。
- **已验证回放参与者**：Information durable checkpoint + tail replay；Morale Pool durable reopen/full replay；Facility/Presence impact 与 passability durable receipt/recovery 测试。当前没有 Morale/Presence `read_as` checkpoint + tail reader。
- **历史资格现状**：Organization delegation writer 与 global-sequence roster reader 已确认，但均不是 `as_of_tick` faction/role qualification reader。
- **未覆盖调用方**：Morale 主体 `GameplayReadAs`、Morale 通用 transport、Presence 主体 reader、Organization temporal qualification writer/reader、Morale/Presence 正向跨角色/跨阵营/历史资格测试、对缺失 event_time 的 `as_of_tick` 读取、真实生产 Gate 数值、实时 Unreal transport、完整 siege。

## 当前可运行的最小验证选择集

新增选择集 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 固定代码基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe` 的 7 个节点，覆盖 Information 私有主体读取、delivery/knowledge 历史 tick、report 撤销、session binding/authoritative clock 与 checkpoint + tail replay。选择集于本轮执行，结果为 `selected=7 problems=0 improvements=0`，对应 7 项均通过。环境和原始输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/`，其中 `environment.log`、`selection.log`、`information-recipient/batch-0000.log`、`information-recipient/batch-0000/results.json` 与 `information-recipient/batch-0000/invocation.json` 分别记录环境、汇总、逐项 pytest 输出、机器结果和执行参数。该选择集是本批实际验证入口，不覆盖 Morale/Presence 的正向资格语义。旧选择集 `m2-2-read-as-next-batch.json` 保留为 Morale/Presence unavailable 边界，不改写其基线。

线程 B 应同时运行冻结回归选择 `ownership=24`、`modifier=12`、`equipment=87`、`inventory=56`、`shared-replay=990`。既有 M2-2 选择集和本轮实际执行证据见 `docs/verification/m2-2-read-as-next-batch-audit-20261130.md` 与 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-02/focused.log`。

## 本轮证据等级

- **已验证**：代码基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe`；Python `3.12.2`；SQLite `3.43.1`；`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`；Information 选择集 `selected=7 problems=0 improvements=0`，pytest 原始输出为 `7 passed, 6 warnings, exit 0`。选择集只验证 Information recipient-private 已接入路径。原始证据位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/`。
- **仅静态**：Owner/scope/visibility/selector/schema 矩阵、Organization delegation 的字段与事件位置、rg 调用位置、生产者/回放参与者和未覆盖调用方扫描。完整调用图 AST、外部仓库消费者扫描和未列入选择集的生产调用方未核实。
- **待 Owner 输入**：Organization 的历史 faction/role 资格事实流和区间语义；Facility/Production breach/impact 来源与 passability 输入合同；通用 Morale transport 的产品入口及生产 Gate 参数。
- **未运行**：冻结五组选集、全量 backend、Harness all、部署和真实 Unreal transport。本次 pytest 的解释器位于既定 D 盘 Python 环境，工作目录、临时输出和验证日志均在 F 盘。

本合同不宣称 Morale 或 Presence 已接入 `GameplayReadAs`，不宣称 M2-2/U7 完成，不宣称全量回归通过或可合并。未修改 runtime、storage core、共同边界、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

## B 执行批次决策（2026-11-30）

本批首个可执行 FactType 为 `fact:information:siege:report`。Information Owner 的 `publish_siege_report` 生产者、`gameplay.information.siege_report_published@1`、recipient-private projection 和绑定 actor selector 均已在 A 代码中确认。它不依赖历史 faction/role 资格，读取身份必须来自当前 session binding。`fact:information:siege:report_knowledge` 与 report 同批作为因果链 companion，验证 delivery 后 knowledge 的主体隔离和 checkpoint + tail replay。二者已经有生产 reader，本批的交付是让 B 以固定契约复验该路径，不代表新增 reader 能力。

| 顺序 | FactType | A 可确认的权威来源 | 本批可执行内容 | 状态 |
|---|---|---|---|
| 1 | `fact:information:siege:report` | Information report publisher 与持久 `siege_report_published@1` | 以 `recipient_of(subject)`、`report_ref`、服务端 tick 验证私有读取、历史 delivery 和跨主体隔离 | 可执行，已有 reader |
| 2 | `fact:information:siege:report_knowledge` | Information delivery 后 knowledge updater 与持久 `knowledge_updated@1` | 验证 report 因果链、recipient 隔离、known time 和 checkpoint + tail 与 full replay 一致 | 可执行，已有 reader |
| 3 | `fact:unit:garrison-east:morale` | Morale Pool 已有权威写入流和 casualty refold | 只验证缺资格时 unavailable 的零写入边界；不得做正向读取 | 正向读取阻塞，缺 Organization 历史资格事实流 |
| 4 | `fact:place:gate-03:passability` | Facility breach/impact 与 Presence passability writer 已存在 | 只验证 reader unavailable 的零写入边界；不得把当前状态投影成历史状态 | 正向读取阻塞，缺稳定有效时间合同与历史主体资格来源 |

候选核查到 Presence 后停止在本轮有证据的候选范围。未发现可凭当前 A 输入开放的第三个 FactType。本条不声称完成全仓库 FactType 消费者普查。B 若继续扫描 registry 中的其他声明，必须为每个新候选找到其 Owner 写入事实、schema、scope/visibility 声明和主体资格依据，再决定是否进入正向支持名单。

### B 的直接执行入口

1. 运行 `docs/verification/selection/m2-2-information-recipient-read-contract.json`，固定 7 个节点，覆盖两个 Information FactType、绑定主体/authoritative clock、历史时间、撤销和 durable checkpoint + tail replay。
2. 运行 `docs/verification/selection/m2-2-read-as-next-batch.json`，固定 5 个节点，确认 Morale/Presence reader 仍不可用，同时保留 Pool refold 与 Information replay 基线。
3. 两个选择集的 pytest 节点都从 A worktree `backend/` 目录启动，设置 `PYTHONPATH` 到当前分支 `backend`，禁用 pytest cache，并将临时目录和输出放到独立 F 盘目录。B 分支执行时应重新核对选择集基线和 `app.__file__`。

首个选择集在 A HEAD `ce76422fb700814fd513c4643bdc095fc9baca1c` 直接运行结果为 `7 passed, 6 warnings, exit 0`。第二个选择集在同一 HEAD 的直接运行结果为 `5 passed, 6 warnings, exit 0`。本次只直接运行了 pytest 节点，未重跑冻结五组选集、比较器或全量 backend。运行目录分别为 `F:/paralls-verification/thread-a/m2-2-read-as-batch-handoff-20261130-02/` 与 `F:/paralls-verification/thread-a/m2-2-read-as-batch-handoff-20261130-03/`。`-01` 保存了首次从错误工作目录启动、未收集到测试的诊断，不作为通过证据。

本次 `rg` 输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-batch-handoff-20261130-02/source-scan.log`。AST 定义与调用位置证据沿用 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/ast-scan.log`，它扫描 A 的 `backend/app` 和 `backend/tests`。选择集代码基线 `38ed5a4d` 至当前 A HEAD 的 `backend/` 与 `packs/` 无差异，因此该 AST 扫描仍对应当前代码。扫描确认了 Information producer/readers、M6-5 wiring、session clock、Morale refold、Organization delegation/roster reader 和测试调用；它不覆盖外部文档仓库消费者。

### 权威资格与结果约束

Information recipient selector 使用当前可信 session actor，不需要 faction/role 历史流。Morale 正向 reader 开放前，Organization Owner 必须登记事件类型与 schema，并提供可从其权威 stream 按 `as_of_tick` 重建的资格状态、`effective_from_tick`/`effective_to_tick`、source stream、source revision、连续 stream revision、可验证 Owner receipt 和 checkpoint/tail 起点。`membership_delegation_recorded@1` 与 `organization_garrison_roster_at` 的 global-sequence roster 折叠不满足这些条件，不能推导角色或阵营资格。缺失、区间歧义、revision 断档、receipt 无效、明确无资格、资格过期/撤销或无法识别状态均返回统一 `read_as_qualification_unavailable` 且零写入，不区分事实是否存在或资格为何无效；该错误码在当前代码中的既有用途不等于已实现这项资格重建。

Presence 还需 Facility/Production 明确 breach/impact 的有效时点与 source revision，并由资格权威流证明目标主体在同一 `as_of_tick` 的阵营资格。其 `event_time` 缺失时，结果必须保持 unknown，不能从当前 passability 回填历史。Production Gate 参数不属于此合同，也未核实。

本批分类为 Information 两个 FactType 的主体读取、授权时钟及 replay 已验证；Morale/Presence 的底层来源与 unavailable 边界已验证；候选排序、资格门槛和生产者/读取方/回放调用映射为静态证据；新的 Organization temporal qualification、Presence 时间合同与正向 reader 仍待对应 Owner 输入。M2-2/U7 继续阻塞。

## A-tip 复验（2026-11-30，HEAD `96d3e20b`）

在 A 当前 HEAD 重跑本合同的 Information 选择集，包括选择集比较器和所选 pytest 节点。环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。结果为 `selected=7 problems=0 improvements=0`，pytest `7 passed, 6 warnings, exit 0`。运行记录确认测试前后 HEAD 相同，`backend/` 与 `packs/` 相对选择集代码基线无变化。

原始输出保存在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-20261130-01/`，包括 `environment.log`、`selection.log`、`pytest.log`、两个退出码文件及选择集机器结果。该复验只覆盖 Information recipient-private 路径、绑定主体/权威时钟和 checkpoint + tail replay。没有运行冻结五组选集或全量 backend。

本次复验不提升 Morale 或 Presence 正向读取状态。Morale 仍需 Organization 提供可按 `as_of_tick` 重建的历史资格事实流，Presence 仍需 Facility/Production 完整的历史 breach/impact 时间和资格合同。读取方、生产者及回放参与者的 `rg`/AST 盘点仍为静态证据，原始扫描见 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/source-scan.log` 与 `ast-scan.log`。M2-2/U7 仍未完成。

## Organization role-event candidate follow-up

对 `gameplay.organization.role_assigned` 与 `gameplay.organization.role_term_recorded` 的补查没有发现可用的 faction qualification source。`role_assigned` 持久化 `RoleAssignment`，没有有效时点字段；`role_term_recorded` 是排班角色时间段，使用 ISO `effective_from` / `effective_to` 与 `observed_at` 比较，没有已定义的 `as_of_tick` 映射，也不声明 faction 资格。静态扫描和当前 A-tip 验证见 `docs/verification/m2-2-read-as-qualification-candidate-followup-20261130.md`。因此本合同的正向支持名单仍只包含已接入的 Information report 与 report_knowledge。Morale 仍等待 Organization Owner 登记权威历史资格流，Presence 仍等待来源时间和资格合同。

## A-tip 复验（2026-11-30）

在 A HEAD `5646f50dc760efc2b7ee5a4fce9fedd9d1cdf398` 重新运行同一组 7 个 Information pytest 节点。Python 为 `3.12.2`，SQLite 为 `3.43.1`，`app.__file__` 指向本 A worktree。结果为 `7 passed, 6 warnings, exit 0`。执行前核实选择集代码基线 `38ed5a4d421d4f23fa84aef74e78b84351ad29fe` 到当前 HEAD 的 `backend/` 与 `packs/` 无差异。新原始输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-05/`，包括 `environment.log`、`pytest.log` 与 `exit-code.txt`。该复验未重跑选择集比较器、冻结五组选集或全量 backend。

## A-tip 复验（2026-12-01，HEAD `58555d458dbcbfa7a43aa1bd3ce8842eb3d26b6b`）

在与 HEAD 相同的 detached worktree 复跑 Information recipient-private 选择集和 Morale/Presence unavailable 边界选择集。Information 为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings, exit 0`；边界组为 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings, exit 0`。两个冻结比较器分别以退出码 0 完成。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向临时 A detached worktree。临时 worktree 已移除。

原始 pytest 输出、比较器批次结果、环境、退出码和静态扫描保存在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-01/`。本轮也在原 A 工作区复跑两组 pytest 选择，结果分别为 `7 passed, 6 warnings` 与 `5 passed, 6 warnings`。比较器实际运行位于干净 detached worktree，避免 M3-3 未提交修改影响结果。先前 AST 扫描基线 `53e25d53` 到本轮 HEAD 的 `backend/` 与 `packs/` 无差异；当前范围内 `rg` 静态复核输出见该目录 `static-scan-scope.log`。

已验证仅包括 Information 两个 recipient-private FactType 的已接入读取、绑定主体与 authoritative clock、历史 delivery/knowledge、checkpoint + tail replay，以及 Morale/Presence reader unavailable 的零写入边界。FactType 合同矩阵、Owner 输入缺口、生产者/读取方/回放参与者与未覆盖调用方仍属限定范围静态证据。Morale 正向读取仍待 Organization Owner 登记并提供可按 `as_of_tick` 重建的历史 faction/role 资格流；Presence 正向读取仍待 Facility/Production 的历史 breach/impact 有效时间与 source revision、Presence 主体 reader 和资格合同。生产 Gate 数值、冻结五组选集、全量 backend、Harness all、部署、实时 Unreal transport 与完整 siege 未运行。M2-2/U7 仍阻塞。
