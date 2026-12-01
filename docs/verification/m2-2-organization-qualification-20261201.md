# M2-2 Organization 历史资格输入合同

日期：2026-12-01
A 分支基线：`8512c5722ac3fe102e7b855256567035cd19b467`
单元：M2-2 / U7 输入合同，R-B-001
结论：Organization 权威资格输入已实现并通过本单元定向验证。Morale/Presence 的 `GameplayReadAs` 正向 reader、跨域联合回放和完整 U7 仍未完成。

## 1. 支持批次和边界

本批优先交付一个可被 B 直接消费的权威输入 FactType。

| FactType | Owner | scope | visibility | selector | EventSchema | 当前状态 |
|---|---|---|---|---|---|---|
| `gameplay.organization.membership_qualification_recorded@1` | Organization | `organization_ref + subject_ref + selector` | `project`，可信域间读取 | 精确的 `role:<id>` 或 `faction:<id>`，非空且不含空白 | `gameplay.organization.membership_qualification_recorded@1`, schema `1`, digest `sha256:organization:membership-qualification:v1` | 已实现并验证 |
| `fact:unit:garrison-east:morale` | Morale | garrison/subject projection | 由 B 的主体 reader 合同决定 | 依赖 Organization qualification | 既有 Pool/Morale schema | 等待 B 接入正向 `GameplayReadAs` |
| `fact:place:gate-03:passability` | Presence/Facility 输入链 | place/facility projection | 由 Presence 合同决定 | 依赖 Facility/Production breach 输入 | 既有 place/facility schema | 本批不伪造，仍阻塞 |

本单元只定义并实现 Organization 的输入事实。Morale 的窄 D8 规则仍按已确认的守城存活比例执行，Presence 仍需 Facility/Production 提供历史 breach/impact 权威事实。

## 2. 写入合同

生产入口为 `OrganizationQualificationAuthority.record(QualificationCommand)`，由 Organization 权威调用方使用。外部请求的角色或阵营声明不能自行创建资格。

`QualificationCommand` 必须包含以下字段。

| 字段 | 合同 |
|---|---|
| `organization_ref` | `organization:<id>@<version>` |
| `subject_ref` | `character:<id>` 或 `organization:<id>` |
| `selector` | `role:<id>` 或 `faction:<id>`，精确匹配，禁止空白 |
| `qualification_state` | `granted`、`revoked` 或 `unknown` |
| `effective_from_tick` | 非负整数，不能早于当前权威 tick |
| `effective_to_tick` | 可空，非空时必须大于起点，区间为半开 `[from, to)` |
| `expected_revision` | 资格流的当前 revision，CAS 语义 |
| `supersedes_event_id` | 首条为空，后继必须精确引用前一事件 |
| `command_id` / `idempotency_key` | 非空，重复命令必须复用原提交结果 |

写入从注入的权威时钟读取 `recorded_at_tick`，同时写入 envelope `event_time`。事件 payload 还包含 `source_stream_id` 和 `source_revision`。事件以现有 EventStore 原子事务提交，事务 receipt、payload digest、command id 和 event id 必须完整存在。

资格流使用 `qualification_stream()` 的长度分帧键，避免主体或 selector 中的分隔符造成碰撞。形式为
`gameplay:organization:{organization_ref}:qualification:{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}`。

后继的 `effective_from_tick` 和 `recorded_at_tick` 必须严格前进。后继缺前驱、同 tick 替换、逆序、重叠、CAS revision 不符、时钟倒退或历史 receipt/payload 损坏均拒绝写入，且保持零写入。

## 3. `as_of_tick` 历史读取合同

读取入口为 `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)`。调用方必须提供权威时钟当前可证明的 tick；读取器在验证完整事件链、schema、stream id、连续 stream revision、source revision、event time、前驱关系、事务和幂等 receipt 后，再折叠历史位置。`as_of_tick` 超过 `authoritative_tick`，或任一 tick 不是非负整数时，结果为 `unknown`。它不读取当前 membership、`global_sequence` 或请求方声明来推测历史资格。

| 条件 | `qualification_at` 结果 | 下游主体 reader 结果 |
|---|---|---|
| 事件尚未到 `recorded_at_tick` 或 `effective_from_tick` | `unknown` | `read_as_qualification_unavailable` |
| `granted` 且位于有效半开区间 | `allowed` | 允许继续做 Morale/Presence 投影 |
| `revoked` 或已到 `effective_to_tick` | `denied` | `read_as_qualification_unavailable` |
| 显式 `unknown` | `unknown` | `read_as_qualification_unavailable` |
| 缺流、断档、schema/payload/receipt/revision 不匹配、selector 非法 | `unknown` | `read_as_qualification_unavailable` |

`read_as_qualification_unavailable` 是 B 的主体 reader 对外统一结果，避免泄露资格事实是否存在或失败原因。当前代码中的 `qualification_at` 返回内部三值视图，主体 `GameplayReadAs` 接线由 B 完成。

持久重开时 reader 直接从权威资格流验证并重放。下游 checkpoint 必须保存资格 `source_stream_id` 和已验证 `source_revision`，tail 到达后重新调用 reader。资格 reader 不维护第二份独立 truth 或独立 checkpoint。

## 4. 跨时点和隔离语义

- 角色与阵营 selector 分属独立资格流，`organization_ref`、`subject_ref`、selector 任一不同都不能读取另一条流。
- 跨角色、跨阵营读取必须通过目标 selector 的资格流。无目标资格、撤销、过期和 unknown 均 fail-closed。
- 历史读取使用调用方指定的 `as_of_tick`，但不得超过服务端 authoritative clock 能证明的范围。缺少有效历史事件时间时保持 unknown。
- 重复命令只返回已验证的持久 receipt，不新增事件、不改变 stream revision。
- durable store 重开后，grant→revoke 的历史结果和 source revision 必须与关闭前一致。
- checkpoint + tail 的联合 Morale/Presence 验证尚未完成，B 必须以本合同提供的 stream/revision 作为输入。

## 5. 代码接线和调用方证据

已验证或静态确认的接线位置如下。

| 位置 | 证据 | 状态 |
|---|---|---|
| `backend/app/gameplay/organization_qualification_runtime.py` | `OrganizationQualificationAuthority`, `qualification_at`, `qualification_stream` | 已实现并定向验证 |
| `backend/app/gameplay/organization_qualification_event_schema.py` | `QUALIFICATION_EVENT` 与 schema digest | 已实现并定向验证 |
| `backend/app/gameplay/event_schema_registry.py:514-527` | `create_stormnight_event_schema_registry()` 注册 Organization schema | 已实现并定向验证 |
| `backend/app/gameplay/event_store.py`、`owner_runtime_base.py` | 原子 append、receipt、`replay_duplicate` | 复用现有机制，静态与测试覆盖 |
| `backend/app/gameplay/read_as.py:87` | 现有统一资格不可用错误入口 | 静态确认，B 负责接入新资格 reader |
| `backend/tests/test_organization_qualification_runtime.py` | 31 个最小节点覆盖 | 已验证 |
| `backend/tests/test_m6_5_siege_runtime.py:146` | Morale 当前 reader-unavailable 边界 | 已有边界证据，正向 reader 未覆盖 |

限定 `rg` 扫描记录在本轮原始输出 `F:/paralls-verification/thread-a/organization-qualification-a-tip-8512c572-20261201-171039/rg-evidence.log`。A `backend/app` 的 617 个 Python 文件 AST 全部通过，变更范围 4 个文件 AST 全部通过。全 `backend` 的 1,713 个 Python 文件扫描发现一个既有测试文件 `backend/tests/test_session_input_router.py` 含 BOM，未修改该文件。

## 6. B 可直接执行的最小向量

选择集文件为 `docs/verification/selection/m2-2-organization-qualification.json`，共 31 个节点，路径已指向 `backend/tests/`。

| 向量 | 预期 |
|---|---|
| grant `[10,30)`，`as_of_tick` 为 0/9/10/29/30/100 | unknown/unknown/allowed/allowed/denied/denied |
| grant 后在 20 生效 revoke | 19 仍 allowed，20 起 denied；历史 10 仍 allowed |
| organization、subject、role/faction 任一隔离 | 不读取另一条流 |
| 非法 selector | unknown，零写入 |
| backdated、revision conflict、错误 successor | 对应拒绝码，零写入 |
| 显式 unknown | unknown，不得转成 allowed |
| receipt、gap、payload、overlap 损坏 | unknown，并阻止新写入 |
| durable reopen grant→revoke | 重开后结果和 revision 不变 |
| 相同 idempotency key | `duplicate_replayed`，不新增事件 |
| schema discovery / graph registry | 能发现新 EventSchema |

B 接入 Morale/Presence 时还必须补跨角色、跨阵营、过期资格、session binding、authoritative clock、持久重开以及 checkpoint + tail 的主体 reader 选择集。当前没有生产 Gate 数值、Facility/Production breach 历史事实或端到端 siege 证据，不能从本合同推断。

## 7. 验证证据

### 已验证

- Python `3.12.2`：`D:\Temp\paralls-g0-py312\Scripts\python.exe`。
- SQLite `3.43.1`。
- `app.__file__`：`F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- 命令：`$env:PYTHONPATH=...\backend; python -m pytest -q --disable-warnings <31 个选择集节点>`。
- 原始输出：`31 passed, 2 warnings in 0.66s`，退出码 0。
- 原始目录：`F:/paralls-verification/thread-a/organization-qualification-a-tip-8512c572-20261201-171039/`。
- `rg`、changed-scope AST 和 `backend/app` AST 输出均保存在该目录。

### 仅静态

- `GameplayReadAs` 到 Morale/Presence 的正向生产 reader 尚未接入，当前只确认统一错误入口和既有 unavailable 边界。
- 生产 Gateway/L5 调度、实时 Unreal 输入、Facility/Production breach source、生产 Gate 数值和完整 siege 未在本单元核验。
- 全 backend AST 的 BOM 问题属于既有未修改测试，不作为本单元代码失败处理，也不掩饰为全仓库 AST 通过。

### 未覆盖和 U 状态

| DoD | 状态 |
|---|---|
| U1 Owner/FactType 登记 | 已有 Organization Owner/事件注册证据，跨域总表仍需合并复核 |
| U2 scope/visibility/schema | 已验证本事件 schema 和 project visibility，Morale/Presence 目标矩阵仅静态 |
| U3 正常提交 | 已验证 |
| U4 拒绝零写入 | 已验证 |
| U5 重放/幂等 | 已验证 |
| U6 读取方完整性 | Organization 资格读取方已枚举，跨域主体 reader 未完成 |
| U7 `read_as` | Organization 历史 reader 已验证，Morale/Presence 主体正向 reader 未完成 |
| U8 规则包/Resolver | 未覆盖 |
| U9 durable reopen/checkpoint | Organization durable reopen 已验证，联合 checkpoint + tail 未完成 |
| U10 选择集/回归 | 原输入交付 31 节点已验证；时钟边界补充后 32 个定向测试已验证，全量与冻结五组选集未运行 |
| U11 schema factory / graph discovery | 已验证 |

本文件描述的是输入合同和当前验证边界，不宣称 Morale、Presence、M2-2/U7 或 Architecture v2 已完成。

## 8. B 接线要求和负责人待决项

B 吸收本提交后可直接使用 `qualification_at` 和 `QUALIFICATION_EVENT`，并把返回的 `source_stream_revision` 固定到 Morale/Presence 投影输入。B 仍需实现主体 `GameplayReadAs` 的 session binding、selector 判断、跨角色/跨阵营隔离、统一 `read_as_qualification_unavailable`、持久 reopen 与 checkpoint + tail replay。

仍待负责人或其他域输入的只有 Presence 的 Facility/Production breach/impact 历史来源、其有效时间和 source revision，以及 Presence 的 passability/主体资格合同。Organization 资格来源本单元已由 A 交付，不再作为 B 的阻塞项。

## 9. 权威读取时钟边界补充（2026-12-01）

合同原有的“`as_of_tick` 不超过服务端 authoritative clock 可证明范围”此前没有落到 `qualification_at` 的参数和运行时检查。现已将 `authoritative_tick` 设为必填参数，任一 tick 不是非负整数或 `as_of_tick > authoritative_tick` 时返回 `unknown`。A 的生产调用树中当前没有 `qualification_at` 调用方，B 接入主体 reader 时必须从既有 authoritative clock 绑定该值，不能使用请求方提供值。

新增回归节点 `test_as_of_tick_cannot_exceed_authoritative_tick`。先运行时按预期因缺少 `authoritative_tick` 参数失败（`TypeError`），实现后完整资格 runtime 文件测试为 `32 passed, 2 warnings`。Python `3.12.2`、`app.__file__` 与 SQLite `3.43.1` 记录及原始输出见 `F:/paralls-verification/thread-a/organization-qualification-clock-boundary-20261201-01/`。这是 A-owned 输入 reader 边界的定向验证，不验证 B 的主体 `GameplayReadAs` 接线或 U7。

本次改动 Python AST 检查和 `git diff --check` 均通过。P-1 对本提交暂存新增行执行五类凭证模式扫描，`patterns-scanned=5 credential-pattern-hits=0`，原始输出在上述目录的 `p1-scan.log`。
