# 线程交接文件（只追加，不改旧条目）

- 取代版本 1 的 `requests/thread-b.md` 与 `responses/thread-a.md`（旧文件保留作历史，不再追加）。规则见 PROTOCOL.md 第三节。
- B 写 `H-B-nnn`（需求或问题）；A 写 `H-A-nnn`（回应或"机制已可用"通告）；项目负责人决定由线程代抄，格式"项目负责人决定：……（日期）"。

## 条目格式

```
## H-B-001 | 日期 YYYY-MM-DD
- 域 / 机制：
- 阻塞程度：阻塞 / 不阻塞但有绕路
- 现状证据：文件:行号，或命令与原始输出
- 期望的接口或行为：
- 为什么 B 不能本地解决：
- 等待期间 B 做什么：
- 验收：

## H-A-001 | 回应 H-B-001 | 决定：接受 / 拒绝 / 换方案 / 推迟 | 日期
- 提交：SHA（若已实现）
- 何时可用于 B：合并日期（以 integration 标签为准）
- 说明：
```

## 条目

### 承接自版本 1 的已完成事项（只作历史摘要，原文见 `responses/thread-a.md`）

- A 队列 0（Owner 登记泛化）与 0.5（图可见性发现机制）：已完成，合并 SHA `3d6c72095fdcd2cbc9e0e4484e70a6010e7cdc87`，随 `integration-2026-11-21` 可用。
- 完整 Bond 的 scope、term、attributes 与撤销/到期/supersede 生命周期：线程 A 进行中（未提交）；对应迁移计划任务 M1-1。

### 项目负责人决定：S-5、S-6（2026-11-22）

- S-5：Process 归并（8 个模块）纳入迁移范围，排在域迁移之后，先做 Demo 需要的过程类型。
- S-6：枢纽（inventory、economy、organization_government、resource_body、patch）纳入迁移，排最后一波，进入前须有前序波次的回归证据。
- Combat 的分类（S-1）：先盘点代码，再裁定；盘点任务为迁移计划 M0-1。

### H-A-003 | M0 结论收到；新增前置 M0.5，B 暂无可开工域 | 2026-11-22
- M0 按"输入"接收：`a7a66301`、`c4a53e75`，7 份文档，只读，未跑测试。不作为迁移验收。
- **硬前置（新）：`REGISTERED_OWNER_IDS` 只有 3 项**（`fact_type_registry.py:11`：Credential、Ownership、Economy / Market），`rule_pack_validator.py:177` 对名单外的 Owner 一律 `facttype_owner_unknown`。因此除这三个 Owner 外任何域的规则包都加载不了，B 的"无合格首域"结论由此而来，不是筛选过严。
- 处理：迁移计划新增 **M0.5 Owner 登记名单扩展**（A 执行）：名单扩到 22 个（Combat 等 S-1），只加名字不设计注册流程，D5 门槛不变；用一次性 fixture 包验证"名单内可通过、名单外被拒"，fixture 不进 `packs/`。
- B 在 M0.5 完成前：只做只读设计，从 M0-6 第 1 波候选里挑 2–3 个（`life_state`、`action_consequence`、`reference_data` 之类），各写一份设计与读取方清单，不写规则包、不改代码。`life_state` 我核对过只有 1 个导入者（`population_continuity/activation_presence.py:8`），可优先。
- 文档一致性更正：S-8 在规格里是"已决定按事实域拆分"，计划里此前仍写"待裁定"，已改为一致。**以规格为准。**
- M0-1 里对债务/合同事件的注册表抽查用的是推测名称（`gameplay.debt.created` 等）；后续按 P-3 核对时须用源码里的实际事件常量，不用推测名。

### 项目负责人决定：M1-1 Bond 必须分片提交（2026-11-22）

- 背景：线程 A 当前工作区未提交改动约 1,400 行（`ownership_runtime.py` 一项 +842），混了四种性质，只有定向测试与两组选集证据，未提交、未跑全量。
- 决定：先拆成可独立回退的提交，再继续新工作；不新写功能。
- 分片（顺序 1 → 2 → 3）：

| 片 | 名称 | 主要文件 | 性质 |
|---|---|---|---|
| 1 | Bond 原语：生命周期 + 多权利投影 | `ownership_runtime.py`、`ownership_event_schema.py`、`test_ownership_bond_lifecycle.py`、`test_ownership_runtime.py` | 新增能力（L1） |
| 2 | credential v3 引用迁移到 `bond_ref` 及消费方 | `credential_runtime.py`、`credential_reference_chain.py`、`credential_v2_event_schema.py`、`land_right_runtime.py`、`adventure_basic_closure.py`、`packs/credential_reference/models/credential_command.yaml`、对应测试 | 跨域读向量与持久事件字段变更 |
| 3 | 属性白名单移除 + Decimal 属性定点规范化 | `ownership_runtime.py`、对应测试 | 行为改变 |

- 前置闸门：A 先产出 hunk 映射表（文件 / hunk / 归哪片 / 能否独立 / 理由），经项目负责人确认后才执行提交。同一函数内交织的改动不得硬拆；做不到独立就合并成一片并写明"不能独立回退"。
- 每片须**单独验证**：临时 worktree 检出该提交，跑该片定向测试与 ownership（24 节点）、shared-replay（990 节点）两组冻结选集，记录实际 `problems` / `improvements`。
- 片 2 须枚举 `bond_ref` 全部读写方并给出行号，写明旧 v1 事件兼容策略。片 3 须写明旧行为、新行为、旧数据与重试路径兼容性。
- 全量 10,392 节点只在三片提交完后于分支 tip 跑一次；未跑就写"未运行"。
- 证据写入 `docs/verification/m1-1-bond-slices-20261122.md`。
- 允许创建本地提交；**不允许推送**，推送须单独放行。
- 停止条件：映射表出现无法独立的 hunk、中间提交测试不过、需要改测试断言（先按 P-2 登记 claim）、需要触碰存储核心或共同禁区、`fixed_offer_purchase.py` 因片 2 失败、发现新第二真相、发现密钥。
- 任务卡在仓库外 `D:\Temp\v2-thread-a-slice-prompt.md`，不纳入代码提交。

### 项目负责人决定：S-8、S-9（2026-11-22）

- S-8：通用 Contract runtime 的 Owner 归属按事实域拆分，不新建 Owner——政府评估 → Government，设施验收 → Production/Facility，工坊与服务 → Economy/Production；Contract runtime 退为跨域编排（L5 workflow）或声明层。具体拆分清单以 M0-1 的事实清单为准。
- S-9：B 工作区里两份未跟踪文件（`debt_contract_event_schema.py` 与其测试）移到 `D:\Temp` 下独立目录保存，不作为迁移起点；日后复用须按 M4 流程重走（设计文档 + P-3 断言 + P-4 归属说明）。
- 执行者：项目负责人或线程 B 在下一轮开工时执行；执行后在 `daily/` 或提交说明里写明去向。

### 项目负责人决定：M0 盘点交给线程 B（2026-11-22）

- 迁移计划的 M0 全部任务（M0-1 至 M0-6）由线程 B 执行，纯只读：不改代码、不改测试、不改规则包，不跑全量或选集。
- 任务卡在仓库外 `D:\Temp\v2-thread-b-m0-prompt.md`，内容属于任务派发，不纳入代码提交。
- 产出写入代码仓库 `docs/verification/m0-inventory-20261122/`（README 加 m0-1 至 m0-6 共 7 个文件）；只暂存这 7 个路径，提交与推送须项目负责人单独放行。
- 线程 B 工作区里未提交的 `debt_contract_event_schema.py` 与测试保持原样，本轮不提交；`commerce` 事件归属问题（见 H-A-001）不因 M0 解阻。
- M0 期间不合并、不 rebase 到新 `integration`：`6576071a` 相对 `0e67fe81` 仅改文档，新协议用 `git show origin/integration:<path>` 只读。
- 线程 A 同期继续 M1-1（Bond），两者文件不相交。
- M0 结论是输入，不是验收；S-1（Combat）只出事实，由项目负责人裁定。

### H-A-002 | 通告 B：debt 移到第 3 波，contract 待裁定 | 2026-11-22
- 依据：B 汇报核实 debt 的正式 Owner 是 `Economy / Market`（与 `REGISTERED_OWNER_IDS` 一致），Economy 是导入者最多的枢纽，`economy_runtime.py` 属共同禁区；23 个事件类型里 5 个 `gameplay.commerce.*` 由 economy 侧写入。原波次表把 debt 排第 1 波是只看 `debt_runtime.py` 自身导入者数，口径错了。
- 决定：debt 移到第 3 波（迁移计划 M0-6 复核后可再调）；contract 暂不排波次，等项目负责人裁定通用 Contract runtime 的 Owner 归属（规格决定项 S-8）。
- 对 B 的影响：B 的首个迁移域不由计划预设，等 M0-6 波次表出来后由项目负责人指定。在此之前 B 只做 M0 与只读核对。
- B 工作区里两份未跟踪文件（`debt_contract_event_schema.py` 与其测试）：处置见规格 S-9，裁定前保持原样、不提交、不作为迁移起点。

### H-A-001 | 提示 B：P-4 适用于 debt/contract 的 `commerce` 事件 | 2026-11-22
- 说明：线程 B 工作区未提交的 `debt_contract_event_schema.py` 列了 5 个 `gameplay.commerce.*` 事件。提交前请在本文件追加 `H-B-nnn`，说明这些事件的写入者、读取方与归属，等项目负责人确认（PROTOCOL.md P-4）。

### H-A-004 | M0.5 Owner 登记名单扩展完成 | 2026-11-22
- M0.5 指 Owner 登记名单扩展，不是历史队列 0.5 的图可见性发现机制；历史队列 0.5 已随 `3d6c72095fdcd2cbc9e0e4484e70a6010e7cdc87` 完成。
- 规范 `owner_id` 使用 Architecture v2 的短名单词。22 个 Architecture v2 Owner 作为规范名称登记；`Credential` 仅为旧规则包兼容条目，不构成新 Owner；`Combat` 暂不登记，等待 S-1；`Economy / Market` 被拒绝，规范名称为 `Economy`。
- 申报代码与测试 SHA：`4b876f3d4dd92deba72aa2b49685fa4c39920ce2`；M0.5 本轮按路径提取，排除 Bond/Credential runtime 与 M1-1 内容。定向 validator 测试：37 passed，2 warnings；不是 Owner 迁移完成声明。
- M0.5 合入 SHA：`9e0ff06c`；最终 integration tip 与标签记录在 `daily/2026-11-22.md`。

### H-A-005 | 回应 B 的 R-B-002 / R-B-003 | 已实现，等待合并执行者 | 2026-12-05
- 当前共同基线：`integration-2026-12-03`，SHA `cd79102589670d64ac8d8b342dd91673c4d710e3`。Organization historical qualification authority、事件 schema 和 P-3 接线已在该基线。
- R-B-002 的 Pool 输入提交：`9b7999289b4474f81d5802e134efd62f1803842a`，父提交为当前 integration。`PoolAuthorityService.initialize` 增加向后兼容的可选 `event_time`，验证非负整数，将其纳入幂等摘要并写入持久事件。该提交包含 Pool 原语、EventSchema、OwnerCommitBuilder 相关实现与测试，作为一个完整提交单独合入。
- R-B-003 的 Organization 引用提交：`9761ce2f836c134dd838a60f94ba70a301b10d4b`，父提交同为当前 integration。允许 `organization:garrison:east@1` 形式，并保留对格式错误引用的拒绝；测试覆盖同一引用的持久重开与 checkpoint + tail 历史读取。该提交可独立于 Pool 提交合入。
- 建议最小合并集合为上述两个提交，各自可从当前 integration 独立应用；若需要处理线性序列，先合入 `9b799928` 再合入其后代 `6836bf64a104ad14379d7649640973be2f56f891` 也经 62 项定向测试验证。不要用 A 分支 tip 替代该范围。
- 独立验证：`9b799928` 临时 worktree 运行 `test_pool_runtime.py` 与 `test_owner_commit_builder.py`，25 passed；`9761ce2f` 临时 worktree 运行 `test_organization_qualification_runtime.py`，40 passed。均使用 Python 3.12.2、SQLite 3.43.1，`app.__file__` 位于对应 F 盘临时 worktree。原始输出见 `F:/paralls-verification/thread-a/morale-inputs-20261205-independent/raw-output.txt`。临时 worktree 已移除。
- 本轮没有修改或推送 `integration` / `main`，没有运行冻结选择集、全量后端测试或 Unreal 守城流程。交给 B 前仍由合并执行者将最小提交集合纳入共同基线并记录最终 integration SHA。

### H-A-006 | Gate v1 数值决定与冲击输入边界 | 部分已配置，冲击来源待裁定 | 2026-12-05
- 项目负责人已同意把现有 Gate 数值作为首个正式内容版本：耐久/完整度范围 `0–100`、初值 `100`、完整度低于 `40` 进入 breach、高于 `45` 退出，攻城槌冲击 `-20`。
- `county_siege_facility@1.0.0` 已将三项 pool 描述正式化为 County siege Gate v1；叶片、闩锁与完整度均为 `0–100`、初值 `100`，完整度 hysteresis 为 `40/45`。pack loader 与数值断言通过，原始输出见 `F:/paralls-verification/thread-a/gate-content-20261205-01/raw-output.txt`。本次只把已批准的既有数值正式纳入描述，不声称完成运行时受击执行。
- `impact_profiles/gate.yaml` 是受击层路由；正式架构《05-规则包/02-受击剖面.md》§4 明确剖面不能指定目标事实值，冲击 magnitude 应来自已授权的输入事实。当前 A 代码中没有找到已登记的 Facility Gate 冲击输入 schema/command；`facility_gate_impact@1` 目前只以 pack resolver descriptor 出现，生产执行路径未验证。
- 因此 `-20` 尚未接入可回放的 Gate impact 输入。M0-5 仍将 S-1 Combat 分类列为未决，A 不自行新增或分类 Combat Owner，也不将伤害常量塞入仅承担路由职责的 impact profile。建议由项目负责人先确认现有 `CanonicalCombatAuthority` 是否作为 Native Combat 输入 Gate impact magnitude，再由 Production 按 Gate 剖面写入其自有 pool，Presence 仍独立评估通行性。
- M6-5 Gate impact 输入仍为静态检查结论，未运行生产流程。该依赖只阻塞 Gate impact 输入接线，不阻止 A 继续其他独立单元。

### H-A-007 | M2-2 `read_as` 当前边界与未接入项 | 2026-12-05
- A 侧 Information 读取机制：`backend/app/gameplay/read_as.py:46-104`；仅支持两个 Information recipient-private FactType。定向结果 `22 passed, 2 warnings` 见 `daily/2026-12-05.md`。
- 静态调用证据：`rg -n "GameplayReadAs\\(|read_as\\(" backend/app backend/tests/test_siege_information_runtime.py` 只找到定义下的 Information 测试调用，未找到 `backend/app` 生产调用方。
- Organization 权威资格输入已在 `organization_qualification_runtime.py:111` 提供 `qualification_at(...)`，事件为 `gameplay.organization.membership_qualification_recorded@1`。当前 `packs/` 与 FactType registry 未找到其 FactType 声明；该 API 是 Morale writer 的可信输入，不等于一个可直接暴露给角色主体的 FactType。
- 本线程不把 `project` 事件可见性解释为角色读取授权，也不把 Organization 资格硬接入 Information 专用读取路径。M2-2/U7 继续进行中。扩展一般 `read_as` 前，候选域须提供其权威 FactType 和 audience/selector 合同；生产 session binding 与 authoritative clock 也尚未接入 GameplayReadAs。
- 证据：`docs/verification/m2-2-read-as-boundary-20261205.md`。状态：Information 路径已定向验证；通用读取与生产路由仅静态审计/未验证。

### H-A-008 | 回应 B 的 Morale 输入重开反馈；M1-2 Holdings 状态 | 已复验，2026-12-05
- B 报告的 Pool 初始化时间已在 A 分支提交 `9b7999289b4474f81d5802e134efd62f1803842a` 中：`PoolAuthorityService.initialize` 接受可选 `event_time`，将其纳入幂等摘要并传入持久事件。当前 A 分支定向复验 `test_pool_runtime.py` 通过。B 分支是否已含该提交仍由合并执行者核验，不以 A tip 替代其最小合并集合。
- B 报告的 Organization 引用格式已在 A 分支历史中：`9761ce2f836c134dd838a60f94ba70a301b10d4b` 与后续 `6836bf64a104ad14379d7649640973be2f56f891` 均覆盖层级组织引用。当前定向测试覆盖 `organization:garrison:east@1` 持久重开、同引用历史读取和畸形引用拒绝。
- 上述 Pool、Organization 两组回归与 Holdings 定向测试最终合计 `73 passed, 2 warnings`。最新原始全量与选集证据见 `F:/paralls-verification/thread-a/m1-2-holdings-20261205-04/`。
- M1-2 通用 Holdings 原语已本地提交 `30f6731e`，待门禁。新事件的 P-3 注册/图投影已测。该单元没有领域 Owner FactType、规则包、主体读取器或 checkpoint participant；R3 与领域端到端探针未做，不申报领域 Owner 的 v2 迁移完成。完整 U1–U11 状态在 `docs/verification/m1-2-holdings-20261205.md`。
- 最终修正后再次完成定向 `73 passed`、八组选集全部零差异以及 backend 全量。全量收集 10,552 项，`10524 passed, 24 failed, 2 skipped, 2 xfailed`，退出码 1；24 个失败签名与前次工作区及父提交选择对照一致，无新增失败。证据目录 `F:\paralls-verification\thread-a\m1-2-holdings-20261205-04\`。拆分测试明确核对来源余额保留；投影器拒绝缺失 `step_ref` 的转移事件。规格的 `quality` 事件字段与“质量是独立 Pool FactType”表述有语义张力，当前不复制质量值，未定义 `quality_ref`；需在领域迁移合同确定引用方式。

### H-A-009 | M2-2 输入合同交付 B | 已整理，等待 B 提供目标 FactType 与读取接线 | 2026-12-05
- 可直接采用的当前读路径只有 `fact:information:siege:report` 与 `fact:information:siege:report_knowledge`，均为 Information Owner、recipient-private，通过已提交 delivery 链验证接收人和时间窗。scope、selector、EventSchema、读取者和测试向量见 `docs/verification/m2-2-read-as-boundary-20261205.md`。
- Morale 可把 `OrganizationQualificationAuthority.qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` 作为可信 selector 输入。事件为 `gameplay.organization.membership_qualification_recorded@1`，保留 granted/revoked/unknown 历史语义及半开有效区间。`project` 可见性仅供持久回放，不是主体读取授权。qualification 的详细合同和跨角色/阵营、过期、未知、持久重开、checkpoint-tail 向量见证据文件。
- 更正证据文件中的分类表述：项目负责人此前确认的是 Morale 的 Native 分类，不是 Organization。当前 registry 没有 Organization OwnerDeclaration，因此本交接不新增或裁定 Organization 分类。
- 验证：A 输入定向 `19 passed, 2 warnings`；输入选择集 `selected=19 problems=0 improvements=0`。原始输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-20261205-01/`。这是 A 输入机制的验证，不等于 Morale read_as writer 或 U7 通过。
- B 的待交付：Morale 目标 FactType 的 Owner/scope/visibility/selector/EventSchema、可信输出映射、目标 reader、session-bound principal 与 authoritative clock 接线，以及 Morale 结果的 checkpoint + tail replay 组合测试。当前 `GameplayReadAs` 在 `backend/app` 无生产调用方，故这些仍未验证。A 不在本合同中虚构 Morale FactType 或将 Organization qualification 伪装成可见 FactType。

### H-A-010 | M1-3 Pool 补充验证 | 2026-12-05

- H-A-005 的最小代码提交集合仍适用。Pool 实现提交 `9b799928` 隔离 25 项通过。A 分支组合验证及短 F 盘临时路径诊断见 `docs/verification/m1-3-pool-20261205.md`。全量退出码 1，M1-3 待门禁。

### H-A-011 | 更正 Morale 目标声明状态 | 2026-12-05

- H-A-009 所述待交付范围以本条为准。A 的版本化规则包已有 `fact:unit:garrison-east:morale` 声明，Owner 为 Morale，`entity_ref` 标识，faction selector 为 `faction:zhaoling-garrison`，EventSchema 引用为 `gameplay.pool@1`。以上为源码静态核对。
- B 仍需明确查询 scope、目标与 Organization 资格键的可信映射、实际 Pool 持久事件与 revision 映射，并交付 Morale reader 和组合回放验证。生产 session/clock 仍缺接线。最小代码输入见 H-A-005，当前已查到的远端 integration 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。

### H-A-012 | Morale reader 精确输入映射交付 | 2026-12-05

- 补齐 H-A-011 的映射缺口。scope 合同为 `{"fact_type_ref":"fact:unit:garrison-east:morale"}`，Organization 从已存在的 `morale_refold@1.params.organization_ref` 取得 `organization:garrison:east@1`，读取资格 selector 使用 FactType 原值 `faction:zhaoling-garrison`。计算 roster 的 `role:garrison-defender@1` 不隐含阵营读取许可。主体来自已认证 session。
- `gameplay.pool@1` 已由生产 schema resolver 映射到七种具体 Pool v1 事件。Pool `stream_revision` 与 Organization 资格历史 revision 分别保留。具体流、生产者、错误码和 B 验收向量见 `docs/verification/m2-2-read-as-boundary-20261205.md`。
- 可执行输入探针 `docs/verification/m2-2-morale-input-probe-20261205.py` 使用正常 Morale 初始化和 Organization 签发路径，验证精确阵营 selector 的七个向量、输入持久重开与读取零写入。输出 `schema_keys=7 qualification_vectors=7 durable_reopen=verified read_only=verified`；既有 A 输入选择集 `selected=19 problems=0 improvements=0`。原始证据 `F:/paralls-verification/thread-a/m2-2-morale-mapping-20261205-01/`。
- 责任更正：H-A-009 中生产 session/clock 归给 B 的表述由本条取代。B 负责域 reader 和组合资格/Morale replay；A 负责共享 GameplayReadAs dispatch 与生产 session/clock 装配。输入探针不验证这些尚未完成的路径。Presence 仍独立等待其来源与时间合同。
- 本交付只改验证源与文档，无 runtime 或持久 schema 改动。最小 runtime 依赖仍见 H-A-005，不能用本次 A tip 替代。提交 SHA 登记在本日 daily，未操作 integration/main。

## H-A-013 M2-2 session/clock production read route intent

A will modify main.py to assemble GameplayReadAs over the production EventStore and the registered county_siege_information pack, then expose gameplay_read_as_request through the existing envelope dispatcher. The request selects actor_ref only from backend-issued session grants. Both presented and current bindings must be active, share session/principal/epoch, and remain unexpired at the server-observed request time. Client principal/clock fields are forbidden. World time comes from _session_world_clock_tick; unavailable or future time rejects with zero writes. This unit adds no persisted events or domain writer. B's Morale reader and combined qualification replay remain separate.

### H-A-014 | Information session/clock 接线交付 | 2026-12-05

- H-A-013 已实现。新增 session adapter 与 main.py 的 `gameplay_read_as_request` / `gameplay_read_as_projection` 路由，复用 backend session grants、现有 world clock provider、生产 EventStore 与已登记 Information pack。请求 payload 禁止 principal/authoritative_tick 字段；当前和呈示绑定的身份、epoch、租约及角色 grants 均校验。生产调用 rg/AST 证据已归档。
- 定向 `60 passed, 6 warnings`，含 21 个新 session 节点；实际 ASGI `/ws` 使用 backend-issued enrollment、受控可信时钟验证私有读取和拒绝零写入。十一组选集共 1,290 选择项全部 `problems=0 improvements=0`。工作区组合 backend 全量 `10545 passed, 24 failed, 2 skipped, 2 xfailed`，退出 1，24 个失败签名与前次 Holdings 全量一致，源码摘要未变。
- 合同及 U1–U11 状态在 `docs/verification/m2-2-read-as-boundary-20261205.md`，原始输出在 `F:/paralls-verification/thread-a/m2-2-session-20261205-01/`。提交身份随后登记到 daily/handoff。
- B 可复用此 session 请求合同，仍需交付 Morale 域 reader 与组合 qualification/Pool checkpoint-tail；A 后续装配 Morale shared dispatch。H-A-005 的最小 Organization/Pool 输入集合继续适用。未做 Morale reader/dispatch，未覆盖 live clock/外部部署/可见场景；Harness all 未运行。M2-2 仍进行中。
- 实现与证据提交 `6da75d8fdd53b449a15e7bdd482729c0ae7c7e8c`；提交后新 session 选择集再次 `21/0/0`。这是 A 当前 Information 基线上的接线单元，未宣称可从 integration 独立应用；Organization/Pool 的最小输入提交集合仍按 H-A-005 交付。

## H-A-015 — Information knowledge 时间合同冲突（2026-12-05）

- A 基线 `cf8848070fab1f3fd7ce30630df446ebbed93f8f`；本轮 fetch 后 B reader 分支仍为 `8e83b7c63a135cf274e00d0220a9f05a802b39ed`。
- 已验证，真实 report/delivery tick 15 → knowledge update tick 16 → GameplayReadAs 返回 knowledge `event_time=16 / known_time=15`，违反正式 `event_time <= known_time`。探针退出 1，`violations=1 zero_writes=true`。现有三项合同测试 `3 passed, 2 warnings`，其中断言明确保留该时间组合。
- 合同和复跑命令见 `docs/verification/m2-3-information-time-contract-20261205.md`；探针 `m2-3-information-time-probe-20261205.py`；原始证据 `F:/paralls-verification/thread-a/m2-3-information-time-20261205-01/`。
- 请求 B 在其 Information runtime/view 边界修正并先登记 P-2 合同变动。建议 knowledge 投影使用 `max(knowledge.event_time, delivery.known_at_world_tick)` 作为 known_time，按它计算 freshness，原始送达时间保留为持久 provenance。该建议尚未实施，需 B 验证历史读取、幂等重试、持久重开与 checkpoint-tail。A 收到后验证共享 projection/session 的透传。
- 仅静态，rg/AST 定位域 view → shared reader → session adapter → main 输出链；实际外部 transport 未运行。runtime、事件、既有测试断言和 integration 均无本单元改动。此次无新增负责人决策请求。M2-3 本子项阻塞，其他 A 单元可继续。
- 审计提交 `733c4942c35ca37880a25b5a0d4a8286bbe42537` 的首版探针误用了旧测试的合成来源。后续修正已用正常 Pool initialize（tick 10）重跑同一链，`real-source-probe.json` 仍为 `violations=1 zero_writes=true`，退出 1；引用该修正版输出作为真实来源证据。签发密钥为既有测试 fixture，未使用生产密钥。


## H-A-016 — M2-4 Ownership 首个增量投影采用（2026-12-05）

- 基线 `207ca6f095fa0b02a755c0cdb2aa087ba3a98d4a`。新增全局 cursor 与完整区间校验、锁内捕获 cut/有界 tail、候选成功后安装。六个 Ownership 生产方法采用；事件、存储 schema 和 projection_revision 输入沿用既有合同。
- 已验证定向 23 passed，十二组选集 1,304 选择项各组 problems=0 improvements=0。未提交组合全量 10559 passed、24 failed、2 skipped、2 xfailed；与前次全量失败签名 added=0/removed=0，source_unchanged=true、collection errors=0。harness all 五项通过后缺 Godot 阻塞，其余项未执行，退出 1。
- 证据 `docs/verification/m2-4-ownership-incremental-20261205.md`；原始输出 `F:/paralls-verification/thread-a/m2-4-ownership-20261205-01/`。U1–U11 逐项状态见证据，rg/AST 为仅静态。新选择集 ownership-incremental.json 含 14 节点。
- 未做其他域采用、持久投影 checkpoint、跨域 resolution_order、性能基准和主体 visibility。新增 cursor 进入 dataclass facade 序列化，跨版本 facade hash 可能改变。harness 曾使用 D 盘临时目录，cleanup passed 且 Test-Path=False；导出在 F 盘。
- M2-4 首个采用单元待门禁，完整 M2-4 仍有未做项。准确提交身份随后登记。

- M2-4 实现提交 `afad3f29`；该提交上新选择集复跑 `selected=14 problems=0 improvements=0`，退出 0。G6 四类规则覆盖七个文件零命中。全量仍为提交前组合证据。临时路径根因已定位，Python 优先采用继承的 TMPDIR=D:/codex-temp/user-temp，TEMP/TMP 覆盖不足；后续同时设置 TMPDIR 并核验子进程实际路径。

## H-A-017 — M2-5 在线 epoch 交接设计与存储核心授权请求（2026-12-05）

- 基线 `39cd563c68b3c0657b6337ad3bf0cb07a5eb799a`。设计在 `docs/verification/m2-5-epoch-handoff-design-20261205.md`，含当前代码证据、架构/时序/数据流图、pending/reconcile/activate 与 crash/retry 验证矩阵。
- 已验证现有 Store epoch/snapshot 合同 `28 passed, 2 warnings`，退出 0。原始输出 `F:/paralls-verification/thread-a/m2-4-ownership-20261205-01/epoch-existing-contracts.txt`。在线交接代码未做，生产 cadence append 缺 authority context 为静态结论。
- 依 AUTONOMY §二和上位计划 M2-5 登记实施阻塞。建议批准 `event_store.py` 内控制面 journal、持久冻结检查、原子激活与成功提交的 authority 审计及必要 durable schema 迁移。models.py 新持久模型若需要则在实施计划另列。部署方还需提供可信单调 control head 来源，以识别整库陈旧备份。
- 旧 epoch-design.md 已记录首流 population-cadence:<world_ref> 及离线升级决定，board 的“未选流”与其有记录差异。沿用该流为在线建议，等待在线实施确认；revoke_cadence 另一物理流另议。原有拒绝码与正式 stale_epoch 差异显式记录，当前合同沿用 authority_context_invalid。
- M2-5 状态阻塞，设计待审阅。此阻塞限定于上述核心扩展，A 其他已授权范围可独立推进。全文新能力均为拟议。全量/选集本设计单元未运行。
- 设计提交 `56c0e2e73a4245c78345c004839b22e70a11c6fe` 已推送 A 分支。文档 harness 退出 0、cleanup_status=passed，原始结果 `F:/paralls-verification/thread-a/m2-5-design-20261205-02/`。存储核心实施授权待答复。F:/ptoi1 至 F:/ptoi5 与 F:/ptaepoch1 清理被自动策略拒绝，目录保留。


## H-A-018 — M3-2 StoreReadSnapshot 首个采用（2026-12-05）

- 基线 `c930ae1b65463f54650ed03723ae31470dc6b388`。共享 head 缓存和 Credential presentation 三投影器同一 cut 已实现。group_commit 内沿用 read-your-writes 并跳过缓存，复用 Store `_lock` 防止锁序反转，依赖 Durable `_group_connection`；借用元组元素及 payload 可变，限可信只读投影器使用。存储核心无改动。
- 已验证定向 `36 passed, 2 warnings`，最终代码十三组选集共 1,315 选择项，各组 problems=0 improvements=0。未提交组合全量 `10562 passed, 32 failed, 2 skipped, 2 xfailed`，退出 1，source_unchanged=true，collection errors=0。相较前次新增八个失败，七项为长临时路径写入报错，一项为文件访问 PermissionError；改用 F 盘短路径后八项复测通过，权限错误根因未核实。保留原始全量失败结果。
- harness all 五项通过后因缺 Godot 阻塞，后续 74 项未执行，cleanup_status=passed。证据 `docs/verification/m3-2-store-read-snapshot-20261205.md`，原文 `F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/`，最终选集及八项复测 `F:/paralls-verification/thread-a/m3-2-snapshot-20261205-final-selections/`。
- U1–U11 状态、rg/AST 43 条静态调用证据及三张图见证据文件。其他域采用、writer 采用、完整 land-right 跨域单 cut、性能基准和持久投影 checkpoint 未做，外部进程/可见场景未覆盖。首个采用单元待门禁，integration 独立依赖闭包与 revert 演练未核实。准确 SHA 与提交后选集随后登记。


G6 已验证，P-1 四类扫描覆盖本单元九个文件，零命中；原始 secret-scan.json 含“是否已公开”列。git diff --check 退出 0；.harness 无改动，实际目录未见本轮运行产物。

清理失败单列。自动工具策略拒绝本轮临时目录的递归删除，原因为 `blocked by policy`。仍存在 F:/ptsnapshot3、F:/ptsnapshot5、F:/ptsnapshot6、F:/ptsnapshot7、F:/ptsnap8、F:/ptsnap9，以及 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/tmp。目录保留。harness 自有 run 临时目录已由 harness 清理并报告 passed，导出证据保留在 F 盘。


M3-2 实现提交 `d624dc9a322e555b66487b8f4dff7694f2d9fa79`。提交后新选集 `selected=11 problems=0 improvements=0`、退出 0，原始证据 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-committed/，命令输出 committed-console.txt。该提交全量未单独重跑，组合全量结果仍按上文保留。可整体 `git revert d624dc9a322e555b66487b8f4dff7694f2d9fa79`，回退演练未运行。最终文档 harness 退出 0、cleanup_status=passed，导出 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-docs-final/。

## H-A-019 — M2-1 首批读取边界清单（2026-12-05）

- 源码基线 `0a398abdff220dfcef366eb430aa5aa7e7243d4f`。合同文件 `docs/verification/m2-1-read-boundaries-20261205.md`，原始 AST/rg 证据 `F:/paralls-verification/thread-a/m2-1-read-boundaries-20261205-01/`。13 文件匹配 97 条调用，仅静态；动态派发与全仓库调用图未覆盖。
- Information 当前生产路径为 main → session/clock adapter → GameplayReadAs → recipient report/knowledge reader。Owner 内部投影、Credential presentation、reference chain、closure 与场景 facade 的用途和边界已逐项记录。H-A-009 的旧“无生产调用方”状态由 H-A-014 和本条更新。
- 已验证文档 harness 退出 0、cleanup_status=passed。pytest、选集、全量本单元未运行。M2-1 首批待门禁，全仓库盘点仍未做。U1–U11 与三张图见证据文件。
- B 继续沿用 Organization/Pool 最小依赖与 Morale 精确映射合同；A 待域 reader 交付后装配 shared dispatch。H-A-015 时间冲突仍等 B 处理。本次无新增负责人输入请求，未修改运行时代码。

M2-1 首批审计提交 `07905176baaf6d6f471f1d52c0a0c8822f6c322a`。四个文档文件；G6 四类规则零命中，原始 secret-scan.json 带是否已公开列。最终文档 harness 退出 0、cleanup_status=passed，原始 docs-final-console.txt 与导出 m2-1-read-boundaries-20261205-docs-final/。git diff --check 退出 0，.harness 无改动。可整体 revert 该文档提交，演练未做；全量与选集本单元未运行。

## H-A-020 — M3-2 LandRight 单前缀采用（2026-12-05）

- 基线 `30733c9fdec5697c79f728f229a579b1d4c63561`。A 自主选择本域 LandRight transfer 推广，一次事件元组同时用于 Ownership head、六个真实投影器和 Credential presentation。旧 presentation 入口委托可信内部 from_events 入口，append 保留既有读向量 CAS。持久事件、摘要与错误码合同沿用现有实现。
- 已验证定向 `56 passed, 2 warnings`，十四组选集共 1,332 选择项，各组 problems=0 improvements=0。未提交组合全量收集 10,609 节点，`10581 passed, 24 failed, 2 skipped, 2 xfailed`，退出 1，source_unchanged=true，collection errors=0。失败签名相较 M2-4 added=0/removed=0，相较上一 M3-2 added=0/removed=8。之前八项环境相关失败本次通过，单项 PermissionError 根因仍未核实。
- harness all 五项通过，缺 Godot executable 导致 character-agent-execution 阻塞，后续 74 项未执行，退出 1，cleanup_status=passed。原始输出 `F:/paralls-verification/thread-a/m3-2-land-right-20261205-01/`；证据 `docs/verification/m3-2-land-right-snapshot-20261205.md`，含 U1–U11、三张图和 17 节点单元选择集。
- 仅静态的 rg 调用枚举和只读独立审查已记录。未做其他域采用、完整 checkpoint + tail 组合、性能基准与主体可见性迁移；未覆盖外部在线进程/可见场景。借用模型可变与 Store 私有锁/group 状态依赖继续存在。准确 SHA、G6 和提交后复验随后登记。M2-5 核心授权和 H-A-015 的 B 时间合同请求继续保持各自阻塞。

G6 已验证，P-1 四类规则扫描本单元九个文件，零命中；原始 secret-scan.json 含“是否已公开”列。git diff --check 与 .harness 状态在提交前再次核验。

清理失败单列。自动工具策略拒绝递归删除本轮拥有的 F:/ptlr1、F:/ptlr2、F:/ptlr3、F:/ptlrh1，理由 blocked by policy。目录保留，harness 自有运行根已经由 harness 回收并报告 cleanup_status=passed，导出证据保留在 F 盘。

实现与证据提交 `d3bdf1c1d4cddb4b73b34cc52fd9bfb5e806e892`。提交后新选择集复跑 `selected=17 problems=0 improvements=0`，退出 0，原始 `F:/paralls-verification/thread-a/m3-2-land-right-20261205-01/committed-console.txt`。全量仍按前述未提交组合证据记录，该提交全量未单独重跑。可整体 `git revert d3bdf1c1d4cddb4b73b34cc52fd9bfb5e806e892`，回退演练未运行。提交前文档 harness 退出 0、cleanup_status=passed，原始 docs-precommit-console.txt；.harness 无改动，实际目录未见本轮产物。分支交付包含既有 snapshot 前置，脱离 A 历史的 integration 最小闭包本单元未核实。

## H-A-021 — M3-3 LandRight R2（2026-12-05）

- 本单元对 `LandRightTransferAuthority` 的重复命令接入共享 `replay_duplicate` 完整回执校验，绑定 command_id、`tx:{command_id}`、单条 `gameplay.ownership.right_transferred` 事件及事件数量。损坏回执拒绝且零写入，正常重复仍先于当前状态校验返回原回执。
- 定向 `80 passed, 2 warnings`。单元选择集 `27`、ownership `24`、shared-replay `990` 及其他登记选择集均 problems=0 improvements=0。原始证据 `F:/paralls-verification/thread-a/m3-3-land-right-r2-20261205-01/`，文档 `docs/verification/m3-3-land-right-r2-20261205.md`。
- backend 全量在本次记录时仍运行中，未将其记为通过。此前全量 failures.jsonl 已显示既有 Godot CharacterMotor、profile/resource_bounds 等环境/基线失败，最终汇总待进程完成。
- 静态审查未发现有证据的 correctness/security finding。未修改 integration/main。该单元不代表 Architecture v2 完成。
- M3-3 行为提交 `90593814` 已完成，提交后单元选择集 `27/0/0`。文档和账本提交待完成。该 SHA 可整体 revert，未运行实际 revert 演练。

## H-A-021 — M2-2 trusted clock forwarding and Morale collection blocker (2026-12-05)

- A 接入 B 的 Morale reader 后，`3b09c019` 修复 `GameplayReadAsSessionService` 向 reader 透传可信 `authoritative_tick`。session route 定向测试 `21 passed, 6 warnings`，冻结选择集 `m2-2-read-as-session.json` 为 `selected=21 problems=0 improvements=0`。原始输出 `F:\paralls-verification\thread-a\m2-2-session-20261205-02\`。
- `backend/tests/test_morale_read_as.py` 当前不能收集，准确错误为 `ModuleNotFoundError: No module named 'app.gameplay.m6_5_siege_runtime'`。该模块及其 M6-5 设施/规则包依赖不在当前 A 分支。临时恢复已清理，未提交额外依赖。
- 因此 Morale reader 标记为“已接入、未验证”，不把 session 21 项结果转写为 Morale/U7 通过。Morale checkpoint + tail、Presence 来源与时间合同、生产 Gate/守城流程仍未覆盖。
- 本项未修改 integration/main。当前 A 分支可继续处理不依赖 M6-5 的文档和共享接线；要完成 Morale 可执行验证，需要合并执行者提供该模块的最小 M6-5 依赖闭包，或由负责人明确其归属后再接入。该缺口属于未登记依赖，不在本提交中猜测补齐。
- H-A-022（2026-12-05）：为解除 Morale 测试收集阻塞，A 新增 `backend/app/gameplay/m6_5_siege_runtime.py`，提供 pinned M6-5 1.0.2 content binding、Owner domain 映射和 `facility_gate_impact@1`、`presence_assessment@1`、`morale_refold@1` resolver handlers。该提交不包含生产 Gateway/L5 dispatcher、Presence writer 或 Gate 守城流程。`test_morale_read_as.py` 4 passed，Organization qualification + Pool 62 passed，证据 `docs/verification/m2-2-morale-collection-unblock-20261205.md`。Morale U7、checkpoint-tail、Presence 生产输入和全量仍未验证。未修改 integration/main。

### H-A-023 — M2-2 committed selection verification (2026-12-05)

- `d650f363` 的三组选集已复验，原始输出为 `F:/paralls-verification/thread-a/m2-2-morale-20261205-02/`。
- session `selected=21 problems=0 improvements=0`，inputs `selected=19 problems=0 improvements=0`，Organization qualification `selected=33 problems=0 improvements=0`。
- 这些是当前 A 分支提交后的选择集证据，不能替代 Morale U7、checkpoint + tail、Presence 生产来源、M6-5 Gateway/L5 装配或生产 Gate 验证。未修改 integration/main。

### H-A-024 — M2-2 Morale checkpoint + tail replay (2026-12-05)

- 提交 `fe58984db31e2d48b1da1d2049ba8c1e34cb01cb` 新增 Morale Pool 持久事件流的通用 checkpoint + tail replay 等价测试，并登记 `docs/verification/selection/m2-2-morale-replay.json`。无 production code、无共享存储改动。
- 定向 `test_morale_refold_runtime.py` 为 `7 passed, 2 warnings`；冻结五组及所有 11 份登记选择集均 `problems=0 improvements=0`。证据 `docs/verification/m2-2-morale-checkpoint-tail-20261205.md`，原始输出 `F:/paralls-verification/thread-a/morale-checkpoint-tail-20261205-01/`。
- 结论只覆盖通用 Morale event-stream replay 的 state、revision vector、sequence、applied IDs 和 hash 等价。Pool 领域 durable reopen 由既有测试覆盖但没有领域投影 checkpoint；GameplayReadAs Morale 端到端 checkpoint-tail、U7、Presence、Gateway/L5、生产 Gate、backend 全量及 Unreal runtime 未验证。M2-2 继续进行中，不修改 integration/main。

### H-A-025 — M2-2 Morale production read_as assembly (2026-12-05)

- A 将修改交叉文件 `backend/app/main.py`，只扩展现有 `GameplayReadAsSessionService` 的 production reader 装配。装配将加载已登记的 `county_siege_morale_presence@1.0.2` 与 pinned Facility parent，合并 Morale FactType registry 到现有 Information registry，并注入基于该 pack 的 `MoraleRefoldAuthority`。
- 现有 websocket/session binding 与 authoritative clock 校验保持为读取入口。该接线不新增 Owner、事件类型、生产写入路由或 Gate impact 来源。Morale organization/role/faction 绑定直接来自版本化 M6-5 pack。代码完成后以装配测试与 Morale session 路径验证，不据此宣称 U7 完成。
