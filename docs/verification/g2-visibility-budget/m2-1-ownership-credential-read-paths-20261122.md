# M2-1 Ownership 与 Credential 读取边界增量盘点

代码快照 `e349187e56be87b1df729cf807162657a886cff6`。沿用 [G2 读取路径盘点](g2-visibility-budget/read-path-inventory.md) 的主体与可信权威/恢复分类。覆盖 M1-1 涉及的读取链，其他域的全库计数沿用各自快照。

| 读取入口 | 分类 | 实际调用关系与授权证据 |
|---|---|---|
| `credential_runtime.py:192` `verify_right_holder_presentation` | 面向主体的决策接口 | 读取事件后重建 Credential、Inventory、Ownership，返回含凭证 ID、权利引用和拒绝原因的决策。参数 `presenter_ref` 表示被检查的主体。源码调用搜索只在测试中发现该公开方法的调用，生产认证及授权入口未核实。 |
| `land_right_runtime.py:126` `transfer` | 可信权威 | 一次读取事件快照，重建产权和凭证。第 154 行调用内部 `_verify_presentation_from_events`，判定结果用于拒绝或继续提交。调用链在 `adventure_basic_reference.py:802` 返回交易结果。 |
| `credential_reference_chain.py:97` `freeze_inputs` | 可信权威 | 第 143 行 `execute` 取冻结输入供 Resolver 决策，使用权益、凭证及持有者库存投影。投影值用于准备命令，入口返回提交结果。 |
| `credential_runtime.py:350`、第 419、456、623 行 | 可信权威 / 幂等恢复 | 授权提交前重建旧记录与当前投影。重复命令按原批次的事件 ID 查回提交凭据。 |
| `adventure_basic_closure.py:67` `capture_adventure_basic_closure` | 可信恢复 / 验证 | 从在线、全量重放和 checkpoint-tail 的事件序列构造领域 facade，核对 Ownership 与 Credential 投影的序列化结果。主体接收方未发现。 |
| `adventure_basic_reference.py:821`、第 1102 行 | 已知样例读取，应用去向未核实 | 样例公开方法直接返回 Ownership 投影。已搜索 Backend 入口与直接调用，未发现用于主体输出的生产证据。 |
| `fixed_offer_purchase.py:172`、第 263 行和 `gift_runtime.py:122` | 可信权威 | 发布交易、购买与赠与时重建 Ownership，检查卖方或赠与方的权利。此处只核对调用。 |
| `ownership_contract_debt_sample.py:103`、第 114 行 | 样例流程内部 | 从 Ownership 投影读取抵押物权利。其余域的生产下游留给对应迁移单元。 |

使用 `rg -n 'verify_right_holder_presentation|_verify_presentation_from_events|CredentialProjector\(|OwnershipProjector\(|CredentialReferenceChain\(|LandRightTransferAuthority\(' backend/app backend/tests scripts -g '*.py'` 枚举显式读者，并逐行阅读上表中的函数。动态调用与生产配置未核实。M2-2 的认证主体、资格解析、事件到可见性声明的映射及 `known_time` 仍待接入，见 H-A-005。此表为静态证据。

## 2026-11-26 M6-5 读取边界增量

本节以 A 分支 `3aa0ea31` 为代码快照，静态追加 M6-5 Information、Morale、Presence 路径。未运行测试，也不替代各域的 U7/`read_as` 验证。

| 读取入口 | 分类 | 实际调用关系与授权证据 |
|---|---|---|
| `InformationAuthority.publish_siege_report` | 可信权威 / 幂等恢复 | 校验签名、来源事件、source stream revision 与当前 head；精确重试通过持久幂等 receipt 取回原报告事件。报告事件和 delivery outbox audience 均限定 `actor:<recipient>`。该方法负责发布和投递，不提供主体查询入口。 |
| `InformationAuthority.update_knowledge` / `update_from_delivery` | 已提交事件触发的可信权威写入 | L5 handler 只在已提交 delivery 触发后执行；核对 recipient、delivery transaction receipt、report stream revision、当前可见 delivery 与知识流 revision 后提交 recipient 私有知识事实。`rg` 未发现生产主体读取该报告/知识事实的查询 API。 |
| `MoraleRefoldAuthority.refold_after_casualty` | 可信权威决策 / 回放恢复 | 按 casualty 的 `global_sequence` 读取 Organization garrison roster 和成员 LifeState 前缀，计算存活比例后写 Morale Pool；未知或无效输入拒绝写入。其 `projection` 方法在 `backend/app` 无调用点，源码调用搜索只命中测试。 |
| `PlacePassabilityAuthority.commit_assessment` 与 `state` | 可信权威输入校验 / 投影读取 | assessment 校验 Facility breach、可信证据事件、transaction Owner 与 revision；`state(gate_ref)` 从 Place stream 重建当前状态。`rg` 未发现生产主体读取调用，现有命中来自测试和 authority 内部恢复。 |

搜索依据：`rg -n 'morale\.projection|presence\.state|information\.view|information.*knowledge' backend/app backend/tests scripts`；并逐行检查 `information_runtime.py`、`morale_refold_runtime.py`、`place_passability_runtime.py` 与 `m6_5_siege_runtime.py`。这些新增路径当前属于可信权威/恢复或测试查询，不证明已经提供 `read_as(principal)` 主体读取能力。principal 资格解析、FactType visibility 授权和 `known_time` 仍由 M2-2 处理。

## 2026-11-26 current-tip M6-5 read-path classification

Code snapshot: A tip `ad6ef57cc575ff87b0daa86cfec1552d93a51942`. This is static call-graph evidence for the current M6-5 implementation. No tests were run.

| Read path | Classification | Evidence and scope |
|---|---|---|
| `InformationAuthority.publish_siege_report` (`information_runtime.py:118-267`) | Trusted signed publisher command and idempotent recovery | Validates authority signature, source event/stream/revision and report window. It reads the idempotency receipt to recover the original private report event, then publishes to `actor:<recipient>` and records delivery. `main.py:3069-3093` is a signed-input command route, not a report query route. |
| `InformationAuthority.update_from_delivery` / `update_knowledge` (`information_runtime.py:273-314`) | Trusted post-delivery Owner write | The L5 reaction handler at `m6_5_siege_runtime.py:357-363` runs on the committed delivery event. It checks delivery/report and recipient evidence before appending recipient-scoped knowledge. No production caller returns a subject's report or knowledge projection. |
| `MoraleRefoldAuthority.refold_after_casualty` (`morale_refold_runtime.py:71-155`) | Trusted Owner decision and historical replay input | Reads the committed death event, Organization roster and member LifeState histories at the death's `global_sequence`, then pins current source heads for the Morale Pool commit. The L5 handler at `m6_5_siege_runtime.py:347-349` is the production caller. `projection` at lines 157-164 has no production caller in `backend/app`; observed callers are tests. |
| `PlacePassabilityAuthority.commit_assessment` / `_commit_impact_assessment` (`place_passability_runtime.py:56-155,215-270`) | Trusted assessment validation and idempotent recovery | Resolves committed breach/impact and evidence events, checks transaction ownership and pinned source heads, then writes Place. Production entry points are the signed Presence route (`main.py:3053-3066`) and L5 reaction (`m6_5_siege_runtime.py:350-356`). The route returns the assessment receipt/result to its input caller. |
| `PlacePassabilityAuthority.state` (`place_passability_runtime.py:272-285`) | Owner-internal projection read | Rebuilds current passability to validate transitions. Callers are within the Presence authority; no subject-facing production read route was found. |

Searches covered `backend/app`, `backend/tests`, and `scripts` for the authority methods, report/knowledge routes, and `morale.projection` / `presence.state` callers. Information reports and knowledge are actor-scoped, and the inspected HTTP routes are input/write routes. No production principal-facing query for these three domains was identified in the inspected A call graph. This is a bounded static result, not proof about external callers. `read_as` enforcement, principal qualification, visibility-to-FactType mapping, and `known_time` remain M2-2 work.

## 2026-11-26 current-tip Ownership/Credential caller classification

Code snapshot: A tip `29976744c6b43a4f67c71c9fc2fa9196f3de4281`. Static search and direct-call tracing update the earlier `e349187e` snapshot classifications.

| Read path | Current classification | Evidence and scope |
|---|---|---|
| `CredentialPresentationValidator.verify_right_holder_presentation` (`credential_runtime.py:192-197`) | Candidate subject decision API; no production caller found | `rg -n verify_right_holder_presentation backend/app backend/tests` finds the definition and test callers only. It returns an authorization decision for a supplied `presenter_ref`, not a fact projection. |
| `LandRightTransferAuthority.transfer_title` (`land_right_runtime.py`) | Trusted Owner write precondition | The transfer path calls the validator's private `_verify_presentation_from_events` over its frozen event inputs, then uses the decision to accept or reject an Ownership write. Search found no production HTTP/Gateway route for this method in `main.py`; scenario invocation is in the sample facade. |
| `CredentialAuthorityService` (`credential_runtime.py:350,419`) | Trusted Owner command validation and idempotent replay | Reads are used to reconstruct credential links before issue/revoke writes. They do not expose event payloads to the requesting principal. |
| `OwnershipAuthorityService` methods (`ownership_runtime.py:356,372,413,469,553,632,685,768,891,972,1143,1216`) | Trusted Owner command validation, revision checks, and evidence resolution | Each read precedes a write or validates a source/contract. No production player-facing query endpoint was found in `main.py`. The municipal certificate path checks a fulfilled Contract before granting a right; package exchange checks the seller's current right. |
| `CredentialReferenceChain.freeze_inputs` (`credential_reference_chain.py:101`) | Trusted resolver input snapshot | Its production-in-module caller executes the declared resolver and uses the frozen Inventory/Credential/Ownership projections to prepare domain writes. It is not a principal query API. |
| `AdventureBasicScenario*.read_*` methods (`adventure_basic_reference.py`) | Sample/debug projections; not established as production reads | Ownership and Credential projection reads at lines 821 and 1102, and neighboring scenario snapshots, have direct callers in tests and `adventure_basic_closure.py`; no production `main.py` route or non-sample service caller was found. |
| `capture_adventure_basic_closure` (`adventure_basic_closure.py:82,87`) | Trusted replay/checkpoint verification | Compares live, full replay, and checkpoint-tail rebuilt projections. It is an evidence harness, not a subject output path. |
| `fixed_offer_purchase`, `gift_runtime`, `ownership_contract_debt_sample` | Trusted domain preconditions or sample-only | Purchase/gift writers verify the seller/donor right before append. The collateral reader is a sample flow and remains outside a production read claim. |

No Ownership/Credential production subject-facing query path was identified in the inspected A call graph. This does not establish that callers elsewhere cannot expose these results. The public validator remains an unconnected candidate interface, and any future production route must pass through a principal-aware boundary. The exact direct callers and unresolved deployment surface are static-only; M2-2 remains responsible for enforcement once the event-time and principal qualification contracts are available.

## 2026-11-27 M6-5 impact Pipeline read-path update

Code snapshot: A branch tip `2a46df6303228993161ccb9f02e1f789083b4134`. Static search covered `backend/app`, `backend/tests`, and `scripts` for `record_gate_impact_v2`, `record_presence_assessment`, `impact_gate_obligations`, `recover_physical_input_obligations`, and `impact_pipeline`.

| Read path | Classification | Evidence and scope |
|---|---|---|
| `M6_5SiegeRuntime._bind_impact_pipeline` and `_resolve_facility_layer` | Trusted Owner settlement input | Called from signed Gate-impact processing and durable recovery. It reconstructs the obligation snapshot from the authenticated impact event sequence, binds the compiled Pipeline to that four-stream revision vector, and evaluates the registered Facility resolver. `FacilityGateLayeredAuthority.apply_signed_impact` validates the plan against the signed impact and current Pool state before committing. |
| `M6_5SiegeRuntime._resolve_presence_assessment` | Trusted Presence settlement input | Called after signed Presence evidence is stored. It evaluates the registered Presence resolver; `PlacePassabilityAuthority` checks the plan's state and exact source events against the signed receipt before writing Place. A mismatch rejects without writing Place facts. |
| `M6_5SiegeRuntime.impact_gate_obligations` | Test projection API; no production caller found | Searches found calls only in M6-5 tests. It rebuilds obligation metadata and is not exposed by `main.py`. |
| `/api/v2/siege/gate-impact-input-v2`, `/api/v2/siege/presence-assessment-input` | Signed command ingress and result response | `SiegePhysicalInputAuthority` validates each receipt signature before storing it. The route invokes the corresponding Owner workflow and returns the input evidence and command result. These routes do not expose arbitrary Pipeline or obligation queries. |
| `recover_physical_input_obligations` at `main.py` startup | Trusted durable recovery | Reconciles committed signed inputs with idempotent Facility and Presence Owner receipts. It is not a subject-facing reader. |

No production principal-facing query for Pipeline or impact-gate obligation projections was found in the inspected call graph. This remains bounded static evidence and does not establish the absence of external callers. It does not implement `read_as`, principal qualification, visibility-to-FactType mapping, or `known_time`; those remain M2-2 work. No tests were run for this classification.

## 2026-11-27 current-tip shared-mechanism call-site update

Code snapshot: A tip `bc639342`. Static search covered `backend/app` and `backend/tests` for `OwnerCommitBuilder` and `StoreReadSnapshot`.

| Mechanism | Current production call sites | Classification |
|---|---|---|
| `OwnerCommitBuilder.build` | `credential_runtime.py:547`, `holdings_runtime.py:796`, `ownership_runtime.py:1269`, `pool_runtime.py:657` | Shared append-envelope construction after each domain has validated its own inputs. It does not select a principal, expose a projection, or choose FactType visibility. |
| `StoreReadSnapshot` | `credential_runtime.py:273`, `land_right_runtime.py:55` | Trusted Owner read snapshot used by Credential and LandRight validation/presentation paths. It supplies immutable event tuples to internal decision and write preparation code. |

The only non-production `StoreReadSnapshot` reference found was `backend/tests/test_owner_runtime_base.py`. `OwnerCommitBuilder` has its unit tests plus the four production domain call sites above. No subject-facing production query or `read_as(principal)` route was found in this increment. This is static call-graph evidence only. Principal qualification, selector semantics, FactType visibility mapping and `known_time` remain M2-2 work.

## 2026-11-27 current-tip Information subject-read update

Code snapshot: A tip `805ec4215db73eeba178b5fbefc90c44c09c55cd`. Static inspection covered `backend/app/main.py`, `backend/app/gameplay/read_as.py`, `backend/app/gameplay/information_runtime.py`, `backend/app/gameplay/m6_5_siege_runtime.py`, and related WebSocket/runtime tests.

| Read path | Current classification | Evidence and scope |
|---|---|---|
| WebSocket `information_report_read` (`main.py:5543-5589`) | Principal-facing, recipient-private report read through `GameplayReadAs` | Requires an active bound session, a request actor in `binding.allowed_actor_refs`, a live session lease, a non-future `as_of_tick` checked against `_session_world_clock_tick()`, and a configured M6-5 runtime. Calls `read_as` with `INFORMATION_REPORT_FACT_TYPE` and `report_ref`. The reader requires the registered Information-owned private FactType with exactly `recipient_of(subject)` and delegates to `InformationAuthority.read_report_for_recipient`, which checks the report and committed delivery chain as of the requested tick. |
| WebSocket `information_knowledge_read` (`main.py:5591-5637`) | Principal-facing, recipient-private knowledge read through `GameplayReadAs` | Applies the same binding, actor, lease, and authoritative-clock checks. Calls `read_as` with `INFORMATION_KNOWLEDGE_FACT_TYPE` and `report_event_id`. The reader applies the same narrow FactType contract and delegates to `InformationAuthority.read_knowledge_for_recipient`, which verifies the committed private report/delivery/knowledge chain as of the requested tick. |
| `GameplayReadAs.read_as` (`read_as.py`) | Narrow production read boundary for two registered Information FactTypes | Validates the principal/scope request, checks Owner, `private` visibility, the exact recipient selector, EventSchema mapping, and scope keys. It rejects unsupported delay/distortion models and `secret`/`debug_only`. Other FactTypes have no reader implementation through this boundary. |

These are production subject-facing reads for Information, contrary to the earlier snapshots that found none. They do not establish generic selector qualification or visibility execution. Ownership/Credential, Morale, and Presence remain without an identified principal-facing production read in the inspected call graph. Historical qualification for other selectors, FactType-wide visibility enforcement, legacy domain-stream attribution, other-owner reader classification, and complete U7 remain M2-2 work. This is bounded static call-graph evidence; tests were not run for this documentation update.

## 2026-11-27 current-tip Holdings and Pool caller update

Code snapshot: A tip `a3d347ff0495871faa29234ad16e0a0157ef9165`. Static searches covered `backend/app/gameplay/holdings_runtime.py`, `pool_runtime.py`, `facility_integrity_runtime.py`, `facility_gate_layered_runtime.py`, `morale_refold_runtime.py`, `main.py`, and tests for `HoldingsAuthorityService.project`, `_read`, `PoolProjector`, and production routes.

| Read path | Current classification | Evidence and scope |
|---|---|---|
| `HoldingsAuthorityService._read` (`holdings_runtime.py:721-726`) | Trusted Owner command preconditions | Called within Holdings mutations to rebuild the current FactType projection for revision, lot, reservation, quantity, and capacity checks. `HoldingsAuthorityService.project` (`:718-719`) has no production caller in `backend/app`; no subject-facing Holdings route was found in `main.py`. |
| `PoolAuthorityService._read` (`pool_runtime.py:593-596`) | Trusted Owner command preconditions | Called by Pool commands to validate current value, reservation, bounds, or threshold transitions before append. It is private to the authority and no production subject-facing Pool route was found in `main.py`. |
| `PoolProjector` in Facility and Morale | Trusted Owner settlement/rebuild input | Facility and Morale use the projector to validate or calculate domain-owned writes and historical recovery. These are not subject query APIs. Morale's public `projection` helper still has no production caller in `backend/app`; existing calls are tests. |

This closes the current A-side static classification for Holdings and Pool reads. It does not establish the absence of readers outside the inspected application tree and does not implement `read_as` for these domains. Future migrated subject-facing reads still need classification; generic selector qualification, FactType-wide visibility enforcement, legacy stream attribution, and full U7 remain M2-2 work. Static only; no tests ran.

## 2026-11-28 current-tip Social Delivery and Information read-path update

Code snapshot: A tip `1c41fb5c367b8a996b82dec7681e227a49b8b7a6`. Static searches covered `backend/app`, `backend/tests`, and `scripts` for `SocialDeliveryAuthority`, `view_for`, the Information recipient readers, and the production WebSocket read handlers.

| Read path | Current classification | Evidence and scope |
|---|---|---|
| `SocialDeliveryAuthority.view_for` (`p5/social_delivery.py:284-328`) | Recipient-scoped internal projection used by trusted Information validation and checkpoint reconstruction | The method filters by recipient, known tick, effective window, expiry, source digest, visibility, and revocation. `InformationAuthority.update_knowledge` calls it before writing recipient-private knowledge (`information_runtime.py:598`). World checkpoint/tail participants call it to capture and rebuild the projection (`world_runtime/replay_participants.py:805-839, 1691-1699, 1977-2017`). No production transport route exposes this projection directly. |
| `InformationAuthority.read_report_for_recipient` / `read_knowledge_for_recipient` | Subject-facing reads behind the registered Information FactTypes | The WebSocket handlers at `main.py:5543-5637` call `GameplayReadAs` with only the report or knowledge FactType and recipient scope. The Information methods verify report/delivery ownership, recipient, event time, expiry/revocation, and committed transaction evidence (`information_runtime.py:317-491`). |
| `submit_social_delivery` / `submit_social_delivery_expiry` | Trusted command ingress, not a read path | `main.py:1104-1170` derives the receiver and temporal pins from the admitted Government notice/cadence grant, then invokes the SocialDelivery caller. It does not accept an arbitrary recipient query. |

Search commands: `rg -n 'SocialDeliveryAuthority|\\.view_for\\(|record_delivery\\(|expire_delivery\\(' backend/app backend/tests scripts -g '*.py'` and `rg -n 'information_report_read|information_knowledge_read|read_report_for_recipient|read_knowledge_for_recipient' backend/app backend/tests -g '*.py'`. This is bounded static evidence. No tests ran for this classification. Generic principal qualification, FactType-wide visibility enforcement, legacy attribution, and complete U7 remain M2-2 work.

## 2026-11-29 current-tip A read-boundary refresh

Code snapshot: A tip `2ff39d86cc619dee2bf820805b21ee10c70a4e44`. Static search covered `backend/app`, `backend/tests`, and `scripts` for `GameplayReadAs`, `read_as`, recipient Information readers, `projection`, and `view_for`. Raw output is retained at `F:/paralls-verification/thread-a/m2-1-read-boundary-current-tip-20261129-01/read-paths.log`.

| Read path | Current classification | Evidence and scope |
|---|---|---|
| WebSocket `information_report_read` and `information_knowledge_read` | Principal-facing recipient-private reads | `main.py` routes both requests through `GameplayReadAs`, with bound actor, session lease, authoritative world tick, and recipient scope checks. |
| `GameplayReadAs.read_as` | Narrow registered FactType reader | Current implementation maps only the two Information recipient-private FactTypes to `InformationAuthority` readers. Unsupported FactTypes, unavailable visibility models, `secret`/`debug_only`, invalid scope, and unsupported delay/distortion fail closed. |
| `SocialDeliveryAuthority.view_for` and Information readers | Trusted internal projection and recipient read chain | Social delivery is consumed by Information validation and replay participants. It has no direct transport route. Information readers validate committed report, delivery, knowledge, event-time, expiry, and revocation evidence. |
| Ownership/Credential, Holdings/Pool, Morale, Presence, and Facility projections | Owner-internal or settlement/recovery reads | Current search found no additional principal-facing production route for these A-owned projections. Their callers are command preconditions, trusted source validation, checkpoint/replay, or tests. |
| Other `projection`/`view_for` methods | Out of M2-1 A-owned read contract | The raw scan includes B-owned, common-boundary, storage-adjacent, and unassigned runtimes. They remain classified for later owner review and were not changed here. |

This refresh is static call-graph evidence only. It does not implement generic selector qualification, FactType-wide visibility enforcement, legacy domain-stream attribution, or complete U7. M2-2 remains blocked on those contracts.

## 2026-12-01 current-tip authoritative-input update

Code snapshot: A tip `f50ec1a2ad106bde5c85fd455b61f56bbf6ed8e8`. This increment records the two authoritative input contracts delivered for the next M2-2 reader batch. It does not claim that either domain has a subject-facing reader.

| Input or read path | Classification | Evidence and scope |
|---|---|---|
| `OrganizationQualificationAuthority.record` and `qualification_at` (`organization_qualification_runtime.py`) | Organization-owned historical qualification producer and resolver input | Persists `gameplay.organization.membership_qualification_recorded@1` with `role:<id>` or `faction:<id>` selector, half-open effective ticks, `recorded_at_tick`, source stream/revision, predecessor/supersede, and a complete durable receipt. `qualification_at` reconstructs the selected qualification at `as_of_tick` and fails closed on absent, ambiguous, expired, or unknown state. Production `GameplayReadAs` caller was not found. |
| Organization qualification EventSchema registration | Production schema discovery | `organization_qualification_event_schema.py` is registered through the existing EventSchema factory. The registered schema is the source for replay and FactType/event attribution. No new Owner was introduced. |
| Facility integrity and gate-impact input chain (`facility_integrity_runtime.py`, `facility_gate_layered_runtime.py`, `siege_physical_input_runtime.py`) | Facility/Production trusted historical source | The `fact:facility:<gate>:integrity` Pool stream and signed gate-impact inputs carry source stream/revision and event time. Layered Facility revisions and Presence assessment inputs are validated against durable receipts. Missing event time is rejected for historical reconstruction. These paths write source facts or settlement inputs, not subject-facing reads. |
| `PlacePassabilityAuthority.state` and `commit_assessment` | Presence owner-internal rebuild and settlement | Rebuilds the Place passability chain and validates Facility breach/assessment evidence, pinned revisions, receipt integrity, and idempotent replay. No production principal-facing caller was found. |
| `GameplayReadAs.read_as` | Existing subject-facing boundary | Current production implementation supports only the two Information recipient-private FactTypes. The Organization qualification and Facility/Presence contracts are inputs for B's next reader batch. Generic selector evaluation, cross-role/faction authorization, and `as_of_tick` reads for Morale/Presence remain unimplemented. |

Static search used `rg -n 'OrganizationQualificationAuthority|qualification_at|membership_qualification_recorded|FacilityIntegrityAuthority|apply_signed_impact|record_presence_assessment|PlacePassabilityAuthority\\.state|GameplayReadAs\\.read_as' backend/app backend/tests scripts -g '*.py'`, followed by direct inspection of the listed definitions and their tests. The current call graph contains Owner writers, replay/settlement readers, and test consumers. It does not contain a positive Morale or Presence `read_as(principal)` route.

The corresponding executable contracts and current-tip evidence are `docs/verification/m2-2-organization-qualification-20261201.md`, `docs/verification/m2-2-facility-presence-source-contract-20261201.md`, and `docs/verification/m2-2-input-contracts-current-tip-20261201-5c3c49ec.md`. The joint verification was `82 passed, 6 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` in this A worktree. This is evidence for the inputs only. B still owns the positive Morale/Presence reader implementation and must cover cross-role, cross-faction, historical qualification, expired/unknown qualification, durable reopen, and checkpoint plus tail replay. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.


## 2026-12-07 production reader reconciliation

代码快照 `6075fa655a48d329fe729c9c1f5f69ac07b3e14a`。本节更新当前状态，前面各日期的记录继续作为对应历史快照。2026-12-01 的 Morale/Presence 输入缺口与缺少生产 reader 的判断已被后续实现和验收推进。

### 当前读取边界

| 路径 | 分类 | 静态源码证据与限制 |
|---|---|---|
| `main.py:5586` Information report | 面向主体的生产读取 | `information_report_read` 调用 GameplayReadAs，scope 为 report_ref，FactType 为 `fact:information:siege:report`。 |
| `main.py:5634` Information knowledge | 面向主体的生产读取 | `information_knowledge_read` 调用同一边界，scope 为 report_event_id，FactType 为 `fact:information:siege:report_knowledge`。 |
| `main.py:5689` Morale | 面向主体的生产读取 | `morale_read` 通过已登记 definition 选择 `fact:unit:garrison-east:morale`，scope 为 organization_ref/role_ref，传入权威时钟。 |
| `main.py:5741` Presence | 面向主体的生产读取 | `presence_read` 支持 `fact:place:gate-03:passability`，scope 为 organization_ref/place_ref，传入权威时钟。通用地点读取尚待合同。 |
| `read_as.py:158,164` → `information_runtime.py:317,406,422` | 主体读取下的可信内部投影 | Information Owner，private，selector 为 `recipient_of(subject)`。knowledge 继续验证 report，实际消费者通过 GameplayReadAs 接入。 |
| `read_as.py:170,207` → `organization_qualification_runtime.py:111` | 历史资格解析 | Organization 提供资格事实。Morale/Presence 使用 `faction:zhaoling-garrison`。解析按 recorded_at_tick 和 effective_from_tick 不晚于 as_of_tick 选取历史状态，到期上界排除。granted/revoked/unknown 映射 allowed/denied/unknown，后两者均不发布事实。 |
| `read_as.py:180` → `morale_refold_runtime.py:210` | 通过资格门禁后的领域历史读取 | Morale Owner，pool，`gameplay.pool@1`，faction visibility。Pool 投影仍读取完整事件流，生产 checkpoint 消费待实现。 |
| `read_as.py:217` → `place_passability_runtime.py:379` | 通过资格门禁后的领域历史读取 | Presence Owner，place，`place@v1`，faction visibility。unknown、无历史记录或 revision 0 不发布事实。 |

四条生产 route 均检查严格 payload、bound_active session、当前绑定一致性与 lease、allowed_actor_refs、权威时钟存在及非未来时点。`_session_world_clock_tick` 定义在 main.py:360。无绑定和续租失败分别返回 `websocket_session_required` 和 `websocket_session_renewal_required`。领域读取异常或空事实映射为相应 `*_read_unavailable`。FactType registry 负责 Owner、primitive、EventSchema 映射和 visibility 声明校验。未登记读取实现、secret/debug_only、未实现 delay/distortion 模型均拒绝。上述均为源码检查结论。

### 可复查搜索

仓库外原始证据 `F:/paralls-verification/thread-a/m21-read-boundary-static-6075fa65-20261207-01/` 保留 `rg-readers.log` 与 `ast-callers.json`。

```powershell
rg -n 'read_report_for_recipient|read_knowledge_for_recipient|\.projection_at\(|\.state_at\(|\.read_as\(' backend/app scripts --glob '*.py'
```

AST 遍历 backend/app 与 scripts 的 1136 个 Python 文件，枚举同名直接调用及 qualification_at、_session_world_clock_tick，得到 15 个调用，其中 main 的 read_as 调用为上述四处。AST 以调用名匹配候选，结合本节定义和源码人工核对归属。动态 getattr、别名转发、插件和仓库外调用尚未穷举。此次审计未重新盘点其他 Owner 的所有 projection/view 方法。

### 已执行验收的归属

| 验收提交 | 已验证范围 | 原始结果与证据 |
|---|---|---|
| `58fb5ff2e47bcdc514fdeae7700020e0ff436211` | Morale 实际生产 HTTP/WebSocket TCP、session/actor 隔离、持久重开与真实子进程 | `99 passed, 10 warnings`，`docs/verification/m2-2-morale-production-tcp-a-20261207.md` |
| `55e38cd46c05648cadcd9013a221e9fbc038aaf5` | Morale 推进权威时钟后的 grant/revoke/expiry/unknown 与持久重开 | `98 passed, 6 warnings`，`docs/verification/m2-2-morale-production-history-a-20261207.md` |
| `61ed5c8e8aa1d476516b962d25ce0eb7ea5275f4` | Presence 实际 TCP、推进时钟的历史资格、排除到期上界、跨阵营、重开和受保护流零写入 | `121 passed, 26 warnings`，`docs/verification/m2-2-presence-production-tcp-history-a-20261207.md` |

最新验收提交执行 133 份登记选集，893 次 selected-node executions，及冻结五组 24/12/87/56/990，全部 problems=0、improvements=0。上述计数归属对应代码提交。本次仅更新文档并执行静态审计，pytest、全量与 Harness 未重跑。

### 当前边界图

```mermaid
flowchart LR
    Client[主体客户端] --> Session[已实现 session 与 actor 绑定]
    Session --> Routes[已实现四条 main 读取路由]
    Routes --> Reader[已实现 GameplayReadAs]
    Registry[已登记 FactType 声明] --> Reader
    Clock[权威世界时钟] --> Routes
    Reader --> Info[Information recipient 校验]
    Reader --> Qual[Organization 历史资格]
    Qual --> Domains[Morale 与 Presence 历史投影]
    Reader -. 待完成 .-> Generic[通用 selector 与其他 FactType]
```

```mermaid
sequenceDiagram
    participant C as 主体客户端
    participant R as 生产路由
    participant G as GameplayReadAs
    participant Q as 资格或收件人权威
    participant D as 领域历史投影
    C->>R: 已绑定 actor 和 as_of_tick
    R->>R: session、lease、actor、权威时钟检查
    R->>G: principal、scope、FactType
    G->>G: registry 与 visibility 校验
    G->>Q: 历史资格或收件人校验
    Q-->>G: allowed、denied 或 unknown
    alt allowed
        G->>D: 重建限定历史事实
        D-->>G: value 与来源时间和 revision
    end
    G-->>R: ScopedProjection
    R-->>C: 事实或明确错误码
    Note over G,D: 当前实现，通用扩展仍待合同
```

```mermaid
flowchart LR
    Events[权威持久事件与 receipts] --> Qualification[资格历史重建]
    Events --> Projection[领域历史重建]
    Declaration[FactType 可见性声明] --> Gate[GameplayReadAs 门禁]
    Qualification --> Gate
    Projection --> Gate
    Subject[session 授权主体与查询时点] --> Gate
    Gate --> Output[限定事实或空事实]
    Output --> Transport[生产路由结果或 unavailable]
    Events -. 生产 Pool 尚未消费 .-> Checkpoint[checkpoint 加 tail 优化]
```

### 未做与未覆盖

本次未做 runtime、schema、Owner 分类和存储变更。通用 selector、完整 U7、其他域消费方穷举、生产 Pool checkpoint reader、生产 child writer dispatch、部署、live Unreal、完整 siege 未覆盖。此前 `2fc0e3bf` 全量为 `5 failed, 11181 passed, 2 skipped, 2 xfailed`，Harness all 在 docs 失败，H-A-552 继续待处理。失败的精确父提交归因尚未核实。

U1/U2/U3/U4/U6 为本次静态核对，U5/U8 实现未做，U7 仅四条限定读取路径，U9 沿用明确 SHA 的既有验收且本次未运行，U10 证据与 H-A-557 登记，U11 选择集变更未做。B 对已验收 Morale reader 无新增输入义务。M2-2 和 Architecture v2 仍待后续门禁。

## 2026-12-08 current-tip refresh

Code snapshot: A tip `75ab6c8230b06aa7f78bf80b8552c9e9d77132ad`. The only code-bearing ancestor of the prior read-boundary audit remains `ecfabc1b`, and the commits after that snapshot are coordination evidence only. A fresh AST scan traversed 1,136 Python files under `backend/app` and `scripts` and found 12 calls matching `read_as`, `qualification_at`, `read_report_for_recipient`, `read_knowledge_for_recipient`, `projection_at`, or `state_at`. The four principal-facing production routes remain `main.py:5586`, `5634`, `5689`, and `5741`, covering Information report, Information knowledge, Morale, and Presence. No additional principal-facing route was found.

Environment was verified with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` at `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. The focused current-tip read contract run used `test_morale_read_as.py`, `test_morale_production_websocket.py`, `test_presence_production_websocket.py`, `test_information_production_wiring.py`, `test_information_source_report_read.py`, and `test_organization_qualification_runtime.py`. It returned `99 passed, 26 warnings`, exit `0`. The first invocation named a nonexistent `test_read_as.py` and exited `4`; that command error is retained in `pytest.log`, and the corrected invocation is retained in `pytest-corrected.log`.

This refresh verifies the existing four-route read contract and the absence of a new caller. It does not close generic FactType-wide visibility, dynamic or external caller enumeration, production Pool automatic checkpoint scheduling, complete U7, U9, deployment, live Unreal, or full siege. M2-1 remains a bounded static audit with focused execution evidence, pending the project gate.

Raw evidence: `F:/paralls-verification/thread-a/m21-read-boundary-refresh-20261208-01/scan.log`, `env-correct.log`, `pytest-corrected.log`.
