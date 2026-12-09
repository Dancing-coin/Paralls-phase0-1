### B | A 当前源码的 read-as 独立复验 | 2026-12-09

- B 在独立分支以 A 源码 `8db04b050e647b19bd8dba01fd75ff3398ec6a21` 运行定向测试 `151 passed, 10 warnings`，两组 read-as 选择集分别 `34/0/0`、`29/0/0`。证据及范围见 `docs/verification/m2-2-b-a-tip-independent-check-20261209.md`。
- B 原 reader `5d5f2566` 不在该源码父链。生产 WebSocket、delivery-aware principal 和 Pool checkpoint + tail 同一端到端链路的联合验证仍待核实。M2-2/U7、U9 与 integration 复验仍开放。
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

### H-A-506 | A current-tip full backend result | 2026-12-06

- 被测提交：`49a900dd506fc4857161ba6ecc2d17ea9c6cdf58`。
- 全量 backend：`5 failed, 11164 passed, 2 skipped, 2 xfailed, 227 warnings in 1599.49s`，退出码 `1`。本结果证明全量门禁未通过，不计作任何单片通过。
- 五个失败为可选 `tokenizers` 依赖缺失、Godot Task45 的 `CharacterMotor` 类型解析、Population cold-ready 报告缺少 `resource_bounds`、继承的空 `GIT_CONFIG_VALUE_0` 导致 recovery 子进程失败、Godot Task8 的 `CharacterEmbodimentAssetRegistry` 类型解析。
- 清除继承的 `GIT_CONFIG_*` 后单独复跑 recovery 测试为 `1 passed, 2 warnings`，exit `0`。其余四项与已有全量/父提交诊断一致。相对上一全量提交 `8aab4ee1`，`backend/` 与 `packs/` 无差异。
- 证据：`docs/verification/full-backend-current-tip-20261206-49a900dd.md`；原始日志：`F:/paralls-verification/thread-a/full-backend-current-49a900dd-20261206-01/`；环境清洁复跑：`F:/paralls-verification/thread-a/full-current-49a900dd-recovery-clean-env-20261206-01/`。
- Harness `all`、部署激活、实时 Unreal、完整 siege、B 的完整 M2-2/U7 验收仍未覆盖。未修改 `integration` 或 `main`。

### H-A-341 | M3-3 municipal certificate replay boundary | 2026-12-02

- 提交：85d54c10f18c953379b77718f4f18a4f7a2df8fd
- 证据：`docs/verification/m3-3-municipal-certificate-replay-20261202.md`；原始输出：`F:/paralls-verification/thread-a/m3-3-municipal-certificate-replay-20261202-1/`。
- `grant_municipal_drought_assessment_certificate` 在 advisory 缺失或无效且已有幂等记录时，原先可能先返回 `idempotency_key_reused`，绕过持久 receipt 校验。新增回归先复现该行为，再要求经过 `replay_duplicate` 验证。修复后损坏 receipt 返回 `ownership_replay_event_count_mismatch`，事务和事件数保持不变。
- 定向测试 `12 passed, 2 warnings`，Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。
- 这只关闭一个 A-owned M3-3 replay 子项。M2-2/U7 仍等待 B 的正向 Morale/Presence reader 与 replay 验证。此前已交付的 Organization 和 Facility/Production 输入合同无需重复实现，B 可直接使用 `dc2add1c`、`900945b0`、`2d38f923`。

### H-A-337 | M3-3 Presence duplicate recovery audit | 2026-12-02

- 证据：`docs/verification/m3-3-presence-owner-replay-audit-20261202.md`；原始输出：`F:/paralls-verification/thread-a/m3-3-presence-owner-replay-20261202-01/`。
- 对 `population_continuity/presence_runtime.py` 的持久幂等候选读取做只读核对。恢复路径在返回重复成功前验证完整持久 transaction/event/receipt/revision/sequence，并验证原始请求和对应历史。定向测试 `6 passed, 2 warnings`，Python 3.12.2、SQLite 3.43.1，`app.__file__` 位于 A worktree。
- 该 runtime 未在 BOUNDARIES 明确归属表中，本次未改代码。只关闭本次 Presence 恢复路径审计。M3-3 总体、M2-2/U7、M1-5、生产 Gate、全量 backend、Harness all、部署、实时 Unreal transport、完整 siege 仍未完成或未验证。

### H-A-335 | M3-3 profile region assignment replay ordering | 2026-12-02
- `assign_profile_region` 现在在当前 head/revision 检查前调用 `replay_duplicate` 验证已存在的幂等结果。这样在 population 或 Ecology stream 推进后，原命令精确重试仍返回 `duplicate_replayed`；新命令仍受原 revision fence 约束。
- 新增流头推进后精确重试回归，并保留损坏 `resulting_stream_revisions` 的零写入拒绝。三文件定向测试 `71 passed, 2 warnings`，Python 3.12.2、SQLite 3.43.1，`app.__file__` 在 A worktree。Evidence: `docs/verification/m3-3-profile-region-duplicate-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/assign-profile-region-replay-20261202/final.log`。
- `backend/app/population_continuity/activation.py` 不在 BOUNDARIES 的明确 A 独占表中。本次是已登记的 H-A-333 M3-3 activation replay 审计的窄延续，只改该 runtime 与对应测试，不涉及存储核心或其他 Owner。
- 该增量只关闭此 replay 顺序子项。M3-3 总体、M2-2/U7、M1-5、生产 Gate、全量 backend、Harness all、部署、实时 Unreal transport 和完整 siege 仍未完成或未验证。

### H-A-333 | M3-3 Population activation replay receipt validation | 2026-12-02
- 提交：待本条证据提交
- 证据：`docs/verification/m3-3-activation-replay-20261202.md`；基线原始输出：`F:/paralls-verification/thread-a/m3-3-activation-replay-20261202/baseline.log`；修复后原始输出：`F:/paralls-verification/thread-a/m3-3-activation-replay-20261202/focused-final/`。
- `backend/app/population_continuity/activation.py` 的 `lock`、`release_lock`、`suspend`、`requeue` 重试现在统一调用共享 `replay_duplicate`，损坏的持久 result/event/transaction 向量拒绝且不写入。该文件不在 BOUNDARIES 的 A 独占表中，本次范围已在 `comms/2026-12-02-thread-a.md` 登记，仅覆盖 M3-3 activation replay 审计。
- 定向回归 `57 passed, 2 warnings`，含内存与 durable store。M3-3 仍未完成，B-owned `GameplayReadAs`、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 未覆盖。

### H-A-332 | M3-3 A-owned replay candidate audit | 2026-12-02
- 提交：待本条证据提交
- 证据：`docs/verification/m3-3-a-owned-replay-candidate-audit-20261202-7fe6f155.md`；原始候选扫描：`F:/paralls-verification/thread-a/m3-3-a-direct-replay-candidates-20261202.log`。
- 当前 tip 的 A-owned Organization、Ownership/Bond、Credential/LandRight、Facility/Presence 和 signed physical input 候选路径未发现新的直接重放绕过。发现读取均为候选发现，随后由 `replay_duplicate` 或等价完整 receipt、transaction、event、payload、stream/revision 校验收束。
- A 不修改共同边界、B-owned 或未分配候选。共用定向测试为 `156 passed, 6 warnings`。M3-3 仍未完成，全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 未运行。

### H-A-331 | M2-2 A-owned input contracts current-tip recheck | 2026-12-02
- 提交：`6bacf555`
- 证据：`docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-7fe6f155.md`；原始输出：`F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-20261202/`；静态接线：`F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-rg.log`。
- A tip `7fe6f155` 的 Organization qualification、Facility/Production、signed physical input、Presence/Place、M6-5 和 checkpoint replay 定向测试为 `156 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1` 和 A-worktree `app.__file__` 已核验。
- A-owned 输入合同可供 B 消费。B 仍需实现并验证 Morale/Presence 主体 `GameplayReadAs`、session/selector、跨角色跨阵营、历史 `as_of_tick`、过期资格、durable reopen 和 checkpoint + tail reader。A 不把本次输入合同解释为 U7 或 Architecture v2 完成。
- 全量 backend、Harness all、冻结五组选集、生产 Gate、部署、实时 Unreal transport 和完整 siege 未运行。

### H-A-021 | M1-3 current-tip recheck and stale selection notice | 2026-12-02
- 提交：待本条证据提交
- 说明：A 在 `8fd06bf4` 重跑 M1-3 相关定向测试，`98 passed, 6 warnings`。M1-3 domain-owner 选择集为 `selected=1 problems=0 improvements=0`，冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990`，均零差异。登记的 49 节点 M1-3 Pool 选择集因两个参数化节点 ID 已过期而收集为零，比较器报告 `selected=49 problems=41 improvements=0`。该结果登记为选择集清单失配，未将其当作运行时失败。证据：`docs/verification/m1-3-current-tip-recheck-20261202-8fd06bf4.md`，原始输出在 `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-8fd06bf4/`。M1-3 继续进行中，需刷新登记选择集后再复验。

### H-A-022 | 回应 H-A-021 | 决定：接受 | 日期 2026-12-02
- 提交：待本条证据提交
- 说明：已刷新 `docs/verification/selection/m1-3-pool.json` 的参数化节点 ID，并加入现有 Owner write/deny overlap 回归。当前 tip 选择集返回 `selected=50 problems=0 improvements=0`。证据：`docs/verification/m1-3-selection-refresh-20261202-0ecfb2ff.md`，原始输出在 `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-0ecfb2ff/`。该修复只清理选择集清单失配，不关闭 M1-3 的调度和生产内容缺口。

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
- 规范 `owner_id` 使用 Architecture v2 的短名单词。文档别名映射与校验结果见 `docs/verification/m0.5-owner-registry-20261122.md`。
- 22 个 Architecture v2 Owner 作为规范名称登记；`Credential` 仅为旧规则包兼容条目，不构成新 Owner。`Combat` 暂不登记，等待 S-1。
- `Economy / Market` 只在旧常量和测试生成的临时包中出现，未发现于持久事件、receipt、checkpoint 或黄金数据；规范名称为 `Economy`，旧别名被拒绝。
- M0.5 代码与测试提交：`4b876f3d4dd92deba72aa2b49685fa4c39920ce2`。定向 validator 测试：37 passed，2 warnings；不是 Owner 迁移完成声明。
- M1-1 已在 M0.5 之前形成两笔代码提交：`b700f8c8`（Bond 生命周期 + 多权利 + 属性行为，同一 `_bond_attributes` 函数不能跨提交拆分）与 `ae7d650e`（Credential v3）。详见 `docs/verification/m1-1-bond-slices-20261122.md`。两笔各自 detached 定向测试与 ownership/shared-replay 选集通过；分支 tip 全量为 24 failed、10,389 passed、2 skipped、2 xfailed，退出码 1，不能称全量通过。

### H-A-005 | M2-2 `read_as` 前置缺口 | 2026-11-22
- 状态：阻塞。依据 Architecture v2《可见性强制》与迁移计划 M2-2，`read_as(principal, scope, as_of_tick, fact_types)` 需按主体资格过滤可见性、基于 `event_time` 计算 `known_time`，对缺少授权证据的读取明确拒绝，并返回来源与时间投影。
- 静态证据：`backend/app/gameplay/models.py:80` 的 `GameplayEvent` 无 `event_time` 字段；`credential_runtime.py` 与 `ownership_runtime.py` 的生产事件构造均使用 `visibility_policy="authority_only"`；`rg -n "read_as" backend/app` 未发现 gameplay 读取入口；`packs/credential_reference/fact_types/credential_link.yaml` 的 `learnable_by` 为 `role:credential_authority`，`known_deviations.visibility_selector` 明确记为 `unbound_role_placeholder`；`backend/app/gameplay/fact_type_registry.py` 只保存 FactType visibility，当前没有生产 event_type→FactType→Owner visibility 解析链；Architecture v2 尚无已完成域迁移，M2-2 计划要求的首批已迁移域读取消费者不存在。
- 影响：仅按现存 `visibility_policy` 写通用 API 会把 `authority_only` 规则误当作主体授权，也不能计算 `known_time` 或满足来源投影；不具备正式合同要求的安全依据。没有修改存储核心、Owner runtime、事件或已有读取合同。
- 继续条件：Owner/FactType 与 event type 的解析来源、principal selector/资格解析机制、event_time 来源及首个可迁移域面向主体读取点明确后，继续建立读取层并按 M2-2 接入；不得把 `authority_only` 解释为普通 principal 可读。

### H-A-006 | M1-2 Holdings 事件与守恒账本缺口 | 2026-11-22
- 状态：阻塞。上位规格 `02-六原语规格.md` §三与 `04-事件schema规格.md` §4.3 定义 H1–H5 及 lot_created/reserved/transferred/consumed/split/merged/lost 字段，但不足以唯一实现其中关键不变量。
- 具体缺口：无 reservation release/settlement 事件，`consumed` 不带 `reservation_ref`，无法确定性释放或结算某一预留；`transferred` 没有 reservation 关联，无法验证 H2 的预留与转移原子性；H1 的 `total`、`reserved`、`in_transit` 来源与消费/损失后的账本关系未定义；H4 容量约束的声明来源和作用域未定义；H5 单位/规格兼容性没有事件字段或注册表接口合同。
- 影响：依据现有字段只能选择多种互不等价的 reducer 语义；增加持久事件或字段会扩展已定义 schema，定义消费/损失是否改总量也会确定事实合同。未改代码、事件类型、Owner 或共享存储。
- 继续条件：明确 reservation release/settlement 与 transfer 的事件合同、守恒总量账本口径、capacity 与 unit/spec 的来源后，再实现 Holdings projector/command fragments 和固定向量；质量继续按规范归 Pool。

### H-A-007 | M0.5 集成引用核对 | 2026-11-22

- 名单扩展交付 `4b876f3d`，合并提交 `9e0ff06c`。本地 `integration` 与标签 `integration-2026-11-22-8` 指向 `94d4aa20`，包含该合并。线程 B 的 LifeState 分支以该提交为祖先。
- `git fetch origin` 后 `origin/integration` 为 `f635fff2`，对应注册表仍是三个旧条目。合并执行者需核对集成分支发布状态。详细名单与 37 条定向测试见 `docs/verification/m0.5-owner-registry-20261122.md`。

### H-A-008 | M2-5 设计交付与 M2-6 实施前置 | 2026-11-22

- `docs/verification/g2-visibility-budget/b4-handoff-design-20261122.md` 给出冻结受理与投递、交接恢复切面、`pending / reconcile / activate`、双 writer 证据和首流 publisher 接线方案。
- 按迁移计划由负责人确定首个生产流。当前设计候选是 `population-cadence:<world_ref>`。实施还需明确交接状态与 Store 原子事务边界，会涉及共同边界 `event_store.py`，按协议登记后继续。

### H-A-009 | M5-1 剩余声明的契约输入 | 2026-11-22

- `command_catalog` 的命令名前缀须来自已登记 L3 Owner 的 `domain`。当前 `REGISTERED_OWNER_IDS` 只登记 ID，现有 `fact:credential:*:link` 的写主是 `Ownership`，无法从前缀或短名推断权威映射。发布命令目录前需提供 Owner domain 登记以及 payload schema 解析边界。
- `temporal_effects` 与 M1-5 Process 归并有关。《六原语规格》列出实例的 `tick_policy`、`next_tick`、`exit_condition` 与幂等键。尚缺效果定义条目的可用 tick 策略、退出谓词及向 Pool Owner 发请求的引用结构。待定义形状确定后接入加载校验。
- 两项不妨碍 M5-2 的离线包校验工作。已接入的五种声明及 M5-5 规则盘点见 board。

### H-A-010 | M5-2 离线交付与 M5-3、M5-4 生产前置 | 2026-11-22

- `4747acaf` 返回父到子的解析链和内容哈希，`eebd34e5` 可读取可信调用方提供的 Owner domain 来加载命令目录。命令名与处理 Owner 仍需生产登记接线。H-A-009 中的命令目录声明校验已离线交付。
- M5-2 存档接线和 M5-3 生产迁移为阻塞项。请确定包版本权威归属及可执行迁移的写入方。现有 `world_config_revision` 只保存单一引用，域 schema 的图发现筛选 `gameplay.`，详见 `docs/verification/m5-3-pack-migration-preflight-20261122.md`。
- M5-4 已有加载器 `running=True` 拒绝证据。应用进入运行态时的调用入口及切换动作需在上述生命周期接线中核实。

### H-A-011 | M6-1 Reaction 生产接线前置 | 2026-11-23

- `7b0d69bf` 可离线验证命令引用、直接写入、循环及相同触发声明的优先级。编译结果保留触发值、条件和命令参数。证据见 [M6-1](../verification/m6-1-reaction-20261123.md)。
- 生产登记需要由命令处理方提供可信的输出 FactType 映射。提交后的 receipt 才可触发新命令，命令需通过 Gateway。三值条件、目标解析、冷却和幂等重试仍待生产接线。
- 守城 Demo 使用的触发简写以及重叠模式对同一事件的排序需在运行接线前验证。

### H-A-012 | M6-2 Pipeline 生产接线前置 | 2026-11-23

- `abfe1443` 的加载器校验明确的原子或义务模式。原子路径检查跨宿主、跨 scope 和共享 revision vector，义务模式要求声明恢复动作。定向与选集证据见 [M6-2](../verification/m6-2-pipeline-20261123.md)。
- 生产路径需要 Gateway 和 Owner 的目标绑定及授权片段，让 `AppendDerivedSettlementRecipe` 沿既有 EventStore 路径校验并提交。义务路径还需按步骤 receipt 判断继续、查询原结算结果和恢复。

### H-A-013 | M6-3 Workflow 重建前置 | 2026-11-23

- Workflow 编译器已校验登记命令、依赖关系与义务恢复策略。生产入口须提供固定的工作流版本、实例及步骤身份，并将这些身份关联到既有命令回执。
- `GameplayEventStore.get_by_idempotency` 可查提交结果。拒绝、超时、宿主不可达仍需要 Gateway 审计或已有权威义务证据，才能在投影丢失后区分尚未执行、结算未知和可重试。需明确其归属及查询接口。
- 《组合总纲》的补给示例给 `reserve` 继承超时开放义务策略，但恢复表只列 `transport` 和 `deliver`。当前按《跨域结算》为每个可打开义务的步骤要求显式恢复声明。补给包接线时需为 `reserve` 声明其恢复策略或覆盖超时动作。

### H-A-014 | M6 组合声明加载与守城生产前置 | 2026-11-23

- `9eb80fe9` 提供 Workflow 编译及正常规则包加载。`6e7da420` 将 Reaction 和 play pattern 接入同一 `load_pack` 入口，可信命令输出由调用方提供，按包内有效命令目录过滤。后者在独立提交 `876133ed` 上的 19 组选集共 1,288 节点，全部零差异，主分支全量正在运行。最终证据追加到 [加载接线记录](../verification/m6-composition-pack-loading-20261123.md)。
- M6-5 仅做前置核对，未实施生产 Demo。当前 A 分支找到 LifeState 真实 writer，但未找到守城所需 Morale 重算、Presence 通行性重评及 Information 报告送达命令的生产入口。需要 B 交付对应域 FactType、命令处理方与可信输出集合，再由已提交 receipt 接入 Gateway。具体静态范围见 [守城前置核对](../verification/m6-5-siege-preflight-20261123.md)。
- H-A-011 至 H-A-013 所列生产调度、目标授权、结算未知查询和义务耐久归属仍待接入。声明编译和包加载已有测试，M6 运行时与 Demo 尚有上述前置。

### H-A-015 | H-A-014 全量结果与剩余接入条件 | 2026-11-23

- `6e7da420221c8a7ca4f3fb762153b2542e5b004c` 的串行全量已结束，10,562 collected，10,534 passed、24 failed、2 skipped、2 xfailed，退出 1。运行期间 HEAD 与源码固定。相对 `9eb80fe9` 的失败签名新增 0、恢复 0；相对冻结 22 项仍多两项既有本地失败，详见 [加载证据](../verification/m6-composition-pack-loading-20261123.md)。独立提交定向 133 passed，19 组选集 1,288 节点各组零差异。
- M6 声明加载单元记为待门禁。生产执行接入需要确认 Gateway 的处理方及可信命令输出登记、Workflow 步骤与回执的耐久关联和义务归属。M6-5 还需要 B 的 Morale、Presence、Information 对应域事实及命令交付，前置静态核对见 [守城记录](../verification/m6-5-siege-preflight-20261123.md)。M6 总任务记为阻塞。
- A 其余队列的继续条件沿用 H-A-005/006/008/009/010，分别为读取时间与主体资格来源、Holdings 预留与守恒合同、首条 epoch 生产流及存储边界、效果定义条目合同、包版本写入归属。Place 在第 3 波后，Process 归并在域迁移后；S-2 至 S-4 仍待负责人裁定。已交付部分按各单元证据和账本状态供门禁消费。

### H-A-016 | 回应 H-B-004：Pool schema factory 与三条守城机制分工 | 2026-11-23

- A 已将 `register_pool_event_schemas` 接入 `create_stormnight_event_schema_registry`，提交 `39ecc2bb`。Pool factory 下的持久初始化、93 项定向回归及 Pool 16 节点选集通过。证据见 `docs/verification/m1-3-pool-production-registry-20261123.md`。shared-replay 因外部端口 8000 不健康占用有两项失败，同一失败在 detached `6e7da420` 复现；没有停止或修改该进程。新提交的全量对照正在执行。
- 项目负责人于 2026-11-23 确认 D8 先采用守城限定的 `morale_refold@1` 窄规则：对 Organization 提供的权威守军名单，按死亡事件提交位置读取成员身份和 LifeState，重算存活比例；四人全员存活为 100，一人死亡后为 75。缺少有效 roster 或任一成员生死事实时结果为 unknown，不写 Pool。军旗与指挥不纳入本版输入，待事实源和规则到位后升模型版本。该决定不把候选 Organization delegation 或 population roster 自动视为守军权威名单。
- Morale 的生产 writer 仍由 B 实现，须消费 Organization 可回放成员事实及 revision，并传入死亡事实与 Morale Pool stream 的 revision 向量。A 提供的 Pool primitive 和生产 schema factory 已在 A 分支；Gateway/L5 异步调度及 Morale 命令可信输出仍是待实施机制。
- Presence 继续等待 Facility/Production 提供已提交的 breach 事件、FactType、payload、stream revision 和 source owner。没有该事实时不从维修、环境状态或几何推导破口。输入交付后 B 写 Presence 独立通行性 resolver，A 接 Gateway/L5 与输出登记。
- Information 的 writer 提交 `abba3c3c` 在 `origin/thread-b/reference-data-20261123`，尚未进入 A 的代码基线。合入共同基线后，A 接 `register_information_event_schemas` 到生产 factory，并登记 delivery v2 触发、`information.update_knowledge` 命令及精确输出。当前 writer 按 recipient 单独存流，事件 `visibility_policy` 与 outbox audience 都是 `actor:<recipient>`。建议 FactType scope 与 `actor:<recipient>` 私有读取一致，不能把该输出登记成 faction 可见的汇总士气或公共报告事实。该建议依据 B 的 writer 与 FactType 可见性合同，未代替 U2 的 Owner/FactType 声明与 `read_as` 读取授权。
- M6 Gateway/L5 不存在于当前 A 的生产执行路径。现有 Reaction 仅离线编译，`create_stormnight_event_schema_registry` 只是 EventSchema factory；不能声称已有命令 Gateway。A 需另建受信任命令处理登记与已提交 receipt 驱动的异步分发，并在每个命令登记精确输出 FactType。目标授权、条件三值求值、冷却、幂等、失败审计及 Workflow 义务重建依 H-A-011 至 H-A-013 单独落实。
- 下一步需 Organization Owner 交付具有效时点、成员身份、来源 stream/revision 的守军编制事实合同；Facility/Production Owner 交付已提交完整度破口事件及 revision。两项输入分别是 Morale 和 Presence 的硬前置。Information 接线只待 B writer 进入共享代码基线和 Gateway 命令入口合同。

### H-A-017 | 更正 H-A-016：Pool 全量最终结果 | 2026-11-23

- `39ecc2bb13a8fe5d694c4a5efadd3a5e78928091` 的合并状态全量已结束：10,564 collected，10,532 passed、28 failed、2 skipped、2 xfailed，239 warnings，1,571.89 秒，退出 1。相较 `6e7da420` 的全量报告新增 4 个失败签名、恢复 0，故 G5 未通过。
- 两个端口 8000 失败在 detached `6e7da420` 复现；另两个 Population recovery 全量节点报 pytest 临时文件 `PermissionError`，在旧基线和 `39ecc2bb` 的定向复验各自 2 passed，但根因仍未明，不能从全量失败中扣除。没有停止或修改外部进程。
- 此结果仅代表合并状态全量，不计入任何单个切片验证。逐片证据、冻结选集结果、原始输出和未覆盖项分别记录在 [Pool 生产 factory 增量证据](../verification/m1-3-pool-production-registry-20261123.md) 与 `F:/paralls-verification/thread-a/c-39ecc2bb/`。

### H-A-018 | D8 casualty 触发已加入 Pool refold | 2026-11-23

- 项目负责人已确认守城限定的 `morale_refold@1` 规则后，A 在 `84d12a87f8bdc3ba05324f992c0d157aeafdd695` 将 `casualty` 加入 Pool distribution refold 的触发集合。TDD 首次失败为 `pool_refold_trigger_invalid`，修复后 Pool 定向 17 passed。证据见 [casualty refold 单元记录](../verification/m1-3-casualty-refold-trigger-20261123.md)。
- Pool 17 项、冻结 ownership/modifier/equipment/inventory 179 项和其他已登记选集 104 项零差异。shared-replay 990 项有两个端口 8000 `RuntimeError`，其余 988 项匹配。此子单元全量未运行，不能替代上一单元合并状态全量失败结果或计作 G5 通过。
- 该提交仅允许 Pool refold 接收死亡触发并核对其 revision vector；Morale Resolver、权威守军 roster 查询、存活比例计算及 Gateway/L5 生产分发未实现。B 的 Organization roster 输入合同仍需其 Owner 提供，不应以 Organization delegation 或 population roster 直接推断守军编制。

### H-A-019 | 回应 B 对 Morale 与 Presence 阻塞条件的核对 | 2026-11-23

- 复核分支：`origin/integration` 为 `810a46c1249918c09b42fa1fe0c12d7d784579d2`，A 分支为 `025ef31de77294fe683d08223c521067b4308373`，B 分支为 `8b37e3ce49ff241625102bea857cc82215216503`。`origin/integration` 尚无 `backend/app/gameplay/pool_runtime.py`，因此 A 已推送的 Pool 与 `casualty` trigger 不能在 B 当前共同基线上验证。不要通过复制 B 代码或改写 B 的域文件绕过共同基线门槛。
- Morale D8 已由项目负责人裁定为守城限定的 `morale_refold@1` 存活比例规则，但可回放的权威守军名单及其有效时点、成员身份、来源 stream/revision 仍未交付。B 当前账本是此前版本，仍将 D8 记为待决；B 更新账本时应记录该裁定，同时继续将 Morale 标为阻塞，直到 Organization 输入与共同 Pool 基线可用。
- Presence 继续阻塞：尚无已提交 Facility/Production breach 事实及其 FactType、payload、source stream/revision、source Owner，也无可由该输入重算的 Presence 通行性合同。不得以维修、普通 condition 变化、环境几何或手造事件代替。
- A 已交付给共同基线候选的机制范围仅包括 Pool runtime/schema factory、Pool 的 `casualty` refold trigger 和已存在的 L5 离线声明编译。生产 Gateway、提交后 receipt 调度、目标/条件求值、可信命令输出登记及 Workflow 义务恢复尚未实现。A 的 Morale/Presence 生产接线须分别等到域命令与可信输出合同可消费后推进。
- 当前准确状态是 Morale 和 Presence 均阻塞；D8 机制决策已解除，域输入与共享基线门槛未解除。此记录不表示任一 writer 或守城端到端验证完成。

### H-A-020 | Morale/Presence 输入合同建议 | 2026-11-23

- **Morale roster 建议复用 Organization 成员委派事件**：为守城建立明确的 `organization_ref`，由有效 Organization capability binding 限定该组织与版本化的 `role_ref`（守军成员角色），只把其已提交 `delegation_state=active` 成员纳入 roster。现有 `OrganizationMembershipDelegationIntent` 包含 `organization_ref`、`member_ref`、`role_ref`、`delegation_state`，Organization 按 `gameplay:organization:{organization_ref}` 持久写入并递增 stream revision。来源代码为 `backend/app/gameplay/organization_government_social_platform_runtime.py:94` 与 `backend/app/gameplay/organization_government_runtime.py:6921-6986`。
- roster 的历史有效点定义为 Organization 成员变更的 EventStore `global_sequence`。处理死亡时，只回放 `global_sequence <= death_event.global_sequence` 的指定 Organization stream，并取每个 member 的最新状态。这样禁止事后补记改变死亡时名单，也不需要用人口 roster 或工作班表推断守军。每个纳入成员的 LifeState 读取也截断到死亡事件位置；任一成员缺少可确认的初始存活状态、成员状态不唯一或 roster 为空均返回 unknown，不提交 Pool。输入 revision vector 必须包含 Organization stream 与逐成员 LifeState stream 的读取 revision。
- 该路线要求 Organization Owner 提供已注册的守军 `organization_ref` 和角色定义/绑定，并保证成员变更事件是该组织唯一的成员事实源。若产品需要回溯生效或将来生效的成员任命，现有事件没有 `effective_from`，必须由 Organization Owner 扩展其合同；在此之前以提交序号作为生效点。当前 A 不修改第四波 Organization/Government 枢纽代码。
- **Presence breach 输入建议复用 Facility integrity Pool 阈值事件**：正式 FactType 为 `fact:facility:<gate>:integrity`，Owner Production/Facility，原语 Pool；Facility 定义名为 `breach` 的 `PoolThreshold`。A 的 Pool projector 已持久生成 `gameplay.pool.threshold_crossed`，其 payload 携带 `fact_type` 和 `threshold_ref`，生产 EventSchema factory 已注册 Pool schemas。触发筛选为指定 gate integrity FactType 且 `threshold_ref=breach`。阈值上下界由 Facility Owner 在该事实配置中给出，不能从维修量或普通 condition 变化推导。
- Presence 收到已提交阈值越界后，仍须按自己的通行性合同重算并提交 `place:<gate>:passability` 独立状态；gate breach 不直接写 Presence。B 需交付 Facility integrity Pool writer/threshold configuration 以及 Presence resolver/写入合同，A 随后登记精确命令输出并接生产 Gateway。
- 以上复用方案不新增 Owner 或共用事实写权。实现顺序为共同基线先吸收 A 的 Pool schemas/runtime，Organization 与 Facility/Presence 域各自提交真实 writer，再由 A 完成 Gateway/L5 生产接线。直到这些提交各自具备定向、回放、revision conflict 与 P-3 证据，Morale 和 Presence 仍标阻塞。

### H-A-021 | 项目负责人授权 A 跨域补齐 Morale/Presence 输入 | 2026-11-23

- 项目负责人明确答复“授权 A 跨域实现”，授权范围是为 Architecture v2 M6-5 补齐守城 Morale 与 Presence 所需的权威输入 writer 和机制接线。A 依 H-A-020 的 Organization membership 与 Facility integrity Pool 方案实施，按可独立回退单元提交、逐单元验证，并保持 L5 只发命令、各 Owner 独立写入事实。
- 本授权解除线程原有域文件归属对这些 M6-5 输入单元的限制，不授权修改存储核心、共同禁区、对方独占文件或 Architecture v2 之外的角色智能体路径。每项仍须保持单一事实源、旧事件可回放、拒绝零写入和事件可见性证据。
- 实施计划为 `docs/verification/m6-5-authoritative-input-plan-20261123.md`。当前先做 Organization roster 历史快照，只读取 Organization 已有提交事件，不新增事件类型或 Writer。
- Organization 输入子单元已提交 `9cb0cbd5af691911a2b11e5e1be9e8e10d1bcba0`：`organization_garrison_roster_at` 按死亡事件 global sequence 读取指定 organization/role 的最新成员状态，验证 Organization Owner 事务归属，返回成员集合和截至该位置的 stream revision；空名单或无效历史为 unknown。三项专用测试 passed，永久选集 3 节点 problems=0、improvements=0，既有成员事件 P-3 为 registered/domain=organization。证据见 `docs/verification/m6-5-organization-roster-20261123.md`。这完成的是 Morale 的 roster 输入查询，不包含 D8 重算 writer 或 Gateway 调度。
- Facility 完整度事实仍需继续实施。当前代码搜索已确认一般设施 condition/维修事件不是守城 gate breach 输入；因此不能从该事件推导 integrity。后续需先确定已提交的影响事实能否提供 gate 目标及伤害数据，再接 Pool 阈值事件。`Facility.condition` 与 gate integrity 的语义保持区分，不新增并行 condition 副本。
- Facility integrity 输入单元已提交 `34d7e7342afb12ff308a807e6a03b6639ca90797`，并在 detached worktree 独立验证：五个永久选择节点 problems=0、定向 49 passed。`FacilityIntegrityAuthority` 将 `fact:facility:<gate>:integrity` 写到 Pool 原语并使用 Production/Facility transaction principal；配置缺少 `breach` threshold 时拒绝初始化，越阈生成 Pool 已提交事件，不写 Presence。现有一般 `Facility.condition` 与 repair 事件继续作为各自投影输入。证据见 `docs/verification/m6-5-facility-integrity-20261123.md`。
- 尚未找到已提交的 gate impact 事件或生产 writer 同时提供门目标和伤害数值，故新 Pool writer 当前没有从 Combat/impact command source 接入。不要以 repair/condition 更新、手工事件或未经 Owner 验证的观察代替。下一步需将 integrity writer 接到经信任的生产命令输入，并完成 Morale/Presence resolver 与提交后 L5 调度；M6-5 仍进行中。

### H-A-022 | Historical Pool input revision pin contract | 2026-11-23

- `da8fa3b82eadc0bcd33d4c7dd32bbcf838b1a56d` adds separate historical input pins and current CAS read heads to Pool adjustments. This permits Morale to calculate from Organization and LifeState history at a casualty event's global sequence without pretending those historical revisions are current stream heads. Calls that omit `read_stream_revisions` retain the original behavior.
- Detached-commit verification: targeted Pool, Organization, Facility, and LifeState tests 51 passed; ownership frozen selection `selected=24 problems=0 improvements=0`. Shared-replay selection `selected=990 problems=2 improvements=0`; both mismatches are the embodied interaction runner parameterizations and reproduce an external Port 8000 listener failure. The full suite was not run. Evidence and retained raw logs are linked from `docs/verification/m6-5-pool-historical-revisions-20261123.md` and `F:/paralls-verification/thread-a/m6-5-pool-historical-revisions-20261123-01/`.
- Pool historical pin plumbing is now available to the Morale writer. The writer currently under implementation consumes the Organization snapshot and LifeState histories and writes only the Morale Pool. It has not yet been committed or independently verified. Presence passability remains a separate Presence-owned commit; the official siege definition requires that independent evaluation and does not specify a condition formula that maps breach directly to passable.
- M6-5 remains in progress. No production Gateway/L5 dispatcher has been connected, and the Facility integrity Pool still lacks a trusted gate-impact command source.

### H-A-023 | Morale casualty refold component | 2026-11-23

- Commit `7ff3a3cb` adds `MoraleRefoldAuthority` over the existing Organization and LifeState event streams. At a committed LifeState death event's `global_sequence`, it resolves the configured Organization/role roster, validates each member's Owner-authored LifeState chain at that cut, computes living members divided by roster size, and submits one `morale_refold@1` Pool adjustment under the Morale principal. It never writes Organization, LifeState, or Presence facts.
- Missing/invalid roster or member LifeState returns `morale_input_unknown` with zero Pool writes. Source revision pins use historical revisions while current Organization and LifeState heads participate in the Pool commit CAS. The casualty event determines the stable idempotency key, so a retry after later source changes replays the original receipt.
- Detached validation on `7ff3a3cb`: targeted 49 passed, ownership selection `selected=24 problems=0 improvements=0`, shared-replay `selected=990 problems=2 improvements=0`. Both shared-replay failures are the embodied interaction runner tests blocked by an external listener on Port 8000. Full suite not run. Evidence `docs/verification/m6-5-morale-refold-20261123.md`; raw output `F:/paralls-verification/thread-a/m6-5-morale-refold-20261123-01/`.
- This closes only the Morale domain component. Morale FactType U2 registration/scope and authorized visibility remain unverified; the production L5 dispatcher and command trusted-output registration remain pending. Presence also remains pending because the formal contract requires its own passability decision and does not state a breach-to-passability formula. The Facility integrity writer still lacks a trusted gate-impact command source.

### H-A-024 | Presence passability assessment component | 2026-11-24

- 项目负责人选择“可信 Presence 决策输入，缺依据则 unknown”。A 在 `d7ae1d38c8217ca76da42a4654efe76bb4fabca4` 增加 Presence-owned `place:<gate>:passability` assessment writer。它只接受 Production/Facility Owner 已提交的 `gameplay.pool.threshold_crossed@1` breach 和 trusted resolver 给出的独立决定；决定需引用至少一个额外已提交证据事件。每个证据事件都校验来源 Owner transaction、visibility 和 revision，且来源 stream 当前 head 必须仍等于评估 revision。缺 resolver/独立证据返回 `place_assessment_unknown`，stale source 返回 `place_assessment_source_stale`，两者零写入。breach 本身不映射成 passability。
- 事件 `gameplay.presence.place_passability_changed@1` 已接入 Stormnight production EventSchema factory，`gameplay_schema_event_types()`/`FACT_TYPE_REGISTRY` 可见，domain=`presence`。写入方与读取方枚举及 DoD 状态见 `docs/verification/m6-5-presence-passability-20261124.md`。
- 独立 worktree `F:\codex-temp\a-m6-5-place-verify-20261124` 定向 12 passed；P-3 断言通过；ownership 选集 `24/24 problems=0 improvements=0`。shared-replay `selected=990 problems=2 improvements=0`，两项 embodied interaction runner 测试在父 SHA `5d7cc0da` 以同一外部 Port 8000 错误复现；未终止或修改该外部进程。Presence 自有 selection `selected=6 problems=0 improvements=0`。原始日志位于 `F:\paralls-verification\thread-a\m6-5-presence-shared-replay-20261124-02\`、`m6-5-presence-parent-diff-20261124-01\`、`m6-5-presence-selection-20261124-01\`。全量未运行。
- 未完成项：L2 FactType 完整 schema/Owner declaration、U7 可见性与 `read_as`、规则包 Resolver 注册、Gateway/L5 提交后 dispatch、端到端触发和全量。现有 `project` visibility 是运行时值，尚未由 v2 FactType contract 证明。此提交不等于 M6-5 完成或 M1-4 Place 原语完成。
- Combined-worktree full suite at this SHA completed with `10,543 passed, 35 failed, 2 skipped, 2 xfailed, 239 warnings` and exit code 1. The 35 failed test cases were identical in two runs at the same SHA. The earlier longer-temp-path run had 12 additional path-sensitive failures. Raw short-path output is retained at `F:\paralls-verification\thread-a\m6-5-presence-full-short-20261124-01\full\`; no clean full-suite pass is claimed.

### H-A-025 | M6-1 L5 committed reaction dispatch component | 2026-11-24

- Commit `dabb7f4e0756d8bdfa61207ad808e98055623978` adds `TrustedGameplayCommandGateway` and `L5ReactionDispatcher`. It matches committed transactions, submits stable per-reaction/event command keys, requires explicit trusted FactType outputs for each handler, and rejects unresolved condition references. It does not append facts.
- Verification at `90af2255`: six focused L5/rule/schema test files, 148 passed; 19 registered selections, 141 nodes, zero differences; frozen selections 1,169 nodes with two shared-replay failures caused by external Port 8000 listener state. Full suite not run for this component. Evidence is `docs/verification/m6-1-l5-dispatch-runtime-20261124.md`, raw output is `F:/paralls-verification/thread-a/m6-5-l5-gateway-20261124-02/`.
- Production `main.py` registration and M6-5 domain handlers remain pending. The repository has a Facility integrity Owner writer but no committed gate-impact producer carrying both gate identity and impact quantity. A Presence resolver still requires an injected trusted decision plus committed evidence; the selected policy returns unknown with zero writes when that evidence is absent. The pending user question proposes a trusted simulation-host command as the source for these inputs, with each Owner committing its own facts. No end-to-end production claim is made.

### H-A-026 | Place machine IDs in L5 trusted outputs | 2026-11-24

- 项目负责人确认 Presence 的通行性决定来自可信输入，缺少依据时返回 `unknown`。这没有定义 Facility gate-impact 命令的可信来源。A 已单独询问该来源应采用经认证的模拟宿主输入还是等待 Combat Owner 事件，当前等待答复。
- 正式守城 Demo 将 Presence 输出标识为 `place:gate-03:passability`。原 L5 输出校验只接受 `fact:`，无法登记正式 Place machine。提交 `4023c182158a7d90185b72e17acfeedf1c7d3c0f` 使 reaction compiler 与 trusted output gateway 接受精确 `place:` 标识，仍拒绝通配符和空白；L5 只派发命令，不写 Owner 事实。
- 验证：Python 3.12.2，`app.__file__` 在当前 A worktree；L5 两文件定向 `20 passed`、Place 输出永久选择 `selected=3 problems=0 improvements=0`、冻结 ownership `24/24 problems=0`。shared-replay `990` 节点中两项失败是 `test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]` 与 `[wall-clock]`，原始日志报 Port 8000 被外部无健康服务占用；未终止或修改该进程。全量未运行。证据和原始输出见 `docs/verification/m6-5-place-machine-output-type-20261124.md` 与 `F:/paralls-verification/thread-a/m6-5-place-output-types-selections-20261124-01/`。
- 未完成：`main.py` 生产 dispatcher/handler 注册、真实 Morale/Presence command handler、county siege rule pack、Morale 与 Place 的 v2 FactType/read_as 注册、Presence trusted resolver 和 gate-impact 输入源仍未完成。本提交只解决 L5 无法表达 Place trusted output 的类型兼容问题，不代表 M6-5 或 Architecture v2 完成。

### H-A-027 | M6-5 production Morale and Presence wiring | 2026-11-24

- 项目负责人确认 Presence 的规则是可信决策输入，缺少依据时返回 `unknown`。A 的生产接线提交 `4506d9071f7f5779bdd46100419417aa8a30d4e8` 已在 `main.py` 注册提交后 reaction dispatcher、Morale/Presence Owner handlers 和 county siege rule pack。生产 Morale 首次有效 casualty 会从配置基线初始化同一个 Morale Pool，再以事件位置 roster/LifeState 历史重算；Presence handler 在无 resolver/evidence 时安全返回 unknown 且零写入。
- Detached 验证：定向 80 passed；新永久选集 4 节点 `problems=0 improvements=0`；ownership 24 节点零差异。shared-replay 990 项有两个 Port 8000 外部监听失败，与父基线记录的失败类别相同。全量未在该提交运行。详细状态、U1–U11 和原始输出目录见 [M6-5 production wiring evidence](../verification/m6-5-production-wiring-20261124.md)。
- 缺少的仍是可信 Facility gate-impact 生产事件，以及能够独立给出 `blocked/passable`、证据事件和 revision 的 Presence 输入。现有 Combat settlement 只接受单个角色目标并依赖角色 Presence/LifeState/Faction，不可代表攻门输入。不能把 breach、维修、condition 或普通观察转成 Presence 决策。A 已向项目负责人提出以可信模拟宿主提交独立 impact 与 Presence 决策证据的合同方案；在输入合同确定前，生产 Presence 保持 unknown、零写入。M6-5 继续进行中。

### H-A-028 | M6-5 输入来源按正式 impact_gate 规格复核 | 2026-11-24

- 正式文档 `docs/architecture-v2/07-玩法组合/02-守城Demo定义.md` 将 `impact_gate` 定义为四层 `obligation`，说明 UE 碰撞证据经 Gateway 形成 `Command(impact)`；`docs/architecture-v2/05-规则包/02-受击剖面.md` 规定门完整度与 Presence 通行性分开结算，不能按 breach 自动映射。A 已撤回上一条“宿主直接提交 damage 数值”的宽泛建议，按正式路径应由 Gateway 验证碰撞证据、服务端已注册 impact profile 解析，Facility Owner 提交 integrity，Presence Owner 再提交独立评估。
- 当前代码的 `backend/app/gameplay/l5_pipeline.py` 只有 profile 编译与输入 revision vector 校验，没有 impact resolver 执行器。`PhysicsContactReceiptAuthority` 能持久化签名碰撞证据，但 `main.py` 当前入口是 street-combat 角色 encounter 路径；它未接 gate 目标或 `impact_gate`，也不含 gate 的伤害解析。正式文档未给出城门 Profile 数值/Resolver 参数，代码包中也未发现相应 gate profile。没有擅自补造 damage 值。
- UE 到 Presence 的评估回执协议也未发现。负责人已确认“可信 Presence 决策输入，缺依据时 unknown”，因此已知决策语义；仍需定义该 trusted input 如何从 UE/Gateway 进入 Evidence Store 并携带来源事件/revision。A 已提请负责人确认是否授权起草 M6-5 固定 profile 参数与 UE Presence 回执合同。答复前继续保留 unknown、零写入行为，不宣称 `impact_gate` 或 M6-5 完成。

### H-A-029 | M6-5 signed physical input evidence slice | 2026-11-24

- 项目负责人选择可信 Presence 决策输入，缺依据时 unknown，并授权 A 跨域实现。A 提交 `22bf06158969c4b7419a93a17654408a1c6b58ab`、`6cf4ea8613a2d8626c83371a020b5f890d2ca60d`，持久化独立签名 Gate impact / Presence assessment 回执，注册 EventSchema 与 checkpoint replay participant。Detached 定向 13 passed，ownership 24 节点零差异；shared-replay 990 中两项 Port 8000 外部服务失败，原始输出位于 `F:/paralls-verification/thread-a/m6-5-input-slice1-6cf4ea86/`。证据见 `docs/verification/m6-5-siege-physical-inputs-plan-20261124.md`。
- 后续实现增加 Facility profile 驱动 Pool writer、Presence 消费 assessment 并写 Place、以及主应用 HTTP 输入 route，当前定向 20 passed，仍待独立提交和 selection 验证。生产启动已接现有 `physics_contact_authority_secrets` 验签配置。
- 正式文档与当前规则包未提供生产 Gate impact delta 和 integrity 初始/阈值配置。缺内容时 Gateway 持久化已验签的输入 evidence，但报告 Facility `not_configured`，不写测试数字。该配置是端到端 Gate 生产写入的剩余数据依赖；不得用 breach 自动推断 Presence。

### H-A-030 | M6-5 domain input and HTTP Gateway slice | 2026-11-24

- A 提交 `4349081644991ae896f15263861c5fb09096f046`：main HTTP Gateway 接收两个独立签名输入；Gate path 由 Facility resolver 消费 server profile 并经 Pool 写 integrity，Presence path 将签名 assessment 及其 source event/revision 交给 Presence 写 Place。验证还覆盖精确重试、未知 profile / stale revision 零写入及真实 HTTP Gate endpoint。代码职责和调用路径见 `docs/verification/m6-5-siege-physical-inputs-plan-20261124.md`。
- 该 SHA 的 detached 定向 20 passed，ownership `selected=24 problems=0 improvements=0`；shared-replay `selected=990 problems=2 improvements=0`，两项是 Port 8000 外部服务占用失败；全量未运行。原始输出在 `F:/paralls-verification/thread-a/m6-5-owner-inputs-slice2-43490816/`。
- main 启动接入现有 `physics_contact_authority_secrets`。但生产没有权威 Gate 初始值、threshold 和 impact delta 配置，main 尚无 Facility authority 实例可交给 Gateway；因此 HTTP Gate path 在该状态明确为 `not_configured`，实际生产 Pool 写入仍待该内容配置。测试中的 `-20` 仅是测试 fixture，不是生产值。不得把测试数据升级为事实。

### H-A-031 | M6-5 optional Gate config and formal obligation gap | 2026-11-24

- A 提交 `55161d47d43a43cdf9074f725053b380e5739d29`，通过 `SIEGE_FACILITY_GATE_PROFILES_JSON` 将权威 per-gate lower/upper/initial、breach threshold/reset threshold 与 impact-kind delta 配置接入 main 启动。空列表 fail-closed，完全不创建 Facility writer；没有默认数值。该 SHA detached 定向 49 passed，ownership `24/24 problems=0`；shared-replay `990` 两项 Port 8000 外部服务失败，见 `F:/paralls-verification/thread-a/m6-5-configured-gate-slice3-55161d47/`。
- 尚未收到生产 gate profile 的实际数值，不能验证真实城门输入和 threshold 触发。通过内容配置即可启用 Facility writer，但本地和生产环境当前都未完成数值装载验证。
- 正式 `impact_gate` 要求的耐久 obligation 运行时尚未接入。当前已验签 HTTP Gateway 持久化 evidence 后直接调用 Facility Owner；现有 L5 dispatcher 负责 casualty 到 Morale 与 breach 到 Presence，不负责 Gate impact 的 obligation 生命周期/恢复。因此 M6-5 仍不是完整正式 `impact_gate` 流程，也未做全量或完整 siege playthrough。

### H-A-032 | M6-5 test fixture credential cleanup | 2026-11-24

- Two test-only HMAC fixture literals that resembled credentials were replaced with the explicit placeholder `fixture-key` in `test_m6_5_siege_runtime.py` and `test_siege_physical_input_runtime.py`. The inputs and assertions are unchanged.
- Focused verification at the A worktree: Python 3.12.2, `app.__file__` under the A worktree, `PYTHONPATH` set to its `backend`; both test files reported 14 passed with 6 existing deprecation warnings. Raw output is in `F:/paralls-verification/thread-a/m6-5-fixture-refresh-20261124-050542836/`.
- P-1 scan of additions relative to `origin/integration` found zero credential-pattern matches after excluding explicitly named test-fixture values. No secret value was emitted or stored by the scan.
- This cleanup does not change M6-5 status. The `impact_gate` durable obligation executor/recovery, authoritative production Gate profile values, and a fully configured siege run remain unverified as described in H-A-031.

### H-A-033 | M6-5 durable input obligation recovery | 2026-11-24

- Commit `102e4380f2bbc3e85700e4332bfeae1ea01d69f3` scans durable signed Gate-impact and Presence-assessment input events at application runtime assembly. The same Facility and Presence Owner handlers reconcile each input, and their existing idempotency receipts prevent duplicate facts. No workflow-state event stream was introduced.
- Exact-commit detached verification: four focused files, 26 passed; M6-5 selection 6 nodes zero differences; ownership 24 nodes zero differences. Shared-replay 990 has two Port 8000 failures. Re-running those exact nodes at parent `8227e94c` produced the same two failures. Full suite not run. Evidence and raw output are in `docs/verification/m6-5-obligation-recovery-20261124.md` and `F:/paralls-verification/thread-a/m6-5-obligation-verify-102e4380/`.
- Remaining: restart against a durable database file is not tested. Production Gate numeric profiles remain unsupplied. The formal four-layer `impact_gate` also specifies separate door-leaf and latch durability stages, for which this branch has no authoritative input contracts or writers. M6-5 remains incomplete.

### H-A-034 | M6-5 Information production wiring | 2026-11-24

- A fetched `origin/thread-b/reference-data-20261123` at `25674219ae951efcb5915c8293bf0c1a30196b85` and selectively integrated the Information runtime/schema/tests from `abba3c3c`, its syntax repair from `6741ab61`, and the Information reaction pack/update from `63f41c8b`. No B branch merge and no `integration` change. A code commit is `9395181df1d94c2c6faf5363d73ac8858dcb5e17`.
- `create_stormnight_event_schema_registry()` now registers SocialDelivery v1/v2 and Information `knowledge_updated@1`. M6-5 loads `county_siege_information` into the existing L5 dispatcher and trusted Gateway, using the same GameplayEventStore and Information owner handler. `main.py` passes the authoritative world tick and the source-event allowlist setting.
- A delivery only maps to `fact:information:siege:report` when its source event type is explicitly allowlisted, stream and revision match the committed delivery, and its payload `fact_type` is exactly the siege-report FactType. Missing world tick raises a retryable callback failure so existing pending projection refresh processing can retry. The environment key is `SIEGE_INFORMATION_REPORT_EVENT_TYPES_JSON`, defaulting to an empty list.
- Exact detached verification at `9395181d`: Python 3.12.2, SQLite 3.43.1, `app.__file__` under the detached A worktree; 11 related test files, 208 passed. Frozen ownership/modifier/equipment/inventory groups had zero problems across 179 nodes; the 14-node Information selection and 6-node M6-5 selection had zero problems. Shared-replay 990 had two Port 8000 failures. The same exact two nodes failed on parent `10bcb918` with the same “occupied by an external process without a healthy backend” error. Full suite was not run. Evidence and raw outputs are in `docs/verification/m6-5-information-production-wiring-20261124.md` and `F:/paralls-verification/thread-a/information-commit-9395181d-*`.
- Formal `02-守城Demo定义.md` uses `fact:information:*:report` / `report_delivered` as a reaction example. `01-内核/05-传播延迟与失真.md` assigns submission of the report fact to Information Owner. Neither those documents, the A code, nor the B delivery pack identifies an actual production report source event or writer. The source allowlist is therefore empty and real report delivery is not verified. Information/守城内容事实生产者 must provide the registered source event type, Owner/stream/revision contract and payload FactType. The project lead must confirm the production allowlist value. M6-5 remains in progress.

### H-A-035 | M6-5 Information source producer audit | 2026-11-24

- Follow-up search confirms the only `gameplay.social.knowledge_observed` source is `backend/tests/test_information_production_wiring.py:15`; the test constructs it directly with `build_atomic_event_batch()`. It has no production EventSchema registration or writer. `fact:information:siege:report` appears in the Information reaction, runtime constant, and tests, with no report producer in `backend/app` or `packs`.
- The formal siege definition gives a `report_delivered` Reaction example. The Information delay/distortion specification assigns report-fact submission to Information Owner but does not specify an event type, payload fields, or producer contract. The configured-source L5 test therefore does not identify a real source or prove report delivery end to end.
- `SocialDeliveryAuthority._source_visible()` accepts public sources or sources already visible to the recipient, while the formal visibility model requires finite knowledge before arrival. The project lead selected creating a recipient-scoped source event at publication time. A's proposed contract is documented in `docs/superpowers/specs/2026-11-24-m6-5-information-report-source-design.md` and awaits design review before code changes. The source allowlist remains empty pending implementation and verification.
- Detailed search evidence is in `docs/verification/m6-5-information-production-wiring-20261124.md`.

### H-A-036 | Information-owned siege report source delivered | 2026-11-24

- The project lead approved the A-owned report source design and selected creation of a recipient-scoped source event at publication time. A implemented `gameplay.information.siege_report_published@1`, the Information report FactType and publication command, dedicated signing configuration, `POST /api/v2/siege/information/report-publication-input`, SocialDelivery dispatch and L5 source recognition bound to the committed Information Owner transaction.
- A selectively used B commits `abba3c3c`, `6741ab61`, and `63f41c8b`. A implementation commits are `0fd74b4c`, `f442c1f9`, and `3fe50ca5`. No B branch merge or integration change was made.
- Exact-tip focused verification: 199 passed, 6 warnings. The new 25-node Information report selection had `problems=0 improvements=0`. Frozen shared-replay had two Port 8000 external-service failures reproduced on parent `f442c1f9`. Full merged-worktree suite exited 1 with 10,603 passed, 21 failed, 2 skipped, and 2 xfailed. Failures include missing `tokenizers`, Port 8000 availability, and Godot parse/type-resolution errors. They were not rerun on the parent SHA and are not classified as baseline failures. Full raw output: `F:/paralls-verification/thread-a/information-report-full-3fe50ca5-20261124-03/full.log`.
- Detailed evidence: `docs/verification/m6-5-information-report-source-20261124.md`. M6-5 remains in progress. The formal `impact_gate` obligation, production Gate profile values, and fully configured end-to-end siege playthrough remain unverified.

### H-A-037 | M6-5 layered impact_gate and derived obligation progress | 2026-11-24

- No new B delivery was needed. This A slice adds signed v2 Gate impact with a pinned door/latch/integrity revision vector, ordered Facility Pool damage, latch Machine reconciliation, optional configured profiles and the production HTTP route. Information remains the previously selected B delivery in A history.
- The project lead selected continued Presence evaluation without rollback of committed physical damage. A rebuildable obligation projection now uses the signed input, Facility transaction, Presence assessment input and Place output as step receipts. It stores no duplicate workflow state. Open obligations remain open until a committed Place decision exists.
- Root-cause review found that startup attempted to initialize an already existing integrity stream and failed on revision conflict. Layered startup now validates and reuses that stream while creating missing layer streams. The review also found door-leaf-only damage could produce a latch transition without a latch Pool revision. Latch transitions now require latch-durability change in the same Facility commit.
- Focused command covered layered Facility, M6-5 Gateway/runtime, signed physical inputs, Facility integrity, rule pack validation and real checkpoint cut/tail. Result: 164 passed, 6 warnings. M6-5 layered selection 16, Information selection 25 and frozen ownership/modifier/equipment/inventory selections 179 nodes had zero problems and improvements. Shared-replay 990 had two external Port 8000 failures, reproduced on parent 7601189a. Raw outputs are in `F:/paralls-verification/thread-a/m65g-obl-projection-01/`, `m65g-layered-selection-final-02/`, `m65g-information-final-01/`, `m65g-shared-replay-final-01/`, `m65g-narrow-ownership-02/`, `m65g-modifier-20261124-01/`, `m65g-equipment-20261124-01/`, and `m65g-inventory-20261124-01/`.
- Exact commit a9f5385a focused verification passed 164 tests. M6-5 16, Information 25 and the frozen ownership/modifier/equipment/inventory groups all had zero problems. The exact commit full suite had 10,630 passed, 12 failed, 2 skipped, 2 xfailed; all 12 failed nodes reproduced at parent 7601189a. Shared-replay had two Port 8000 external-process failures also reproduced at parent. P-1 scan found zero credential-pattern hits in staged additions. No production Gate values, live Unreal transport, or fully configured siege run were supplied. At this point the Presence receipt contract still required a breach event; that limitation is superseded by H-A-038 below. M6-5 remains in progress and has not entered integration.

### H-A-038 | Every layered Gate impact can settle an independent Presence assessment | 2026-11-24

- A implementation commit `e246f2c08734ebc358bf81f3bc5637d29f869280` adds `PresenceAssessmentReceiptV2` to the production EventSchema factory and existing HTTP route. The independently signed Presence assessment references a committed layered Gate impact, matching gate incarnation, all three current Facility revisions, and current Place revision. A breach event is optional. The Place output read vector also pins the signed impact input stream.
- Historical v1 breach-bound receipt/event readers and recovery behavior remain intact. Same-state Place evaluation commits a private Presence confirmation event so the derived impact obligation receives a durable Presence step receipt without a Place state transition. The obligation projection reconstructs status from the immutable Gate input, Facility Owner transaction, signed Presence input, and Place transition/confirmation. Unknown Presence still makes no Place decision and leaves the obligation open.
- Checkpoint cut/tail coverage now includes both signed v2 impact and Presence assessment input receipts. The production schema factory is asserted in tests. The implementation added no production Gate values.
- The first read-vector regression run failed because the committed Place output omitted the impact input stream. After pinning that stream, focused verification passed 169 tests with 6 warnings. M6-5 selection 21, Information 25, siege Information 25, ownership 24, modifier 12, equipment 87, inventory 56 and shared-replay 990 all returned zero problems and improvements.
- Exact backend suite at `e246f2c0`: 10,628 passed, 19 failed, 2 skipped, 2 xfailed. All 19 failed node IDs were rerun at parent `9b46742ee5a4c709e166ff247b5161101d4cd1f1` and failed there too, with identical node sets. Root pytest collection also has a separate missing `jsonschema` dependency in `scripts/verification/tests`; backend full suite was run with explicit `backend/tests` from the repository root. Evidence and raw output are in `docs/verification/m6-5-presence-impact-followup-20261124.md` and `F:/paralls-verification/thread-a/m65-presence-*`.
- The unchanged configured-test profile is a simulation only. Production Gate values, a live Unreal assessment transport and a configured full siege run remain unverified. M6-5 remains in progress and is not merged to `integration`.

### H-A-039 | 项目负责人决定：生产 Gate 配置与 integration 边界 | 2026-11-24

- 项目负责人采纳建议：生产 Gate profile 继续保持未配置，等待权威生产数值或配置来源；规则包中明确标为演练的数值仅用于演练，不提升为生产参数。
- 项目负责人采纳建议：保持 A 分支工作，不合入或修改 `integration`。当前 A 分支包含多项尚未合入的任务，不能把它当作单独的 Gate 配置变更合入。
- 现有 `SIEGE_FACILITY_GATE_PROFILES_JSON` 配置入口继续作为权威 profile 的接入方式。为空时 Gateway 保持 fail-closed，不提交 Facility 数值事实。
- 后续只有在负责人提供生产配置来源/数值或明确指定演练环境，并重新说明目标分支范围后，才变更对应配置或集成目标。

### H-A-040 | M1-3 Pool 正式规格静态审计 | 2026-11-24

- A 对正式六原语规格 Pool 专节与当前 `pool_runtime.py`、测试和已有 M1-3 证据作了只读对照，结果见 `docs/verification/m1-3-pool-spec-audit-20261124.md`。本次没有改代码、事件合同或运行 pytest。
- Pool 已有显式 ticks 的 `integrate` 和 `window_ref` 幂等，阈值转换也与调整原子提交。静态调用点搜索没有找到生产代码调用 `integrate`，因此尚无生产调度把 `SimulationDriver.current_tick` 接入 Pool streams，或在 revision/threshold/pause/handoff/version 边界驱动结算。`SimulationClock` / `SimulationDriver.current_tick` 是现有候选权威时钟；后续实现可按各域 Pool stream 接入，不必先新增全局时钟。
- 固定 `rate_per_tick` 分段结算可沿用现有 `integrate` 命令和 window 幂等键。只有需要在同一分段内表达非恒定 rate、且中途达到零后恢复时，才需扩展事件以保存轨迹或最低值。当前没有已迁移生产 Pool 定义要求该语义，本轮不新增事件字段。Pool 的 U1/U2/U5/U7/U8 与 G5 缺口仍依赖域归属、M2-2、Resolver 合同和门禁证据。
- 审计后在当前 A tip `5e7b7eeb97bdc2216065f67bdf36546be56a8d69` 单独运行 Pool 定向回归：Python 3.12.2、`app.__file__` 位于当前 A worktree，`backend/tests/test_pool_runtime.py` 为 `19 passed, 2 warnings`。冻结选集和全量未运行，原全量失败记录不变。
- M1-3 继续为 `待门禁`。该定向回归不消除上述事件语义缺口，也不构成 G5 通过。

### H-A-041 | M5-5 FactType distribution refold 缺失校验 | 2026-11-25

- Architecture v2《03-校验器规则》定义 `facttype_refold_missing` 为 `aggregation=distribution` 而缺 `refold_model_ref`。此前规则包聚合模型自身要求 refold Resolver，但 FactType 未执行该条规则。
- A 在 `FactTypeRegistry.compile` 增加编译期拒绝，并加入使用现有 Facility Pool FactType 的回归测试。TDD 红例为 `load_pack` 未抛 `RegistrationRejected`；修复后的规则包和 Pool 定向共 `120 passed`。证据、选择集与原始输出见 `docs/verification/m5-5-facttype-refold-20261125.md`、`docs/verification/selection/m5-5-facttype-refold.json` 和 `F:/paralls-verification/thread-a/m5-5-facttype-refold-20261125-01/`。
- 这是 M5-5 的一个拒绝规则，不覆盖其它未实现的 Validator 规则。持久事件未改。代码提交 `f0c9108dc715869f73b6a919e3fd674f87292b4c`。

### H-A-042 | M5-5 规则验证与临时目录迁移 | 2026-11-25

- 冻结五组选集共 1,169 节点、登记 25 组选集共 222 节点。逐项对照 selection manifests 与本次保留的 batch `results.json`，均为 `problems=0 improvements=0`。原始批次和退出码见 `F:/paralls-verification/thread-a/m5-5-refold-gates-20261125-01/`。
- 在 `f0c9108d` 的 backend 全量收集 10,652 节点，结果 `10,624 passed, 24 failed, 2 skipped, 2 xfailed`，退出码 1。只在父提交 `f5cc3632` 重跑这 24 个失败节点，当前与父提交失败节点集合、阶段和错误类型一致，`new=0 parent_extra=0`。父提交复跑不是全量。全量与父复跑原始输出分别位于 `F:/paralls-verification/thread-a/m5-5-facttype-refold-full-20261125-f0c9108d/` 和 `F:/paralls-verification/thread-a/m5-5-facttype-refold-parent-20261125-03/`。这表示该单元没有增加所比较的失败，不表示全量通过。
- 运行时环境为 Python 3.12.2，`app.__file__` 指向 A worktree，SQLite 3.43.1。证据列出 U1–U11 状态和未覆盖的 M5 工作；M5 与 Architecture v2 均未完成。
- 本轮 pytest 临时数据从 `D:/codex-temp/user-temp/pytest-of-User/pytest-2026` 搬到 `F:/paralls-verification/thread-a/pytest-scratch-m5-5-f0c9108d`，共 8,176 个文件、937,244,243 bytes。D 源目录目前无普通文件，留有 1,446 个指向 F 盘本轮 scratch 的目录符号链接；没有删除这些链接，也没有触碰 `pytest-2027`。

### H-A-043 | M5-5 FactType scope 缺失拒绝码与全量复验 | 2026-11-25

- 依据正式《03-校验器规则》，`facttype_scope_missing` 与 `facttype_naming_invalid` 是两个独立拒绝码。提交 `3907d4eb45b93cc95d4d5e866b25cd92a5e6f74a` 将省略 scope 的 `fact:credential:link` 和空 scope 的 `fact:credential::link` 分别映射到专用拒绝码。两条测试先红后绿；`test_rule_pack_validator.py` 与 `test_pool_runtime.py` 共 `122 passed, 2 warnings`。
- 使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 和修正路径的 F 盘临时配置重跑冻结及全部登记集：冻结 5 组、1,169 节点；登记 25 组、224 节点；所有组均 `problems=0 improvements=0`。原始批次在 `F:/paralls-verification/thread-a/m5-5-scope-gates-corrected-20261125-3907d4eb/`。
- 修正环境下 full suite 收集 10,654 节点，`10,623 passed, 27 failed, 2 skipped, 2 xfailed`，退出码 1。24 个失败节点、阶段和错误类型与 `f0c9108d` 全量结果一致；新增的两个 `test_embodied_interaction_session_runner` 失败均报告外部 `D:\cl-laya` 占用 Port 8000。另有一项 outbox hard-kill recovery 的 `PermissionError` 在从 worktree 根目录单测重跑后 `1 passed`。全量原始输出为 `F:/paralls-verification/thread-a/m5-5-scope-full-corrected-20261125-3907d4eb/`，单测重跑为 `F:/paralls-verification/thread-a/m5-5-outbox-recheck-20261125-3907d4eb/pytest.log`。full suite 仍未通过，不能记作全量通过。
- 初始尝试将 Windows 反斜杠路径写入 `PYTEST_ADDOPTS`，pytest 将反斜杠按转义解析，使临时目录错误地进入 `backend` 并产生 48 项失败。该轮明确作废，两个本轮临时树已移到 `F:/paralls-verification/thread-a/pytest-scratch-m5-5-scope-full-3907d4eb-misparsed` 与 `pytest-scratch-m5-5-scope-gates-3907d4eb-misparsed`。之后统一在 `PYTEST_ADDOPTS` 使用正斜杠，并从 A worktree 根启动测试。
- M5-5 的这两条拒绝规则已实现并有回归，但其它 Validator 规则、M5-3/M5-4 及 Architecture v2 总体验收仍未完成。

### H-A-044 | M5-5 FactType primitive 缺失拒绝码与全量复验 | 2026-11-25

- 提交 `a5823c4b08265954ebdf0f7bc03b95864b9cbd1e` 让缺少 `primitive` 的 FactType 通过 pack shape 检查到 `FactTypeRegistry.compile`，由编译器发出 `primitive_missing`。不支持的非空原语仍在 shape 层拒绝。回归测试先红后绿，Validator、Pool 与 FactType 定向共 `126 passed`。
- 冻结 5 组选集 1,169 节点及登记 25 组选集 225 节点均 `problems=0 improvements=0`。新增 M5-5 登记选择现有 4 个回归节点，`selected=4 problems=0 improvements=0`。
- 清理继承的 `GIT_CONFIG_*` 后全量 backend suite 为 `10,647 passed, 4 failed, 2 skipped, 2 xfailed`，退出码 1。四个失败节点是 calibration budget、Task45 Godot probe、population cold-ready 和 Task8 Godot probe。在父提交 `735e283f` 上同样四项失败。首次未清理环境的尝试另有一个 population recovery 子进程受空 `GIT_CONFIG_VALUE_0` 影响；清理该环境后该节点在父提交与当前代码均通过。全量结果不是通过。
- 环境为 Python 3.12.2、pytest 9.1.1、SQLite 3.43.1，`app.__file__` 指向 A worktree。原始验证输出位于 `F:/paralls-verification/thread-a/m5-5-primitive-focused-clean-6bc5e6dd5fb8444aad830cba322c14a7/`、`m5-5-primitive-gates-de033677e0964158a3a151394aa1ddb6/`、`m5-5-primitive-regression-exact-6ae3c9e3fc734133aa7b808f4d9d8368/`、`m5-5-primitive-full-clean-69d67f5380614bcba373828e38ea4c2d/`。
- 此提交只完成 M5-5 的一项拒绝规则。其它 Validator 规则、M5-3/M5-4 和 Architecture v2 总体验收仍未完成。

### H-A-045 | M5-5 pack_defines_primitive 与全量复验 | 2026-11-25

- 提交 `553c35bd139fa6bf4dd0b0d2e7adea046931b626` 在 `pack.yaml` 顶层或 `contents` 区段出现 `primitives` 时发出专用 `pack_defines_primitive`，不再静默接受或降为通用 schema 错误。TDD 两个红例在父提交 `a5823c4b` 复现。实现后 Validator、Pool 与 FactType 定向 `128 passed`。
- 冻结五组选集共 1,169 节点、全部登记 25 组选集共 227 节点均 `problems=0 improvements=0`。M5-5 自有回归选集目前 6 节点，`selected=6 problems=0 improvements=0`。
- 清洁环境 backend 全量为 `10,648 passed, 5 failed, 2 skipped, 2 xfailed`，退出码 1。四个失败在父提交 `a5823c4b` 复现。第五个 `test_original_owner_provider_pending_survives_hard_kill_without_reingest[character]` 在父提交及当前提交的定向重跑均通过，记录为单次全量失败，不能由此宣称全量通过。
- 环境 Python 3.12.2、pytest 9.1.1、SQLite 3.43.1，`app.__file__` 在 A worktree；验证输出保留于 `F:/paralls-verification/thread-a/m5-5-pack-defines-primitive-red-repro-20261125-confirmed.log`、`m5-5-pack-defines-primitive-focused-clean-dd5abc0da5b04e629ae45aeb27904ea2/`、`m5-5-pack-defines-primitive-selection-d089cad043ff490baa822cf2a2a152d3/`、`m5-5-pack-defines-primitive-gates-d49ba160907842178acef60d67841bbc/`、`m5-5-pack-defines-primitive-full-46dda022c3cc4a9486bc221b28103e0e/`、`m5-5-pack-defines-primitive-parent-failures-20261125.log` 和 `m5-5-pack-defines-primitive-current-failure-recheck-20261125.log`。
- 本提交只覆盖规则包不得定义原语这一项规则。其余 Validator 目录、M5-3/M5-4 和 Architecture v2 总体验收仍未完成。

### H-A-046 | M5-5 primitive_unknown 专用诊断与全量复验 | 2026-11-25

- 提交 `888ec615d9ac87480905ae661fbf51d2931a5670` 让规则包 loader 将六种已登记原语之外的值归为 `primitive_unknown`。这是注册期校验，不改变已持久事实或运行时。已知但尚未实现的 Bond、Holdings、Process、Place 与六种之外的未知值区分；当前 FactType 编译仍只支持 Machine 与 Pool。
- 未知原语回归先红后绿。FactType、RulePack Validator 和 Pool 定向共 `129 passed`。冻结五组选集 1,169 节点及登记 25 组选集 228 节点均 `problems=0 improvements=0`。M5-5 七节点回归选择 `selected=7 problems=0 improvements=0`。
- 清洁环境 backend 全量 `10,650 passed, 4 failed, 2 skipped, 2 xfailed`，退出码 1。四个失败均为前几轮确认的 baseline/environment failures：calibration budget assertion、Task45 Godot probe、population cold-ready report、Task8 Godot probe；同四项已在父提交 `a5823c4b` 的 M5-5 failure comparison 中复现。此处不宣称全量通过。
- 环境 Python 3.12.2、pytest 9.1.1、SQLite 3.43.1，`app.__file__` 位于 A worktree；原始验证输出在 `F:/paralls-verification/thread-a/m5-5-primitive-unknown-red-20261125/`、`m5-5-primitive-unknown-focused-9178ee71d16d453e89a72eacbbb20295/`、`m5-5-primitive-unknown-selection-8283035f75c54a5a918f5817b2ef1479/`、`m5-5-primitive-unknown-gates-53116699456140fb923dcd3f56c1664e/`、`m5-5-primitive-unknown-full-9bd3859f809244019c3c8b23ed37cccf/`。
- 该提交只完成 `primitive_unknown` 诊断。其余 Validator 规则、Bond/Holdings/Process/Place 编译与 M5-3/M5-4、Architecture v2 总体验收仍未完成。

### H-A-047 | FactType primitive 登记集合收敛 | 2026-11-25

- 提交 `cbee0c6cf8c436ff7fbfa00373c655b3131d2ed3` 将六个 primitive ID 放到 `fact_type_registry.py` 的 `REGISTERED_FACT_TYPE_PRIMITIVES`，规则包 shape validator 引用同一集合，删除重复硬编码。这是行为保持的维护提交。
- 定向 FactType、Validator、Pool 测试 `129 passed`。冻结 1,169 节点和登记 25 组选集 228 节点均 `problems=0 improvements=0`。复用紧邻提交的清洁全量 `10,650 passed, 4 failed, 2 skipped, 2 xfailed`，不重复长测；本维护提交没有单独全量结果。
- 环境 Python 3.12.2、pytest 9.1.1、SQLite 3.43.1，`app.__file__` 在 A worktree。原始输出为 `F:/paralls-verification/thread-a/m5-5-primitive-registry-focused-f584e2521bbd40209ee6f0ae4c6d0431/pytest.log` 与 `m5-5-primitive-registry-gates-bb88817fca714eb29b09c96e134a253d/gate-run.log`。
### H-A-048 | primitive_count_exceeded 结构性保证 | 2026-11-25

- M5-5 回归测试提交 1fb14ba45df0ebd3f9ff9448de9d754b40122c40 固定 REGISTERED_FACT_TYPE_PRIMITIVES 恰为六项。结合包不能定义原语且运行态 registry 不可变，primitive_count_exceeded 由结构性约束覆盖；它不是可由包输入触发的动态拒绝路径。
- 定向 FactType/RulePack Validator 111 passed, 2 warnings。冻结五组选集 1,169 节点与全部登记 25 组选集 229 节点，各组均 problems=0 improvements=0。M5-5 自有选择集为 8 个节点。原始 gate 日志在 F:/paralls-verification/thread-a/m5-5-primitive-count-gates-74182d4414634f6cb3dc6e0020cba46e/gate-run.log。
- 当前提交只新增测试。未在 1fb14ba4 重跑全量；最近前序全量仍为 10,650 passed, 4 failed, 2 skipped, 2 xfailed、退出 1，不视作当前提交全量验证。Python 3.12.2、pytest 9.1.1、SQLite 3.43.1；app.__file__ 指向 A worktree。
- 验证命令的三组 pytest 临时目录共 2,105,631 bytes，已移至上述 F 盘 pytest-temp/。D 盘只保留 pytest 管理的空目录及指向 F 盘副本的链接。本条对应的证据和选择集更新在 M5-5 evidence 与 m5-5-facttype-refold.json。

### H-A-049 | FactType ID naming limits and full-suite parent comparison | 2026-11-25

- Commit `3a0e35b6bf9d02ce7f34e3a9e43010946c49005f` enforces the formal FactType domain, name, and total-ID length constraints in `fact_type_registry.py`. Six malformed identifier regressions were added. Focused Validator tests: `117 passed, 2 warnings`. Frozen selections: 1,169 nodes. Registered selections: 25 manifests, 235 nodes. All selection comparisons returned `problems=0 improvements=0`.
- Exact-commit backend suite: `10,637 passed, 24 failed, 2 skipped, 2 xfailed`, exit 1. Parent `aa1f2507`: `10,631 passed, 24 failed, 2 skipped, 2 xfailed`, exit 1. Twenty-three failures matched by node, phase, and error data. The sole swapped failures were `test_recovery_owner_probe_measures_original_startup_before_full_oracle` on the current full run and `test_original_owner_outbox_recovers_after_hard_kill[domain]` on the parent full run; both tests passed when rerun alone at both commits. No persistent new failure was observed, and neither full-suite run is green.
- Runtime checks used Python 3.12.2, pytest 9.1.1, SQLite 3.43.1, and worktree-local `PYTHONPATH`; `app.__file__` resolved inside each A verification worktree. Raw logs and result manifests are referenced in `docs/verification/m5-5-facttype-refold-20261125.md` and retained under `F:/paralls-verification/thread-a/`.
- Remaining M5-5 gap: formal examples use schema references such as `pool@v1` and `machine@v1`, while the runtime registry is keyed by event type and version and the existing Credential pack uses a legacy symbolic reference. The validator has no registered `event_schema_ref` namespace or explicit alias-to-registration contract. Do not infer a mapping from primitive names or event types; resolve this as a separate schema-registry unit. This does not block independent M5-5 work.

### H-A-050 | FactType `process_kind` registration rejection | 2026-11-25

- Commit `d02e8c736a9b9f9e36e661d65f96f046fe89371f` adds `facttype_process_kind_invalid` when a non-Process FactType declares `process_kind`. A TDD regression first failed because the pack loaded without rejection. Focused FactType/Validator tests: `118 passed, 2 warnings`; frozen selections: 1,169 nodes; registered selections: 25 manifests, 236 nodes; all selections returned zero problems and improvements.
- Exact backend full suite: `10,639 passed, 23 failed, 2 skipped, 2 xfailed`, exit 1. Against parent `3a0e35b6`, all 23 failures match by node, phase and error data. The parent's one additional intermittent failure passed at the current commit. The new regression passed in the full suite. Full result remains non-green.
- Environment: Python 3.12.2, pytest 9.1.1, SQLite 3.43.1, with `app.__file__` in the A worktree. Detailed results and F-drive raw outputs are in `docs/verification/m5-5-facttype-refold-20261125.md`.
- This is a Validator rule only. It does not implement Process primitive runtime, `event_schema_ref` resolution, or broader M5/Architecture v2 requirements.

### H-A-051 | Owner-ordered FactType resolution follow-up | 2026-11-25

- Commit `64421f00a6049a4598d642a1a0736dd409db7cf9` changes topological ready-node ordering to `(owner_ref, fact_type_id)`, matching the formal resolution-order contract. Corrected regression coverage distinguishes Owner ordering from FactType ID ordering.
- Focused FactType, Validator and Information-reader tests: `136 passed, 6 warnings`. Registered selections: 25 manifests, 237 nodes, zero problems/improvements. Frozen ownership, modifier, equipment and inventory selections: 179 nodes, zero differences.
- Frozen shared-replay remains incomplete after 400 batch nodes and five isolated nodes returned zero differences. The sixth isolated websocket-session probe exceeded 12 minutes without a result and was interrupted. Full backend suite was interrupted around 31% after 53 minutes with no final summary, JUnit or exit code. Neither run is a pass.
- Detailed evidence and raw-output paths are in `docs/verification/m5-5-facttype-refold-20261125.md`; the M5-5 selection manifest points at the exact commit. Python 3.12.2 and SQLite 3.43.1 were used, with `app.__file__` in the A worktree. Only this run's two pytest temporary directories were moved from D to `F:/paralls-verification/thread-a/pytest-temp-recovery-20261125-01/`.
- M5-5 remains in progress. This change does not implement Process support, `event_schema_ref` resolution, remaining package lifecycle requirements, or Architecture v2 completion.

### H-A-052 | Exact M5-5 selection rerun | 2026-11-25

- Re-ran the 16-node M5-5 selection at implementation commit `64421f00a6049a4598d642a1a0736dd409db7cf9` after recording the unit evidence. Result: `selected=16 problems=0 improvements=0`. The import check resolved `app.__file__` to the A worktree backend. Raw output is under `F:/paralls-verification/thread-a/m5-5-owner-order-exact-selection-20261125-01/`.

### H-A-053 | Local M6-5 Gate profile configured run | 2026-11-25

- Per the project lead's accepted recommendation, the A worktree root `.env` now configures `gate-03` with three 0–100 durability layers, initial values 100, integrity breach enter/reset thresholds 40/45, and battering-ram impact delta -20. The file is Git-ignored and was not committed or distributed as a production deployment configuration.
- With Python 3.12.2 and `app.__file__` in the A worktree, the configured smoke processed 14 signed and revision-pinned Gate impacts, emitted one breach-enter event at integrity 20, depleted door and latch durability, and emitted no Place facts. This preserves the separate Presence decision path.
- Focused tests: `184 passed, 6 warnings`. Exact M6-5 selection: `selected=21 problems=0 improvements=0`. Full backend suite, shared-replay, production deployment and real Unreal transport were not rerun. Raw evidence paths are recorded in `docs/verification/m6-5-impact-gate-layered-execution-20261124.md`.

### H-A-054 | M5-5 Resolver rejection regression coverage | 2026-11-25

- Test-only commit `964cc5e4f3d58093deae61ab9de7993da1c61f50` adds witnesses for `resolver_writes_undeclared` when a layer output is absent from the model write set, and `resolver_missing_determinism` when randomness is not fixed to `none`.
- Focused FactType registry/rejection tests: `12 passed, 2 warnings`. Exact M5-5 selection: `selected=18 problems=0 improvements=0`. The `m5-5-facttype-refold.json` manifest records the two nodes at the exact commit.
- No runtime behavior changed. Full backend suite and shared-replay were not run for this test-only commit. Evidence is in `docs/verification/m5-5-facttype-refold-20261125.md`.


### H-A-055 | M6-5 configured Gate→Presence runtime closure | 2026-11-25

- 使用 A worktree 本地 `.env` 的 `gate-03` profile，Python 3.12.2 / SQLite 3.43.1 / A worktree `app.__file__`。14 次独立签名 Gate impacts 产生一个 breach-enter；随后对 impact 14 提交独立签名 Presence assessment。实际输出为 integrity `20`、Place commit `1`、passability `passable`、`impact_gate` obligation `settled`。损伤未回滚。
- 原始输出 `F:/paralls-verification/thread-a/m6-5-gate-presence-obligation-20261125-01/runtime.log`。这补齐本地 Gate→Presence→obligation 运行链，不构成生产部署、UE 实机传输或完整 siege playthrough 证据；M6-5 仍进行中。

### H-A-056 | M1-2 Holdings additive event contract ruling | 2026-11-25

- 为解除 H-A-006 中缺少 release/settlement 与 reservation-transfer 关联的机制阻塞，本轮按项目负责人此前授予的“线 A 全权授权”采用最小追加合同，不修改 Architecture v2 文档仓库。
- v1 正式事件 `lot_created`、`reserved`、`transferred`、`consumed`、`split`、`merged`、`lost` 保留类型名与既有字段。Projector 读取正式 v1 字段；`lot_created.quality` 可选但仅校验格式，质量仍由 Pool 管理。
- 为使 H2 可验证，新增首版事件 `reservation_released`、`reservation_settled`、`reservation_transferred`。后者将活动 reservation_ref 从源 lot 移至目标 lot，并与转移一同提交；新事件不改变既有 v1 事件语义。
- 投影定义 `lot.quantity` 为未预留可用量，reservation 单列；`total_quantity = available + reserved`。当前 transfer 是同一 FactType stream 内即时转移，`in_transit` 固定为零且不声称覆盖异步运输。capacity 按该 FactType stream 的可用量与预留量总和校验。拆分/合并要求没有活动 reservation；合并要求单位、规格兼容且容器一致。
- 在代码、测试、脚本中枚举 `gameplay.holdings.*` 的读取方，只有本轮 Holdings runtime/schema 与对应测试；未发现既有生产消费者或历史 Holdings 写入方。正式 v1 payload 的投影重建由 `test_formal_v1_holdings_events_rebuild_with_quality_kept_out_of_quantity` 验证。
- 当前定向验证已通过 58 项相关测试与 14 项 FactType/Validator 测试。M1-2 仍未完成： checkpoint 恢复、完整聚合/Resolver、完整 R1/R2/R3、U1–U11、冻结选集、所有登记选集及全量验证待完成。不得据此宣称 Holdings 或 v2 已完成。

### H-A-057 | M1-2 checkpoint 回放增量与验证状态 | 2026-11-25

- `HoldingsProjector.rebuild` 增加 `checkpoint_at`，按既有 `OwnershipProjector` 的全局序号边界合同先重建前缀，再从投影状态继续回放后缀。投影保留关闭 lot 引用，避免 checkpoint 后丢失 split/merge 生命周期状态。新增 checkpoint 后缀等价、关闭 lot 保留和负边界拒绝测试。
- `HoldingsProjection.sum_by_item` 汇总多 lot 的 available/reserved/total quantity，并附带 item definition 的 unit/spec，保持不同物料各自聚合。依据正式聚合规格，这是 `sum` 型守恒总量，**不是**不守恒的 `distribution` refold。固定向量覆盖同物料多 lot 与不同 unit/spec 的隔离。
- 当前 Holdings 与 FactType 定向测试为 22 passed、2 warnings，Python 3.12.2 / SQLite 3.43.1，`app.__file__` 位于 A worktree。完整命令和逐项证据见 `docs/verification/m1-2-holdings-runtime-20261125.md`。
- 新增 22 节点选集 `docs/verification/selection/m1-2-holdings.json` 并对当前工作区运行冻结比较器，原始结果 `selected=22 problems=0 improvements=0`。
- 19 个非 shared-replay 登记选择集共 304 项通过。shared-replay 前 10 批共 400 项通过，第 11 批停在既有 `test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]`，没有最终结果或退出码；该测试单独复跑也停在该用例后被本线程中断。完整 shared-replay 选择集和全量未验证。
- 此实现是事件流边界的 checkpoint 重建，不定义或存储持久化快照格式。Resolver 消费接线及 U1–U11 证据仍待核对，M1-2 继续进行中。

### H-A-058 | M1-2 shared-replay 验证恢复 | 2026-11-25

- 更正 H-A-057 的 shared-replay 未完成状态：在同一未提交工作区重新运行 frozen ownership/modifier/equipment/inventory、M1-2 Holdings 和 shared-replay selections，共 1,191 节点，均 `problems=0 improvements=0`。完整 990 节点 shared-replay 本次通过。
- Windows PowerShell 空闲端口 listener 查询在该环境下未返回。验证目录内临时 shim 仅响应 `Get-NetTCPConnection -LocalPort 8000 -State Listen` 并报告当时已由 `netstat -ano -p tcp` 确认的空闲状态；没有修改仓库 Harness 或测试代码。此前一次 full selection 运行中本线程自己的临时 backend 占用了端口并导致两节点失败，停止后单测复跑 2 passed，随后完整选择集通过。
- 全量 backend suite 未运行。生产 Resolver 消费、持久化 checkpoint 编码及 U1–U11 其余未完成项仍未完成，M1-2 继续进行中。

### H-A-059 | M1-2 FactType/规则包增补与 G5 阻塞 | 2026-11-25

- 在 A worktree 9f565d69c446ba11a752cdce6c7964d0eda6b775 的未提交工作区中，rule_pack_validator.py 改为读取 REGISTERED_FACT_TYPE_PRIMITIVES，避免新 primitive 只被 FactType 编译器接受、却被规则包入口拒绝。新增 holdings 规则包加载测试，并将 M1-2 登记选集从 22 项扩至 24 项。
- 复核发现原有缺失事件重试测试假设 replay_duplicate 会读取每个 committed_event_id 对应事件。实际共享 helper 只读取幂等记录和持久化 receipt，未调用 get_event。测试改为验证 helper 已声明的“幂等记录存在但结果 receipt 缺失”拒绝路径，未更改生产重试行为。
- 定向测试 24 passed、2 warnings，原始日志 F:/paralls-verification/thread-a/m1-2-holdings-final-20261125-04/pytest.log。M1-2 选集 selected=24 problems=0 improvements=0，M5-5 FactType 选集 selected=18 problems=0 improvements=0。
- G5 首次尝试在 frozen shared-replay 第 11 批停于 test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]。此前四组选集 equipment 87、inventory 56、modifier 12、ownership 24 均零差异，shared-replay 批次 0–9 共 400 项完成且通过。第 11 批无最终结果文件，日志显示该节点之前 5 项通过后停住。
- 第二次在临时目录 F:/paralls-verification/thread-a/m1-2-holdings-gates-20261125-02/ 重跑，使用只响应 8000 端口查询的 powershell.cmd 后仍停在同一节点。直接运行 powershell.exe -NoProfile -NonInteractive 查询命令 10 秒无输出后中断。紧邻重跑前 netstat -ano -p tcp 没有 LISTEN 记录。shim 无法替代 Python subprocess 启动的 PowerShell 进程。没有修改 Harness 源码，没有终止其他进程。
- G5 冻结五组选集共 1,169 节点未完成，26 组已登记选择集未启动，全量 backend suite 未运行。完整记录在 docs/verification/m1-2-holdings-runtime-20261125.md。连续两次门禁运行停在同一环境检查，M1-2 依 AUTONOMY §二转为阻塞。
- 正式 Owner 定义表将 Inventory/Resource 列为 stewarded。代码中尚无 Inventory Owner 声明或 Resolver 消费者。M1-2 的 Owner 声明、Resolver 消费接线、读取主体分类与其余 U1–U11 状态未改变。

### H-A-060 | M1-2 G5 冻结选集恢复 | 2026-11-25

- 更正 H-A-059 的 G5 阻塞：在未提交 M1-2 工作区重新运行 ownership 24、inventory 56、equipment 87、modifier 12 与 shared-replay 990 节点，全部 `problems=0 improvements=0`。shared-replay 的第 11 批（包含此前卡住的 `test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]`）40 项通过。
- 原因是 PowerShell 子进程在此环境中连最小退出命令也不返回。运行前由 `netstat -ano -p tcp` 确认 8000 没有 listener，运行后也没有 listener。本轮临时将 Python 3.12.2 可执行文件放在 F 盘验证目录并命名为 `powershell.exe`，使该空闲端口查询返回空 stdout。这个替身没有验证“端口已被其他进程占用”时的读取路径；未修改仓库测试或 Harness 源码，也未终止其他进程。准确命令摘要与原始 batch 输出位于 `F:/paralls-verification/thread-a/m1-2-holdings-g5-resume-20261125-03/`。
- M1-2 的 G5 冻结选集门禁已恢复，账本回到 `进行中`。26 组登记选择集、全量 backend suite、Inventory Owner 声明、生产 Resolver 消费与 U1–U11 其余证据仍未完成。

### H-A-061 | M1-2 Inventory 生产接线共同边界 | 2026-11-25

- 正式承接映射要求 `inventory_runtime.py` 保留为 Inventory Owner 领域规则层，其 FactType 声明指向 Holdings 与 Pool。当前旧 Inventory 命令消费仍直接调用该 runtime；A 侧 Holdings 原语虽能独立写入/重建，尚未接管该生产调用链。
- `docs/v2-coordination/BOUNDARIES.md` 将 `inventory_runtime.py` 列为 A/B 共同边界，禁止线程 A 单方面修改。将旧命令切换到 Holdings/Pool 会改变该边界文件及相关生产消费者，不能以新增并行 Inventory writer 代替，因为那会留下两套数量事实源。
- M1-2 已完成原语和 G5 冻结选择集验证，生产迁移暂标阻塞。后续需由共同边界负责人决定接线归属与调用面，再完成 Owner 声明、Resolver 消费及完整 U1–U11 证据。未修改 `inventory_runtime.py`、外部文档仓库或 `integration`。

### H-A-062 | M5-5 event_schema_ref 注册解析增量 | 2026-11-25

- 当前未提交工作区实现了显式 `event_schema_ref` 的生产注册解析。支持 `pool@v1`、`gameplay.pool@1`、`holdings@v1`、`gameplay.holdings@1`、`machine@v1`、Information 报告与 reaction 两个事件引用，并保留 `credential_link_legacy_v1` 历史兼容符号。未注册引用由 RulePack Validator 返回 `facttype_schema_unknown`。
- Holdings 规则包已加入 `holdings@v1` 引用，新增未知 schema 拒绝和注册加载回归。定向 Validator/Information/Holdings 测试 `130 passed, 6 warnings`。M5-5 18 节点和 M1-2 24 节点选集，以及 ownership 24、modifier 12、equipment 87、inventory 56 冻结选集均 `problems=0 improvements=0`。
- shared-replay 在 websocket-session 批次的 backend 启动路径停住，没有最终结果文件，不能记为通过。全量 backend suite 未运行。验证原始输出位于 `F:/paralls-verification/thread-a/m5-5-event-schema-ref-20261125-02/`。
- 本增量不改变持久事件 payload，不移除 Credential 历史符号，也不接管 `inventory_runtime.py`。M1-2 生产迁移仍受 H-A-061 的共同边界阻塞。生产 Gate 数值仍未配置到生产环境，本地 `.env` 仅为 A worktree 演示配置。

### H-A-063 | M5-5 event_schema_ref follow-up verification | 2026-11-25

- 提交 `76a2c155` 记录了 `16ad9b9c` 的独立回归验证，未混入 M1-2 工作区文件。Validator、Information production wiring、Holdings FactType registry 和 Credential schema compatibility 定向测试为 `138 passed, 6 warnings`。
- 原始输出位于 `F:/paralls-verification/thread-a/m5-5-event-schema-ref-20261125-03/pytest.log`，证据文件为 `docs/verification/m5-5-event-schema-ref-followup-20261125.md`。本轮未运行全量 backend suite，也未重跑冻结选择集。
- M5-5 仍有 package lifecycle、生产注册和 M5-3/M5-4 未完成项。M1-2 仍因共同 `inventory_runtime.py` 边界阻塞。生产 Gate 数值仍未配置，不能将本地 `.env` 视为生产部署。
### H-A-064 | M5-5 verification resume at `e1de1090` | 2026-11-25

- Revalidated the committed `event_schema_ref` increment at exact A tip `e1de1090f3070b3dcdb073e86423ae0af00bc3a7`. Focused RulePack Validator, Information production, Holdings registry, and Credential schema tests: `138 passed, 6 warnings`.
- Frozen M5-5 18, ownership 24, modifier 12, equipment 87 and inventory 56 selections, plus registered M1-2 Holdings 24 selection, each returned `problems=0 improvements=0`.
- Frozen shared-replay did not complete. Batches 0–9 passed. Batch 10 reached collection/environment metadata but produced no test log or results because the pre-test backend listener check stalled at PowerShell `Get-NetTCPConnection`. A direct listener query also failed to return. The runner was interrupted, with no unrelated process terminated. This is incomplete evidence, not a pass.
- Environment recorded Python 3.12.2, pytest 9.1.1, A worktree `PYTHONPATH`, backend as pytest rootdir, and no source/worktree changes. Earlier A evidence records SQLite 3.43.1; it was not independently queried during this rerun. `TEMP/TMP` resolved under D, so pytest temporary data from this run may remain in the shared D temp root. No move was attempted because that root contains concurrent processes' data. Raw retained outputs: `F:/paralls-verification/thread-a/m5-5-resume-20261125-01/`.
- M5-5 remains in progress. Full suite was not run. Remaining items include `temporal_effects`, production command registration, package-version write boundary and M5-3/M5-4. M1-2 production consumption remains blocked by the shared `inventory_runtime.py` boundary. Detailed results are recorded in `docs/verification/m5-5-facttype-refold-20261125.md`.
- Formal-source audit of `temporal_effects`: the migration plan requires validation and rejection codes, while the package format only names a directory and two example IDs (`bleeding`, `burning`). The formal validator catalog contains no temporal-effect schema or diagnostics. No implementation or consumer was found under A `backend/app`, tests, or packs. Required input is the item field schema, reference namespace, validity rules, rejection codes, and intended consumer. Do not infer these from the non-normative combat analysis document. The precise gap is in the M5-5 verification evidence.

### H-A-065 | M5-5 shared-replay selection recovery | 2026-11-25

- Re-ran the frozen shared-replay selection using the existing F-drive Python executable as a temporary `powershell.exe` name mapping for the harness listener query. `netstat -ano -p tcp` showed no LISTENING socket on port 8000 immediately before the run. The selection manifest contains no other tests that invoke PowerShell.
- `TEMP`, `TMP`, `PYTEST_ADDOPTS=--basetemp=...`, `PYTHONPATH`, and `PATH` were set for this process only. Pytest temp data and raw outputs were directed to `F:/paralls-verification/thread-a/m5-5-resume-20261125-01/`.
- Result: `selected=990 problems=0 improvements=0`, all 25 serial batches completed. This supersedes the incomplete shared-replay attempt recorded under H-A-064. It does not establish full backend suite success.
- The shim only maps the exact runner-side listener query to an empty output after the independent port check; no repository Harness code or user process was changed or terminated.
- Correction: pytest's option parser treated backslashes in `PYTEST_ADDOPTS=--basetemp=F:\...` as escapes and created `backend/paralls-verificationthread-am5-5-resume-20261125-01pytest-temp-shared/`. Confirmed 119 entries (12,606,316 bytes), this exact run-owned folder was relocated to `F:/paralls-verification/thread-a/m5-5-resume-20261125-01/pytest-temp-shared-recovered/`; `backend/` no longer contains it. Pytest `current` convenience symlinks may retain the original absolute targets. Use forward slashes in this option. `TEMP`/`TMP` were already set to F; the misparsed option overrode them for pytest's base temp.

### H-A-066 | M5-5 Resolver determinism policy | 2026-11-25

- Commit `14f4fbd70579ab902665faefcdde417638c242d3` aligns FactType registry validation with the Resolver contract. It accepts `float64` and seeded randomness only with `world_tick` or `command_id`; missing or unsupported seed sources remain rejected.
- The focused Validator, Information, Holdings and Credential/Resolver tests returned `150 passed, 6 warnings`. The M5-5 22-node selection, M1-2 Holdings 24-node selection and frozen ownership/modifier/equipment/inventory selections (24/12/87/56) returned zero problems and improvements.
- Python 3.12.2 and pytest 9.1.1 were used. `app.__file__` resolved inside the A worktree. Pytest temporary paths and retained output were directed to the unique F-drive run directory. The interpreter itself remains at its existing D-drive location. SQLite was not queried independently. Full backend suite and shared-replay were not rerun for this increment; the latest shared-replay result remains H-A-065.
- M5-5 remains in progress. `temporal_effects`, production command registration, package-version write boundary and M5-3 remain open. M5-4's loader-level runtime guard is implemented and tested, while production load wiring remains absent. Production Gate values remain unconfigured; the ignored A worktree `.env` is only a local demo profile. Evidence is in `docs/verification/m5-5-facttype-refold-20261125.md` and raw output is under `F:/paralls-verification/thread-a/m5-5-resolver-policy-20261125-02/`.

### H-A-067 | M5-3 package migration ownership and replay boundary | 2026-11-25

- The formal migration event specifies `from`, `to`, `migration_ref`, and `affected_fact_types`, with replay using the old package before the event and the new package after it. The codebase has no `pack.migrated` producer or consumer, and application code has no production call to `load_pack`.
- `LoadedPack` retains package/version/hash pins and the loader resolves explicit parent paths. The production package-version archive and event-stream initial package pin are not implemented. The migration event changes replay interpretation, so its authority needs a defined owner.
- The registered gameplay Owner list contains no RuleSet/Package Owner. Per the A boundary rule, A will not add an Owner or assign this event to an existing domain without classification. Recommended handling is an L4 platform control-plane lifecycle event, outside gameplay FactTypes, with an explicit platform migration authority and replay pin resolver. Awaiting project lead decision. M5-3 remains blocked.
- M5-4 is implemented at loader level. `running=True` returns `pack_runtime_reload_forbidden`, and a regression assertion exists in `test_rule_pack_validator.py`. No production code calls `load_pack`, so production lifecycle enforcement remains unverified.

### H-A-068 | M5-3 platform control event approval and implementation | 2026-11-26

- The project lead approved treating `pack.migrated` as an L4 platform control-plane lifecycle event, with no new gameplay Owner. This resolves the authority classification raised in H-A-067.
- A implemented the `pack.migrated@1` schema registration, immutable archive lookup requiring trusted content-hash pins, one-world migration authority, duplicate replay before active-source validation, zero-write source/revision/archive rejection, and replay by global sequence. The event stays outside gameplay FactType discovery and is written with `authority_only` visibility through the existing event store API.
- Tests cover normal and durable commits, duplicate retry after reopening, changed duplicate rejection, stale source pins, revision conflicts, missing archive identities, changed archive hashes, malformed history, and package resolution before/at/after the migration sequence.
- Implementation commit is `aa8711683068ae220c3602e89f3da0a871f7f284`. Final targeted results and the M5-3/Ownership/shared-replay selections (16/24/990 nodes) are recorded in `docs/verification/m5-3-package-migration-20261126.md`; raw output is under `F:\paralls-verification\thread-a\m5-3-package-migration-20261126-final\`.
- The production archive bootstrap must provide the trusted immutable hash manifest. No production v2 `load_pack` consumer exists, so production bootstrap and startup wiring remain deferred and are not claimed as verified. The backend full suite was not run for this unit.

### H-A-069 | M5-3 trusted archive bootstrap API | 2026-11-26

- Commit `2a5d66402aaf566bb8414ec61d51aa5cb5999b45` adds `load_package_archive`. Callers provide explicit `PackageRef` to directory mappings and a trusted `PackageRef` to content-hash mapping. The loader resolves parent directories, validates loaded identities, and `PackageArchive` rejects missing or mismatched pins.
- Focused package migration, schema, and rule-pack validator tests returned 148 passed. M5-3 selection (20 nodes) and Ownership (24 nodes) reported zero problems and improvements.
- The shared-replay selection did not complete. Ten 40-node batches passed, then the next batch stalled at `test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]` without log progress for over ten minutes. The comparator was interrupted and produced no aggregate result. Cause remains unclassified. No unidentified process was terminated. The full backend suite was not run.
- This API does not parse or authenticate a deployment manifest and does not settle cross-language canonical serialization. The caller must supply trusted pins from a deployment-controlled source. No production v2 package consumer or startup wiring exists. Production Gate values remain unconfigured; `integration` was not modified.

### H-A-070 | M5-3 shared-replay verification resumed | 2026-11-26

- Revalidated current A code state `24b369c0`; the M5-3 runtime source is unchanged from `2a5d6640`. Frozen shared-replay completed with `selected=990 problems=0 improvements=0`, superseding the incomplete comparison in H-A-069.
- Root cause of the earlier stall was the runner's PowerShell `Get-NetTCPConnection` listener query hanging in `subprocess.communicate()`. A fresh `netstat -ano -p tcp` check showed port 8000 unbound before rerun. A temporary F-drive `powershell.exe` name shim was applied only to that lookup; no external process was stopped.
- Python `3.12.2`, SQLite `3.43.1`, A worktree import path verified. Raw output: `F:/paralls-verification/thread-a/m5-3-shared-replay-complete-20261126-01/shared-replay/`. Full backend suite remains unrun. Deployment manifest loading and package startup wiring remain open.

### H-A-071 | M6-5 tracked Gate profile template | 2026-11-26

- Commit `24b369c0` adds the exercised `gate-03` profile to tracked `.env.example`. Its JSON parsed through `FacilityGateProfileSettings`; focused config and M6-5 runtime tests returned 52 passed, 6 warnings.
- This provides version-controlled deployment input, not evidence that a production server has loaded it. No deployment target or server manifest exists in this repository. Raw output: `F:/paralls-verification/thread-a/m6-5-gate-profile-template-20261126-02/pytest.log`.

### H-A-072 | M6-5 versioned Gate profile input contract | 2026-11-26

- Commit `d693686b` adds a schema-versioned `FacilityGateProfileSettings` contract. Missing version remains compatible as v1; unsupported versions, unknown fields, non-finite or float/bool decimal inputs, invalid thresholds, non-negative impact deltas, and invalid layered bounds reject.
- The tracked `.env.example` values are marked demonstration-only. Production Gate values remain unset per H-A-039; no deployment target, production config, or `integration` change was made.
- Python `3.12.2`, SQLite `3.43.1`, the A worktree `app.__file__`, and F-drive temp paths were verified. Focused tests returned `71 passed, 6 warnings`; the registered profile contract selection returned `selected=19 problems=0 improvements=0`. P-1 staged-line credential-pattern scan reported zero hits.
- The backend full-suite attempt reached approximately 31% after about 40 minutes and was interrupted. A `pytest -x` probe identified the first failure as `test_all_22_repaired_budgets_equal_fixed_official_usage`, caused by missing `tokenizers`; the same node failed identically at parent `6d31a831`, confirming it as a baseline environment failure. The second marker from the interrupted run remains unclassified. Raw output is under `F:/paralls-verification/thread-a/m6-5-gate-profile-contract-full-20261126-01/`, `F:/paralls-verification/thread-a/m6-5-profile-first-failure-20261126-01/`, and `F:/paralls-verification/thread-a/m6-5-profile-parent-failure-20261126-01/`; focused evidence is `docs/verification/m6-5-gate-profile-contract-20261126.md`.

### H-A-073 | M6-5 interrupted full-suite failures classified; M5-3 production inputs | 2026-11-26

- The second visible failure in the interrupted M6-5 full suite was node 2308, `test_task45_headless_probe_observes_shared_path_and_contact_contract`. It failed at current `cdf99158` and parent `6d31a831` with matching Godot 4.6.3 `CharacterMotor` parse errors and downstream type-inference errors. Both visible suite failures are now reproduced at the parent. The suite remains incomplete and is not a pass. Evidence and exact outputs are recorded in `docs/verification/m6-5-gate-profile-contract-20261126.md` and `F:/paralls-verification/thread-a/m6-5-full-failure-triage-20261126-01/`.
- M5-3 code has the platform control event and trusted archive API, and frozen shared-replay is verified at 990 nodes. Production manifest loading and startup consumption still lack an upstream contract. Before production wiring can be verified, the deployment/release owner must identify the trusted manifest source and authentication boundary, initial package identities per world/runtime, and the consumer entry point that binds loaded package registries to domain commands and resolvers. Cross-language package hash canonicalization also needs a platform-wide algorithm decision because `load_pack` currently hashes parsed YAML structures with Python `json.dumps`. The formal migration plan specifies the migration event fields and old/new historical interpretation, but does not specify these deployment contracts. No manifest format or production trust source has been invented in this unit.
- Production Gate values remain unconfigured under H-A-039. The tracked `.env.example` profile is for demonstration only.

### H-A-074 | M1-3 Pool production scheduling and M2-1 read-path refresh | 2026-11-26

- Static search at A branch tip `3aa0ea31` found the `PoolAuthorityService.integrate` definition but no production call site. The only pack-authored Pool definitions are the three `county_siege_facility/pool_defs/*.yaml` entries, all declare `integration: {mode: "none"}`. Runtime M6-5 morale, Facility, and Presence Pool definitions also use the default zero rate. `_validate_pool_definition` constructs a validated `PoolDefinition` but the current production package startup does not load pool definitions into a scheduler registry.
- Therefore the current code has no domain Pool for which a production integration tick may be scheduled. Adding a cadence callback now would emit no-op persisted adjustment events or require inventing a domain rate, both contrary to the package declarations and migration scope. The missing prerequisite is a production package consumer that supplies active, version-pinned Pool definitions and a domain-authored non-zero rate where time integration is intended. After that contract exists, A can wire confirmed world windows and lifecycle cut boundaries. No changes were made to `main.py`, runtime files, persisted events, or integration.
- Updated M1-3 status remains `待门禁`; its previous test evidence is unchanged and does not cover production scheduling. No tests ran for this static audit.
- M2-1 now includes the M6-5 Information, Morale, and Presence read paths at `3aa0ea31`. They are classified as trusted authority/recovery or test-only queries. The Morale projection and Presence state methods have no backend/app call sites; current matches are tests. No production subject-facing reader was found for these outputs, so M2-2 `read_as` remains a separate unresolved prerequisite.
- Evidence: `docs/verification/m1-3-pool-spec-audit-20261124.md`, `docs/verification/m1-3-pool-runtime-20261122.md`, `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`, source searches in `pool_runtime.py`, `rule_pack_validator.py`, `main.py`, and `packs/county_siege_facility/pool_defs/`.

### H-A-075 | M5-3 production package consumer world scope audit | 2026-11-26

- Source evidence at A tip `514da66f`: `main.py:1970` constructs one global `M6_5SiegeRuntime` using the shared `gameplay_event_store`, without a `world_ref`. `m6_5_siege_runtime.py:309,318` directly calls `load_pack` for the Morale/Presence and Information directories. A source search found no production call to `load_package_archive` or `PackageMigrationAuthority`; migration API calls are currently in tests.
- The approved M5-3 authority is world-scoped (`platform:rule-packs:<world_ref>`), and historical resolution requires that world's initial package refs. The scenario identifier `county_siege_day_03` in the play-pattern documents is a `world_mode_ref`, not evidence of a `world_ref`. Wiring the singleton consumer to one migration stream would misapply package versions to other worlds if they share this store/dispatcher.
- Production wiring therefore needs the platform/runtime contract that binds dispatched gameplay events to a `world_ref`, plus the trusted initial package refs and hashes for that world. The current M6-5 event consumer does not expose that context. Do not infer it from the scenario name or silently use an empty package set. No production code or persisted event was changed in this audit.
- The focused M5-3 tests on this tip returned `32 passed, 2 warnings`; frozen Ownership returned `selected=24 problems=0 improvements=0`. The current shared-replay rerun stopped at the known PowerShell listener lookup stall before aggregate output. H-A-070's `selected=990 problems=0 improvements=0` remains evidence for code state `24b369c0`, not for this exact tip. Full backend suite not run. Current-turn logs are under `F:/paralls-verification/thread-a/m5-3-current-20261126-02/`.
- Formal M5-3 plan requires the migration event and old/new package replay interpretation but does not define the deployment manifest or world-routing contract. M5-5 `temporal_effects` likewise remains underspecified in the formal rule-pack file format, which gives only the directory and example IDs.

### H-A-076 | M5-3 world-pinned M6-5 package consumer mechanism | 2026-11-26
- 提交：`29492189`。
- `build_m6_5_siege_runtime` now accepts a `PackageArchive` plus explicit `PackageRef` entries for the Morale/Presence and Information packages. When supplied, both packages are resolved from the same immutable archive. A missing archive/ref pair or either required pin raises an explicit configuration error before the gateway is built.
- Tests use the real package directories to build an archive with trusted content hashes, then monkeypatch the legacy `load_pack` path to prove the factory consumes the archive. The incomplete configuration path is also covered. Combined migration/schema/M6-5 targeted result: `66 passed, 6 warnings`.
- This is a consumer mechanism, not a deployment claim. `main.py` still needs a deployment-provided single-world `world_ref`, initial package refs, archive directory mapping, and trusted hash manifest before startup can call this path. No `integration` change was made.
- Exact-tip frozen comparisons: M5-3 registered selection `selected=22 problems=0 improvements=0`; Ownership `selected=24 problems=0 improvements=0`. Shared-replay 990 produced no output for about three minutes and was interrupted at the known PowerShell listener lookup stall. It is incomplete evidence for this commit, not a pass. No external process was stopped.

### H-A-077 | M5-3 deployment contract and startup archive wiring | 2026-11-26
- A added an optional `RulePackDeploymentSettings` contract driven by `SIEGE_RULE_PACK_WORLD_REF`, `SIEGE_RULE_PACK_INITIAL_REFS_JSON`, `SIEGE_RULE_PACK_ARCHIVE_DIRECTORIES_JSON`, and `SIEGE_RULE_PACK_TRUSTED_HASHES_JSON`. All four inputs are required together. When absent, the existing local `load_pack` compatibility path remains active. Partial or mismatched manifests fail before the M6-5 gateway is built.
- `load_deployment_package_archive` parses canonical `pack_id@pack_version` keys, resolves relative directories under the repository root, and delegates content validation to the existing trusted hash bootstrap. The M6-5 startup path now passes the loaded immutable archive, the `morale_presence` and `information` refs, and the configured single-world `world_ref` to the consumer.
- Exact-tip targeted tests returned `58 passed, 6 warnings`, including both real county siege package directories, complete manifest loading, partial manifest rejection, and the world-pinned runtime field. `git diff --check` and Python 3.12.2 compile checks passed. No production server, deployment manifest, trusted external manifest source, cross-language hash canonicalization, or UE transport was available, so those remain unverified. `integration` was not modified.

### H-A-078 | M5-3 startup contract exact-tip verification | 2026-11-26
- At exact tip `45480fb2`, the targeted package/schema/M6-5 command returned `71 passed, 6 warnings`. M5-3 registration selection returned `selected=22 problems=0 improvements=0`; Ownership returned `selected=24 problems=0 improvements=0`.
- Frozen shared-replay 990 was started at the same tip. Batches 0000-0009 completed, then batch 0010 stopped at the known PowerShell listener lookup stall. The runner was interrupted after about four minutes without aggregate output. It is not a pass. Raw output is under `F:/paralls-verification/thread-a/m5-3-startup-contract-20261126-01/`.
- Evidence is `docs/verification/m5-3-startup-contract-20261126.md`. No external process was stopped. Production manifest source, Gate values, full backend regression, production server startup, cross-language hash canonicalization, and UE transport remain unverified.

### H-A-079 | M5-5 temporal_effects formal contract audit | 2026-11-26
- The external Architecture v2 sources specify `temporal_effect` as `primitive: process` with `process_kind: temporal`, and the temporal-process abstract fields `tick_policy`, `next_tick`, `exit_condition`, plus idempotency `process_id + scheduled_world_tick`.
- The formal rule-pack format only declares the `temporal_effects/` directory and example IDs `bleeding` and `burning`. It does not define entry fields, reference namespaces, validation/rejection codes, a production scheduler/consumer, or package-version and persistence boundaries. A-tip code and pack search found no temporal-effect entries or consumer.
- Evidence: `docs/verification/m5-5-temporal-effects-contract-audit-20261126.md`. This is static-only. M5-5 remains blocked on the formal input contract, and no temporal-effect code or package content was added.

### H-A-080 | M5-3 shared-replay current-tip attempt | 2026-11-26
- At `bd02be3cbf3949742113c2e79d5216a7c23c20d1`, the frozen 990-node shared-replay runner completed batches 0000-0009 (400 nodes) and logged five passing tests in batch 0010 before pausing at `test_embodied_interaction_session_runner.py::test_profile_repeated_in_one_run_receives_fresh_events[isolated-storage]`.
- The current runner was interrupted after no progress; it produced no aggregate `selected/problems/improvements` result. This is incomplete, not a pass. Raw output and exact environment are recorded in `docs/verification/m5-3-shared-replay-current-tip-20261126.md` and `F:/paralls-verification/thread-a/m5-3-shared-replay-exact-tip-20261126-02/`.
- Python 3.12.2 and the A worktree `app.__file__` were verified. SQLite was 3.43.1. Port 8000 had no listener before or after the run. No external process was stopped.

### H-A-081 | M5-3 shared-replay listener inspection repair | 2026-11-26
- Commit `4d366b9e7e7c9d542f15b1dba0ad9c7ffeb96aea` replaces the unbounded PowerShell listener lookup with a bounded `netstat` TCP listener query. The exact-commit `test_harness_processes.py` run returned `15 passed in 4.59s`.
- At that commit the frozen shared-replay comparison returned `selected=990 problems=0 improvements=0`. The previously stalled batch-0010 WebSocket cases passed. Exact environment, commands, and raw-output paths are in `docs/verification/m5-3-shared-replay-netstat-20261126.md` and `F:/paralls-verification/thread-a/m5-3-shared-replay-netstat-20261126-01/`.
- Python 3.12.2, A worktree `app.__file__`, and SQLite 3.43.1 were verified. `head_after` matched the tested commit, source hashes were unchanged, and no external process was stopped. Full backend regression and production deployment were not run.

### H-A-082 | M6-5 production assembly static audit | 2026-11-26
- At A commit `195c2795`, static call-site inspection confirms `main.py` constructs the M6-5 runtime, registers all three trusted command outputs, and dispatches committed transactions to its L5 dispatcher. The runtime constructs Morale, Presence, and Information handlers, binds `facility_breach@1`, loads/resolves both rule packs, and recovers durable signed physical inputs.
- `impact_gate_obligations()` rebuilds a projection, but no production caller executes or settles the formal durable obligation lifecycle. Existing recovery reconciles physical inputs and Owner writes only. Thus the old board statement that main registration, domain handlers, pack/condition loading, and physical-input recovery were all unimplemented was stale; the durable obligation executor/restart recovery remains a real gap.
- Static-only evidence is `docs/verification/m6-5-production-assembly-audit-20261126.md`. No tests were run for this audit. Production Gate configuration, server deployment, UE transport, and a complete siege run remain unverified.

### H-A-083 | M2-2 `read_as` contract audit | 2026-11-26

- A branch `945953db` static audit confirms the gameplay `GameplayEvent` model has no persisted `event_time`; the event schema registry carries only event type, schema version, and digest; and the FactType registry currently maps event types to domains rather than v2 visibility declarations.
- No common gameplay `read_as` or principal-selector interpreter exists. `learnable_by` appears in rule-pack validation only for compatibility-preservation checks. A has statically enumerated Ownership/Credential `read_events()`/`read_stream()` call sites, but still needs to classify trusted Owner/recovery reads versus principal-facing reads before wiring.
- Implementing M2-2's required time semantics currently requires changing the persisted event/time contract in `models.py`/`event_store.py`, which the coordination boundary reserves for escalation. A will not substitute sequence, caller input, or payload conventions for authoritative world time.
- Required inputs are project-owner approval and cross-thread coordination for an additive, replay-compatible event-time source; a principal qualification source plus selector grammar; a production event-to-FactType/visibility mapping; and reader classification. Static evidence is `docs/verification/m2-2-read-as-contract-audit-20261126.md`. M2-2 remains blocked; no runtime code or event contract was changed.

### H-A-084 | M6-5 obligation audit correction | 2026-11-26

- Correction to H-A-082: startup does invoke `recover_physical_input_obligations()` in `main.py:2396`; the runtime replays persisted signed Gate/Presence inputs and Owner writes, and the existing durable-store restart test verifies idempotent recovery without repeated damage. It was inaccurate to say restart recovery was unimplemented.
- The actual gap is the formal L5 obligation lifecycle shape. `ImpactGateObligation` currently contains only ID, gate ref, open/settled status, and durable step receipt IDs. It has no pipeline ref, completed/pending steps, pending reason, responsible Owner refs, recovery action, or deadline tick. The runtime does not consume a compiled `Pipeline` for this flow.
- Reusing event-derived receipts and startup reconciliation remains the selected direction because the formal contract says Workflow state is rebuildable and is not a second domain fact ledger. The missing fields need a package/runtime contract, especially a source for deadline and failure classification. Do not invent production deadlines or treat the demo Gate profile as production values.
- Corrected static evidence is `docs/verification/m6-5-production-assembly-audit-20261126.md`. This correction did not rerun tests and does not claim M6-5 complete.

### H-A-085 | M6-5 obligation recovery exact-tip test | 2026-11-26

- At A tip `9b77738d`, Python 3.12.2, SQLite 3.43.1, and the A worktree `app.__file__` were verified. `test_m6_5_siege_runtime.py` plus `test_facility_gate_layered_runtime.py` returned `51 passed, 6 warnings in 1.59s`, exit 0. This includes durable-store restart and idempotent Owner receipt recovery.
- Raw output is `F:/paralls-verification/thread-a/m6-5-obligation-current-tip-20261126-03/pytest.log`; pytest temporary data is under the same F-drive run root. Failed command-line quoting attempts are separately retained in run IDs `...-01` and `...-02`; neither reached pytest.
- No frozen selection or full backend suite was run. The result verifies the focused recovery path only; it does not verify full L5 obligation metadata, production deployment, or UE transport.

### H-A-086 | M2-1 Ownership/Credential caller classification current-tip update | 2026-11-26

- At A tip `299767446515338576a615c36c6fccfa03cacda5`, static classification of the listed Ownership/Credential reads is recorded in `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md` and appended to `docs/verification/m2-2-read-as-contract-audit-20261126.md`.
- The inspected paths are trusted Owner preconditions, resolver snapshots, idempotent recovery, sample/debug projections, or replay/checkpoint verification. `CredentialPresentationValidator.verify_right_holder_presentation` has no production caller in the inspected application call graph. No production subject-facing Ownership/Credential projection route was identified.
- This completes only the static classification of the enumerated A-side callers. It does not establish absence of readers outside the inspected tree and does not provide `read_as` enforcement. Newly migrated readers still require classification. M2-2 remains blocked on persisted event-time semantics, principal qualification/selector semantics, and the event-to-FactType visibility contract. No code or test behavior changed; no tests were run.

### H-A-087 | M5-3 `pack.migrated` ownership decision recorded | 2026-11-26

- 项目负责人决定：`pack.migrated` 按平台控制面事件处理，不新增玩法 Owner。
- Current implementation evidence: `PackageMigrationAuthority.PRINCIPAL_REF` is `authority:platform:rule-pack-migration`; the per-world stream is `platform:rule-packs:<world_ref>`; schema v1 is registered for `pack.migrated`. The replay resolver validates and applies the persisted migration chain by global sequence.
- Existing tests cover durable reopen and historical sequence resolution, exact idempotent retry, changed-payload rejection, stale-source rejection, and rejected-command zero-write behavior. At exact tip `299767446515338576a615c36c6fccfa03cacda5`, `test_package_migration_runtime.py` returned `21 passed, 2 warnings in 0.46s`. Python 3.12.2, SQLite 3.43.1, and `app.__file__` under the A worktree were verified. Raw output: `F:/paralls-verification/thread-a/m5-3-platform-event-20261126-02/pytest.log`. This verifies the migration runtime tests, not production deployment or external manifest supply.

### H-A-088 | M6-5 exact-tip focused recovery verification | 2026-11-26

- At A tip `f9ed782d690f4796dbc1ae517bbc105fa8fddbbe`, the documentation-only follow-up was verified with `test_m6_5_siege_runtime.py` and `test_facility_gate_layered_runtime.py`: `51 passed, 6 warnings in 1.96s`, exit 0.
- Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` were verified. Raw output: `F:/paralls-verification/thread-a/m6-5-current-tip-20261126-04/pytest.log`.
- This is focused runtime evidence only. Formal obligation metadata, production Gate configuration, deployment, UE transport, frozen selections, and full backend regression remain unverified.

### H-A-089 | M6-5 obligation formal shape cross-check | 2026-11-26

- The external settlement contract now confirms the obligation fields and enums: `pipeline_ref`, `completed_steps`, `pending_steps`, `pending_reason` (`rejected | unknown | timeout | host_unavailable`), `owner_refs`, `recovery_action` (`retry | reconcile | manual | compensate`), and `deadline_world_tick`, alongside `obligation_id`.
- The same contract requires original-idempotency lookup before retrying unknown results, no automatic rollback on timeout, and append-only compensation events.
- This removes ambiguity about field names and allowed values. It does not provide M6-5-specific pipeline identity, Owner mapping, or deadline source. The runtime will not invent those values. `impact_gate_obligation.py` remains incomplete and no code was changed.

### H-A-090 | M6-5 obligation implementation dependencies narrowed | 2026-11-26

- M6-2 evidence confirms `l5_pipeline.py` currently compiles and binds versioned impact profiles, but production host resolution, committed obligation step receipts, and query-failure handling are not connected. The county siege packs contain no pipeline declaration that can supply an `impact_gate` pipeline identity.
- Before implementation, three concrete inputs are required: a versioned pipeline declaration/ref for the Gate impact to Facility integrity to Presence passability path; the authoritative Owner refs for each pending step; and a world-tick/deadline policy with its source and unknown behavior.
- The existing evidence can map durable receipts to completed steps (`impact`, `facility`, `presence_input`, `passability`) and known principals, but it cannot derive the missing pipeline/deadline contract. No placeholder values or runtime fields were added.

### H-A-091 | M6-5 rebuildable obligation metadata implemented | 2026-11-26

- `ImpactGateObligation` now exposes the formal metadata from the existing durable receipt projection. `pipeline_ref="impact_gate"`; completed and pending steps derive from `impact`, `facility`, `presence_input`, and `passability` receipts. Pending Owner refs are `Production` for facility work and `Presence` for presence/passability work. Open state uses `pending_reason="unknown"` and `recovery_action="reconcile"`; settled state has no pending fields.
- `deadline_world_tick` is explicitly `None` because no M6-5 deadline policy or authoritative tick source exists. No value is inferred from physics ticks, global sequence, or the demo profile.
- Focused M6-5 tests returned `51 passed, 6 warnings in 1.74s`. Raw output: `F:/paralls-verification/thread-a/m6-5-obligation-metadata-full-20261126-01/pytest.log`.
- This is a rebuildable projection over existing receipts. No new persisted event or workflow ledger was introduced. Production deployment, authoritative Gate values, UE transport, frozen selections, and full backend regression remain unverified.

### H-A-092 | M6-5 obligation metadata selection verification | 2026-11-26

- At exact tip `20c67b18`, `m6-5-impact-gate-layered-execution.json` returned `selected=21 problems=0 improvements=0` and `m6-5-production-wiring.json` returned `selected=6 problems=0 improvements=0`.
- Raw outputs are under `F:/paralls-verification/thread-a/m6-5-obligation-selection-20261126-01/`. This is registered-selection evidence only; full backend regression, production deployment, Gate values, and UE transport remain unverified.

### H-A-093 | M6-5 all registered selection verification | 2026-11-26

- At exact tip `20c67b18`, the remaining M6-5 registered selections returned: facility-integrity `5/0/0`, gate-profile-contract `19/0/0`, information-report-source `25/0/0`, organization-roster `3/0/0`, place-output-types `3/0/0`, presence-passability `6/0/0` (`selected/problems/improvements`).
- Combined with H-A-092, M6-5 registered coverage is `81 selected, 0 problems, 0 improvements`. Raw outputs: `F:/paralls-verification/thread-a/m6-5-all-selections-20261126-01/`.
- This does not establish production deployment, authoritative Gate values, UE transport, or full backend regression.

### H-A-094 | M6-5 selection count and revision correction | 2026-11-26

- Raw `results.json` reports confirm that the six H-A-093 groups ran at `a294fce4` and cover 61 nodes. The two H-A-092 groups ran at `20c67b18` and cover 27 nodes. The eight groups cover 88 unique nodes with zero problems and zero improvements. The intermediate commit changed only documentation.

### H-A-095 | M5-3 historical package replay across multiple migrations | 2026-11-26

- Commit `c9a22c53` fixes historical replay after two or more committed migrations. The chain validator advances through every migration, while the returned package set advances through the requested sequence. The v1 event schema and write path are unchanged.
- The regression failed with `package_migration_from_chain_invalid` before the fix. Package migration and schema registry tests returned 35 passed and two warnings with Python 3.12.2, SQLite 3.43.1, and the A worktree app import.
- At `c9a22c53`, the 23-node M5-3 selection and the five frozen groups (24, 12, 87, 56, 990) each reported zero problems and improvements. Logs are under `F:/paralls-verification/thread-a/m5-3-history-20261126-01/`. Other registered groups, full backend regression, and production deployment were not run for this fix.

### H-A-096 | M5-3 historical replay registered selection follow-up | 2026-11-26

- The 27 registered groups run at `83d1dd12` returned 286 selections, zero problems and zero improvements. With the 23-node M5-3 group at `c9a22c53`, this is 28 groups and 309 selections, counting a shared node once per group. The commits differ only in evidence documentation.
- The per-group table is in `docs/verification/m5-3-package-migration-20261126.md`. The full backend run is queued behind B's full run. Production deployment remains unverified.

### H-A-097 | A full backend regression at current tip | 2026-11-26

- At `7ab4d72e08ed2afa17db4deb8d1cac262f5dd50b`, the frozen G0 backend suite collected 10,745 nodes and exited 1: 10,718 passed, 23 failed, 4 skipped including 2 xfailed, 239 warnings, in approximately 1,332.86 seconds. Python 3.12.2 and the A worktree import path were verified. Twenty-two failed node IDs match the frozen README table and one additional ID is absent. This is not a zero-difference result. Evidence: `docs/verification/m5-3-full-backend-20261126.md`.
- Registered selection evidence remains 28 groups, 309 node selections, zero problems and zero improvements.

### H-A-100 | M5-5 FactType identity and scope contract increment | 2026-11-26

- 提交：`177765ba300a26f6aebfc77bcdb291e58da480ad`。`fact_type_registry.py` 现在拒绝缺失或未知 `identity`，并强制 `singleton` 只配 `global`、其他三种 identity 不配 `global`。直接编译的 credential test fixture 已声明 `entity_ref`。
- 证据：`docs/verification/m5-5-facttype-identity-20261126.md`。定向 `124 passed, 2 warnings`；M5-5 选集 `selected=27 problems=0 improvements=0`；ownership/modifier/equipment/inventory/shared-replay 分别 `24/0/0`、`12/0/0`、`87/0/0`、`56/0/0`、`990/0/0`。
- 该增量只完成 FactType identity/schema 一致性，M5-5 规则目录中需要正式 Resolver、Owner 或 temporal_effects 合同的项目仍未完成。全量 10,745 节点未因本增量重跑。

### H-A-101 | M5-5 resolution-order regression assertion | 2026-11-26

- 提交：`7690df59deb49f5af179dcca92f552a1caaf890f`。在已有 credential registry 测试中补充 resolution order 唯一性与从 10 开始连续性的回归断言。定向节点 `1 passed, 2 warnings`，原始输出在 `F:/paralls-verification/thread-a/m5-5-order-contract-20261126-01/focused.log`。
- 该断言只验证编译器已实现的结构性保证，未新增规则包语义或 Owner。

### H-A-102 | M5-5 identity enum positive coverage | 2026-11-26

- 提交：`38a1ccd0`。补充 `collection_ref` 和 `region_ref` 合法 identity 的规则包正例，四种正式 identity 均有运行覆盖。完整 validator 定向 `123 passed, 2 warnings`；M5-5 选择集 `29/0/0`。原始输出在 `F:/paralls-verification/thread-a/m5-5-identity-enum-20261126-02/focused.log` 与 `F:/paralls-verification/thread-a/m5-5-identity-enum-selection-20261126-01/`。
- 该测试增量仍只验证现有 FactType schema，不新增 Owner 或持久事件语义。

### H-A-103 | M3-1 OwnerCommitBuilder current-tip revalidation | 2026-11-26

- At current A tip `9cee2f25911dcc6221c43e89b9b42ace38ae3d06`, focused OwnerCommitBuilder/Ownership/Credential tests returned 23 passed, 2 warnings. Frozen selections returned ownership 24/0/0 and shared-replay 990/0/0. Python 3.12.2 and current A worktree `app.__file__` were verified.
- Raw evidence is under `F:/paralls-verification/thread-a/m3-1-current-tip-20261126-01/`. Full backend suite was not rerun. M3-1 remains `待门禁`.

### H-A-098 | Additional full-suite failure scope classification | 2026-11-26

- The additional node is `tests/test_population_cold_ready_gate.py::test_cold_ready`; it fails because `report["resource_bounds"]["passed"]` is false. The test, its `scripts/verification/verify_population_long_session_recovery.py` runner, and `backend/app/population/` have no changes relative to `origin/integration`. This lies outside the Architecture v2 A scope, so no code change was made. Detailed result is in `docs/verification/m5-3-full-backend-20261126.md`.

### H-A-099 | M5-5 formal Validator rule catalog coverage | 2026-11-26

- Cross-checked every code in the formal Validator rule directory against the current A implementation, tests, and supported pack sections. Evidence is docs/verification/m5-5-rule-catalog-coverage-20261126.md.
- FactType resolution-order duplicates and gaps are prevented by enumerating a topological ordering from 10, though direct assertions are absent. primitive_count_exceeded is prevented by the fixed six-value registry and package primitive rejection. Owner-set rules, executable-invariant validation, Resolver purity attestation, and impact-profile cycle validation have no corresponding package declaration or graph contract in the current loader. No such package fields or semantics were invented. M5-5 remains incomplete. Static-only; no tests were run.

### H-A-104 | M5-5 FactType primitive field contract increment | 2026-11-26

- The package validator now rejects primitive-incompatible `aggregation`, `refold_model_ref`, `state_set_ref`, `bond_types`, and `place_kind` fields. The registry accepts the registered `holdings`, `bond`, `process`, and `place` primitives as well as existing `machine` and `pool` primitives. No new primitive was registered.
- Focused validator/registry tests: `134 passed, 2 warnings`. M5-5 selection: `36/0/0`; frozen selections ownership/modifier/equipment/inventory/shared-replay: `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, `990/0/0`. Evidence: `docs/verification/m5-5-facttype-primitives-20261126.md` and raw outputs under `F:/paralls-verification/thread-a/`.
- The full backend run at `1be69ba3` collected 10,759 and exited 1 with `10,693 passed, 62 failed, 2 skipped, 2 xfailed, 236 warnings`. Failures were not compared against parent or frozen baseline and remain unclassified. `source_unchanged=true`. A run-created malformed pytest temp directory was moved intact from the A backend to the run evidence directory on F: after pytest exited.
- M5-5 remains in progress; this increment does not establish full-suite success or complete the rule catalog.

### H-A-105 | M5-5 primitive field regression coverage completion | 2026-11-26

- The regression suite now exercises incompatible values for all five fields in `_FACT_TYPE_FIELD_PRIMITIVES`. The `state_set_ref` negative case is tested directly through `FactTypeRegistry.compile`, because package parsing already rejects the field shape before registry compilation for non-machine primitives.
- At pushed tip `30c4bf5051ebf789e7e724a3fbd19ba793da6d29`, focused validator/registry tests returned `136 passed, 2 warnings`; the updated M5-5 selection returned `38/0/0`. Both exact-tip outputs and F-drive temporary data are under `F:/paralls-verification/thread-a/m5-5-field-coverage-exacttip-20261126-01/`.
- The earlier full run at `1be69ba3` used the same production implementation but preceded these test-only changes. Its `62` failures remain unclassified; the full suite was not rerun after the additional tests.

### H-A-106 | M5-5 full-suite failure triage and Holdings fixture alignment | 2026-11-26

- Commit `955fd258` adds the required `identity: entity_ref` to the M1-2 Holdings test fixtures and updates the expected rejection for `state_set_ref` on a Holdings primitive to `facttype_field_primitive_invalid`.
- The original 62 full-suite failure node IDs were rerun with an F-drive basetemp. Result: `57 passed, 5 failed`. The five remaining node IDs reproduced at parent `9cee2f25`; this sampled comparison is not the frozen G0 baseline comparison. Focused validator/registry/Holdings tests returned `139 passed, 2 warnings`; M5-5 selection returned `38/0/0`.
- The prior full-suite run was at commit `1be69ba3` with uncommitted M5-5 source and test changes. Its backslash-form pytest temp setting produced 32 `FileNotFoundError` failures and a malformed temp tree under `backend`. The run-owned tree remains preserved with the F-drive evidence. Full backend suite at exact tip `955fd258` has not been run.
- Evidence: `docs/verification/m5-5-facttype-primitives-20261126.md`. Raw triage output: `F:/paralls-verification/thread-a/m5-5-failure-triage-20261126-03/`, `m5-5-failure-triage-parent-20261126-01/`, and `m5-5-holdings-fixture-20261126-02/`.

### H-A-107 | M5-5 exact-tip backend full-suite result | 2026-11-26

- At pushed tip `8febee38542567246a18f28700d2abc313ba20aa`, `backend/tests` returned `10,750 passed, 7 failed, 2 skipped, 2 xfailed, 227 warnings` in `1,242.66s`, exit 1. Three failed nodes match the frozen G0 failure table. `test_cold_ready` is the previously documented out-of-scope failure H-A-098. `test_recovery_owner_probe_measures_original_startup_before_full_oracle` also fails at parent `c0f85969`.
- The two `test_profile_repeated_in_one_run_receives_fresh_events` variants failed because Port 8000 was occupied by the existing backend at `D:\cl-laya`. A left that process untouched. No new M5-5 failure was identified; the run is not a zero-failure pass.
- Python 3.12.2, SQLite 3.43.1, and the A-worktree app import path were verified. `PYTHONPATH` referenced the A worktree backend, `PYTEST_ADDOPTS` was cleared, and pytest temporary paths were directed to F:. Raw output: `F:/paralls-verification/thread-a/m5-5-current-tip-backend-full-20261126-01/full.log`.

### H-A-108 | M5-5 rule-catalog current-tip correction | 2026-11-26

- The H-A-099 audit was static at an earlier tip. Commits `7690df59` and `38a1ccd0` subsequently added explicit resolution-order uniqueness/density assertions and positive coverage for all four FactType identity values. The updated static audit is `docs/verification/m5-5-rule-catalog-coverage-20261126.md`.
- At A tip `27c2aaa0`, command `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend\tests\test_credential_fact_type_registry.py backend\tests\test_rule_pack_validator.py --basetemp=F:\paralls-verification\thread-a\m5-5-rule-catalog-current-tip-20261126-01\pytest-tmp-raw` returned `136 passed, 2 warnings in 3.32s`, exit 0. Raw output is `F:/paralls-verification/thread-a/m5-5-rule-catalog-current-tip-20261126-01/focused.log`. Python 3.12.2, SQLite 3.43.1, and `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py` were verified with `PYTHONPATH` set to that worktree's `backend`.
- Remaining M5-5 gaps require formal Owner, Resolver-purity, and invariant-expression contracts; impact-profile cycles are not representable by the current flat layer format. `temporal_effects` remains blocked on its formal package and runtime-consumer contract. No code behavior changed. M5-5 remains in progress.

### H-A-109 | M2-1 current-tip M6-5 read-path classification | 2026-11-26

- At A tip `ad6ef57cc575ff87b0daa86cfec1552d93a51942`, the Information, Morale, and Presence reads added by M6-5 were statically classified in `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`.
- Information report publication and recipient-knowledge updates are trusted signed or post-delivery Owner writes. Morale reads roster/LifeState history at the committed casualty sequence before its Pool write. Presence validates breach/impact evidence and pinned revisions before writing Place. The HTTP routes accept authority inputs and return command results. No subject-facing production query route was found in the inspected A call graph.
- This is static-only evidence. It does not implement `read_as` or establish absence of external readers. Principal qualification, visibility-to-FactType mapping, and `known_time` remain M2-2 dependencies. No code behavior changed and no tests ran.

### H-A-110 | M5-5 Owner and invariant contract scope correction | 2026-11-26

- The formal Owner definition already specifies declaration fields (`kind`, `domain`, `writes`, `denies`, `invariants`, `commands`, `resolvers`, `reads`, and related metadata). The gap is in implementation: A code has only an Owner ID allowlist, with no machine-readable declaration registry/compiler or complete code-consumable declaration set for migrated Owners. Package files intentionally do not own these declarations.
- The invariant document requires a restricted expression and gives examples, but no complete grammar/operator registry was found. Resolver purity is required by the Resolver contract, but the package format has no consumed code-capability or side-effect attestation. M5-5 cannot safely implement those checks by inventing syntax or declarations.
- Updated static catalog evidence: `docs/verification/m5-5-rule-catalog-coverage-20261126.md`. No code or tests changed. The audit is static-only and does not complete M5-5.

### H-A-111 | M6-5 production pipeline and Gate configuration status | 2026-11-26

- Current A-tip static search confirms `packs/county_siege_morale_presence/play_patterns/play_pattern.yaml` declares `pipelines: []`; no package declares an impact pipeline, and no production caller in `backend/app/gameplay` or `backend/app/main.py` invokes or consumes a compiled `Pipeline`. `l5_pipeline.py` currently provides declaration compilation and input binding only. This is a real M6-5 production integration gap, separate from the receipt-based recovery and obligation metadata projection completed in H-A-091.
- `SIEGE_FACILITY_GATE_PROFILES_JSON` is parsed by `backend/app/config.py` and passed into the M6-5 runtime. The tracked `.env.example` labels its `gate-03` profile as demonstration-only and requires authorized values before deployment. Static repository search found no deployment manifest or target that supplies authoritative Gate durability, breach thresholds, or impact deltas. No values were promoted from the demo profile to production configuration.
- No source code, tests, integration branch, or production configuration changed in this audit. This is static-only evidence. To close the production pipeline gap, M6-5 needs an approved impact-profile and pipeline declaration for the Facility-to-Presence flow, including the resolver/step contract. To verify deployment, the production owner must supply the target and authoritative per-Gate values. Deadline policy/source remains unspecified, so `deadline_world_tick` continues to be unknown.

### H-A-112 | M6-5 four-layer Pipeline execution contract gap | 2026-11-26

- The formal `02-守城Demo定义.md` specifies four ordered `impact_gate` layers: door durability, latch durability, integrity, and passability; the pipeline is an obligation because the final step is a separate Presence commit. The current `FacilityGateLayeredAuthority` commits its three Production pool layers together. `PlacePassabilityAuthority._commit_impact_assessment` consumes the later Presence receipt's post-Facility layer revisions as its current read set. In contrast, `Pipeline.bind_inputs` requires all four steps to receive exactly the same revision vector.
- The county siege package still has `pipelines: []` and declares no impact profile. The M6-5 production path has no compiled-Pipeline consumer. `main.py` calls `load_deployment_package_archive(..., handlers={})`, while FactTypeRegistry requires a registered handler for each declared code Resolver, so adding resolver-backed package content also requires production handler registration.
- Proposed implementation preserving formal H10: reconstruct and pin the original shared pipeline input vector from the signed Gate input and its event-sequence snapshot, keep each Owner's current CAS/read set separate, and derive obligation progress from existing durable receipts. This must be tested against the existing no-auto-passability rule and restart replay. The production handler registration touches shared `backend/app/main.py`; BOUNDARIES requires A/B coordination before editing it.
- No code or tests changed in this audit. Static-only evidence. Production Gate values and target remain unavailable as recorded in H-A-111.

### H-A-113 | M6-5 shared input revision snapshot projection | 2026-11-26

- Commit `4cf77e5d3f59ff1c1203808dac1bbb8a93a7ee0c` adds a rebuildable four-stream `input_revision_vector` to each v2 Gate obligation. It derives the door durability, latch durability, integrity, and Place passability revisions from events preceding the authenticated impact input's `global_sequence`; a durable-store reopen test confirms later Facility and Presence writes do not change the vector.
- This preserves the distinction raised in H-A-112: the pipeline vector is the original shared snapshot, while Facility and Presence retain their own current CAS/read sets. No persisted event field or Owner write contract changed.
- Verification: 52 focused tests passed; the registered impact-gate selection passed 22 nodes; frozen ownership and shared-replay selections passed 24 and 990 nodes with zero problems and improvements. Evidence and raw outputs are recorded in `docs/verification/m6-5-shared-pipeline-input-vector-20261126.md` and `F:\paralls-verification\thread-a\m6-5-vector-final-20261126-01\` / `F:\paralls-verification\thread-a\m6-5-vector-selections-20261126-01\`.
- The projection is not yet consumed by a compiled production `Pipeline`. The county siege pack still lacks its Pipeline declaration, production Resolver handlers remain unregistered, and `main.py` requires A/B coordination before wiring. M6-5 remains incomplete; full backend regression, live deployment, authoritative Gate values, UE transport, and a complete siege run are not verified.

### H-A-114 | M6-5 Place FactType schema reference | 2026-11-26

- Commit `2e6cc2ee` makes `require_event_schema_ref` resolve `place@v1` through the existing `PLACE_EVENT_SCHEMAS` registrations. Before the change, the regression test failed with `event_schema_unregistered`; after the change, the schema-registry and rule-pack-validator tests returned `141 passed, 2 warnings`.
- At the worktree containing this increment, the registered impact-gate selection returned `23/0/0`; frozen ownership and shared-replay returned `24/0/0` and `990/0/0`. Raw output is under `F:/paralls-verification/thread-a/m6-5-place-schema-contract-20261126-01/` and `m6-5-place-schema-exacttip-20261126-01/`.
- This only makes the existing Place event schemas referable from a FactType declaration. It does not declare a package Place FactType, satisfy U2/U3, add a Pipeline, or consume a compiled Pipeline. M6-5 remains in progress; the full backend suite was not run.
- Commits `2e6cc2ee` and `8f5dd7de` are local. The SSH push stalled without returning; GitHub API recheck still showed remote branch tip `dc71c554`, so this increment and its comms notice have not reached B's remote branch.

### H-A-115 | M6-5 versioned impact Pipeline production consumer | 2026-11-27

- Current worktree adds `impact_gate` to `county_siege_morale_presence@1.0.1`, retaining `1.0.0` for historical package pins. Startup registers its code Resolver handlers. The runtime binds each step to the four-stream revision snapshot reconstructed from the signed input sequence; Facility and Presence Owners validate Resolver output against their signed source and reject mismatches without writing their facts.
- Focused tests: `197 passed, 6 warnings`. M6-5 registered selection: `26/0/0`; frozen Ownership: `24/0/0`; frozen shared-replay: `990/0/0`. Python 3.12.2, SQLite 3.43.1, A worktree import path; raw outputs are under `F:/paralls-verification/thread-a/m6-5-impact-pipeline-20261127-01/`. Evidence: `docs/verification/m6-5-impact-gate-pipeline-20261127.md`.
- Implementation commit `3c003e42` is on the A branch. The full backend suite was not run. M6-5 remains in progress because authoritative production Gate values and a deployment target are unavailable; `.env.example` remains demo-only. UE transport and a complete siege run were not verified. `deadline_world_tick` remains unknown.

### H-A-116 | M2-1 M6-5 impact Pipeline read-path classification | 2026-11-27

- Static caller review at A tip `2a46df6303228993161ccb9f02e1f789083b4134` classifies Pipeline vector reconstruction and both Resolver reads as trusted inputs to Facility/Presence settlement. Their production callers are the signed-input command path and startup recovery; both Owners validate the resolved plan against signed evidence before fact writes.
- `impact_gate_obligations()` has no production caller in the inspected `backend/app` call graph; matches are tests. The Gateway routes accept signed command receipts and return their own command result, with no general Pipeline/obligation query route found.
- No production principal-facing query path was found by the inspected searches. This is static-only evidence and does not prove the absence of external callers. It does not satisfy M2-2 `read_as`, principal qualification, visibility mapping, or `known_time`. Evidence is appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`. No tests ran.

### H-A-117 | M2-2 optional persisted event_time foundation | 2026-11-27

- Project-owner authorization for the A thread covers this storage-core increment. `GameplayEvent.event_time` is now an optional strict nonnegative integer. Legacy events without the field load as unknown and keep their prior serialized shape. No sequence-based fallback is used.
- Exact implementation code is in the current A worktree after `6bea7490`; it is not committed yet. Tests cover durable reopen, snapshot round-trip, legacy snapshot compatibility, and invalid bool rejection.
- Focused event-store/persistence/replay tests: 50 passed. Frozen selections: ownership 24/0/0, modifier 12/0/0, equipment 87/0/0, inventory 56/0/0, shared-replay 990/0/0. All 28 registered selections had zero problems.
- Full backend suite: 10,761 passed, 5 failed, 2 skipped, 2 xfailed, exit 1. Four failures reproduced on parent `6bea7490`; the recovery-measurement node passed on both parent and current after clearing malformed process Git-config override state.
- Evidence: `docs/verification/m2-2-read-as-contract-audit-20261126.md`; raw outputs: `F:/paralls-verification/thread-a/m2-2-event-time-20261127-01/`.
- M2-2 remains blocked. There is still no authoritative event-time producer, shared principal selector interpreter, or production event-type to FactType/visibility mapping. This increment does not implement `read_as` or satisfy U7.

### H-A-118 | M2-2 Information report event-time producer | 2026-11-27

- Commit `583cf8df` writes the validated publication `world_now` to the top-level `GameplayEvent.event_time` for Information report facts. The existing `published_at_world_tick` payload, event identity, visibility, and retry contract remain unchanged. Legacy events remain unknown.
- TDD evidence: before the implementation, `test_information_owner_publishes_signed_report_and_replays_after_window` failed because `report.event_time` was `None`; after implementation the Information runtime file returned 12 passed and the event persistence file returned 26 passed.
- Frozen results: Information report selection `25/0/0`, Ownership `24/0/0`, shared-replay `990/0/0`. Python 3.12.2, SQLite 3.43.1, `app.__file__` inside the A worktree. Raw outputs are under `F:/paralls-verification/thread-a/m2-2-information-event-time-20261127-02/`.
- This provides a producer for this Information event only. M2-2 remains blocked and U7 remains unmet pending principal qualification and selector semantics, event-type-to-FactType visibility mapping, and a subject-facing reader. Full backend suite was not run for this increment.

### H-A-119 | M2-2 Information event-time full verification | 2026-11-27

- The full backend suite at A tip `2b9e81bb` was run with Python 3.12.2, `PYTHONPATH` pointing to the A worktree, `GIT_CONFIG_COUNT=0`, and all pytest temporary paths on F drive. Result: `10,744 passed, 22 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, 1377.68 seconds.
- Twenty-one failures in the calibration, Godot/external-engine, cold-ready, population harness/capacity/recovery, and role-presentation files reproduced at parent `207dd8d7` in a focused parent run. The remaining full-run runtime-process-transport failure passed when isolated on both parent and current tip, indicating an order/environment-sensitive full-run failure. No Information report test failed. This is not a full-suite pass and does not change M2-2's blocked status.
- The first interrupted attempt created a D-drive pytest directory because the inherited `TEMP/TMP` values pointed there. That owned run's regular files were moved to `F:/paralls-verification/thread-a/m2-2-information-event-time-full-20261127-01/`; the completed rerun used F drive for all temporary paths. No unrelated D-drive directories were changed.

### H-A-120 | M5-3/M6-5 current-tip focused verification | 2026-11-27

- At the current A tip `d98d442f`, the focused M5-3 package migration/control-plane tests, M6-5 siege assembly, Morale refold, Presence admission, and Information production wiring tests returned `128 passed, 6 warnings` in `8.77s` with Python 3.12.2. `PYTHONPATH` resolved to the A worktree backend and pytest temporary data was directed to `F:/paralls-verification/thread-a/m5-m6-current-tip-20261127/`.
- This verifies the existing platform `pack.migrated` replay path and the current Morale/Presence/Information wiring. It does not provide production Gate values, a deployment target, UE transport, a subject-facing `read_as` route, or a formal `temporal_effects` contract.
- Morale production writes currently flow through the shared Pool commit path, which has no trusted `world_now` input. Presence code inspected in this pass is a source reader/admission path, not an event-time producer. Adding event-time fields there would require a new shared Pool or source-event contract, so no code was changed in this pass.

### H-A-121 | M2-2 Morale event-time producer | 2026-11-27

- The Morale refold path now passes a casualty event's optional strict nonnegative `event_time` through the Pool adjustment commit. The value is included in the idempotency digest. Legacy callers omit it and preserve the prior event shape. Code and tests are in the current A worktree.
- TDD evidence: the new propagation test first failed with `adjusted.event_time is None`; after the minimal Pool/Morale change, Pool + Morale returned `22 passed, 2 warnings`. The broader M5-3/M6-5/Morale/Presence/Information + Pool set returned `147 passed, 6 warnings`.
- This is one additional event-time producer. It does not implement `read_as`, selector qualification, event-to-FactType visibility mapping, or a Presence event-time producer. Full backend verification was not run.
- The two direct regression nodes are registered in `docs/verification/selection/m2-2-morale-event-time.json`. Frozen-baseline comparison: `selected=2 problems=0 improvements=0`; raw output is under `F:/paralls-verification/thread-a/m2-2-morale-event-time-selection-20261127-01/`.
### H-A-122 | M5-3/M6-5 current-tip regression follow-up | 2026-11-27

- At A tip `e99de108`, the focused package migration/control-plane, schema registry, Information production wiring, siege runtime, Morale refold, Pool runtime, and siege Information tests returned `119 passed, 6 warnings` with Python 3.12.2. `app.__file__` was resolved from the A worktree and pytest temporary paths were directed to `F:`.
- This is current-tip focused evidence. It does not verify production Gate values, a deployment target, UE transport, a complete siege run, subject-facing `read_as`, or the full backend suite.
- The approved M5-3 ownership decision remains in force. `pack.migrated` is an L4 platform control-plane event and does not add a gameplay Owner.
### H-A-123 | M1-4 Place contract audit | 2026-11-27

- Static audit recorded in `docs/verification/m1-4-place-contract-audit-20261127.md`.
- The formal Place primitive requires general occupancy/movement semantics, revisioned path and occupancy facts, independent passability commits, and a space-registry reference. Current A code only provides Presence-specific passability assessment and Place event schema entries for that path.
- No general Place runtime or space registry was found in the inspected A code and tests. Reusing Presence would conflate authorities, so no code was changed. M1-4 remains queued pending the space-registry, Owner mapping, persistence-event, and producer/reader contracts.

### H-A-124 | A current-tip frozen selection recheck | 2026-11-27

- After the M1-4 audit, the current A tip was rechecked with the frozen comparator. Ownership returned `selected=24 problems=0 improvements=0`; shared-replay returned `selected=990 problems=0 improvements=0`.
- Raw outputs are under `F:/paralls-verification/thread-a/tip-20261127-01/`. This is selection evidence only and does not close M1-4, M2-2, production deployment, Gate configuration, UE transport, or the full backend suite.

### H-A-125 | M5-5 validator current-tip check | 2026-11-27

- Current A-tip validator coverage passed `144 tests, 2 warnings` across `test_rule_pack_validator.py`, `test_fact_type_registry.py`, and `test_gameplay_event_schema_registry.py` under Python 3.12.2 with the A-worktree import path. Temporary paths were directed to `F:/paralls-verification/thread-a/m5-5-validator-20261127-01/`.
- This is verification of the existing contract only. M5-5 remains open because the formal machine-readable Owner declaration registry, invariant expression grammar, Resolver capability/side-effect attestation, and `temporal_effects` package/runtime contract are still unspecified.
### H-A-126 | M6-4 L5 composition current-tip check | 2026-11-27

- The valid current-tip focused L5 command returned `32 passed, 2 warnings` across play-pattern compilation, reaction validation, and dispatch runtime tests under Python 3.12.2 and the A-worktree import path.
- An initial command included nonexistent `backend/tests/test_l5_pipeline.py` and exited during collection. No test or source file was changed, and the corrected command produced the result above.
- This verifies existing offline composition and dispatch behavior. Application registration/activation and production package dispatch remain unverified, so M6-4 stays pending gate.
### H-A-127 | M6-1 to M6-4 current-tip composition regression | 2026-11-27

- The current A tip passed the combined L5 declaration and loading regression: `test_rule_pack_validator.py`, `test_l5_reaction.py`, `test_l5_play_pattern.py`, and `test_l5_workflow.py` returned `162 passed, 2 warnings` with Python 3.12.2 and the A-worktree import path.
- This verifies offline reaction, pipeline/workflow/play-pattern contracts and rule-pack loading. Production application activation, deployment package dispatch, UE transport, and a complete siege run remain unverified.
### H-A-128 | M6-5 startup and runtime current-tip verification | 2026-11-27

- The current A tip passed `test_m6_5_siege_runtime.py` and `test_runtime_asgi.py`: `55 passed, 6 warnings` with Python 3.12.2 and the A-worktree import path.
- The tests cover package-consumer construction, startup assembly, dispatch/recovery paths, and ASGI lifecycle behavior. Production deployment, authoritative Gate values, UE transport, and a complete external siege run remain unverified.
### H-A-129 | Current A-tip full backend suite | 2026-11-27

- Full `backend/tests` run at current A tip with Python 3.12.2 and all pytest temporary paths on F: returned `10,761 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1, after about 22 minutes.
- The five failures were external or pre-existing environment/runtime families: missing `tokenizers`, Godot headless parse errors, population cold-ready report schema, recovery probe Git configuration, and a role-presentation Godot headless probe. This run does not establish a full-suite pass and does not identify an Architecture v2 M5/M6 focused-path failure.
- The result is recorded as merge-state full-suite evidence only, separate from individual slice verification.
- Environment difference: one pytest `tmp_path` diagnostic resolved under inherited `D:\codex-temp\user-temp` despite F-drive `TEMP/TMP`; no unrelated D-drive content was moved or deleted. A future rerun must pass an explicit F-drive `--basetemp`.
### H-A-130 | M6-5 explicit F-drive pytest basetemp recheck | 2026-11-27

- M6-5 siege runtime and ASGI tests returned `55 passed, 6 warnings` under Python 3.12.2 with explicit F-drive `TEMP`, `TMP`, `PYTHONPYCACHEPREFIX`, and `--basetemp`.
- Raw pytest temporary data is under `F:/paralls-verification/thread-a/m6-basetemp-20261127-01/`. This closes the prior focused-test environment difference only. Production deployment, Gate values, UE transport, and full siege execution remain unverified.
### H-A-131 | Verification temp migration follow-up | 2026-11-27

- Files from the A full-run pytest directory `D:/codex-temp/user-temp/pytest-of-User/pytest-3354` were moved to `F:/paralls-verification/thread-a/migrated-pytest-3354/`. The source was verified file-empty afterward.
- Deleting only the empty source directory was attempted but rejected by execution policy. No other D-drive content was touched.

### H-A-132 | M3-1 current-tip revalidation | 2026-11-27

- At A tip `3978f4f9ecc02990e2be8d09681a3beaed40ad58`, `OwnerCommitBuilder` focused tests returned `23 passed, 2 warnings`. Frozen ownership selection returned `selected=24 problems=0 improvements=0`; frozen shared-replay returned `selected=990 problems=0 improvements=0`.
- Raw outputs are retained under `F:/paralls-verification/thread-a/m3-1-current-tip-20261127-02/`. This is slice-level current-tip evidence. The latest full backend suite remains a merge-state result with `10,761 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1, and is not attributed to M3-1.
- M3-1 remains `待门禁`; no integration or main branch was modified.

### H-A-133 | M3-2 current-tip revalidation | 2026-11-27

- At A tip `259314e2`, the `StoreReadSnapshot` focused tests returned `34 passed, 2 warnings`. Its registered selection returned `selected=7 problems=0 improvements=0`. Frozen ownership, modifier, equipment, inventory and shared-replay returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0` and `990/0/0` respectively.
- Raw outputs are retained under `F:/paralls-verification/thread-a/m3-2-current-tip-20261127-01/`. This is current-tip mechanism evidence only. The current-tip full backend suite was not rerun for M3-2.
- M3-2 remains `待门禁`; no integration or main branch was modified.

### H-A-134 | M2-1 shared-mechanism read-path update | 2026-11-27

- Static inspection at A tip `bc639342` enumerated `OwnerCommitBuilder.build` production callers in Credential, Holdings, Ownership and Pool, plus `StoreReadSnapshot` callers in Credential and LandRight.
- These are trusted append-envelope and validation snapshot helpers. No subject-facing production query or `read_as(principal)` route was found. The evidence was appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`.
- This increment ran no tests and does not resolve M2-2 principal qualification, selector semantics, FactType visibility mapping or `known_time`.

### H-A-135 | M2-4 current-tip replay/startup revalidation | 2026-11-27

- At A tip `74a291c4`, `test_gameplay_event_replay.py` and `test_gameplay_projection_startup.py` returned `15 passed, 2 warnings` with explicit F-drive pytest basetemp.
- This is a mechanism-focused revalidation. It covers cursor/tail replay, stream revision continuity, failure without partial installation, checkpoint-free rebuild and checkpoint-plus-tail digest equality. No code changed and no current-tip full suite was run.
- Raw output is under `F:/paralls-verification/thread-a/m2-4-current-tip-20261127-01/`; M2-4 remains `待门禁`.

### H-A-136 | M6-1 current-tip Reaction revalidation | 2026-11-27

- At A tip `1e318bb5`, focused Reaction, Play Pattern and RulePack Validator tests returned `154 passed, 2 warnings`. The Reaction registered selection returned `selected=14 problems=0 improvements=0`; L5 dispatch runtime returned `selected=5 problems=0 improvements=0`.
- This is offline declaration/loader evidence only. Production asynchronous trigger scheduling, target authorization, cooldown/idempotency dispatch, UE transport and a complete siege run remain unverified. M6-1 remains `待门禁`.

### H-A-137 | M6-2 current-tip Pipeline revalidation | 2026-11-27

- At A tip `9f4cfd82`, focused RulePack Validator, Reaction and Play Pattern tests returned `154 passed, 2 warnings`. Pipeline selection returned `8/0/0`, ownership `24/0/0`, and shared-replay `990/0/0`.
- This confirms offline declaration and input-binding behavior. Production settlement, durable obligation execution/recovery and application activation remain unverified. M6-2 remains `待门禁`.

### H-A-138 | M6-3 current-tip Workflow revalidation | 2026-11-27

- At A tip `8ff452c7`, focused Workflow, RulePack Validator, Reaction and Play Pattern tests returned `162 passed, 2 warnings`. Workflow selection returned `8/0/0`, ownership `24/0/0`, and shared-replay `990/0/0`.
- This verifies offline declaration and package loading. Production workflow execution, durable obligation recovery and Gateway activation remain unverified. M6-3 remains `待门禁`.

### H-A-139 | M6-4 current-tip Play Pattern revalidation | 2026-11-27

- At A tip `90e72a67`, focused Play Pattern, RulePack Validator, Reaction and Workflow tests returned `162 passed, 2 warnings`. Play Pattern selection returned `12/0/0`, ownership `24/0/0`, and shared-replay `990/0/0`.
- This verifies offline declaration and package-loading behavior. Production application activation and combined pattern execution remain unverified. M6-4 remains `待门禁`.

### H-A-140 | M6-5 current-tip production-path regression | 2026-11-27

- At A tip `cd1b1c9b`, eight focused M6-5 test files returned `228 passed, 6 warnings`. Layered impact, production wiring and Information selections returned `26/0/0`, `6/0/0` and `25/0/0`; frozen Ownership and shared-replay returned `24/0/0` and `990/0/0`.
- This verifies local tested startup, command, Owner and replay paths. No production Gate values, deployment target, UE transport or complete external siege execution were supplied. `deadline_world_tick` remains unknown. The full backend suite was not rerun.
- Raw outputs are under `F:/paralls-verification/thread-a/m6-5-current-tip-20261127-01/`. M6-5 remains in progress.

### H-A-141 | M5-5 current-tip validator and registry revalidation | 2026-11-27

- At A tip `e002eb24`, five focused validator/registry/EventSchema files returned `165 passed, 2 warnings`. M5-5 selection returned `38/0/0`; frozen Ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all zero differences.
- The first invocation did not reach test execution because the explicit F-drive `--basetemp` parent directory was absent. After creating that run-owned directory, the identical test command passed.
- Raw outputs are under `F:/paralls-verification/thread-a/m5-5-current-tip-20261127-01/`. Formal Owner registry/compiler, invariant grammar, Resolver capability attestation, and `temporal_effects` remain unresolved; M5-5 remains in progress.

### H-A-142 | M5-3 current-tip package migration and archive revalidation | 2026-11-27

- At A tip `e09bcf1a`, package migration, EventSchema registry and M6-5 runtime focused tests returned `74 passed, 6 warnings`. Current M5-3 selection returned `23/0/0`, Ownership `24/0/0`, and shared-replay `990/0/0`.
- The M5-3 selection file now contains 23 nodes; this supersedes the older 22-node count in prior evidence. Production manifest trust source, cross-language hash canonicalization, production deployment, Gate values, UE transport and complete siege execution remain unverified.
- Raw outputs are under `F:/paralls-verification/thread-a/m5-3-current-tip-20261127-01/`. M5-3 remains in progress pending deployment inputs.

### H-A-143 | M2-2 event-time producer audit | 2026-11-27

- Static `rg -n event_time backend/app/gameplay backend/app/main.py` inventory and M6-5 call-path trace are recorded in `docs/verification/m2-2-event-time-producer-audit-20261127.md`.
- The only source-time producer is Information report publication. Morale propagates time only when the casualty source event already has one. The M6-5 Presence route does not pass a world tick, and signed physical receipts persist `physics_tick` without an established mapping to the session world-tick epoch. Facility and Presence source-time producers remain absent.
- This was static-only. No code or tests changed. M2-2 remains blocked on the shared principal/selector and FactType visibility contracts, subject-facing `read_as`, and authoritative event-time sources for the other domains.

### H-A-144 | M3-3 shared Owner replay receipt validation | 2026-11-27

- `owner_runtime_base.replay_duplicate` now validates committed result/transaction identity, idempotency record identity, committed event count and uniqueness, event resolution and exact transaction membership, optional expected event types, global sequence range, and resulting stream revisions before returning a duplicate receipt. Credential's duplicate path uses this shared validation with its existing event-type and error-code expectations.
- Code commit: `78fa4548` (`feat-owner-replay-validation`).
- Three failing-first Ownership tests proved absent validation for a missing event, event count mismatch, and missing transaction. Current focused shared/primary-domain tests returned `112 passed, 2 warnings`; tests for other helper callers returned `87 passed, 6 warnings`. The new M3-3 selection returned `9/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences.
- Evidence: `docs/verification/m3-3-shared-owner-replay-validation-20261127.md`. Full backend suite was not run. Replay paths bypassing `replay_duplicate` and remaining domain R2 promotions are not covered; M3-3 remains in progress.

### H-A-145 | M5-5 principal selector registration | 2026-11-27

- The current A worktree validates FactType `learnable_by` selector syntax at registration and rejects nested `group_of` selectors with `facttype_selector_nesting_invalid`. Existing Information `recipient_of(subject)` declarations remain accepted.
- This is schema registration only. It does not implement principal qualification sources, runtime selector evaluation, event-to-FactType visibility mapping, or `read_as`.
- Evidence: `docs/verification/m5-5-selector-registration-20261127.md`. Focused tests returned `218 passed, 6 warnings`; new selection `6/0/0`; 30 existing registered selections and frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections all returned zero differences. Full backend suite was not run.
- M2-2 remains blocked and M5-5 remains in progress.

### H-A-146 | M3-3 R2 replay path audit | 2026-11-27

- Static `rg` inventory at A tip `ea3c727f` confirms A-owned Credential, Ownership, LandRight, Holdings, Pool and package migration command paths use shared `replay_duplicate`.
- Repository-wide direct idempotency and custom duplicate paths remain in other domains and shared/forbidden files. `event_store.py`, `models.py`, `economy_runtime.py`, and `inventory_runtime.py` were not edited.
- Evidence: `docs/verification/m3-3-r2-replay-path-audit-20261127.md`. No tests ran. M3-3 remains in progress and is not globally R2-complete.

### H-A-147 | M2-2 compiled FactType event-schema reference retention | 2026-11-27

- The compiled immutable FactType now retains the optional `event_schema_ref` already validated by RulePack loading. Legacy/direct declarations without the field retain `None`.
- This gives a future visibility projection a read-only schema reference. It does not implement event-to-FactType mapping, principal qualification, selector evaluation, or `read_as`.
- Evidence: `docs/verification/m2-2-event-schema-ref-retention-20261127.md`. Registry/validator/EventSchema tests returned `168 passed, 2 warnings`; related package tests returned `44 passed, 6 warnings`; new selection `1/0/0`. M2-2 remains blocked.

### H-A-148 | M2-2 FactType event-schema reverse index | 2026-11-27

- `FactTypeRegistry` now exposes an immutable exact-reference index from validated `event_schema_ref` values to compiled FactTypes. It does not canonicalize aliases or infer event types.
- Evidence: `docs/verification/m2-2-event-schema-index-20261127.md`. Registry/RulePack/FactType/EventSchema tests returned `169 passed, 2 warnings`; related package tests returned `44 passed, 6 warnings`; new selection `1/0/0`.
- This remains a mapping input only. Principal qualification, visibility projection, `read_as`, and event-time producer gaps remain. M2-2 is blocked.

### H-A-149 | A tip full backend regression | 2026-11-27

- Current A tip `c821c558` full backend suite: `10,783 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1.
- The five failing node IDs were rerun at parent `e8c9f841` and all five failed there with the same failure families. No failure was attributed to the M2-2 FactType schema-ref retention or reverse-index changes.
- Evidence: `docs/verification/a-tip-full-backend-20261127.md`. This is merge-state regression evidence, not a full-suite pass. M2-2 remains blocked.
### H-A-150 | M3-3 A-owned current-tip replay audit | 2026-11-27

- At A tip `684b4b1f`, the A-owned migrated command paths use the shared `replay_duplicate` helper. The municipal drought assessment certificate path remains a special settlement-plan flow. Its durable payload digest derives from the complete `GameplayCommandEnvelope`, and its duplicate check validates the committed certificate against advisory, causation, and correlation fields after admission. No behavior was changed without a path-specific contract.
- Focused municipal certificate and shared-helper tests returned `17 passed, 2 warnings` under Python 3.12.2 with F-drive temporary data. Evidence: `docs/verification/m3-3-a-owned-current-tip-audit-20261127.md`.
- M3-3 remains in progress. Repository-wide R2 completion and the special path's contract-specific migration remain unverified.

### H-A-151 | M3-3 municipal certificate replay validation | 2026-11-27

- Commit `7ba82daf` routes municipal certificate retries through shared `replay_duplicate`, using the complete expected `GameplayCommandEnvelope` digest and explicit command, transaction, and event-type expectations. The retry check remains before current revision checks, preserving replay after the original commit advances source streams. Helper failures retain the path's rejected-result shape.
- TDD red exposed that an incomplete committed-event receipt returned generic `idempotency_key_reused`; the new path returns `ownership_replay_event_count_mismatch` without appending transactions or events. Final focused tests: `18 passed, 2 warnings`; new M3-3 selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections total `1,169/0/0`.
- Evidence and raw logs: `docs/verification/m3-3-municipal-certificate-replay-20261127.md`; `F:/paralls-verification/thread-a/m3-3-municipal-final-20261127-01/` and `F:/paralls-verification/thread-a/m3-3-municipal-frozen-20261127-01/`. Full backend suite was not run. M3-3 remains in progress because repository-wide direct/custom replay paths are not fully audited.

### H-A-152 | M3-3 Morale refold replay validation | 2026-11-27

- Commits `11fd1754` and `2d0ef9c6` route Morale casualty refold retries through shared `replay_duplicate`. The stored Pool digest is retained for retries because historical roster/life-state reads can advance after the original commit. Durable transaction, event count, event references, event type, sequence and resulting revisions are still validated.
- TDD red exposed that an incomplete committed-event receipt returned `morale_idempotency_key_reused`; the new path returns `morale_replay_event_count_mismatch` without writes. Focused tests: `27 passed, 2 warnings`; new selection `1/0/0`; frozen selections total `1,169/0/0`.
- Evidence and raw logs: `docs/verification/m3-3-morale-refold-replay-20261127.md`; `F:/paralls-verification/thread-a/m3-3-morale-r2-20261127-01/` and `F:/paralls-verification/thread-a/m3-3-morale-frozen-20261127-01/`. Full backend suite was not run. M3-3 remains in progress because repository-wide direct/custom replay paths are not fully audited.

### H-A-153 | M3-3 Facility and Presence replay validation | 2026-11-27

- Commit `32373b52` routes Facility layered impact, legacy Presence assessment, and signed-impact Presence retries through shared `replay_duplicate` validation. Presence accepts the two committed event shapes only on their corresponding streams and checks the original source-event relationship. Rejected damaged receipts leave the store snapshot unchanged.
- TDD red reproduced a committed Facility result with a truncated multi-event receipt and an `IndexError` on damaged Presence receipts. The four-node selection returned `4/0/0`. Facility/Presence/physical-input/M6-5 focused tests returned `76 passed, 6 warnings`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero differences.
- Evidence: `docs/verification/m3-3-facility-presence-replay-20261127.md`. Raw outputs are under `F:/paralls-verification/thread-a/m3-3-facility-presence-red-20261127-01/`, `m3-3-facility-presence-focused-20261127-01/`, `m3-3-presence-legacy-red-20261127-01/`, `m3-3-facility-presence-integration-20261127-01/`, and `m3-3-facility-presence-selections-20261127-01/`.
- Full backend suite was not run. M3-3 remains in progress because other direct/custom replay paths remain. Production Gate values remain unconfigured pending an authoritative deployment profile.

### H-A-154 | M3-3 Information report replay validation | 2026-11-27

- Commit `094669f1` routes the Information siege-report publication retry through shared `replay_duplicate` validation before follow-on delivery. Existing report-content matching remains, and recovery still publishes delivery using the original report's committed world tick.
- TDD red showed an empty committed-event receipt returning generic `information_report_idempotency_key_reused`. The new path returns `information_report_replay_event_count_mismatch` without changing the store snapshot. Information/M6-5 focused tests returned `51 passed, 6 warnings`; the new M3-3 selection returned `1/0/0`; the existing M6-5 Information selection returned `25/0/0`; frozen five selections returned `24/12/87/56/990`, all with zero differences.
- Evidence: `docs/verification/m3-3-information-report-replay-20261127.md`. Raw output: `F:/paralls-verification/thread-a/m3-3-information-report-red-20261127-01/`, `m3-3-information-report-focused-20261127-01/`, and `m3-3-information-report-selections-20261127-01/`.
- This does not cover Information knowledge-update or signed physical-input retries. Full backend suite not run; M3-3 remains in progress. Production Gate values remain unconfigured pending an authoritative deployment profile.

### H-A-155 | M3-3 signed physical-input replay validation | 2026-11-27

- Commit `81e047e0` routes signed physical-input retries through shared `replay_duplicate` before returning an existing receipt. It retains the v1/v2 event-type expectation, verifies the receipt-derived stream and payload, and keeps duplicate lookup ahead of v2 Presence source freshness checks.
- TDD red showed an empty committed-event list returning generic `siege_input_receipt_conflict`. The new path returns `siege_input_replay_event_count_mismatch` without changing the store snapshot. Focused physical-input/Facility/Presence/M6-5 tests returned `77 passed, 6 warnings`; M3-3 selection `1/0/0`; M6-5 impact-gate selection `26/0/0`; frozen five selections `24/12/87/56/990`, all with zero differences.
- Evidence: `docs/verification/m3-3-physical-input-replay-20261127.md`. Raw outputs: `F:/paralls-verification/thread-a/m3-3-physical-input-red-20261127-01/`, `m3-3-physical-input-focused-20261127-01/`, and `m3-3-physical-input-selections-20261127-01/`.
- This does not complete M3-3 or the full backend suite. Other direct/custom replay paths remain; production Gate values remain unconfigured pending an authoritative deployment profile.

### H-A-156 | M3-3 Information knowledge replay and B checkpoint-tail delivery | 2026-11-27

- A commit `33a1c38a` routes Information knowledge-update retries through shared `replay_duplicate` validation. A damaged receipt is rejected without changing the durable snapshot. B commits `a61c93ad` and `a1719826` were selectively cherry-picked as A commits `07db5404` and `400d4ff9`; the knowledge event now persists its existing top-level `event_time`, and durable checkpoint-plus-tail replay is covered by a new test. B's selection update in `e185cfa8` was already present on A and required no duplicate commit.
- After the selective integration, Information/M6-5/checkpoint focused tests returned `53 passed, 6 warnings`; M3-3 knowledge selection `1/0/0`; B `siege_information` selection `26/0/0`; M6-5 Information report selection `25/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero differences.
- Evidence: `docs/verification/m3-3-information-knowledge-replay-20261127.md`; raw output `F:/paralls-verification/thread-a/information-b-replay-a-tip-20261127-01/`. Python 3.12.2 and A-worktree import path were verified; all temporary paths were on F:.
- `integration` was not modified. M3-3 remains in progress because other direct/custom replay paths remain. M6-5 remains in progress because production Gate values, deployment target, live Unreal transport and complete siege execution remain unverified; `deadline_world_tick` is unknown.
### H-B-010 | Information durable checkpoint-tail replay verification | 2026-11-27

- B verified on A baseline `99c7be5f5b290e82f4f2f4d70ea0ac40d7499851` that the recipient-private report and SocialDelivery state can be checkpointed, an Information knowledge event can be appended as tail, and durable reopen preserves a checkpoint-plus-tail projection equal to full replay.
- Snapshot restoration rejects a missing report event and a report event ID changed while its committed transaction still refers to the original ID. Report, delivery and knowledge transaction principals and the knowledge input revision vector are asserted.
- Focused Information replay/runtime/production-wiring tests returned `24 passed, 6 warnings`. The L5-generated knowledge event now stores the existing top-level `event_time`; event type and payload schema are unchanged.
- Full backend regression returned `10,769 passed, 22 failed, 2 skipped, 2 xfailed`, exit 1. Seventeen failing nodes reproduced on the unchanged A parent. Five others passed when isolated on both parent and current worktrees after failing only in the full-suite run context. No full-suite pass is claimed. Details and logs are in `docs/verification/information-replay-20261127/evidence.md` and `F:/paralls-verification/thread-b/information-replay-20261127-a99c7b/`.
- This evidence does not cover `read_as`, full visibility semantics, production Gate values, live Unreal input or complete siege execution. The Information unit remains pending gate.

### H-A-157 | M2-2 event-schema reference resolution increment | 2026-11-27

- Commit `c55b009fa601f0334345741f1fcb3d8dc5e08948` exposes exact `(event_type, schema_version)` keys for explicitly registered schema references. `require_event_schema_ref` reuses the mapping, preserves registry checks, and retains the legacy Credential reference behavior. This gives a future FactType projection reader a stable mapping input; no inference or visibility policy was added.
- EventSchema, RulePack, FactType, and Holdings focused tests returned `174 passed, 2 warnings`. All 40 registered selections and all five frozen selections returned zero problems and improvements. The frozen set covered 1,169 nodes. Full backend at the commit returned `10,794 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1.
- Four full-suite failures reproduced at the parent: unavailable `tokenizers`, two Godot parser failures, and a population readiness report missing `resource_bounds`. The recovery subprocess failure was caused by inherited malformed `GIT_CONFIG_COUNT` values and passed on the parent with `GIT_CONFIG_COUNT=0`. The full-suite ASGI timeout passed on both parent and current commit when isolated. No full-suite pass is claimed.
- Evidence: `docs/verification/m2-2-event-schema-ref-resolution-20261127.md`; new U11 selection `docs/verification/selection/m2-2-event-schema-ref-resolution.json`; raw output under `F:/paralls-verification/thread-a/m2-2-event-schema-resolution-20261127-01/` through `...-07/`.
- M2-2 remains blocked. The runtime event-to-FactType/visibility consumer, principal qualification and selector execution, reader classification, subject-facing `read_as`, and cross-domain authoritative event-time producers remain incomplete. U7 is not complete.

### H-A-158 | M2-2 Facility and Presence event-time producers | 2026-11-27

- Commit `35cf812a88ae970ac899e43bae734a507c0de87f` reads the trusted M6-5 `world_tick_provider` only for a new signed input. Physical input events persist that time; Facility and Presence derived facts reuse the persisted input time. Exact retries do not call the provider again. Legacy inputs without `event_time` remain readable and retain unknown time.
- TDD red showed that an exact retry consumed a second tick. Focused M6-5/Facility/Presence/physical-input tests returned `83 passed, 6 warnings`. New selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems or improvements.
- Current full backend returned `10,797 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Parent `357cbdea` comparison under `GIT_CONFIG_COUNT=0` reproduced four failures among five selected nodes. The remaining recovery node passed under clean Git configuration and also passed alone on current. `cold_ready` failed its resource bound in isolation, while the full run reported `KeyError: resource_bounds`. This is not a full-suite pass.
- Evidence: `docs/verification/m2-2-facility-presence-event-time-20261127.md`; raw outputs under `F:/paralls-verification/thread-a/m2-2-event-time-owner-producers-20261127-08/` through `...-13/` and `F:/paralls-verification/thread-a/m2-2-facility-presence-event-time-20261127-01/`.
- M2-2 remains blocked on principal qualification and selector evaluation, the runtime event-type-to-FactType/visibility consumer, reader classification, the subject-facing `read_as` entry point, and inventory of other migrated-domain event-time sources. U7 is not complete.

### H-A-159 | M2-2 exact event-schema to FactType candidate index | 2026-11-27

- Commit `b42a1c2420f7c808944243120ec50a27663e9ac6` adds an immutable exact `(event_type, schema_version)` index over compiled FactType schema references. Shared schema references retain all candidates, and the legacy Credential alias resolves.
- Focused registry/RulePack/FactType/EventSchema/Holdings/selector tests returned `147 passed, 2 warnings`; the new selection returned `2/0/0`; related schema selections returned `2/0/0`, `1/0/0`, and `1/0/0`; principal-selector registration returned `6/0/0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990` with zero differences.
- Evidence: `docs/verification/m2-2-facttype-event-mapping-20261127.md`; raw outputs under `F:/paralls-verification/thread-a/m2-2-facttype-event-mapping-focused-20261127-01/` and `F:/paralls-verification/thread-a/m2-2-facttype-event-mapping-20261127-01/`.
- This index returns candidates only. It does not establish instance FactType attribution, visibility, selector evaluation, or subject-facing `read_as`. M2-2 remains blocked and U7 remains incomplete. Full backend suite was not run for this increment.

### H-A-160 | M2-2 migrated-domain event-time source inventory | 2026-11-27

- Static repository search found event-time writes in Information report/knowledge publication and M6-5 signed physical input; derived Facility, Presence, and Morale events preserve their committed source event time. Ownership/Credential have no `GameplayEvent.event_time` producer in their runtimes. Their Bond/Credential `world_tick` fields are for term/expiry semantics and cannot substitute for event occurrence time.
- Legacy inputs and casualty events without time remain unknown. No time was inferred from global sequence, stream revision, or Bond expiry ticks. `embodied_interaction_session_service.py` has a separate `known_time` payload field and is not part of the `GameplayEvent.event_time` producer set.
- Evidence: `docs/verification/m2-2-event-time-source-audit-20261127.md`. Static only; no tests ran.
- The current A-side source inventory is recorded. M2-2 remains blocked on trusted principal qualification/selector execution, FactType/visibility enforcement, classifying future migrated readers, and subject-facing `read_as`. U7 is incomplete.

### H-A-161 | M2-2 authenticated principal source and bounded read recommendation | 2026-11-27

- Static tracing found `WebSocketSessionAuthService` binding a deployment-verified or trusted-loopback `principal_ref` and fixed `allowed_actor_refs` into backend-held connection state. Existing session projection checks resolve the current binding before authorizing an actor scope.
- This supplies a potential trusted identity root for a recipient-private read. It does not supply faction, role, group, `owner_of`, or `holder_of` qualifications, and it is not itself the gameplay `read_as` mechanism.
- Recommendation: first implement a narrow recipient-private read using the authenticated binding and explicit actor scope. Add other selectors only when their owning fact sources can resolve historical qualifications. Do not accept qualifications from request payloads. Measure a bounded query under D6 before expanding event history reads.
- Evidence: the authenticated principal source follow-up in `docs/verification/m2-2-read-as-contract-audit-20261126.md`. Static only; no tests ran. M2-2 remains blocked and U7 is incomplete.

### H-A-162 | M2-2 Information recipient-private read slice | 2026-11-27

- A adds an Information-only report read and a `information_report_read` WebSocket message. The current backend-issued binding must authorize the requested actor, the current server world clock bounds `as_of_tick`, and the client cannot supply a principal or selector qualification.
- The read verifies the deterministic Information report and SocialDelivery streams, Owner transaction principals, recipient visibility, source revision, event time, known time, delivery window, expiry, and revocation. Missing/unknown or malformed evidence returns unavailable. The result includes FactType, Information Owner, source revision, event_time, known_time, and freshness.
- Revocation lookup is event-type filtered because the existing P5 revocation contract has no recipient/source index. It may scan all matching revocation events. No event-store/storage-core change or persistent event contract change was made.
- Focused Information/checkpoint/wiring/WebSocket tests returned `41 passed, 6 warnings`; new selection `5/0/0`; frozen five selections returned `24/12/87/56/990` with zero differences. Full backend suite was not run.
- D6's existing durable fixture scan ran in two independent processes. Both 4,096-event rows exceeded the provisional 40 ms p95; run 2 also exceeded the provisional 1.10 ratio for one 256-event and one 1,024-event row. This diagnostic does not measure the new authorization path or a production workload and does not pass D6. One first-run fixture accidentally landed on D and was moved to F; the D source directory is absent.
- Evidence: `docs/verification/m2-2-information-report-read-20261127.md`; exact-commit focused output is in `F:/paralls-verification/thread-a/m2-2-information-read-20261127-13/`, independent WebSocket rerun in `...-12/`, frozen selections in `...-08/`, and P-1 scan in `...-11/`; D6 results are in `F:/paralls-verification/thread-a/m2-2-d6-durable-visibility-20261127-01/` and `...-02/`.
- M2-2 remains blocked. This narrow Information route is not generic `read_as` and does not complete U7. Generic selector qualification, FactType/visibility enforcement, broader owner-backed reads, revocation lookup cost, and real workload D6 evidence remain open.
- Code commit: `8faeab2331187b3e13f3c2583fb8c3f6087dd090`. The registered 5-node selection points to this exact code commit. P-1 five-family scan of staged code additions reported zero credential-pattern hits.

### H-A-163 | M2-2 compiled FactType identity metadata | 2026-11-27

- Commit `57d8f4f4b21f985282f472633e6e193a8641e6a8` retains the validated FactType `identity` field in compiled runtime metadata. The new assertion failed first with `AttributeError`; the full RulePack validator module then returned `132 passed, 2 warnings`.
- The registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements.
- The full backend suite returned `10,790 passed, 20 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fourteen nested evidence cases failed under the deeply nested F-drive TEMP path, and the recovery measurement inherited an empty `GIT_CONFIG_VALUE_0`. A short-TEMP, process-clean rerun of the evidence test module, recovery measurement and runtime-process node returned `42 passed, 2 warnings`. Four other environment/known failure families remain in the full-suite log. This is not a full-suite pass.
- Evidence: `docs/verification/m2-2-facttype-identity-20261127.md`; full-suite raw output is under `F:/paralls-verification/thread-a/m2-2-facttype-identity-20261127-02/full-backend/`; corrected rerun is under `F:/paralls-verification/thread-a/m2-2-facttype-identity-20261127-03/`.
- This only preserves schema metadata. Event-to-instance mapping, historical principal qualification, selector evaluation, runtime visibility enforcement and generic `read_as` remain incomplete. M2-2 remains blocked and U7 is not complete.

### H-A-164 | M2-2 FactType instance resolution | 2026-11-27

- Commits `9520808e0a67919663d1d167efa389b2fdffb431` and `244a120920fc197ef9721bac34992226255e959b` add `FactTypeRegistry.resolve_event_fact_type` and reject an explicitly null payload `fact_type`. Resolution requires an exact event type/version candidate and a FactType-ID `stream_id`; registered wildcard scopes resolve to the concrete stream reference. A present payload `fact_type` must agree with the stream. Legacy domain stream IDs, unknown or ambiguous candidates, and conflicts return `None`.
- This follows the formal event envelope (`stream_id = FactType ID`) and does not change persisted events or existing callers. It resolves formal Pool-shaped events, including a shared schema where payload `fact_type` selects one of several candidate FactTypes.
- Focused resolver tests returned `5 passed`; RulePack/FactType rejection/Holdings registry modules returned `178 passed, 2 warnings`. Registered selection `5/0/0`; frozen ownership/modifier/equipment/inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Full backend suite not run for this increment.
- Evidence: `docs/verification/m2-2-facttype-instance-20261127.md`; raw runs under `F:/paralls-verification/thread-a/m2-2-facttype-instance-20261127-01/` through `-08/` and `F:/paralls-verification/thread-a/m2-2-facttype-null-20261127-01/` through `-02/`.
- Information and legacy Credential events with domain-specific stream IDs do not resolve through this contract. Historical selector qualification, runtime visibility enforcement, and generic `read_as` remain open; M2-2 remains blocked and U7 incomplete.

### H-A-165 | Information checkpoint-tail current-tip recheck | 2026-11-27

- At A tip `a3e9bc3fcc3ee9aa6af17c99b635f86dc976a9c5`, Information replay/runtime/production-wiring tests returned `30 passed, 6 warnings`, exit 0. The registered `siege_information` selection returned `selected=26 problems=0 improvements=0`.
- Python `3.12.2` was run from `F:\codex-temp\thread-a-python312\Scripts\python.exe`; SQLite `3.43.1`; `app.__file__` resolved to this A worktree. `PYTHONPATH`, all temporary/cache paths, and outputs were on F:.
- The tested B checkpoint-tail contribution was already present in A through prior selective commits; no duplicate cherry-pick or code change was needed. This recheck did not rerun the frozen five selections or the full backend suite.
- Evidence and raw logs: `docs/verification/m3-3-information-knowledge-replay-20261127.md` and `F:/paralls-verification/thread-a/information-replay-current-tip-20261127-01/`. M2-2/U7 and M3-3 remain open. `integration` was not modified.

### H-A-166 | M2-2 Information knowledge recipient read | 2026-11-27

- Commit `ebb28f737840f5786c3c5789d68d7c5458f57847` adds the recipient-private `information_knowledge_read` WebSocket message and its Information-owned reader. Access is anchored to the active bound session actor and server world clock. The reader validates the report, recipient-private delivery, knowledge transaction, causation relationship and source revision vector before returning `report_knowledge` with `event_time`, `known_time` and freshness.
- Exact-tip focused Information runtime, checkpoint-tail replay, production-wiring and WebSocket tests returned `42 passed, 6 warnings`. The existing five-node Information recipient-read frozen selection returned `selected=5 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python 3.12.2 and the A-worktree import path were verified; temporary paths were on F:.
- Evidence and raw output: `docs/verification/m2-2-information-knowledge-read-20261127.md` and `F:/paralls-verification/thread-a/m2-2-information-knowledge-read-20261127-04/`.
- This adds a bounded Information consumer only. Generic `read_as`, historical selector qualification, FactType-wide visibility execution, legacy stream attribution, U7 and full backend regression remain unverified. M2-2 stays blocked. `integration` was not modified.

### H-A-167 | M2-2 Information `read_as` wiring | 2026-11-27

- Commit `97c21f06b2e00e69926e6e77515aa967bae4c805` adds `GameplayReadAs` and routes the report and report-knowledge WebSocket reads through it. It accepts only the two registered Information FactTypes with private visibility and `recipient_of(subject)`, exact scope keys, the session-bound character, and the server world tick. The Information authority validates the recipient-private source chain and revision evidence.
- Focused Information runtime, checkpoint-tail, production-wiring, WebSocket, and M6-5 tests returned `81 passed, 6 warnings`; the new 3-node selection returned `3/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. All temporary/output paths were on F:.
- Evidence: `docs/verification/m2-2-information-read-as-20261127.md`; raw outputs under `F:/paralls-verification/thread-a/m2-2-read-as-info-20261127-01/`.
- This does not implement historical qualification for other selectors, FactType-wide visibility execution, legacy domain-stream attribution, or full U7. The full backend suite was not run. M2-2 remains blocked; `integration` was not modified.

### H-A-168 | M2-2 reject unsupported visibility models | 2026-11-27

- Commit `e941b91b` rejects non-null `delay`, `delay_model`, `distortion`, and `distortion_model` declarations when the registered Information reader has no executor for them.
- TDD red showed an Information FactType with a distortion declaration still returned a projection. After the guard, focused Information/checkpoint/wiring/WebSocket/M6-5 tests returned `81 passed, 6 warnings`; the Information selection returned `3/0/0`; frozen five selections totaled `1,169/0/0`.
- Evidence is appended to `docs/verification/m2-2-information-read-as-20261127.md`; raw output is under `F:/paralls-verification/thread-a/m2-2-read-as-info-20261127-02/` and `...-03/`.
- Delay/distortion models remain unimplemented. M2-2 remains blocked and U7 incomplete; the full backend suite was not run.

### H-A-169 | M2-2 explicit secret/debug visibility denial | 2026-11-27

- Commit `76a55dd2169b2834de9bbc53693f2a24bc3ea503` makes `secret` and `debug_only` visibility return the explicit `read_as_visibility_forbidden` error before invoking an Information reader.
- TDD red showed these classes already failed closed but were classified as generic qualification failures. The new assertions require the explicit visibility-denial code for both classes.
- Focused tests returned `81 passed, 6 warnings`; Information selection `3/0/0`; frozen five selections totaled `1,169/0/0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence is in `docs/verification/m2-2-information-read-as-20261127.md`; raw outputs are under `F:/paralls-verification/thread-a/m2-2-information-class-denial-20261127-01/` and `...-02/`.
- No debug access path or other selector qualification was added. M2-2 remains blocked and U7 incomplete; full backend suite not run.

### H-A-170 | M2-1 Information subject-read classification | 2026-11-27

- At A tip `805ec421`, static call-path inspection confirmed that `information_report_read` and `information_knowledge_read` are principal-facing WebSocket reads through `GameplayReadAs`. Both enforce active session binding, allowed actor membership, live lease and server world-clock bounds before requesting recipient-private Information FactTypes; the Information authority checks the committed recipient/report/delivery/knowledge chain.
- The current classification is appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`. This corrects earlier snapshots that predated the reader wiring. No tests were run for this static documentation update.
- This narrow Information reader does not complete generic selector qualification, FactType-wide visibility enforcement, legacy stream attribution, other-domain reader classification, or U7. M2-2 remains blocked; `integration` was not modified.

### H-A-171 | M6-5 production Gate input audit | 2026-11-27

- Static inspection of the read-only formal siege demo definition and PRD found the four-layer `impact_gate` order and `gate-03` target, but no authoritative numeric durability, breach, reset, or impact-delta values. The searched PRD also supplied no numeric profile.
- The tracked `.env.example` profile uses the locally exercised `gate-03` values but labels them demonstration-only. `SIEGE_FACILITY_GATE_PROFILES_JSON` is already parsed by settings; an empty profile leaves Facility unconfigured. No production target or manifest was found. Evidence: `docs/verification/m6-5-gate-production-input-audit-20261127.md`.
- No source code, production config, or tests changed. Production Gate configuration remains open pending an authorized per-Gate parameter table and the deployment target that loads it. The demo values were not promoted. M6-5 remains in progress; `integration` was not modified.

### H-A-172 | M3-1 current-tip revalidation | 2026-11-27

- At A tip `caa062aa`, the `OwnerCommitBuilder`, Ownership, and Credential focused tests returned `23 passed, 2 warnings`. The frozen Ownership selection returned `24/0/0`; shared-replay returned `990/0/0`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pytest temp and raw output are under `F:/paralls-verification/thread-a/m3-1-current-tip-20261127-03/`.
- This is M3-1 slice-level evidence. The full backend suite was not run; M3-1 remains `待门禁`, and `integration` was not modified.

### H-A-173 | Current A-tip full backend regression | 2026-11-27

- At A tip `3e87cadb`, `backend/tests` returned `10,806 passed, 11 failed, 2 skipped, 2 xfailed, 227 warnings` in `1494.01s`, exit 1. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. All temp and raw output paths were on F:. The raw full log is `F:/paralls-verification/thread-a/a-tip-backend-full-20261127-01/full.log`.
- Seven nested `test_population_harness_evidence.py::test_nested_gameplay_evidence[...]` failures were `FileNotFoundError` under the long F-drive temp root. The exact seven-node family passed with short temp root `F:/paralls-verification/thread-a/p3/` (`7 passed, 33 deselected, 2 warnings`). The full run itself remains exit 1.
- The remaining four failures are missing optional `tokenizers`, the existing Task45 and Task8 Godot parser/type-resolution probes, and the previously recorded out-of-scope `test_cold_ready` resource-bound failure. Prior parent evidence for these failure families is recorded under H-A-129/H-A-098; this follow-up did not rerun them on a parent.
- Evidence: `docs/verification/a-tip-full-backend-20261127.md`. No full-suite pass is claimed; `integration` was not modified.

### H-A-174 | M2-1 Holdings and Pool read-path classification | 2026-11-27

- At A tip `a3d347ff`, static call tracing classified Holdings and Pool reads. Holdings `_read` and Pool `_read` are internal Owner-command preconditions; `HoldingsAuthorityService.project` has no production caller in `backend/app`. Facility and Morale `PoolProjector` uses are trusted settlement/rebuild inputs, and no subject-facing Holdings/Pool query route was found in `main.py`.
- The current-tip classification is appended to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`. This is static-only and does not establish absence of callers outside the inspected application tree. No tests ran.
- M2-2 generic `read_as`, selector qualification, FactType-wide visibility enforcement, legacy stream attribution, and U7 remain incomplete. M2-1 stays open for newly migrated reads; `integration` was not modified.

### H-A-175 | M3-3 current-tip Information replay and remaining SocialDelivery paths | 2026-11-27

- Refreshed `origin/thread-b/information-replay-20261127` at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`. Its `event_time` write and checkpoint-tail test are already present on A through `07db5404` and `400d4ff9`; the `e185cfa8` selection content is already equivalent on A. No B commits were newly applied.
- At A tip `9ee5c74a`, current-tip focused Information/checkpoint/wiring/M6-5 tests returned `70 passed, 6 warnings`; M3-3 Information knowledge selection returned `1/0/0`; `siege_information` returned `26/0/0`. Python 3.12.2, SQLite 3.43.1 and the A-worktree import path were verified. Full backend suite and frozen five selections were not rerun. Evidence and raw output are recorded in `docs/verification/m3-3-information-knowledge-replay-20261127.md` and `F:/paralls-verification/thread-a/a-continuation-20261127-02/`.
- Static inspection found direct retry handling in `SocialDeliveryAuthority.record_delivery` and `expire_delivery` (`backend/app/gameplay/p5/social_delivery.py:94-110,199-212`). These paths do not use `replay_duplicate`; the delivery path does not validate the durable transaction/event set before returning the prior receipt. The expiry path checks selected event fields and transaction ID but does not validate the transaction's committed event references. `BOUNDARIES.md` does not assign this file to A, so A has not changed it. M3-3 still needs this file's owner to confirm responsibility and add R2 coverage.
- `integration` was not modified.

### H-A-176 | M3-3 SocialDelivery replay validation | 2026-11-28

- Under the user's continuing full authorization, A took the two unassigned paths in `backend/app/gameplay/p5/social_delivery.py` and routed `record_delivery` and `expire_delivery` duplicate handling through `replay_duplicate`. The shared helper now validates transaction identity, committed event references, count, sequence and revisions before replay returns. Existing semantic payload checks and legacy/current recorded event support remain.
- TDD red reproduced both paths accepting a receipt whose durable transaction `command_id` disagreed with the result. Focused SocialDelivery/caller/Information tests returned `69 passed, 6 warnings`; the new selection returned `2/0/0`; frozen five selections returned `1,169/0/0`; all 47 registered selections completed with zero differences.
- Current-tip focused rerun at documentation commit `617e965a` returned `80 passed, 6 warnings` across SocialDelivery, its caller, and Information production/siege readers. Raw output: `F:/paralls-verification/thread-a/m3-3-social-delivery-followup-20261128-01/focused.log`.
- Full backend suite returned `10,805 passed, 14 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Ten failed cases passed isolated short-path/clean-environment reruns. Four failure families match the prior A-tip record. A parent full-suite comparison was not run. Evidence: `docs/verification/m3-3-social-delivery-replay-20261128.md`; raw output under `F:/paralls-verification/thread-a/m3-3-social-delivery-20261127-04/` through `...-08/`.
- P-1 final supplemental scan checked the 6 documentation lines added after the 155-line branch scan, with zero hits for assignment-shaped secrets, AWS access keys, GitHub tokens, JWTs and private-key headers. Raw output: `F:/paralls-verification/thread-a/m3-3-social-delivery-followup-20261128-04/p1-scan.log`.
- M3-3 remains in progress because other direct/custom replay paths need ownership and contract review. `BOUNDARIES.md` and `integration` were not modified.

### H-A-177 | M2-1 SocialDelivery / Information read-path classification | 2026-11-28

- At A tip `1c41fb5c`, static tracing found `SocialDeliveryAuthority.view_for` is consumed by `InformationAuthority.update_knowledge` to validate a recipient's committed delivery and by the scoped checkpoint/tail participant to reconstruct a recipient projection. No production transport route exposes the generic SocialDelivery projection directly.
- Principal-facing Information report and knowledge reads remain behind the registered Information FactTypes and session-bound `GameplayReadAs` WebSocket handlers. The SocialDelivery projection is an internal validation/reconstruction input, not a second query authority.
- Evidence: `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`. Static-only; no tests ran. M2-2's generic selector qualification, FactType-wide visibility enforcement, legacy attribution, and U7 remain open. `integration` was not modified.
- P-1 scan of this documentation increment found zero hits in all five credential-pattern families. Raw output: `F:/paralls-verification/thread-a/m2-1-read-path-20261128-01/p1-scan.log`.

### H-A-178 | M3-1 current-tip revalidation | 2026-11-28

- At A tip `a1be4c25`, OwnerCommitBuilder/Ownership/Credential tests returned `23 passed, 2 warnings`; frozen ownership and shared-replay selections returned `24/0/0` and `990/0/0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified.
- Full backend suite was not rerun. M3-1 remains `待门禁`; this is current-tip focused and frozen-selection evidence only.
- Evidence and raw logs: `docs/verification/m3-1-owner-commit-builder-20261122.md` and `F:/paralls-verification/thread-a/m3-1-current-tip-20261128-01/`.
- P-1 scan of the staged M3-1 evidence increment found zero hits across all five credential-pattern families. Raw output: `F:/paralls-verification/thread-a/m3-1-current-tip-20261128-03/p1-scan.log`.

### H-A-179 | M2-2 visibility denial ordering | 2026-11-28

- Code commit `95a56461b7502f9c9d681c9c8429c3c6575d51ed` moves unsupported delay/distortion and `secret`/`debug_only` checks before domain reader dispatch. TDD RED reproduced `read_as_fact_type_reader_unavailable` masking the required `read_as_visibility_forbidden`; GREEN related tests returned `32 passed, 6 warnings`.
- All 47 registered selections and frozen five (1,169 nodes) returned zero problems and improvements. Full backend run returned `10,813 passed, 6 failed, 2 skipped, 2 xfailed`; all six failed node IDs reproduced at parent `f709f82eb041affad7e99f39e5e33c3f479ba914`. The full suite is not green.
- Evidence: `docs/verification/m2-2-visibility-denial-order-20261128.md`; raw output under `F:/paralls-verification/thread-a/m2-2-read-as-metadata-order-20261128-03/` through `...-08/`.
- M2-2 remains blocked on historical selector qualification, FactType-wide visibility filtering, legacy domain stream attribution, broader Owner-backed readers, and U7. No integration change.

### H-A-180 | M3-3 SocialFactAuthority public-milling acknowledgment replay | 2026-11-28

- Under the user's continuing full authorization, A updated the unassigned `backend/app/gameplay/p5/social_knowledge.py` public-milling acknowledgment retry path to call shared `replay_duplicate`. No `BOUNDARIES.md` change was made. Code commit: `93aa11274730e09830171ea59746f3abb623349b`.
- TDD RED reproduced an invalid successful retry after the durable transaction's `command_id` diverged from the receipt. GREEN focused tests returned `30 passed, 2 warnings`; unit selection `1/0/0`; frozen five selections `1,169/0/0`. The 48 manifests present during the registered-selection sweep returned zero differences; the added one-node selection was run separately and also returned `1/0/0`.
- Full backend suite returned `10,800 passed, 20 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fourteen nested gameplay-evidence failures passed with short F-drive TEMP (`14 passed, 2 warnings`). Six other failures remain: optional `tokenizers`, Task45 Godot probe, `test_cold_ready`, process outbox recovery `[before_done]`, recovery measurement, and Task8 Godot probe. No parent full-suite comparison was run. Full raw output: `F:/paralls-verification/thread-a/m3-3-social-knowledge-20261128-04/full-backend.log`.
- Evidence: `docs/verification/m3-3-social-knowledge-public-milling-replay-20261128.md`. M3-3 remains in progress; this increment closes only this retry path. No push or integration modification.

### H-A-181 | M3-3 SocialFactAuthority completed-handshake replay | 2026-11-28

- Under the user's continuing full authorization, A updated the unassigned `backend/app/gameplay/p5/social_knowledge.py` completed-handshake retry path to validate its durable transaction and event references through `replay_duplicate`. No `BOUNDARIES.md` change was made. Code commit: `f431c8969025ebc0b409183c5ff769251fc19246`.
- TDD RED reproduced an invalid successful retry when the durable transaction `command_id` diverged from the receipt. GREEN focused tests returned `39 passed, 6 warnings`; the registered unit selection returned `1/0/0`.
- Full backend suite returned `10,802 passed, 19 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fourteen nested gameplay-evidence nodes passed with short F-drive TEMP (`14 passed, 2 warnings`). Five other failures remain: missing optional `tokenizers`, Task45 Godot probe, `test_cold_ready`, recovery measurement, and Task8 Godot probe. The outbox `[before_done]` failure from the prior run passed in this run. No parent full-suite comparison was run. Raw output: `F:/paralls-verification/thread-a/m3-3-social-handshake-20261128-04/full-backend.log`.
- Evidence: `docs/verification/m3-3-social-handshake-replay-20261128.md`. M3-3 remains in progress; this closes only the handshake retry path. No push or integration modification.

### H-A-182 | M3-3 SocialFactAuthority resolve replay | 2026-11-28

- Under the user's continuing authorization, A updated the unassigned `backend/app/gameplay/p5/social_knowledge.py` direct `resolve` duplicate path to validate its durable transaction, command/transaction IDs, event references, and event types through shared `replay_duplicate`. The existing `idempotency_key_reused` zero-write rejection is preserved. Code commit: `8b75524073978f8608ebd229002b37844b65be00`; no boundary file changed.
- TDD RED reproduced a corrupted durable transaction returning `committed_success`. GREEN focused P5 social knowledge tests returned `22 passed, 2 warnings`; new unit selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend suite returned `10,817 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The five failures were missing optional `tokenizers`, Task45 Godot parser errors, `test_cold_ready` missing `resource_bounds`, recovery measurement missing `GIT_CONFIG_VALUE_0`, and Task8 Godot parser errors. All five reproduced at parent `f34dd3a6` in a targeted five-node run; this was not a parent full-suite run.
- Evidence: `docs/verification/m3-3-social-resolve-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-social-resolve-20261128-01/`. M3-3 remains in progress because other direct/custom replay paths remain. No push or `integration` change.

### H-A-183 | M3-3 private follow-on replay | 2026-11-28

- Under the user's continuing authorization, A routed the legacy milling and package-generic workshop private follow-on retry branches through durable receipt validation in `backend/app/gameplay/p5/social_knowledge.py`. The existing two actor-private event contract and `private_follow_on_idempotency_key_reused` zero-write rejection remain. Code commit: `c48503c196b1617d5383ec3be83500aae2414f60`; no boundary file changed.
- TDD RED reproduced both branches returning `committed_success` after the durable transaction `command_id` diverged from the receipt. GREEN focused tests returned `44 passed, 2 warnings`; new unit selection `2/0/0`; frozen five selections `1,169/0/0`.
- Full backend suite returned `10,819 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The five failures were missing optional `tokenizers`, Task45 Godot parser errors, `test_cold_ready` missing `resource_bounds`, recovery measurement missing `GIT_CONFIG_VALUE_0`, and Task8 Godot parser errors. All five reproduced at direct parent `8b755240` in a targeted five-node run; this was not a parent full-suite run.
- Evidence: `docs/verification/m3-3-social-private-follow-on-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-private-follow-on-20261128-01/`. M3-3 remains in progress because other direct/custom replay paths remain. No push or `integration` change.

### H-A-184 | M3-3 scripted mystery case phase/outcome replay | 2026-11-28

- Under the user's continuing authorization, A updated `backend/app/gameplay/p5/scripted_mystery_case_runtime.py` so `_append_phase` and `resolve_outcome` validate duplicate receipts through shared `replay_duplicate`, then verify request payload identity and causal metadata. Corrupt transaction metadata and changed retry payloads return `idempotency_key_reused` without writes. Code commits `b6ca607d` and `8e6d70df`; no boundary file changed.
- TDD RED reproduced both paths returning `committed=True` after the append result `command_id` diverged from the durable transaction. Final-tip focused Stormnight tests returned `26 passed, 2 warnings`; the registered selection returned `2/0/0`; frozen five selections returned `1,169/0/0`.
- Full backend at `b6ca607d` returned `10,821 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The five failed nodes were calibration repair contract, Task45 Godot probe, `test_cold_ready`, recovery measurement, and Task8 Godot probe. All five reproduced with the same node IDs and failure types at direct parent `15a25e07`; this was not a parent full-suite run. Final context refinement `8e6d70df` was not covered by a full backend rerun.
- P-1 branch-addition scan found zero credential hits after excluding three explicit test-fixture placeholders; the scan reported their hashes and `public=no` without emitting matched values. Evidence: `docs/verification/m3-3-scripted-mystery-case-replay-20261128.md` and `F:/paralls-verification/thread-a/m3-3-scripted-mystery-case-replay-20261128-01/p1-scan-branch-delta.log`. M3-3 remains in progress. `integration` unchanged.

### H-A-185 | M3-3 action-window durable replay | 2026-11-28

- Under the user's continuing authorization, A updated the unassigned `backend/app/gameplay/p5/investigation_conflict.py` `resolve_action_window` duplicate path to validate its durable receipt through shared `replay_duplicate`. It now verifies the transaction identity and complete ordered four-event set before the existing intent, command, role, and caller-digest checks. Code commit `4409b6fe`; no storage core or event contract changed.
- TDD RED reproduced a corrupted append result command ID being returned as `duplicate_replayed`. One first focused run had three temporary-directory setup errors because the basetemp parent did not exist; after creating the F-drive parent, the focused suite returned `54 passed, 6 warnings`. The registered selection returned `1/0/0`; frozen five returned `1,169/0/0`.
- Full backend suite returned `10,822 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The same five node IDs and failure types reproduced at direct parent `d96317a4` in a targeted run. The first parent command had a misspelled Task8 node and failed collection; the corrected command produced the comparison.
- Evidence: `docs/verification/m3-3-action-window-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-action-window-replay-20261128-01/`. M3-3 remains in progress. `integration` unchanged.
- P-1 branch-addition scan found zero credential hits after excluding three explicit test-fixture placeholders, with their hashes and `public=no` recorded without emitting matched values. Raw output: `F:/paralls-verification/thread-a/m3-3-action-window-replay-20261128-01/p1-scan-branch-delta.log`.

### H-A-186 | M3-3 InvestigationConflictAuthority resolve durable replay | 2026-11-28

- `InvestigationConflictAuthority.resolve` now routes direct duplicate retries through shared `replay_duplicate`, validating transaction identity, event references, and expected command/transaction IDs. Integrity failures retain `idempotency_key_reused` and make no writes. Code commit `0bb4b9e7`; no event contract or storage-core change.
- TDD RED reproduced a corrupted committed receipt being returned as `committed_success`. Focused P5/bakery/action-window/scripted-mystery tests returned `39 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend returned `10,823 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at direct parent `1127b431` in a targeted run. Evidence: `docs/verification/m3-3-investigation-conflict-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-investigation-conflict-replay-20261128-01/`.
- P-1 scanned the added code and documentation lines across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/m3-3-investigation-conflict-replay-20261128-01/p1-scan.log`.
- M3-3 remains in progress; other direct/custom replay paths remain to inventory. `integration` unchanged. This increment does not configure production Gate numeric thresholds.

### H-A-187 | M3-3 QuestEvidenceAuthority resolve durable replay | 2026-11-28

- `QuestEvidenceAuthority.resolve` now routes direct duplicate retries through shared `replay_duplicate`, validating transaction identity, committed event references, and expected command/transaction IDs. Integrity failures retain `idempotency_key_reused` and make no writes. Code commit `9ee8eb23`; no event contract or storage-core change.
- TDD RED reproduced a corrupted committed receipt being returned as `committed_success`. Focused Quest Evidence/P5 bakery/InvestigationConflict tests returned `49 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend returned `10,824 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at direct parent `0bb4b9e7` in a targeted run. Evidence: `docs/verification/m3-3-quest-evidence-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-quest-evidence-replay-20261128-01/`.
- P-1 scan of added code and documentation lines found zero hits across five credential-pattern families. M3-3 remains in progress; the `confirm_world_death` custom receipt path and other direct/custom replay paths remain to inventory. `integration` unchanged. Production Gate numeric thresholds remain unconfigured.

### H-A-188 | M3-3 world-death confirmation durable replay | 2026-11-28

- `InvestigationConflictAuthority.confirm_world_death` now routes duplicate retries through shared `replay_duplicate`, validating the durable transaction, event references, expected decision event type, and command/transaction identities. Existing intent payload, command, transaction, causation, and correlation checks remain. Integrity failures retain `world_death_idempotency_reused` and make no writes. Code commit `36d589c4`; no event contract or storage-core change.
- TDD RED reproduced a corrupted receipt being returned as `duplicate_replayed`. Focused ActionConsequence/LifeState caller/ActionWindow/P5 tests returned `55 passed, 2 warnings`; registered selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend returned `10,825 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at direct parent `335e85be` in a targeted run. Evidence: `docs/verification/m3-3-world-death-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-world-death-replay-20261128-01/`.
- M3-3 remains in progress; other direct/custom replay paths remain to inventory. `integration` unchanged. Production Gate numeric thresholds remain unconfigured.

### H-A-189 | M3-3 Stormnight legacy-compatible action replay | 2026-11-28

- `StormnightRealtimeSessionService._replay_action` now validates the durable transaction, ordered action-window event set, sequence, and stream revisions through `replay_duplicate` before examining frozen or process-local legacy caller data. Corrupt receipts return `stormnight_player_idempotency_reused` without writes. Code commit `20934a37`; no event contract or storage-core change.
- TDD RED reproduced a corrupted `command_id` being accepted as `duplicate_replayed`. Focused Stormnight realtime/action-window/world-death/P5 tests returned `56 passed, 6 warnings`; registered selection `1/0/0`; frozen five selections `1,169/0/0`.
- Full backend returned `10,826 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. The same five node IDs and failure types reproduced at direct parent `5e178aeb` in a targeted run. Evidence: `docs/verification/m3-3-stormnight-legacy-replay-20261128.md`; raw logs under `F:/paralls-verification/thread-a/m3-3-stormnight-replay-20261128-02/`.
- P-1 scanned the code and test additions across five credential-pattern families and found zero hits. M3-3 remains in progress; this closes only the legacy-compatible realtime adapter path. `integration` unchanged.

### H-A-190 | M3-3 P5 current-tip replay lookup audit | 2026-11-28

- AST inventory at A tip `4e71754f` found four P5 methods that read durable idempotency records without directly calling `replay_duplicate`. Manual call tracing confirmed each only gates or normalizes a result, then forwards duplicate handling to an Owner/helper path that validates the receipt. The P5 adapter path audit is recorded in `docs/verification/m3-3-p5-replay-path-audit-20261128.md`; raw inventory is under `F:/paralls-verification/thread-a/m3-3-p5-current-tip-audit-20261128/`.
- All P5 direct replay-result paths inspected now route through the shared helper. A-owned migrated Owner paths also use it; the municipal certificate's special settlement-plan path has separate validation evidence.
- This is static call-path evidence, not global runtime proof. Shared storage, B/other-domain and remaining repository-wide direct/custom paths have not been qualified here. M3-3 remains in progress; `integration` unchanged.

### H-A-191 | B Information delivery and M2-2 reader boundary recheck | 2026-11-28

- Refreshed `origin/thread-b/information-replay-20261127` at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`. Its three commits are not all ancestors of A, but their effective code/test changes already exist at A tip `51d88a4c47e9b92bc8cb24080d540034eecf30b3`: `a61c93ad` and `e185cfa8` are patch-equivalent, while the checkpoint-tail test file has identical blob `3203a1693227420eb76fa6ae6deff80a84808c02` to A's `400d4ff9`. `a1719826` therefore needs no duplicate cherry-pick. No changes were made to `integration`.
- On A tip, Python `3.12.2`, `app.__file__` under the A worktree, and SQLite `3.43.1` were verified. Information checkpoint/runtime/wiring tests returned `32 passed, 6 warnings`; the 26-node `siege_information` selection returned `selected=26 problems=0 improvements=0`. Raw output: `F:/paralls-verification/thread-a/information-b-recheck-20261128-01/`. Full backend and frozen five selections were not run in this recheck.
- M2-2 contract review found the current recipient-private Information reader has authoritative recipient, delivery, report, and knowledge inputs. No authoritative historical membership source or generic FactType reader mapping was identified for faction/role or other selector families. Those reads remain unavailable/unknown until their source domain supplies replayable qualification facts and revision semantics. No code or tests changed for this static classification; M2-2 remains blocked/incomplete.

### H-A-192 | M1-3 Pool current-tip regression recheck | 2026-11-28

- At exact A HEAD `72082ffd8d7bb5143fc0b2acda2e5faf7eb354ba`, Python `3.12.2`, A-worktree `app.__file__`, and SQLite `3.43.1` were verified. Pool/Facility integrity/Morale Pool focused tests returned `27 passed, 2 warnings`. Registered M1-3 Pool and domain-owner selections returned `17/0/0` and `1/0/0`; frozen ownership, modifier, equipment, inventory and shared-replay selections returned `24/12/87/56/990` nodes with zero problems and improvements. Raw output: `F:/paralls-verification/thread-a/m1-3-current-tip-20261128-01/`.
- Full backend suite was not run. M1-3 remains `待门禁`; this recheck does not close U1/U2/U5/U7/U8, production Pool scheduling, non-zero rate-bearing Pool content, or domain Resolver registration. No runtime code changed and `integration` was not modified.

### H-A-193 | M2-2 Organization temporal qualification input | 2026-11-28

- Follow-up to H-A-191: current code does contain replayable Organization membership/delegation history, resolved at a supplied `global_sequence` by `organization_garrison_roster_at`. The event payload contains organization, member, role, and delegation state but no effective world tick; the writer does not set `event_time`. Its semantics are delegation records, not an established complete roster or faction membership contract.
- `GameplayReadAs` qualifies facts at `as_of_tick`, so the existing sequence-position snapshot cannot safely establish whether a principal held a role at that tick. Required external input is an Organization-owned, replayable qualification contract with effective world-time and revision semantics, plus an explicit mapping for which `role:` and `faction:` selectors it supports. A can then implement the time-aware qualification reader and keep unsupported selectors denied. Static evidence: `docs/verification/m2-2-selector-qualification-source-audit-20261128.md`; no tests ran. M2-2 remains incomplete.

### H-A-194 | M3-3 Contract public-milling fulfillment replay integrity finding | 2026-11-28

- At A tip `5709368f1bf24b69289ced61d9a3e0a0547fad5a`, static inspection and a prior runtime reproduction found that `ContractAuthorityService.fulfill_public_milling_session_by_policy` validates only the first event in a two-event durable receipt before returning `duplicate_replayed`. Replacing the second event ID with a missing ID still returned `committed=True`, `duplicate_replayed`; raw output is `F:/paralls-verification/thread-a/m3-3-contract-r2-static-repro-20261128-01/repro.log`.
- `backend/app/gameplay/contract_runtime.py` and its domain tests are B-exclusive under `BOUNDARIES.md`; A made no code changes. B needs to validate the transaction and both ordered event references before replay success. The adjacent facility-commissioning path already loads both references, so the finding is limited to public-milling fulfillment.
- Evidence: `docs/verification/m3-3-contract-fulfillment-replay-audit-20261128.md`. No tests ran in this audit. M3-3 remains in progress pending the owning thread's fix and verification.

### H-A-195 | M6-5 production Gate numeric source audit | 2026-11-28

- Formal Architecture v2 siege-demo materials specify the `breach` meaning and four-step `impact_gate` order, but do not provide production integrity bounds, breach/reset values, or impact deltas. Test values `40` / `45` are fixtures only.
- Runtime accepts a versioned profile through `SIEGE_FACILITY_GATE_PROFILES_JSON`; the setting defaults to an empty list and validates the profile's ranges. A did not invent or configure production values. The gameplay/deployment authority must provide the target world's profile before production deployment or live siege verification.
- Static evidence: `docs/verification/m6-5-production-gate-profile-source-audit-20261128.md`. No tests ran; `integration` and deployment configuration were not changed.

### H-A-196 | M1-1 Bond formal delta and expiry scheduler audit | 2026-11-28

- Formal Bond spec §4 defines per-type closed attribute keys; the authorized M1-1 task card requested removal of that key whitelist. Current `_bond_attributes` accepts arbitrary string keys up to eight entries, so implementation follows the task card but differs from the read-only formal spec. No behavior was changed in this audit.
- The formal spec requires world-clock expiry to append `bond.expired`. `expire_bond` exists, but `rg` found no production caller; `active_bonds` filters expired terms only when queried at a supplied tick. This leaves durable scheduled expiry unverified and awaiting an owned Process/world-tick scheduler path.
- Static evidence: `docs/verification/m1-1-bond-formal-delta-audit-20261128.md`. No tests ran. M1-1 remains pending gate review; this audit does not claim the Bond lifecycle is complete.

### H-A-197 | B Information checkpoint-tail delivery rechecked on current A | 2026-11-28

- The commits on `origin/thread-b/information-replay-20261127` (`a61c93ad`, `a1719826`, `e185cfa8`) already have effective equivalents in A history. The durable knowledge `event_time` change and 26-node selection are patch-equivalent; the checkpoint-tail test has the same blob. No cherry-pick or branch merge was needed.
- After A's Population startup change, the Information checkpoint, siege runtime and production-wiring test files returned `32 passed, 6 warnings`; `siege_information` returned `selected=26 problems=0 improvements=0`. Raw output: `F:/paralls-verification/thread-a/bond-expiry-information-recheck-20261128-15/`.
- This recheck covers B's delivered Information persistence and checkpoint-tail behavior only. It does not close `read_as`, complete visibility semantics, production Gate inputs, Unreal transport or full siege execution.

### H-A-198 | M1-1 Population-confirmed Bond expiry scheduler | 2026-11-28

- A added `OwnershipBondExpiryConsumer` and wired the existing Ownership expiry authority to confirmed Population cadence pins. The bounded `ownership` temporal grant is verified before expiry processing. Legacy cadence pins are accepted only when that grant alone is absent; other pin mismatches continue to reject. Code commit `aba7dea902a7eb757aaff23b2b4f01334bac1673`; regression-test correction `616d9815053e9309e996cd81998c1c47fc2906e2`.
- A late callback records the actual confirmed processing tick, uses `term_expires_at` for due selection and stable idempotency identity, and does not backdate the event. This is an application Population-cadence verification, not live Unreal clock evidence.
- TDD comparison on parent `6276757f` produced 6 expected missing-consumer failures; current consumer tests returned 6 passed, and focused Ownership/Population/temporal tests returned 106 passed, 6 warnings. Registered Bond-expiry selection returned 10/0/0. Frozen five selections returned 1,169 nodes with zero problems/improvements. Full backend returned 10,835 passed, 6 failed, 2 skipped, 2 xfailed, exit 1. Five of the six full-run failures reproduced on the parent targeted comparison. Character recovery failed only in the current full run and passed isolated reruns on both parent and current code; its full-suite PermissionError remains unclassified. Evidence: `docs/verification/m1-1-bond-slices-20261122.md`; raw outputs under `F:/paralls-verification/thread-a/ownership-bond-expiry-*`.
- M1-1 remains pending gate review. The formal closed Bond-attribute set and the task-card-requested open key behavior still differ (H-A-196). No claim of completed Bond migration or Architecture v2 is made.

### H-A-199 | B Information checkpoint-tail current-tip recheck | 2026-11-28

- B branch `origin/thread-b/information-replay-20261127` at `e185cfa8` was compared with A. The checkpoint-tail test blob and registered selection are identical; the event-time and selection code commits are patch-equivalent in A history. The checkpoint-test commit also contains B-only documentation, so no complete B commit was cherry-picked.
- At A documentation HEAD `58f5efd8` and backend code tip `616d9815`, focused Information checkpoint/runtime/production-wiring tests returned `32 passed, 6 warnings`; `siege_information` returned `selected=26 problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, A-worktree import path verified. Raw output: `F:/paralls-verification/thread-a/information-current-tip-20261128-02/`.
- Frozen five selections and the full backend suite were not run. This verifies the delivered Information persistence and checkpoint-tail path only; M2-2/U7, production Gate values, live Unreal transport, and complete siege execution remain open. `integration` was not modified.

### H-A-200 | M1-3 Pool regression recheck after Bond expiry code | 2026-11-28

- At documentation HEAD `6f84de9e` and backend tip `616d9815`, focused Pool/Facility integrity/Morale Pool tests returned `27 passed, 2 warnings`. The registered Pool/domain-owner selections returned `17/0/0` and `1/0/0`; frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- The first frozen-selection loop pointed to `docs/verification/selection/` and stopped because the frozen manifests are located in `docs/verification/absorb-main-3bf3418e/`. It ran no affected test nodes. The corrected run used the frozen baseline directory; its logs and the initial path error are retained in `F:/paralls-verification/thread-a/m1-3-current-tip-20261128-02/`.
- Full backend suite was not run. M1-3 remains `待门禁`; this recheck does not close production scheduling, non-zero rate-bearing content, domain declarations/Resolver, R1/R2/R3, or subject-facing reads. `integration` was not modified.

### H-A-201 | M3-3 Organization admitted-membership replay integrity | 2026-11-28

- Code commit `f1f6b30b`: `OrganizationAuthority.record_admitted_platform_organization_membership` now uses shared `replay_duplicate` to validate the durable transaction and committed event set before returning an exact retry. Corrupt transaction references retain `ogs_organization_membership_idempotency_reused` and produce zero additional writes. No event contract or storage-core code changed.
- Focused Organization descriptor/platform and Morale refold tests returned `25 passed, 3 warnings`; the registered selection returned `1/0/0`; frozen five selections returned 1,169 nodes with zero differences.
- Full backend returned `10,836 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. All five failed nodes reproduced on clean parent `60d206d4` in a targeted run. Evidence: `docs/verification/m3-3-organization-membership-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/organization-membership-replay-20261128-01/` through `-04/`.
- M3-3 remains in progress; this closes only the admitted Organization membership custom replay path. `integration` was not modified.

### H-A-202 | M1-1 Bond formal attribute contract convergence | 2026-11-28

- Code commit `8bdf01dc4539b3f67898a9c4276fa941be90bdda` restricts newly granted/superseded Bond attributes to the formal per-type key sets. Historical event projection still accepts prior extension keys, preserving old event/snapshot rebuild. Mutable obligation amount remains outside Bond attributes.
- TDD RED reproduced acceptance of `outstanding_amount` on obligation Bond. Focused Ownership/Bond/expiry/Credential tests returned `37 passed, 6 warnings`; updated M1-1 selection returned `12/0/0`; frozen five selections returned 1,169 nodes with zero differences.
- Full backend returned `10,837 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1. All five failures reproduced on code parent `dbaae2c7` in a targeted run. Evidence and raw logs: `docs/verification/m1-1-bond-slices-20261122.md` and `F:/paralls-verification/thread-a/bond-closed-attributes-20261128-01/` through `-05/`.
- This follows the formal Architecture v2 attribute contract and differs from the prior M1-1 task-card instruction to remove the whitelist. M1-1 remains pending gate review; no event schema changed and `integration` was not modified.

### H-A-203 | M3-1 current-tip registered selection revalidation | 2026-11-28

- At documentation HEAD `e62ce9d8`, all 59 registered selections plus the five frozen selections completed serially: 64 invocations, 1,575 summed selected nodes including overlap, all `problems=0 improvements=0`. The source tree matches code commit `8bdf01dc`; raw outputs are under `F:/paralls-verification/thread-a/m3-1-current-tip-a5e32538/`.
- The exact source tree full backend result is separately recorded in M1-1 evidence as `10,837 passed, 5 failed, 2 skipped, 2 xfailed`, exit 1; all five failures reproduced on code parent `dbaae2c7` in targeted comparisons. This does not make the full suite green.
- M3-1 stays `待门禁`; `integration` was not modified. The B Information delivery at `e185cfa8` already has effective equivalents in A and was revalidated under H-A-191/H-A-199, so no B commits were cherry-picked.

### H-A-204 | M1-3 Morale D8 narrow rule package and M6-5 assembly | 2026-11-28

- Code commit `f76089a4` adds immutable `county_siege_morale_presence@1.0.2`, declaring the Morale Pool FactType, bounds/initial value, `casualty` distribution refold trigger, and registered `morale_refold@1`. The approved rule uses the replayable garrison living-member percentage at the casualty sequence; missing roster or LifeState remains unknown and causes no write. The package pins two decimal places with half-up rounding.
- M6-5 derives the Pool definition from the selected locked package and evaluates its registered Resolver. Existing `1.0.0` and `1.0.1` package pins remain readable, with legacy Decimal division precision preserved. The `1.0.2` content hash is `sha256:4e294533b2f45f43980a502c1d0350bca821f9541046f1620c1c7108b553674c`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Focused M6-5/Morale/Pool/RulePack tests returned `200 passed, 6 warnings`. The updated M1-3 U11 selection has 26 nodes and returned `26/0/0`; seven other registered selections plus frozen five completed serially, for 13 comparisons and 1,259 summed selected nodes including overlap, all zero problems/improvements. Evidence: `docs/verification/m1-3-morale-rulepack-20261128.md`; raw output under `F:/paralls-verification/thread-a/m1-3-morale-package-final-20261128-02/`, `m1-3-morale-package-final-selections-20261128-02/`, and `m1-3-morale-selection-20261128-01/`.
- U1 is partial because complete Morale Owner declaration/classification was not audited; U2 and U8 are verified for this package; U3 is partial because full P-3 was not run; U4 shared mechanism use is verified on the tested path; U5 is partial with R3 open; U6 reader inventory is partial; U7 lacks a Morale `read_as` reader; U9 probe is not verified; U10 evidence is recorded; U11 selection is registered. This is not completion of M1-3. Pool integration scheduling, non-zero rate-bearing production content, full backend regression, production Gate values, live Unreal transport, and complete siege execution remain open or unverified. `integration` and deployment configuration were not changed.

### H-A-205 | M1-3 Pool event graph-projection P-3 coverage | 2026-11-28

- Code/test commit `2cbe48d5` adds seven `gameplay.pool.*` event cases to `test_domain_schema_events_are_discovered_and_projected`. Each case confirms registry discovery, `pool` domain mapping and one graph node from `HeavenlyAuthorityEventProjector`. `main.py` startup's subscription over every registered `gameplay.*` type was statically checked.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified. Focused pytest returned `7 passed, 26 deselected, 6 warnings`. The updated M1-3 U11 selection returned `33/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Six comparisons covered 1,202 summed nodes including overlap. Raw outputs: `F:/paralls-verification/thread-a/m1-3-p3-20261128-01/`.
- U3 is verified for Pool event schema discovery and graph projection. M1-3 remains in progress: full L3 Owner declaration, R3, downstream read inventory, subject-facing reader, post-freeze declaration probe, production Pool scheduler/content and production Gate profile remain open or unverified. Full backend suite was not run; `integration` was not modified.
- Follow-up verification at backend/test tip `2cbe48d5`: the backend full suite returned `10,839 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. All 12 failure IDs and categories reproduced at parent `6816a2ee`. Repository-root pytest stopped during collection because Python 3.12.2 lacks `jsonschema`; no dependency files were changed. Raw logs are recorded in the M1-3 evidence file. The full suite does not pass, and `integration` remains unchanged.

### H-A-206 | M1-3 Pool/Morale A-side reader inventory | 2026-11-28

- Static search at code/test commit `2cbe48d5` enumerated Pool stream rebuild, Morale historical-input/Pool reads, Facility integrity/Gate settlement, Pool threshold consumers in Impact obligations, Place passability and signed siege-breach validation, plus the startup graph projector subscription to registered `gameplay.*` types. Paths and read classifications are in `docs/verification/m1-3-morale-rulepack-20261128.md`.
- No subject-facing Pool or Morale query route was found in the inspected `backend/app` call graph. This is bounded static evidence; it does not establish absence of consumers outside this repository. M1-3 U6 remains partial, U7 remains open, and no runtime code or tests changed in this update.

### H-A-207 | M1-3 Pool tick integration dependency audit | 2026-11-28

- Formal RulePack/primitive provisions define tick-triggered Pool integration through `temporal_process`; the performance contract requires Pool integration and Process ticks to share one compiled loop. Current Facility Gate integrity/durability/latch and Morale packages all use `integration: none`. `PoolAuthorityService.integrate` exists but has no production caller tied to `PopulationDriver.current_tick`.
- Production integration is therefore an M1-5 Process-path dependency plus authored nonzero rate-bearing content. Existing demo/test values were not promoted or inferred. This is static-only; no runtime code or tests changed, and M1-3 remains in progress.

### H-A-208 | M3-3 Government policy registration replay receipt validation | 2026-11-28

- Code commit `dff057516187091f916519b222546036dae5d49a` replaces the custom duplicate path in `GovernmentAuthority.register_commercial_inspection_policy` with shared `replay_duplicate` validation. A corrupted transaction reference now rejects as `idempotency_key_reused`; the test asserts persisted events, outbox, and idempotency state remain unchanged after fault injection. Existing changed-policy retry rejection is preserved.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused policy-registration tests returned `10 passed, 2 warnings`; registered M3-3 selection `1/0/0`; frozen five selections `24/12/87/56/990`, all with zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-policy-registration-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-government-policy-replay-20261128-01/`. This closes one custom replay path only; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan of 76 final staged added lines returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/m3-3-government-policy-replay-20261128-01/p1-scan-final.log`.

### H-A-209 | M3-3 Government drought advisory replay receipt validation | 2026-11-28

- Code commit `e2d44b667e8c264786054c18c1780742024351b4` replaces the custom duplicate path in `GovernmentAuthority.issue_drought_advisory` with shared `replay_duplicate` validation. A corrupted transaction reference now rejects as `idempotency_key_reused`; source, causation, and correlation checks remain. The test asserts no writes after corruption injection.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused advisory/assessment/closed-loop tests returned `13 passed, 2 warnings`; registered M3-3 selection `1/0/0`; frozen selections `24/12/87/56/990`, all with zero differences. Exact retry after Ecology source advancement remains covered. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-drought-advisory-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-government-drought-advisory-replay-20261128-01/`. This closes one custom replay path only; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan of 75 final staged added lines returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/m3-3-government-drought-advisory-replay-20261128-01/p1-scan-final.log`.

### H-A-210 | M3-3 Government public workshop notice replay receipt validation | 2026-11-28

- Code commit `e1b520d17af37112239ea93c0c35695dfe66186b` replaces the custom duplicate path in `GovernmentAuthority.record_public_workshop_notice` with shared `replay_duplicate` validation. A corrupted transaction reference now rejects with the existing `public_workshop_notice_idempotency_key_reused` domain code; source activity, causation, and correlation checks remain. The regression asserts zero writes after fault injection.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused public notice/private follow-on tests returned `17 passed, 2 warnings`; registered M3-3 selection `1/0/0`; frozen selections `24/12/87/56/990`, all with zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-public-notice-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-government-public-notice-replay-20261128-01/`. This closes one custom replay path only; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan of 75 final staged added lines returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/m3-3-government-public-notice-replay-20261128-01/p1-scan-final.log`.

### H-A-211 | M3-3 Government public milling notice replay receipt validation | 2026-11-28

- Code commit `5f823c51fb34beede353acb8d9bf419df8b2f40f` replaces the custom duplicate path in `GovernmentAuthority.record_public_milling_notice` with shared `replay_duplicate` validation. A corrupted transaction reference now rejects with the existing `public_milling_notice_idempotency_key_reused` domain code; command, source activity, validity window, causation, and correlation checks remain. The regression asserts zero writes after fault injection.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused milling/acknowledgement/private follow-on tests returned `26 passed, 2 warnings`; registered M3-3 selection `1/0/0`; frozen selections `24/12/87/56/990`, all with zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-public-milling-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-government-public-milling-replay-20261128-01/`. This closes one custom replay path only; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan of 75 final staged added lines returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/m3-3-government-public-milling-replay-20261128-01/p1-scan-final.log`.

### H-A-212 | M3-3 Public project execution acknowledgment replay receipt validation | 2026-11-28

- Code commit `a47dacd0386d458cd37b7f1d3a22bed326079c55` replaces the custom duplicate path in `GovernmentAuthority.acknowledge_public_project_execution` with shared `replay_duplicate` validation. A corrupted transaction reference now rejects with the existing `public_project_execution_acknowledgment_idempotency_key_reused` domain code; execution source/revision, causation, and correlation checks remain. The regression asserts zero writes after fault injection.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused acknowledgment/execution/workshop tests returned `16 passed, 2 warnings`; registered M3-3 selection `1/0/0`; frozen selections `24/12/87/56/990`, all with zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-public-project-ack-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-public-project-ack-replay-20261128-01/`. This closes one custom replay path only; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan of 75 final staged added lines returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/m3-3-public-project-ack-replay-20261128-01/p1-scan-final.log`.

### H-A-213 | B Information replay delivery current-A-tip recheck and next boundary | 2026-11-28

- Fetched `origin/thread-b/information-replay-20261127` at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`. A already contains the Information knowledge `event_time` writer, checkpoint-tail test, and selection through A commits `07db5404`, `400d4ff9`, and `0c3173f2`. The B branch was not merged and no duplicate cherry-pick was needed.
- At A tip `66bb91166871fb323197bf7a27016d73ddf1aa52`, Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Focused Information tests returned `32 passed, 6 warnings`; `siege_information` returned `26/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero differences. The full backend suite was not run. Evidence and raw outputs are in `docs/verification/m3-3-information-knowledge-replay-20261127.md` and `F:/paralls-verification/thread-a/information-b-delivery-current-20261128-01/`.
- Static inspection identified `OrganizationAuthority.record_public_project_execution` as a potential remaining custom retry path. It resides in `organization_government_runtime.py`, which `BOUNDARIES.md` lists as a shared fourth-wave ban. A did not modify it. The municipal certificate path in A-owned `ownership_runtime.py` already calls `replay_duplicate`; M3-3 remains in progress for other-owner and shared paths.
- P-1 scanned the added coordination and evidence lines across five credential-pattern families: `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:/paralls-verification/thread-a/information-b-delivery-current-20261128-01/p1-scan.log`.

### H-A-214 | M1-3 Pool checkpoint-free state digest recheck | 2026-11-28

- Test commits `d9f1206aad287fcc7672374a649abde53b3eb5c6` and `b398cddf3c7a784c2560e28880642619b5485afc` update the Pool rebuild regression. It checks the durable snapshot has no projection checkpoints, closes/reopens the existing SQLite event ledger, fully rebuilds Pool state, and compares a canonical state digest.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pool tests returned `19 passed, 2 warnings`; M1-3 Pool selection `33/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all zero differences. Full backend suite was not run.
- This verifies Pool's checkpoint-free reconstruction path. No Pool checkpoint existed to physically delete; checkpoint deletion for other M1-3 consumers remains unverified, so U5 remains partial and M1-3 stays in progress. Evidence: `docs/verification/m1-3-pool-r3-checkpoint-free-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m1-3-pool-r3-checkpoint-free-20261128-02/`. `integration` was not modified.
- P-1 scanned both test commits across five credential-pattern families; each returned `patterns-scanned=5 credential-pattern-hits=0`. Raw outputs: `F:/paralls-verification/thread-a/m1-3-pool-r3-checkpoint-free-20261128-01/p1-code-scan.log` and `F:/paralls-verification/thread-a/m1-3-pool-r3-checkpoint-free-20261128-02/p1-code-scan.log`.

### H-A-215 | M1-3 Pool duplicate receipt consumer validation | 2026-11-28

- Code/test commit `0b7852fe1152588aaf1ec4c718834677a0112b8d` adds a Pool consumer-level R2 regression. A receipt referencing a missing committed event rejects with `pool_replay_event_missing`, and the exported store snapshot remains unchanged.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pool focused tests returned `20 passed, 2 warnings`; the registered M1-3 Pool selection now contains 34 nodes and returns `34/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Full backend suite was not run.
- Evidence: `docs/verification/m1-3-pool-r2-receipt-consumer-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m1-3-pool-r2-receipt-consumer-20261128-01/`. This proves one Pool receipt-validation path, not full M1-3 R2 or U5 completion. `integration` was not modified.
- P-1 scanned added test lines across five credential-pattern families: `patterns-scanned=5 credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m1-3-pool-r2-receipt-consumer-20261128-01/p1-code-scan.log`.

### H-A-216 | M1-3 Pool production reader inventory current-tip recheck | 2026-11-28

- Static search at A HEAD `285318225cffc3e9a9733b6c1da72d8b45119e1c` maps eight production reader/consumer paths across Pool, Morale, Facility integrity/layered settlement, impact obligations, Place passability, signed siege input, and graph projection. Each path is mapped to focused tests. Searches also covered `scripts`, `packs`, and `Godot`; pack hits are declarations and no further script/Godot runtime consumer was found.
- The formal Owner table classifies Morale/Formation and Production/Facility as stewarded Owners. FactType keeps `owner_ref` separate from `primitive`, so Pool remains a shared primitive rather than a new Owner.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. The eight reader test files returned `142 passed, 6 warnings`. Evidence: `docs/verification/m1-3-pool-reader-inventory-20261128.md`; raw output: `F:/paralls-verification/thread-a/m1-3-reader-inventory-20261128-01/pytest.log` and `junit.xml`.
- This closes the current searched A-repository reader map only. External consumers remain static/unverified, no Morale/Pool subject-facing `read_as` reader was found, U7 remains open, and M1-3 is not complete. No runtime/package content or `integration` changed.

### H-A-217 | M1-3 Morale Owner 声明合同缺口 | 2026-11-28

- 静态核对发现，正式 Owner 表将 Morale / Formation 列为 stewarded，但当前 A 代码存在 `MoraleRefoldAuthority` 与 code Resolver。请项目负责人按 D5 裁定，是保留 stewarded 并明确该 runtime 为允许的 Resolver adapter，还是将 Morale 分类裁定为 native。
- 正式 Owner 字段包括 `writes`、`denies`、跨事实 `invariants`、`commands`、`resolvers`、`reads` 与部署元数据。当前代码只有 `REGISTERED_OWNER_IDS` 名单及包内 FactType/Resolver/command 声明，没有完整的 Owner 声明注册/校验合同。请同时确认 Owner 声明消费正式字段的机制，并避免在 invariant expression grammar 未定义时把 `MORALE_D8_NARROW@1` 擅自翻译为新语法。
- 证据：`docs/verification/m1-3-owner-declaration-gap-20261128.md`。M1-3 U1 保持 partial，未修改运行时代码或 `integration`。

### H-A-218 | M1-3 Morale Pool durable reopen 重建验证 | 2026-11-28

- Code/test commit `02534c86` adds a durable SQLite Morale Pool projection rebuild regression. The Morale/Pool state digest after closing and reopening the event ledger matches the pre-close digest. Focused Morale tests returned `6 passed, 2 warnings`; the new node alone returned `1 passed, 2 warnings`.
- The updated M1-3 Pool selection returned `35/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified before pytest and comparisons. Full backend suite was not run.
- This is checkpoint-free durable replay evidence. The snapshot contains no projection checkpoint, and PoolProjector does not accept or consult one, so physical checkpoint deletion remains unverified. Evidence: `docs/verification/m1-3-morale-durable-rebuild-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m1-3-morale-durable-rebuild-20261128-01/`. U5 remains partial; `integration` was not modified.

### H-A-219 | M3-3 Government Treasury replay receipt audit | 2026-11-28

- Static inspection found a candidate R2 gap in `backend/app/gameplay/government_treasury_runtime.py:197-204`: `admit_collector_account` compares the stored payload digest, then returns `get_by_idempotency` without validating the durable transaction or committed event references through `replay_duplicate`.
- The current `test_infra_economy_tax_payment_owner_admission.py` covers a normal admitted identity and stale revision rejection, but no corrupt-receipt case was found in the relevant tests. No corruption was injected and no runtime claim is made from this static finding.
- `government_treasury_runtime.py` is not listed as A-owned in `BOUNDARIES.md`. The architecture migration plan assigns domain migrations to B, but the current ownership table names only debt and contract for B. Request explicit domain ownership before changing the runtime. Suggested regression: corrupt/remove the persisted transaction event receipt after the first successful admission, retry the exact command, assert deterministic rejection and unchanged event/outbox snapshots, then route a healthy exact retry through `replay_duplicate`.
- Evidence level: static candidate only. No tests ran, no code changed, and `integration` was not modified.

### H-A-220 | M1-3 U9 probe readiness audit | 2026-11-28

- The formal migration spec requires a declaration/package-only probe after a domain is frozen. The formal watershed experiment is scheduled for stage 5 after Inventory is fully migrated; experiment A specifically requires the Inventory domain to be complete.
- M1-3 is not frozen because U1, U5, U6, U7, and production Pool scheduling remain open. M1-2 production integration remains blocked by the shared `inventory_runtime.py` boundary. A package-only Morale probe now would not establish U9 for a frozen domain and could not establish the formal stage-5 watershed experiment.
- Existing M1-3 package tests and selections remain valid evidence for their stated checks, but are not reclassified as U9. No probe files or runtime code changed; this is a static sequencing audit.

### H-A-221 | M1-3 Pool R3 and M2-4 replay-contract reconciliation | 2026-11-28

- The M2-4 verification contract defines replay correctness through both full reconstruction when no compatible checkpoint is available and checkpoint-plus-tail reconstruction with an equal projection hash. It explicitly records that the store has no checkpoint deletion API and that its test did not physically delete a persisted checkpoint.
- Pool has no checkpoint input, persistence, or cache. The durable SQLite reopen test verifies Pool's full reconstruction path and equal canonical state digest. It does not verify Pool checkpoint-plus-tail, because no such Pool path exists, and it does not physically delete a Pool checkpoint.
- This narrows the open question to whether M1-3 R3 accepts full replay for a consumer that has no checkpoint path, or requires every consumer to demonstrate checkpoint-tail equivalence even when it does not use checkpoints. No code or test changed; leave U5 partial pending that interpretation.

### H-A-222 | M3-3 Government Treasury replay receipt validation | 2026-11-28

- A's M3-3 audit found `GovernmentTreasuryCollectorAuthority.admit_collector_account` returned a stored receipt after checking only the payload digest. A added shared `replay_duplicate` validation and a regression that corrupts the committed event reference vector, verifies deterministic rejection, and asserts the event-store snapshot is unchanged.
- Code/test/evidence commit: `6f0214bb` (`fix(government): validate Treasury collector replay receipts`).
- The runtime is not assigned in `BOUNDARIES.md`. A notified B in `comms/2026-11-28-thread-a.md`; this work was performed under the project lead's cross-domain authorization. No reply was recorded before validation.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Treasury focused tests returned `10 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-government-treasury-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-government-treasury-replay-20261128-02/`. This verifies one Treasury custom replay path; M3-3 remains in progress and `integration` is unchanged.
- P-1 scan returned `patterns-scanned=5 credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m3-3-government-treasury-replay-20261128-02/p1-scan.log`.

### H-A-224 | M5-5 temporal_effects static package declaration increment | 2026-11-28

- The offline rule-pack loader now exposes `temporal_effects` declarations through `LoadedPack`. Each entry references a registered temporal-process FactType and a registered Pool FactType, plus version-shaped tick-policy and exit-condition identifiers.
- This is a provisional A-side package shape. Tick/exit reference namespaces and package-version migration behavior remain unspecified by the formal package format. `next_tick` remains instance state. No scheduler, process-instance persistence, command registration, or Pool settlement consumer was added.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified. Validator tests returned `140 passed, 2 warnings`; M5-5 selections returned `38/0/0` and `3/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. Full backend suite was not run.
- Evidence: `docs/verification/m5-5-temporal-effects-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m5-5-temporal-effects-20261128-01/`. M5-5 remains in progress.

### H-A-225 | M5-5 process_kind value validation | 2026-11-28

- FactType registration now accepts explicit `process_kind` values `temporal` and `stepwise` only when `primitive` is `process`. Omission retains the documented `stepwise` default. Invalid values use `facttype_process_kind_invalid`.
- RED reproduced three accepted invalid values: an unknown string, `None`, and an integer. GREEN FactType registry and RulePack validator tests returned `169 passed, 2 warnings`; new and existing M5-5 selections returned `3/0/0` and `38/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero differences.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified. Full backend suite was not run. Evidence: `docs/verification/m5-5-process-kind-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m5-5-process-kind-20261128-01/`. M5-5 remains in progress.

### H-A-226 | M3-3 Organization grain-intake replay receipt validation | 2026-11-28

- Commit `2cf41e18` replaces the digest-only duplicate return in `record_grain_intake_from_inventory` with shared `replay_duplicate` validation. RED reproduced corrupt committed-event references returning success; the regression now rejects with `idempotency_key_reused` and confirms no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No schema, payload, command contract, or storage-core changes were made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Focused related tests returned `47 passed, 3 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. P-1 found zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-organization-grain-intake-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-organization-grain-intake-replay-20261128-01/`. M3-3 remains in progress; `integration` was not modified.

### H-A-227 | M3-3 Government shared settlement replay receipt validation | 2026-11-28

- `GovernmentAuthority._settle` serves permit activation, inspection, tax, and permit verification. It previously dereferenced stored receipt IDs before validating the transaction and allowed a corrupt event reference to escape as `KeyError`. The shared helper now runs `replay_duplicate` first, using the persisted command digest, then applies the existing event field checks.
- TDD RED reproduced the uncaught dangling-reference `KeyError`. Focused regulation/Economy/municipal tests returned `26 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all zero differences. P-1 returned five scanned families and zero hits. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified.
- Evidence: `docs/verification/m3-3-government-settle-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-government-settle-replay-20261128-01/`. Full backend suite not run. M3-3 remains in progress; `integration` unchanged.

### H-A-228 | M3-3 Domain Acceptance Marker replay receipt validation | 2026-11-28

- Code/test commit `d9d3f92e` updates the generic marker source-event recovery branch. It now runs the indexed receipt through `replay_duplicate` before success. TDD RED reproduced acceptance of a committed-event vector containing a missing ID; the regression now rejects with `domain_acceptance_marker_idempotency_key_reused` and confirms no writes.
- Focused Domain Acceptance Marker, closed generic family, and grain-intake tests returned `37 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, A-worktree import path verified. P-1 zero hits in five scanned credential-pattern families. Full backend suite not run.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. Evidence: `docs/verification/m3-3-domain-acceptance-marker-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-domain-acceptance-marker-replay-20261128-04/`. M3-3 remains in progress; `integration` unchanged.

### H-A-223 | M3-3 Organization public project execution replay receipt validation | 2026-11-28

- Code/test/selection commit `956fbe67689d893f61ce2e3d4d8e6d21710e4db8` replaces the custom receipt lookup in `record_public_project_execution` with shared `replay_duplicate` validation before existing request-specific matching. TDD RED reproduced successful duplicate replay with a missing event ID appended to the durable receipt; the retry now rejects with the existing reused-key failure and the store snapshot remains unchanged.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply was recorded before validation. No schema, event payload, storage-core, or command-contract change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Related production-path tests returned `19 passed, 2 warnings`; registered selection `1/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero problems and improvements. P-1 returned `5/0`. Full backend suite was not run.
- Evidence: `docs/verification/m3-3-organization-project-execution-replay-20261128.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-organization-project-execution-replay-20261128-01/` and `-02/`. This closes the identified Organization execution retry path only. M3-3 remains in progress; `integration` is unchanged.

### H-A-229 | M3-3 Organization role-assignment replay receipt validation | 2026-11-28

- Code/test commit `880cb39b` replaces the direct receipt-event dereference in `OrganizationAuthority.settle_role_assignment` with shared `replay_duplicate` validation before the existing exact role payload checks. TDD RED reproduced an uncaught `KeyError` for a missing receipt event; the retry now rejects with `idempotency_key_reused` and no writes. Organization rejection uses its existing result factory.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No schema, payload, command contract, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused role-assignment and Organization promotion tests returned `22 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-organization-role-assignment-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-organization-role-assignment-replay-20261128-04/`. M3-3 remains in progress; `integration` unchanged.

### H-A-230 | M3-3 Organization public workshop activity replay receipt validation | 2026-11-28

- Code/test commit `81b1f657` replaces `record_public_workshop_activity`'s search for any resolvable receipt event with shared `replay_duplicate` validation before the existing fulfilled-source, causation, and correlation checks. TDD RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `public_workshop_activity_idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event, schema, command, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused workshop activity/notice/service-exchange tests returned `11 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-public-workshop-activity-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-public-workshop-activity-replay-20261128-03/`. M3-3 remains in progress; `integration` unchanged.

### H-A-231 | M3-3 Organization public milling activity replay receipt validation | 2026-11-28

- Code/test commit `e4f66c3f` replaces `record_public_milling_activity`'s search for any resolvable receipt event with shared `replay_duplicate` validation before the existing fulfilled-source, causation, and correlation checks. TDD RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `public_milling_activity_idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event, schema, command, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused milling activity/notice/session tests returned `14 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-public-milling-activity-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-public-milling-activity-replay-20261128-03/`. M3-3 remains in progress; `integration` unchanged.

### H-A-232 | M3-3 Organization work order fulfillment replay receipt validation | 2026-11-28

- Code/test commit `9d165634` replaces `fulfill_production_work_order`'s search for any resolvable receipt event with shared `replay_duplicate` validation before the existing accepted-event, causation, and correlation checks. TDD RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `organization_work_order_fulfillment_idempotency_key_reused` and no writes. The established retry contract permits a new command ID, so helper validation checks durable transaction/event consistency without pinning that ID.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event, schema, command, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused fulfillment/public-step tests returned `15 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-work-order-fulfillment-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-work-order-fulfillment-replay-20261128-04/`. M3-3 remains in progress; `integration` unchanged.

### H-A-233 | M3-3 Organization work contribution replay receipt validation | 2026-11-28

- Code/test commit `0863c824` replaces `accept_production_work_contribution`'s search for any resolvable receipt event with shared `replay_duplicate` validation before existing source and correlation checks. TDD RED reproduced a corrupt committed-event vector returning `committed=True`; the retry now rejects with `organization_work_contribution_idempotency_key_reused` and no writes. The established retry contract permits a new command ID, so helper validation checks durable transaction/event consistency without pinning that ID.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. The project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event, schema, command, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused contribution acceptance/public-step tests returned `16 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-work-contribution-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-work-contribution-replay-20261128-03/`. M3-3 remains in progress; `integration` unchanged.

### H-A-234 | M3-3 legacy Domain Acceptance Marker replay receipt validation | 2026-11-28

- Code/test commit `6751d3d9` validates the receipt on `settle_domain_acceptance_marker`'s `package_registry=None` source-event recovery path. TDD RED reproduced a corrupt committed-event vector returning `committed=True`; the path now runs `replay_duplicate` and verifies the recovered marker event belongs to the receipt before replay success. Corrupt retries reject with `idempotency_key_reused` and no writes.
- The generic package-registry marker adapter was covered separately in `d9d3f92e`; this increment covers the legacy fallback. `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; no reply is recorded yet. No event, schema, command, or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused marker/grain-intake tests returned `22 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. P-1 code/test and docs/selection scans returned zero credential-pattern hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-domain-marker-legacy-replay-20261128.md`; raw output: `F:/paralls-verification/thread-a/m3-3-domain-marker-legacy-replay-20261128-03/`. M3-3 remains in progress; `integration` unchanged.

### H-A-235 | M3-3 operating-window replay receipt validation | 2026-11-29

- Code/test commit `64230527` adds full `replay_duplicate` validation to `OrganizationAuthority.close_operating_window` and `record_operating_window_due`. RED reproduced both corrupt receipts returning `committed=True`; retries now reject with `idempotency_key_reused` and no writes. Due's unindexed historical-event recovery remains unchanged.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 change. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Related tests returned `24 passed, 2 warnings`; registered selection `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-operating-window-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-operating-window-replay-20261129-04/` and `F:/paralls-verification/thread-a/m3-3-operating-window-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-236 | M3-3 operating-window due batch replay receipt validation | 2026-11-29

- Code/test commit `d9578e4c` validates the complete batch receipt before event grouping in `record_operating_windows_due_batch`. RED reproduced a dangling event ID escaping as `KeyError`; corrupted retries now return per-request `idempotency_key_reused` with `append_count=0` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Related tests returned `25 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-operating-window-batch-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-operating-window-batch-replay-20261129-03/` and `F:/paralls-verification/thread-a/m3-3-operating-window-batch-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-237 | M3-3 Government municipal certificate acknowledgment replay receipt validation | 2026-11-29

- Code/test commit `777e1090` validates the stored transaction/event vector before dereferencing the duplicate receipt in `acknowledge_municipal_drought_assessment_certificate`. RED reproduced a dangling event ID escaping as `KeyError`; the corrupt retry now rejects with `idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused acknowledgment/certificate tests returned `15 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-municipal-ack-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-municipal-ack-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-municipal-ack-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-238 | M3-3 Government branch inspection promotion replay receipt validation | 2026-11-29

- Code/test commit `c61240a8` validates the complete receipt in `promote_branch_inspection` before reading the committed event. RED reproduced an invalid event reference being returned as the error code; retries now reject with `idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused inspection-promotion tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-government-inspection-promotion-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-government-inspection-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-government-inspection-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-239 | M3-3 Government failed branch inspection promotion replay receipt validation | 2026-11-29

- Code/test commit `012f796f` validates the complete receipt in `promote_failed_branch_inspection` using the failed-promotion command and transaction identity. RED reproduced the missing event ID escaping as the error code; corrupted retries now reject with `idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-government-failed-inspection-promotion-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-government-failed-inspection-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-government-failed-inspection-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-240 | M3-3 Organization branch supply promotion replay receipt validation | 2026-11-29

- Code/test commit `ffb86023` validates the complete receipt in `promote_branch_supply` using the supply-promotion command and transaction identity. RED reproduced a dangling event ID escaping as the error code; corrupt retries now reject with `idempotency_key_reused` and no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. B was notified in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused tests returned `9 passed, 2 warnings`; registered selection `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. P-1 code/test scan returned zero hits. Full backend suite not run.
- Evidence: `docs/verification/m3-3-organization-supply-promotion-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-organization-supply-promotion-replay-20261129-02/` and `F:/paralls-verification/thread-a/m3-3-organization-supply-promotion-replay-20261129-selections-01/`. M3-3 remains in progress; `integration` unchanged.

### H-A-241 | M3-3 Organization weather-front fanout replay receipt validation | 2026-11-29

- Code/test commit `42474331` validates the complete durable transaction and two-event vector in `settle_canonical_weather_front_supply_fanout` before semantic receipt checks. RED reproduced a same-cardinality dangling event reference escaping as `KeyError`; corrupted retries now return `idempotency_key_reused` with no writes.
- `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `comms/2026-11-28-thread-a.md`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. No event/schema/payload or storage-core change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused related tests returned `11 passed, 2 warnings`; 84 registered selections plus five frozen selections returned zero problems and improvements. Full backend suite returned `10,877 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The same six failed nodes reproduced on parent `d441548d`.
- Evidence: `docs/verification/m3-3-weather-front-fanout-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-20261129-03/`, `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-selections-20261129-02/`, `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-full-20261129-01/`, and `F:/paralls-verification/thread-a/m3-3-weather-front-fanout-replay-parent-20261129-02/`. M3-3 remains in progress; `integration` unchanged.

### H-A-242 | M3-3 Organization weather-front single-response replay receipt validation | 2026-11-29

- The `settle_canonical_weather_front_supply` retry path now calls `replay_duplicate` before dereferencing the stored event ID, then retains its existing stream and payload checks. A same-cardinality missing event reference rejects as `idempotency_key_reused` with the snapshot unchanged. No event/schema or storage-core changes were made.
- This touches shared fourth-wave `organization_government_runtime.py`; the project lead's continuing cross-domain authorization covers this narrow M3-3 path. `integration` was not modified.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Related weather-front edge/fanout tests returned `11 passed, 2 warnings`. The registered M3-3 selection plus 84 prior registered selections and five frozen selections returned zero differences across 90 runs; frozen counts were `24/12/87/56/990`.
- The backend full-suite evidence is for parent `a2412742`, before this increment: `10,878 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. All six nodes reproduced at that parent under inherited environment. A clean-environment rerun passed `test_recovery_owner_probe_measures_original_startup_before_full_oracle`; the other five remained failed. The current increment full suite was not run.
- Evidence: `docs/verification/m3-3-weather-front-single-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-20261129-01/`, `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-20261129-02/`, `F:/paralls-verification/thread-a/m3-3-weather-front-single-replay-selections-20261129-01/`, `F:/paralls-verification/thread-a/weather-front-single-parent-a241-recheck-20261129-02/`, and `...-03/`. M3-3 remains in progress.

### H-A-243 | M3-3 Organization lifecycle replay receipt validation | 2026-11-29

- `GovernmentAuthority._append_platform_organization_lifecycle` now validates the complete durable receipt via `replay_duplicate` before its existing payload comparison. A same-length missing event reference rejects with `ogs_organization_lifecycle_idempotency_reused` and leaves the snapshot unchanged. The existing successful retry contract remains intact.
- This is a narrow replay change in shared fourth-wave `organization_government_runtime.py`, covered by the project lead's continuing cross-domain authorization. No schema, event payload, or storage-core change was made; `integration` remains unchanged.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused descriptor-binding/platform-runtime tests returned `22 passed, 3 warnings`; new selection `1/0/0`; frozen selections returned `24/12/87/56/990`, all zero differences. Full backend was not run for this increment.
- Evidence: `docs/verification/m3-3-organization-lifecycle-replay-20261129.md`; raw RED/focused outputs at `F:/paralls-verification/thread-a/organization-lifecycle-replay-red-20261129-01/` and `...focused-20261129-01/`; selection outputs at `F:/paralls-verification/thread-a/organization-lifecycle-replay-selections-20261129-01/`.

### H-A-244 | M3-3 Organization generic marker and batch replay integrity | 2026-11-29

- Code/test/selection commit `25e78206` routes generic Domain Acceptance Marker idempotency retries through `replay_duplicate`. A dangling committed marker event previously escaped through the fallback as `committed=True, duplicate_replayed`; it now rejects with `domain_acceptance_marker_idempotency_key_reused` and no writes. The operating-window due batch duplicate path now groups the transaction events already validated by `replay_duplicate`, preserving the one-read-per-event behavior.
- `organization_government_runtime.py` is a shared fourth-wave boundary covered by the continuing project-lead authorization for narrow M3-3 replay work. No event/schema/payload or storage-core changes were made. `integration` was not modified.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Focused tests returned `50 passed, 2 warnings`; marker and batch selections returned `2/0/0` each; frozen selections returned `24/12/87/56/990`, all zero differences. P-1 addition scan returned zero hits and `git diff --check` passed.
- Final backend full suite returned `10,881 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The five failures were the optional tokenizer dependency, Task45 Godot parser, out-of-scope `cold_ready`, recovery measurement, and Task8 Godot parser nodes. No parent full suite was run in this turn. Full raw output: `F:/paralls-verification/thread-a/organization-m3-3-final-full-20261129-01/full.log`.
- Evidence: `docs/verification/m3-3-organization-marker-batch-replay-20261129.md`; raw RED and focused outputs: `F:/paralls-verification/thread-a/organization-m3-3-red-parent-20261129-01/` and `organization-m3-3-combined-focused-20261129-01/`; final selection outputs under `organization-marker-receipt-final-selection-20261129-01/`, `organization-window-batch-final-selection-20261129-01/`, and the five `organization-m3-3-final-*` directories. M3-3 remains in progress.

### H-A-245 | M3-3 Organization idempotency entry static audit | 2026-11-29

- At A tip `a39e07a2`, all 11 `get_by_idempotency` call sites in `organization_government_runtime.py` were traced. Duplicate success validates the durable receipt through `replay_duplicate` before returning or dereferencing events, or delegates to the validated `record_operating_window_due` method. No uncovered path or reproducible defect was found.
- Static-only. No code or tests changed, pytest and selections were not run, and repository-wide M3-3 remains in progress.
- Evidence: `docs/verification/m3-3-organization-idempotency-entry-audit-20261129.md`. `integration` was not modified.

### H-A-246 | M6-5 Information current-code replay recheck | 2026-11-29

- A code tip `a39e07a2` includes the effective Information checkpoint-tail and event-time changes from B `e185cfa8`; no cherry-pick or branch merge was needed. Current A focused tests returned `32 passed, 6 warnings`; `siege_information` returned `26/0/0`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified. Raw output: `F:/paralls-verification/thread-a/information-a-tip-20261129-01/`. Full backend and frozen five selections were not run. Production Gate values, live Unreal transport, complete siege execution, and M2-2/U7 remain unverified; `integration` was not modified.
- Evidence: `docs/verification/information-replay-a-current-tip-20261128.md`.

### H-A-247 | M1-3 Pool/Morale current A-code replay revalidation | 2026-11-29

- At A code tip `a39e07a2`, Pool/Morale/RulePack focused tests returned `205 passed, 6 warnings`. M1-3 Pool/domain-owner and Morale R2 selections returned `35/0/0`, `1/0/0`, and `1/0/0`; frozen selections returned `24/12/87/56/990`, all zero differences.
- R1 exact retries and R2 corrupted-receipt rejection have focused coverage. R3 durable checkpoint-free rebuild digest coverage passes, but no test creates and deletes a populated checkpoint. U5 remains partial against the formal R3 criterion. U1/U6/U7/U9 and production Pool scheduling remain open.
- Evidence and raw outputs: `docs/verification/m1-3-morale-rulepack-20261128.md`, `F:/paralls-verification/thread-a/m1-3-r1-r3-current-tip-20261129-01/`. Full backend was not run; `integration` was not modified.

### H-A-248 | M1-3 Pool/Morale A-repository reader inventory | 2026-11-29

- Static search covered `backend/app`, `backend/tests`, `scripts`, and `packs`. It enumerated Pool and Facility/Morale projectors, Impact obligation reconstruction, Place and signed-input breach validation, L5 reaction dispatch, graph discovery, rule-pack declaration parsing, and test-only event fixtures. No additional A-repository Pool event consumer was found under `scripts`.
- Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified. Focused reader tests returned `319 passed, 6 warnings`; M1-3/domain-owner/Morale replay and frozen five selections returned zero differences for 1,169 frozen nodes and the three registered selections.
- Evidence: `docs/verification/m1-3-pool-reader-inventory-20261129.md`; raw output: `F:/paralls-verification/thread-a/m1-3-reader-audit-20261129-01/`. This completes the static inventory for inspected A-repository paths only. Unreal/Godot and deployment readers were not inspected, so cross-repository U6 remains partial. Full backend was not run; `integration` was not modified.

### H-A-249 | M3-3 Presence Facility-source receipt validation | 2026-11-29

- `SiegePhysicalInputAuthority._valid_impact_source` now checks the referenced Facility receipt with `replay_duplicate` before trusting its committed stream revisions. A signed Presence assessment rejects a truncated Facility event vector with `siege_presence_evidence_invalid` and no store writes.
- Regression test RED returned `1 failed` because the malformed source was accepted. After the fix, focused Facility/Presence, physical-input, M6-5 and Place tests returned `81 passed, 6 warnings`. Facility/presence and physical-input selections returned `5/0/0` and `1/0/0`; frozen five returned `24/12/87/56/990`, all zero differences.
- Code/test commit `7d520f11b4ad5a3f249d589bb1a45876c996b957`. Evidence: `docs/verification/m3-3-presence-facility-source-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-red-20261129-01/`, `m3-3-facility-source-receipt-green-20261129-01/`, and `m3-3-facility-source-receipt-selections-20261129-01/`. Full backend was not run; `integration` was not modified.

### H-A-250 | M6-5 Information frozen-selection current-tip recheck | 2026-11-29

- At A code tip `53def9d5b173598fcfdb7202942e92b2559cd56f`, `siege_information` and the frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `26/24/12/87/56/990`, all with zero problems and improvements. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified.
- B's Information delivery at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` is already patch-equivalent on A. No merge or cherry-pick was needed. The run did not test production Gate configuration, deployment, Unreal transport, or the complete siege flow. M6-5 remains in progress.
- Evidence: `docs/verification/m6-5-information-frozen-selection-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/information-a-tip-frozen-20261129-01/`. Full backend was not run; `integration` was not modified.

### H-A-251 | M3-3 Information read-chain receipt validation | 2026-11-29

- Code/test commit `98273465`.
- `InformationAuthority._has_committed_delivery` and `read_knowledge_for_recipient` now validate complete durable receipts with `replay_duplicate`. RED reproduced private knowledge being returned when the persisted transaction event payload differed from the event-index copy. Corrupt delivery and knowledge chains now both return no knowledge.
- Focused tests returned `34 passed, 6 warnings`; M3-3 Information selection `3/0/0`; `siege_information` `28/0/0`; frozen five `24/12/87/56/990`, all with zero differences. The change does not alter Owner declarations, event schemas or payloads, or storage core. Full backend was not run and `integration` was not modified.
- Evidence: `docs/verification/m6-5-information-frozen-selection-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/information-delivery-read-red-20261129-01/`, `information-knowledge-transaction-red-20261129-01/`, `information-receipt-consumer-focused-20261129-01/`, and `information-receipt-consumer-selections-20261129-01/`.

### H-A-252 | M3-3 Presence legacy-source receipt validation | 2026-11-29

- Code/test commit `08283bf91b53c494e8efb0bab6b577bbc60e2778` validates the complete Facility transaction receipt on the legacy Presence source path. The regression reproduced a truncated receipt containing only the breach event being accepted; the fixed reader rejects before writing.
- Fresh focused tests returned `82 passed, 6 warnings`; six registered selections returned `36/5/2/5/26/6` selected with zero differences; frozen selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path verified.
- Evidence: `docs/verification/m3-3-presence-legacy-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-presence-legacy-source-final-20261129-01/`. Full backend was not run. M3-3 remains in progress; `integration` was not modified.

### H-A-253 | M3-3 Presence v2 impact-source receipt validation | 2026-11-29

- Code/test commit `0d8a7e3d9a54f62fb3ad3b1e984dd64790623d9f` validates the complete physical-input receipt before using a v2 Gate impact event as Presence evidence. TDD RED confirmed that an empty committed-event vector could still produce a Presence write; the fixed path rejects with no writes.
- Focused tests returned `83 passed, 6 warnings`; registered selections returned `36/5/3/5/26/6` selected with zero differences; frozen selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified.
- Evidence: `docs/verification/m3-3-presence-v2-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-presence-v2-source-final-20261129-01/`. Full backend was not run. M3-3 remains in progress; `integration` was not modified.

### H-A-254 | M3-3 Place source receipt validation | 2026-11-29

- Code/test commit `3a7b98e1094879a1a4c70a238ca5ac09cd074f49` validates the complete durable receipt for Facility breach and other trusted evidence source events before Place passability writes. RED reproduced a truncated Facility receipt being accepted; the fixed path rejects with no writes.
- Focused tests returned `85 passed, 6 warnings`; six registered selections returned `36/7/3/5/26/8` selected with zero differences; frozen selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified.
- Evidence: `docs/verification/m3-3-place-source-receipt-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-place-source-final-20261129-01/`. Full backend was not run. M3-3 remains in progress; `integration` was not modified.

### H-A-255 | M3-3 Information report-source reader receipt validation | 2026-11-29

- M6-5 `fact_type_for` now validates Information report source transactions through `replay_duplicate` before triggering the knowledge writer. RED reproduced a damaged `resulting_stream_revisions` receipt producing an Information knowledge event. The fixed reader rejects it with no write.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `73 passed, 6 warnings`; M3-3 reader `1/0/0`, M6-5 Information source `25/0/0`, and frozen five selections `24/12/87/56/990`, all zero differences. P-1 five-family staged-addition scan returned `patterns-scanned=5 credential-pattern-hits=0`. Evidence: `docs/verification/m3-3-information-report-reader-replay-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-information-report-reader-{red,focused,selections}-20261129-01/`.
- The adjacent Presence getter's callers were traced. Its write consumers already perform full replay validation, so this increment made no redundant change there. Full backend was not run; M3-3 remains in progress and `integration` was not modified.

### H-A-256 | M3-3 physical-input receipt validation at Facility impact reader | 2026-11-29

- `SiegePhysicalInputAuthority._receipt_event` now validates the durable transaction result through `replay_duplicate` before returning signed physical input events. RED reproduced a damaged v2 impact receipt authorizing Facility durability writes; the fixed reader rejects it before downstream mutation.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `51 passed, 6 warnings`; M3-3 physical-input selection `4/0/0`, M6-5 layered impact `27/0/0`, and frozen five selections `24/12/87/56/990`, all zero differences. P-1 five-family staged-addition scan returned `patterns-scanned=5 credential-pattern-hits=0`. Evidence: `docs/verification/m3-3-physical-impact-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-physical-impact-reader-{red,focused,selections}-20261129-01/`.
- No schema, payload, Owner declaration, or storage-core change was made. Full backend was not run; M3-3 remains in progress and `integration` was not modified.

### H-A-257 | M3-3 impact-gate obligation rebuild receipt validation | 2026-11-29

- `rebuild_impact_gate_obligations` now validates durable event receipts through `replay_duplicate` before counting impact, Facility, Presence-input, and Place events in reconstructed progress. RED reproduced a damaged impact receipt generating an open obligation; the fixed projector omits the invalid source.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `48 passed, 6 warnings`; M6-5 layered impact selection `28/0/0`, frozen five selections `24/12/87/56/990`, all zero differences. P-1 five-family staged-addition scan returned `patterns-scanned=5 credential-pattern-hits=0`. Evidence: `docs/verification/m3-3-impact-obligation-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-impact-obligation-reader-{red,focused,selections}-20261129-01/`.
- No event schema, payload, or storage-core change was made. Full backend was not run; M3-3 remains in progress and `integration` was not modified.

### H-A-258 | M3-3 layered Facility latch-state reader receipt validation | 2026-11-29

- `FacilityGateLayeredAuthority._latch_state` now validates the complete durable Facility receipt before using a machine-transition event and its condition adjustment. RED reproduced a damaged `resulting_stream_revisions` vector being accepted as current latch state; the fixed reader rejects through `facility_gate_latch_history_invalid`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `40 passed, 6 warnings`; M6-5 layered impact `29/0/0`, frozen five selections `24/12/87/56/990`, all zero differences. P-1 five-family staged-addition scan returned `patterns-scanned=5 credential-pattern-hits=0`. Evidence: `docs/verification/m3-3-latch-state-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-latch-state-reader-{red,focused,selections}-20261129-01/`, with corrected RED at `F:/paralls-verification/thread-a/m3-3-latch-state-reader-red-20261129-02/`.
- No event schema, payload, Owner declaration, or storage-core change was made. Full backend was not run; M3-3 remains in progress and `integration` was not modified.
### H-A-259 | M3-3 Place state reader receipt validation | 2026-11-29

- Code/test commit `7b250500129e2f3d608c1ffc9e6c4dcd7fabf9ee`. `PlacePassabilityAuthority.state` now validates the complete durable Presence transaction receipt before using passability events to reconstruct current state. RED reproduced a damaged `resulting_stream_revisions` vector being accepted; the fixed reader raises `place_passability_history_invalid`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `63 passed, 6 warnings`; M3-3 Facility/Presence, physical-input, M6-5 Place, Presence, and layered impact selections returned `7/4/3/8/29`, all zero differences. Frozen five selections returned `24/12/87/56/990`, all zero differences. Full backend returned `10,893 passed, 5 failed, 2 skipped, 2 xfailed`; the five failures match the preceding run at `25e78206`. P-1 code, docs, and branch-delta scans each returned five patterns scanned and zero credential-pattern hits; branch-delta raw output is under `F:/paralls-verification/thread-a/m3-3-place-state-reader-p1-branch-20261129-01/`. Evidence: `docs/verification/m3-3-place-state-reader-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-place-state-reader-*-20261129-01/`.
- No event schema, payload, Owner declaration, or storage-core code changed. Full backend is not a pass; M3-3 remains in progress. Production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified. `integration` was not modified.
### H-A-260 | M3-3 LifeState case-death source receipt validation | 2026-11-29

- `CanonicalLifeStateAuthority._source_owned` now validates the durable idempotency result with `replay_duplicate` before accepting case-death confirmation and terminal source events. RED reproduced both damaged-receipt paths; both now reject without a LifeState write. Code/test commit `677a30ac9dba0dc6a129ed0e7f26ddb676f2f9c1`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `57 passed, 2 warnings`; M3-3 world-death selection `1/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Full backend returned `10,895 passed, 5 failed, 2 skipped, 2 xfailed`; the five failing nodes match the preceding run at `25e78206`. P-1 staged code/test scan returned `patterns-scanned=5 credential-pattern-hits=0`.
- Evidence: `docs/verification/m3-3-life-state-source-receipt-20261129.md`; raw RED/focused/full/selection/P-1 outputs under `F:/paralls-verification/thread-a/m3-3-life-state-source-*-20261129-01/`, with the corrected RED run under `...-red-20261129-02/`. No schema, payload, Owner declaration, or storage-core change was made. Production Gate values remain unconfigured pending an authoritative deployment profile. M3-3 remains in progress; `integration` was not modified.
### H-A-261 | M3-3 LifeState Population source receipt validation | 2026-11-29

- P-1 code, docs, and staged/committed branch-delta scans each returned five patterns scanned and zero credential-pattern hits. Docs and combined branch output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-p1-docs-branch-20261129-01/p1-docs-branch-scan.log`.

- LifeState initial-alive admission now validates the durable transaction receipt for Population activation and Presence sources with `replay_duplicate`. RED reproduced a damaged receipt on each path still committing `alive`; both now reject without writes. Existing principal rules remain unchanged. Code/test commit `9d48ab688aad04e076a2fc690d554599f285d5d1`.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `46 passed, 1 xfailed, 2 warnings`; frozen five selections `24/12/87/56/990`, all zero differences; 87 registered selections totaled 475 nodes, all zero differences. The current-code full backend returned `10,897 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`; the same five failures are listed at `677a30ac`, with no new failing node. P-1 staged code/test scan returned `patterns-scanned=5 credential-pattern-hits=0`.
- Evidence: `docs/verification/m3-3-life-state-presence-source-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-*-20261129-01/`. No schema, payload, Owner declaration, or storage-core change was made. Production Gate values remain unconfigured pending an authoritative deployment profile. M3-3 remains in progress; `integration` was not modified.
- After updating the evidence with the current-code full suite and all registered selection results, the final staged-doc/branch-delta P-1 scan returned five patterns scanned and zero credential-pattern hits. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-p1-final-docs-branch-20261129-01/p1-docs-branch-scan.log`.
### H-A-262 | M3-3 Soul Life reader receipt audit | 2026-11-29

- Static inspection found `SoulLifeSourceReader._validate_receipt` and `_receipt_matches` do not compare the durable result `command_id` with its transaction command. A read-only in-memory probe changed only that result field to `tampered-command`; `SoulLifeSourceReader.read` still returned `alive`.
- `backend/app/gameplay/soul_life_sources.py` is not assigned to A or B in `BOUNDARIES.md`. A did not change this module or its tests. Proposed fix: use `replay_duplicate` for LifeState and linked source receipts, preserving existing owner checks. The module owner or assignment must be established before implementation.
- Evidence: `docs/verification/m3-3-soul-life-reader-receipt-audit-20261129.md`; raw probe output: `F:/paralls-verification/thread-a/m3-3-soul-life-command-id-probe-20261129-01/probe.log`. This is not a pytest or full-suite result. A continues the M3-3 audit in assigned paths.

### H-A-263 | M3-3 Soul Life reader source receipt validation | 2026-11-29

- Code/test commit `5e7e34ab3e55a9ff73adf064bc33f86edc5d6ec1`. `SoulLifeSourceReader` now uses `replay_duplicate` to verify LifeState and linked source transaction receipts, including result/transaction command identity. RED reproduced both paths returning `alive` from malformed receipts; both now reject through their existing reader errors.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path verified. Focused tests returned `7 passed, 2 warnings`; the new registered selection returned `2/0/0`; existing M3-3 R2 returned `9/0/0`; frozen five returned `24/12/87/56/990`, all zero differences.
- Full backend returned `10,892 passed, 12 failed, 2 skipped, 2 xfailed`, exit `1`. Seven `test_population_harness_evidence` cases failed due to the deep F-drive `TMPDIR` producing nested Windows paths that could not create `*.json.tmp`; all seven passed when rerun with short F-drive temp roots. The remaining five failures match the prior full run at `9d48ab68`. This is not a full-suite pass.
- Evidence: `docs/verification/m3-3-soul-life-source-receipt-20261129.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-soul-life-{receipt-red,receipt-green,selections,full,env-recheck}-20261129-01/`. No event, Owner, schema, or storage-core changes were made. M3-3 remains in progress; `integration` unchanged.

### H-A-264 | M1-3 Pool R3 applicability decision and current-tip recheck | 2026-11-29

- At A code tip `5272959c5e9a696ab945dda7b92f8ad23157865a`, the Morale Pool durable reopen regression returned the same canonical digest after rebuilding from the full event stream. The current M1-3 selection returned `36/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import path were verified.
- R3 is verified for this consumer's applicable full-replay path because Pool has no checkpoint writer, reader, persisted cache, or checkpoint input. This records the implementation applicability decision; it does not claim physical deletion of a persisted checkpoint. Full backend suite was not run. M1-3 remains in progress with U1, external U6, U7, U9, and production scheduling/content open or dependent on other milestones.
- Evidence: `docs/verification/m1-3-pool-r3-current-tip-20261129.md`; raw output: `F:/paralls-verification/thread-a/m1-3-r3-applicable-20261129-01/`. `integration` was not modified.

### H-A-265 | B Information replay delivery current-tip recheck | 2026-11-29

- A re-fetched `origin/thread-b/information-replay-20261127` at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9`. The three B commits are not ancestors of the current A branch, but A already contains the Information `event_time` write, checkpoint-tail replay test and selection. Current A focused checkpoint/runtime/production-wiring tests returned `35 passed, 6 warnings`; the `siege_information` selection returned `28/0/0`. No B commit was merged or cherry-picked because the behavior and test are present in A with additional receipt-consistency coverage.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw outputs: `F:/paralls-verification/thread-a/information-b-replay-current-tip-20261129-01/`. `integration` was not modified.

### H-A-266 | M1-3 Morale native subdomain Owner declaration | 2026-11-29

- The formal Owner definition explicitly permits a stewarded Owner to grow a Resolver-bearing native subdomain. A registers the D8 Morale refold as native and leaves Formation stewarded. The declaration validates writes, neighboring denies, invariant reference, command and Resolver metadata against the package. A missing declared command now rejects with `owner_command_missing`; the regression test failed before the fix and passed afterward.
- Focused tests returned `236 passed, 6 warnings`; M1-3 selection `49/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Information current-tip focused tests returned `35 passed, 6 warnings`; `siege_information` returned `28/0/0`.
- The backend full suite returned `10,898 passed, 19 failed, 2 skipped, 2 xfailed`, exit `1`. A shorter temporary-root rerun of the failed IDs returned `14 passed, 5 failed`, exit `1`; the full run remains non-clean. The five persistent failure categories are missing optional `tokenizers`, unresolved Godot `CharacterMotor` and `CharacterEmbodimentAssetRegistry` types, the existing `cold_ready` bound assertion, and malformed injected `GIT_CONFIG_VALUE_0` in the recovery probe.
- Required code/test/selection commits are `f3b3e9c0` and loader activation `639d2173`; the pair is the complete unit. Evidence: `docs/verification/m1-3-morale-owner-declaration-20261129.md`. P-1 and `git diff --check` evidence are recorded there. This increment does not complete M1-3, and no integration change was made.

### H-A-267 | M5-3 exact A-tip verification | 2026-11-29

- At A tip `3d81875fe9cb0b6a989feee3606bbb81090e515e`, package migration/schema/M6-5 consumer tests returned `223 passed, 6 warnings`. Frozen selections returned M5-3 `23/0/0`, Ownership `24/0/0`, Modifier `12/0/0`, Equipment `87/0/0`, Inventory `56/0/0`, and shared-replay `990/0/0`.
- Python `3.12.2`, SQLite `3.43.1`, and the A worktree import path were verified. Raw logs are under `F:/paralls-verification/thread-a/m5-3-platform-event-current-tip-20261129-01/`. Evidence: `docs/verification/m5-3-current-tip-20261129.md`.
- This verifies current-tip tests and frozen selections only. Production-owned world context, initial package pins, archive paths and trusted hashes remain unavailable; production startup/replay, production Gate values, complete siege execution, Unreal transport, and backend full-suite status were not established by this run. `pack.migrated` remains an L4 platform control-plane event with no gameplay Owner. `integration` was not modified.

### H-A-019 M3-3 combat faction replay receipt validation | 2026-11-29

A audited `CombatFactionRelationAuthority._replay_or_reject`. A RED regression changed the durable transaction payload digest while leaving the event and indexed result intact. The old path returned `duplicate_replayed`; the new path derives the expected single-stream digest and uses shared `replay_duplicate`, then applies faction-specific checks. Focused combat authority/lifecycle tests returned 39 passed with 2 warnings. Frozen ownership/modifier/equipment/inventory/shared-replay selections returned 24/12/87/56/990 with zero problems and improvements. Evidence is `docs/verification/m3-3-faction-replay-20261129.md`, raw output is under `F:/paralls-verification/thread-a/m3-3-faction-replay-20261129-01/`. Production Gate values, deployment, live Unreal transport, complete siege, and full backend remain unverified. Integration was not modified.

### H-A-020 M3-3 combat Threat replay receipt validation (2026-11-29)

- Current worktree change updates `CanonicalCombatThreatAuthority._replay_or_reject` to validate the durable transaction and event vector through `replay_duplicate` before returning `duplicate_replayed`. RED reproduced a corrupted transaction payload digest being accepted by the old manual path. The new regression rejects with `threat_idempotency_key_reused` and no write.
- Focused combat tests returned `54 passed, 2 warnings`; frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements. Evidence: `docs/verification/m3-3-threat-replay-20261129.md`; raw output: `F:/paralls-verification/thread-a/m3-3-threat-replay-20261129-01/`.
- Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified. M3-3 remains in progress; `integration` was not modified.

### H-A-021 M3-3 Threat and Encounter fresh verification | 2026-11-29

- Fresh verification supersedes the stale combat counts. Current focused combat selection returned `41 passed, 10883 deselected, 6 warnings`. Frozen selections returned ownership `24`, modifier `12`, equipment `87`, inventory `56`, and shared-replay `990`, each with `problems=0 improvements=0`.
- Evidence is `docs/verification/m3-3-threat-encounter-replay-20261129.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-combat-lifecycle-replay-20261129-02/`. This verifies the focused change and frozen selections only. Full backend, production Gate values, deployment, live Unreal transport and complete siege execution remain unverified. `integration` was not modified.

### H-A-022 M3-3 remaining replay-path ownership audit | 2026-11-29

- A-owned replay paths in `credential_runtime.py`, `ownership_runtime.py`, `land_right_runtime.py`, `information_runtime.py`, and `pool_runtime.py` already route duplicate recovery through shared `replay_duplicate`. No new A-owned manual duplicate path was found in this static pass.
- Remaining manual duplicate paths include `combat_durable_adapter.py`, `life_state_runtime.py`, `civilization_capability_runtime.py`, `contract_runtime.py`, `construction_production_runtime.py`, `economy_runtime.py`, and `inventory_runtime.py`. The coordination boundaries classify several as B-owned or shared禁区, so A did not modify them. The `contract_runtime.py` corrupt-receipt finding is already handed to B in H-A-194.
- This is a static ownership result. It does not establish those paths as safe. M3-3 remains in progress and requires the owning thread or an explicit boundary decision for the remaining paths.
### H-A-268 | A-owned replay audit closure boundary | 2026-11-29

- A 已完成当前 A-owned replay 路径的静态审计。Credential、Ownership/Bond、LandRight、Pool/Morale、Information、Place、Facility/Presence input、Combat faction/Threat/Encounter 以及已审计的 Organization 路径均使用共享 `replay_duplicate` 校验持久 receipt。
- 审计中仍出现的直接 `get_by_idempotency` 调用集中在 `contract_runtime.py`、`economy_runtime.py`、`inventory_runtime.py`、存储核心或未分配 runtime。它们分别属于 B-owned、共同边界、存储核心或归属未定，本线程未修改。证据：`docs/verification/m3-3-a-owned-replay-audit-20261129.md`。
- M3-3 不能据此标记完成。仓库范围 replay 收口仍需要 B-owned、共同边界和未分配路径的负责人处理。M6-5 的生产 Gate 数值、部署、实时 Unreal transport 和完整 siege 仍未验证。
- 本条是 A 线程的 replay 审计记录，与历史队列 0.5 的图可见性发现机制无关。

### H-A-269 | Facility integrity replay receipt validation | 2026-11-29

- `FacilityIntegrityAuthority.apply_signed_impact` 的新命令 revision 预检改为读取 idempotency record，已提交命令由 `PoolAuthorityService.adjust` 统一通过 `replay_duplicate` 校验持久 receipt。新增损坏 `resulting_stream_revisions` 回归，重试返回 `pool_replay_transaction_mismatch` 且零写入。
- 定向测试 `41 passed, 6 warnings`，冻结选择 Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990` 且零差异。证据：`docs/verification/m3-3-facility-integrity-replay-20261129.md`，原始输出：`F:/paralls-verification/thread-a/m3-3-facility-integrity-replay-20261129-01/`。
- M3-3 仍未完成。B-owned、共同边界及未分配 replay 路径、全量 backend、生产 Gate、部署、Unreal transport 和完整 siege 仍待处理或验证。`integration` 与 `main` 未修改。

### H-A-270 | A-owned replay audit follow-up | 2026-11-29

- A-owned 路径复扫未发现新的未校验写入重放入口。`siege_physical_input_runtime.py` 的直接 `get_by_idempotency` 仅服务事件查询，Combat 与 Organization 的重复入口均已通过 `replay_duplicate` 或已校验委托路径处理。
- 未处理的直接查询集中在 B-owned、共同禁区、存储核心和未分配 runtime。A 不越界修改。M3-3、M6-5 仍不能据此标记完成，生产 Gate 数值、部署、实时 Unreal transport、完整 siege 和全量 backend 仍未验证。

### H-A-266 | M3-1 OwnerCommitBuilder current-tip revalidation | 2026-11-29

- At A HEAD `d1ddf01e`, focused OwnerCommitBuilder, Ownership, Credential, Holdings, and Pool tests returned `64 passed, 2 warnings`, exit 0. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Frozen selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are under `F:/paralls-verification/thread-a/m3-1-current-tip-20261129-01/`. Full backend was not run. M3-1 remains `待门禁`.
- This revalidation does not claim Architecture v2 completion, an integration merge, a green full suite, or production Gate values. `integration` and `main` were not modified.
- H-A-271 | Information/Morale/Presence current-tip revalidation | 2026-11-29
  - A fetched `origin/thread-b/information-replay-20261127` at `e185cfa8`. The three B commits are not ancestors of A, but their Information behavior and selection are already present in A with additional receipt checks. No B merge or cherry-pick was performed.
  - A tip `6b97eeef` passed 87 focused tests. Frozen registered selections returned `siege_information 28/0/0` and `m1-3-pool 49/0/0`. Evidence is `docs/verification/m6-5-information-morale-presence-current-tip-20261129.md`; raw output is under `F:\paralls-verification\thread-a\a-tip-information-morale-presence-20261129-01\`.
  - M6-5 and M1-3 remain in progress. Production Gate numeric configuration, deployment, live Unreal transport, complete siege, M1-3 U7/U9, and full backend remain unverified. This does not modify `integration` or `main`.
### H-A-272 | A-tip Information/Morale/Presence 合并状态全量 | 2026-11-29

- A tip backend 全量结果为 `10,909 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1。原始输出在 `F:/paralls-verification/thread-a/a-tip-full-backend-20261129-01/full.log`。
- 失败为固定预算校准、Godot CharacterMotor、cold-ready、7 个深层临时路径 harness 用例、恢复探针和 Task8 Godot 注册探针。当前没有证据表明 Information、Morale、Presence、Pool 或 A-owned replay 出现新增回归。
- 该全量结果只描述当前合并状态，不能替代逐片验证。生产 Gate 数值、部署、实时 Unreal transport 和完整 siege 仍未验证。
- 使用短 F 盘临时根复跑后，7 个深层临时路径 harness 用例通过。其余 3 个相关失败分别为缺少外部 `tokenizers`、注入 `GIT_CONFIG_VALUE_0` 错误和 cold-ready 报告缺少 `resource_bounds`。原始输出在 `F:/paralls-verification/thread-a/a-tip-full-failure-recheck-20261129-01/recheck.log`。

### H-A-273 | M5-5 follow-up dependencies and current-tip evidence | 2026-11-29

- M5-5 focused current-tip revalidation at `f0a887bd4a6f826bb440b959e814ec647aa4f4d2` returned `172 passed, 2 warnings`; frozen `m5-5-temporal-effects` and `m5-5-process-kind` selections returned `3/0/0` each. Evidence `docs/verification/m5-5-current-tip-20261129.md`; raw output `F:/paralls-verification/thread-a/m5-5-current-tip-20261129-01/`.
- `temporal_effects` is still a provisional metadata shape. Before M5-5 can advance, the project must assign or specify the tick namespace, exit-condition namespace, scheduler ownership and dispatch contract, durable process-instance persistence, package migration behavior, and the Pool settlement consumer contract. A will not invent these contracts or mark M5-5 complete without them.
- `pack.migrated` remains an L4 platform control-plane event and does not create a gameplay Owner. This unit changed no runtime code and did not modify `integration`, `main`, B's branch, the external documentation repository, or `Godot/`.

### H-A-274 | M3-2 StoreReadSnapshot current-tip revalidation | 2026-11-29

- At A HEAD `009e01d4b5a4025783b295bc59c51d9857baf2b1`, focused M3-2 tests returned `37 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path.
- Frozen selections returned M3-2 `7/0/0`, ownership `24/0/0`, modifier `12/0/0`, equipment `87/0/0`, inventory `56/0/0`, and shared-replay `990/0/0`. Raw output is under `F:/paralls-verification/thread-a/m3-2-current-tip-20261129-01/`. Evidence is appended to `docs/verification/m3-2-store-read-snapshot-20261122.md`.
- Full backend was not rerun. M3-2 remains `待门禁`; no integration/main change. This does not claim Architecture v2 completion.
### H-A-275 | M3-3 current-tip A-owned replay audit and M1-5 Process boundary | 2026-11-29

- 当前 tip `902e43e9b2ba72f4089db04a929fb48f45e47ea6` 复扫 `backend/app/gameplay` 的 `get_by_idempotency`、`get_idempotency_record` 与 `replay_duplicate` 调用，未发现新的 A-owned 写入重放路径绕过共享 `replay_duplicate` 回执校验。已审计的 A-owned Credential、Ownership/Bond、LandRight、Holdings、Pool/Morale、Information、Place、Facility/Presence input、Combat faction/Threat/Encounter、LifeState source 和 Organization 路径继续使用共享校验。
- 仍出现的直接或自定义幂等读取集中在 `civilization_capability_runtime.py`、`contract_runtime.py`、`construction_production_runtime.py`、`econ1_economy_runtime.py`、`economy_runtime.py`、`ecology_*`、`equipment_runtime.py`、`inventory_runtime.py`、`government_treasury_runtime.py`、`combat_durable_adapter.py`。这些路径分别属于 B/其他域、共同边界、存储核心邻接或未分配范围，本线程未修改。`government_treasury_runtime.py` 仍需先分配 Owner 才能实施代码变更。
- M1-5 Process 继续阻塞。正式合同尚未提供 tick namespace、exit-condition namespace、scheduler ownership/dispatch、durable process-instance、package migration 和 Pool settlement 合同。`SimulationClock`、`PopulationDriver.current_tick` 与 temporal consumers 不能据此提升为统一 Process runtime。账本已更新为 `阻塞`。
- 证据：`docs/verification/m3-3-a-owned-replay-current-tip-20261129.md`；原始扫描：`F:/paralls-verification/thread-a/m3-3-current-tip-replay-scan-20261129.log`。本轮未修改 runtime、schema、storage core、`integration` 或 `main`。
### H-A-276 | M2-1 current-tip read-boundary refresh | 2026-11-29

- At A tip `2ff39d86cc619dee2bf820805b21ee10c70a4e44`, the bounded scan of `GameplayReadAs`, Information recipient readers, `projection`, and `view_for` confirms the two principal-facing Information reads remain the only A-owned production `read_as` routes found in the inspected tree.
- Ownership/Credential, Holdings/Pool, Morale, Presence, and Facility projections remain owner-internal, trusted settlement/recovery, checkpoint/replay, or test paths. Other projection/view methods are recorded as B-owned, common-boundary, storage-adjacent, or unassigned candidates and were not modified.
- Evidence: `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`; raw scan: `F:/paralls-verification/thread-a/m2-1-read-boundary-current-tip-20261129-01/read-paths.log`. This is static-only. Generic selector qualification, FactType-wide visibility, legacy attribution, and U7 remain incomplete.

### H-A-277 | M5-5 temporal effects current-tip contract audit | 2026-11-29

- At A tip `c11f898db3a3a7ec79d936f5b9193e6ff9d0dfec`, a static audit cross-checked the formal temporal process fields and the current A validator. The formal contract defines `tick_policy`, `next_tick`, `exit_condition`, and idempotency `process_id + scheduled_world_tick`. The current validator accepts only the provisional references `process_fact_type_ref`, `pool_fact_type_ref`, `tick_policy_ref`, and `exit_condition_ref`.
- The formal rule-pack file format does not define temporal-effect entry fields, tick or exit namespaces, scheduler ownership and dispatch, durable process-instance persistence, package migration behavior, or the Pool settlement consumer contract. A did not infer these from clocks, test fixtures, or demo values. M5-5 remains blocked and in progress.
- Evidence: `docs/verification/m5-5-temporal-effects-current-tip-20261129.md`. No pytest ran for this static increment. `pack.migrated` remains an L4 platform control-plane event. Production Gate values remain unconfigured. `integration`, `main`, B's branch, the external documentation repository, and `Godot/` were not modified.
- This M5-5 audit is separate from the historical queue 0.5 graph-visibility discovery mechanism.

### H-A-278 | M2-2 `read_as` 下一批合同与 B 输入（2026-11-29）

- A 新增合同与证据：`docs/verification/m2-2-read-as-next-batch-contract-20261129.md`。它以当前已验证的 Information report / knowledge recipient-private FactType 为基线，优先给出 `fact:unit:garrison-east:morale` 的 Owner、scope、faction visibility、Pool EventSchema、生产输入、错误码、历史/过期/重开/checkpoint+tail 语义和 B 可直接使用的最小向量。
- Morale 的生产与回放输入已经能按 death `global_sequence` 重建 roster 与 LifeState，`morale_refold@1` 的 100→75 向量有现有证据。现有 Organization delegation stream 没有 `event_time` 或 `effective_from_tick`，所以不能被当作 `read_as(as_of_tick)` 的历史 faction/role 资格源。B 需要 Organization 提供带 `effective_from_tick`/`effective_to_tick`、资格状态、source revision、连续 stream revision、durable receipt 的资格事实流，或在该输入到位前保持 Morale selector reader gated。
- Presence 的 `fact:place:gate-03:passability` 仍阻塞。A 没有发现已登记的 Facility/Production breach 权威来源、有效 tick/source revision 合同或生产 `read_as` reader。A 不构造 breach，不猜测 Gate 参数。B 不应把维修或测试事件作为生产来源。
- 信息接线位置已枚举：`GameplayReadAs`、session binding、authoritative clock、M6-5 assembly、FactType registry、Pool/Place/EventSchema registry 和 Information reader。当前 Information 仍是唯一已接入的生产 `GameplayReadAs` reader。
- 本轮只改文档。没有运行 pytest，没有修改 `integration` 或 `main`，也没有触碰用户已有未跟踪的 `Godot/`。M2-2、U7 继续未完成，生产 Gate、实时 Unreal transport 和完整 siege 仍未验证。
### H-A-279 | M2-2 `read_as` 合同向量映射（2026-11-29）

- A 新增 `docs/verification/m2-2-read-as-next-batch-vector-map-20261129.md`，将 11 个合同向量逐一映射到实际测试节点、选择集和缺口。
- A-tip 定向底层测试为 `100 passed, 6 warnings`。这验证 Morale/Pool、Information 和 Facility/Presence 输入底层行为，不等于 Morale/Presence 已接入主体 `GameplayReadAs`。
- M2-2-M3/M4/M5/M7/P1 无实际主体 reader 节点，继续阻塞。Organization temporal qualification、Presence breach/source revision/effective tick 和生产 Gate 仍需对应域或负责人输入。
- B 可在输入到位后按证据表实现 Morale reader dispatch、资格判定、M3-M8 测试与选择集。A 未新增 runtime、未伪造来源、未修改 `integration`/`main`/`Godot/`。

### H-B-012 | M2-2 Morale read_as 阻塞边界 | 2026-11-29

- 基于 A 合同 `ce26e049a63bc398e3d0876b775703e0a6c108ee`，B 补充两个 M6-5 注册声明的拒绝回归：Morale 与 Presence reader 未提供时返回 `read_as_fact_type_reader_unavailable`，store snapshot 不变。A 提出的 Morale 正向向量因 Organization temporal qualification source 缺失仍不能实现；B 追加 R-B-001 请求。
- B tip `67ba5322b5a668545cf3ce40ef42d89819fa217b` 五文件定向组合 `110 passed, 6 warnings`；Morale 选择集 `5/0/0`，冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990`，均零差异。检查范围是阻塞边界加 Information 回归，不是 11 项下一批合同全覆盖。初次选择集比较因旧参数化节点 ID 收集不匹配，修正为两个普通测试节点后重跑通过。
- Morale selector 正向读取等 Organization 提供有效 tick、资格状态、连续 revision 和 durable receipt；Presence reader 等权威 breach 来源及时间合同。M2-2/U7 仍阻塞。全量 backend 与 Harness all 未运行。
- 最终原始输出 `F:/paralls-verification/thread-b/m2-2-morale-read-20261129-02/`；首次收集不匹配的诊断保留在 `...-01/`。

### H-A-280 | 回应 M2-2 下一批 `read_as` 合同请求 | 决定：换方案 / 阻塞输入 | 2026-11-30
- 提交：待本轮文档提交创建；未修改 runtime。
- 何时可用于 B：合同审计文件提交后即可用于 B 的实现计划，正向 Morale reader 需 Organization 输入到共同基线，Presence 需 Facility/Production 输入到共同基线。
- 说明：本轮只补 `docs/verification/m2-2-read-as-next-batch-audit-20261130.md`。Information report 与 knowledge recipient-private FactType 是当前唯一确认接入生产 `GameplayReadAs` 的路径，已验证 session binding、authoritative clock、durable receipt 和 checkpoint + tail replay。Morale 继续等待 Organization 提供可按 `as_of_tick` 重建的历史资格事实流，至少包含 `effective_from_tick`、`effective_to_tick`、qualification state、source stream/revision、连续 revision 和 durable receipt。现有 `membership_delegation_recorded@1` 不足以承担该合同。Presence 继续等待 Facility/Production 的已提交 breach/impact 权威事实及其 FactType、payload、source stream/revision、effective tick 和 passability 输入，A 不伪造来源。
- B 所需输入：Organization temporal qualification writer/reader、连续 revision 与 checkpoint + tail 规则、缺失/未知语义；Facility/Production breach/impact writer、FactType/EventSchema、时间和来源合同；共同基线中的 Pool 机制和生产装配。未覆盖：Morale 主体正向 `GameplayReadAs`、Presence writer/reader、跨角色/跨阵营历史读取、生产 Gate 数值、完整 siege、实时 Unreal transport、全量绿色回归。
- 结论等级：Information 路径与底层 Morale/Pool 回放已验证；FactType 矩阵、schema/registry 接线、资格边界和读取方枚举为静态；Organization temporal qualification、Presence 权威来源及 M2-2/U7 仍未完成。未修改 storage core、共同边界、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-281 | M2-2 审计交付与 Owner 分类确认 | 2026-11-30

- H-A-280 的合同审计已在提交 `cb209d2b116a31825ff1cf209cdf1eefcf293445` 推送至 A 分支。最终证据为 `docs/verification/m2-2-read-as-next-batch-audit-20261130.md`，原始底层和边界验证记录按该文件引用。
- 项目负责人选择 Morale Owner 分类为 Native，以符合当前代码 Resolver 定位。该决定已写入审计，只解决 Owner 分类，不补充历史资格来源。
- A 获取 B 分支 `d3b2b2dd10bfe1b7dc62546bec3e045f0171d0f7` 后复核差异，B 的交付是 Morale/Presence reader unavailable 零写入边界测试和协作文档，没有新增 Organization temporal qualification 事实流或 writer。A 未 cherry-pick B 分支改动。
- M2-2 账本继续为阻塞。Morale 仍需 Organization 提供可按 `as_of_tick` 重建的资格事实流；Presence 仍需 Facility/Production 提供已提交 breach/impact 权威事实及完整时间与 revision 合同。当前交付仅文档，无新 pytest 运行。

### H-A-282 | M2-2 `read_as` 下一批执行合同 | 2026-11-30

- 新增 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`，面向 B 给出 Information 已接入基线、Morale selector-gated 候选、Presence 阻塞候选、Owner/scope/visibility/selector/EventSchema 矩阵、资格时间流门槛、拒绝结果、历史与 replay 向量、接线位置和最小选择集。
- 当前 A 源码扫描与定向选择集已复核。Python `3.12.2`、SQLite `3.43.1`、A worktree import path 正确；5 个合同基线节点 `5 passed, 6 warnings`。原始输出与 `rg` 匹配位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-03/`。
- 已验证：Information 两类 recipient-private FactType 的生产 reader/session binding/authoritative clock/replay 基线；Morale Pool casualty refold 的底层输入；Morale/Presence 当前 reader-unavailable 的零写入边界。
- 仅静态：FactType 合同矩阵、源码接线与当前 Organization delegation/roster reader 边界。`read_as_qualification_unavailable` 作为新资格 reader 的 unknown 结果建议仍待 B 实现，目前该码只拒绝不受支持的 selector declaration。
- B 可直接使用该合同开展 reader 设计；Morale 正向读取仍需 Organization Owner 提供已登记、按 `as_of_tick` 重建的历史 faction/role qualification stream。Presence 需 Facility/Production Owner 提供已提交 breach/impact、FactType/EventSchema、source stream/revision、effective tick 和 passability 输入规则。
- 未覆盖：Morale/Presence 正向 `GameplayReadAs`、资格起止及跨角色/跨阵营主体测试、通用 Morale transport、Presence 权威生产输入、checkpoint + tail 资格 reader、冻结五组选集、全量 backend、生产 Gate 参数、部署、Unreal transport、完整 siege。M2-2/U7 仍未完成；本交付未修改 runtime、`integration` 或 `main`。

### H-A-283 | M3-1 OwnerCommitBuilder 当前 A-tip 复验 | 2026-11-30

- 当前 A HEAD `b8081e24b97c321a188d6321074d372a51b0fdf5` 的 OwnerCommitBuilder、Ownership、Credential、Holdings、Pool 五个定向测试 `64 passed, 2 warnings`；M6-5 siege runtime 定向 `41 passed, 6 warnings`，其中包含新增 Morale/Presence unavailable-reader 零写入边界。
- 冻结五组选集 Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990`，全部 `problems=0 improvements=0`。Python `3.12.2`、SQLite `3.43.1`、A-worktree import path 已核实。原始结果位于 `F:/paralls-verification/thread-a/m3-1-current-tip-20261130-01/`。
- `d1ddf01e..HEAD` 的 `backend/` 与 `packs/` 差异只有 `test_m6_5_siege_runtime.py` 中的两个测试节点，没有生产源码变化。当前 tip 全量 backend 未运行；此前全量结果不得归到本次切片。M3-1 仍为待门禁，未修改 `integration` 或 `main`。

### H-A-284 | M1-3 Pool/Morale 当前 A-tip 复验 | 2026-11-30

- 依据 A HEAD `9467ff80145b2387f066cca09adb195acea6a2c0` 的留存原始产物，Pool/Morale focused log 为 `253 passed, 6 warnings`，M1-3 Pool selection `49/0/0`，Domain Owner selection `1/0/0`；冻结 Ownership/Modifier/Equipment/Inventory/Shared Replay selections 为 `24/12/87/56/990`，均零差异。证据：`docs/verification/m1-3-current-tip-recheck-20261130.md`；原始输出：`F:/paralls-verification/thread-a/m1-3-current-tip-20261130-01/`。
- 留存选择集环境元数据核实 Python `3.12.2`、解释器和 A worktree 路径、测试前 `?? Godot/`。本轮独立环境检查确认 SQLite `3.43.1`、`app.__file__` 位于 A worktree；`backend/` 与 `backend/tests/` 相对前一提交 `b8081e24` 无差异。
- 本条只归档和复核已有原始测试结果，没有在本轮重新运行 pytest。未运行 A-tip 全量 backend。M1-3 保持进行中，U7 subject-facing Pool/Morale `read_as`、U9 冻结后探针、U6 外部消费者完整性及 M1-5 `temporal_process` 生产调度/权威内容依赖仍未闭环。U1 声明项不因本次复验提升状态，Morale 子域分类依据项目负责人已确认的 Native 决策和既有声明证据。
- 未修改 runtime、schema、storage core、共同边界、`integration`、`main`、外部文档仓库或 `Godot/`。全量、生产 Gate、部署、Unreal transport、完整 siege 仍未验证。

### H-A-287 | M2-2 `read_as` 下一批合同 A-tip 复验 | 2026-11-30

- 在 A HEAD `96d3e20b5be8575fefcdd611dff394dac7306062` 重跑 Information 选择集比较器与 7 个 pytest 节点，结果为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree；运行记录确认 `backend/` 与 `packs/` 相对选择集基线未变化。
- 当前复验原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-20261130-01/`。本轮未运行冻结五组选集或全量 backend。
- 合同更新于 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。已验证项仍限 Information recipient-private report/knowledge、session binding、authoritative clock 和 checkpoint + tail replay。FactType 接线矩阵与 `rg`/AST 生产者/读取者盘点为静态证据。
- B 可立即复跑 Information 七节点选择集。Morale 正向 `read_as` 仍需 Organization 的历史资格事实流；Presence 仍需 Facility/Production 的可历史重建 breach/impact 输入与资格合同。跨角色/跨阵营历史读取、资格 checkpoint + tail reader、生产 Gate 参数、实时 Unreal transport、完整 siege 和全量回归均未覆盖。M2-2/U7 保持阻塞。
- 本轮仅更新证据与协作文档，未改 runtime、Owner、FactType registry、EventSchema、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-285 | M2-2 `read_as` 合同与 Information 验证基线 | 2026-11-30

- 提交：合同、账本、选择集与本条记录提交于 `d834b8ee570cfe6120a54667e04a3b3d25e4912a`；SHA 和验证深度记入 `daily/2026-11-30.md`。
- 何时可用于 B：A 分支推送后可直接复跑 Information 7 节点选择集，并据合同实现输入到位后的主体 reader。当前 Information report / report_knowledge 是仅有的已接入 recipient-private FactType；Morale 是唯一有 Pool 权威事实来源的正向候选，但资格 reader 必须保持 gated。
- 已验证：Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__`；Information 选择集 `selected=7 problems=0 improvements=0`，pytest `7 passed, 6 warnings, exit 0`。原始环境、选择集和 pytest 输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/`。
- 仅静态：FactType/Owner/scope/visibility/selector/EventSchema 矩阵；限定 `rg`/AST 对读取方、生产者、回放参与者和未覆盖调用方的枚举；Organization delegation/roster 不能提供历史资格的边界。合同与调用证据：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。
- B 实现 Morale 正向 reader 前所需输入：Organization 登记的权威 faction/role qualification stream，含可由 `as_of_tick` 折叠的有效区间、资格状态、来源 stream/source revision、连续 stream revision、Owner receipt 与 checkpoint + tail 恢复规则。现有 `membership_delegation_recorded@1` 不满足该合同。
- Presence 的 Facility breach → passability 生产链已存在。仍需 Facility/Production 给出可历史重建的 breach/impact 有效时间、source revision 与 passability 输入合同；随后接入 Presence 主体 reader。该路径没有列为当前可正向实施项。
- 未覆盖：Morale/Presence 正向 `GameplayReadAs`、跨角色/跨阵营历史向量、资格 reader checkpoint + tail、冻结五组选集、全量 backend、生产 Gate 数值、部署、实时 Unreal transport、完整 siege。M2-2/U7 保持阻塞。
- 本轮只改文档与验证选择集；未改 runtime、Owner、FactType registry、EventSchema、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。生产 Gate 数值仍未配置。

### H-A-286 | M2-2 Information 合同 A-tip 复验 | 2026-11-30

- A HEAD `5646f50dc760efc2b7ee5a4fce9fedd9d1cdf398` 的 7 个 Information pytest 节点复跑为 `7 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree；选择集代码基线到当前 HEAD 的 `backend/` 与 `packs/` 无差异。
- 新原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-05/`。本次只重跑 pytest，没有重跑选择集比较器、冻结五组选集或全量 backend。
- 复验只覆盖 Information recipient-private reader、绑定主体/权威时钟与 checkpoint + tail。Morale/Presence 正向 reader、跨角色/跨阵营历史资格、资格 replay、生产 Gate 数值、实时 Unreal transport、完整 siege 和全量回归仍未覆盖。M2-2/U7 仍阻塞。
- 本轮只更新验证记录，无 runtime 改动；未修改 `integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-288 | M1-3 Morale Owner 声明状态更正 | 2026-11-30

- 当前 M1-3 复核记录和 board 将 U1 限定更新为已验证的 Morale D8 原生子域 L3 Owner 声明。项目负责人已选择 Morale 为 Native，既有声明及 Resolver 回归证据见 `docs/verification/m1-3-morale-owner-declaration-20261129.md`；本次只校正状态描述，没有新增 Owner 分类决定或重跑测试。
- 该更正不覆盖其他 Owner 声明，也不改变 M1-3 整体状态。U6 外部仓库完整性、U7 主体 `read_as`、U9 冻结后探针及 M1-5 `temporal_process` 调度/权威内容依赖仍未闭环。
- 本轮为文档核对，无 pytest、选择集或全量重跑。保留 `Godot/` 用户数据；未改 runtime、`integration`、`main`、外部文档仓库或生产 Gate 配置。

### H-A-289 | M2-2 `read_as` 下一批执行合同 | 2026-11-30

- 将 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md` 补成面向 B 的可执行合同。当前唯一可正向验收的 FactType 批次是 Information `fact:information:siege:report` 与其因果 companion `fact:information:siege:report_knowledge`。两者已有生产 reader，本批固定复验合同，不声称新增 reader。Morale 和 Presence 作为 gated/unavailable 候选保留。
- 在 A HEAD `ce76422fb700814fd513c4643bdc095fc9baca1c`，Information 7 节点定向选择 `7 passed, 6 warnings, exit 0`；Morale/Presence 边界 5 节点 `5 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 指向当前 A worktree。原始日志分别在 `F:/paralls-verification/thread-a/m2-2-read-as-batch-handoff-20261130-02/` 和 `...-03/`。
- 已验证范围限 Information 私有主体读取、session binding、authoritative clock、历史 delivery/knowledge 与 checkpoint + tail replay，以及 Morale/Presence 当前 unavailable 的零写入边界。仅静态范围包括候选矩阵、Owner/scope/visibility/selector/EventSchema 接线、限定 `rg`/AST 生产者/读取者/回放调用盘点和 Organization delegation/roster 的历史资格边界。扫描原始记录在 `...-02/source-scan.log` 与 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/ast-scan.log`。
- Morale 的正向历史 selector 读取仍需 Organization 登记权威资格流，包含资格状态、有效 tick 区间、source stream/revision、连续 stream revision、Owner receipt 和 checkpoint + tail 恢复语义。不得将 `membership_delegation_recorded@1` 或当前 roster 当作历史 faction/role 资格。Presence 仍需 Facility/Production 提供可按历史 tick 重建的 breach/impact 时间、source revision 与 passability 输入合同。
- 未覆盖 Morale/Presence 正向 reader、跨角色/跨阵营资格、资格 reader 的 checkpoint + tail、完整调用方盘点、冻结五组选集、全量 backend、生产 Gate 数值、部署、实时 Unreal transport 与完整 siege。M2-2/U7 继续阻塞。生产 Gate 数值仍未配置。
- 为让 B 的拒绝结果可直接实现，未来 faction/role reader 对资格缺失、unknown、确认无资格及过期/撤销统一返回 `read_as_qualification_unavailable`，并保持零写入，不区分事实存在性或资格无效原因。该规定不代表当前已有资格 reader。
- 本次仅改证据及协作文档，未改 runtime、Owner、FactType registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-290 | M2-2 `read_as` 合同 A-tip 选择集与调用扫描复验 | 2026-11-30

- 在 A HEAD `53e25d53b9fcde3ddd9d580587bc6792349c5bd9` 重跑 Information recipient-private 选择集与 Morale/Presence unavailable 边界选择集，分别为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings` 和 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。测试前后 HEAD 一致，Information 选择集基线到当前 HEAD 的 `backend/` 与 `packs/` 无差异。
- 证据：`docs/verification/m2-2-read-as-next-batch-current-tip-20261130.md`；原始输出、选择结果和本次限定 `rg`/AST 扫描：`F:/paralls-verification/thread-a/m2-2-read-as-contract-final-20261130-01/`。
- 已验证仍限 Information report/report_knowledge 私有读取、session binding、服务端 authoritative clock、历史 delivery/knowledge 与 checkpoint + tail replay，以及 Morale/Presence 当前 reader-unavailable 边界。FactType 接线、生产者/读取者/回放参与者分类与 Organization delegation 历史资格缺口为静态证据。
- Morale 仍需 Organization Owner 登记按 `as_of_tick` 重建的权威 faction/role 资格流及其 receipt/revision/replay 合同。Presence 仍需 Facility/Production 与 Presence Owner 确认可历史重建的 breach/impact 时间、source revision 和 passability 输入语义。当前不新增或推断 Owner、历史资格事实或生产 Gate 参数。
- 冻结五组选集、全量 backend、Harness all、生产 Gate 参数、部署、实时 Unreal transport、完整 siege 和 Morale/Presence 正向 reader 均未验证；M2-2/U7 继续阻塞。
- 本轮仅新增验证证据并更新 board/handoff，未改 runtime、Owner、FactType registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-291 | M2-2 `read_as` 候选筛选与 A-tip 复验 | 2026-11-30

- 新增 `docs/verification/m2-2-read-as-candidate-audit-20261130.md`，并在 `m2-2-read-as-next-batch-contract-20261130.md` 写入候选筛选结论。当前可执行正向批次仍为 Information `fact:information:siege:report` 与 `fact:information:siege:report_knowledge`，固定已有 reader 验收，不代表新增 reader。Morale 是下一优先候选但缺 Organization 历史资格流；Presence 缺完整历史来源时间、主体资格与 reader。未推测 Owner、事件 schema 或 Gate 参数。
- 在 A HEAD `8f03b54647db58f097fa15cb2b3b23985779ce56` 复跑 Information 选择集为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings`；Morale/Presence 边界选择集为 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings`。环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-candidate-audit-20261130-02/`。
- `rg`/AST 证据限定于 A `backend/app`、`backend/tests` 和规则包。AST 扫描 HEAD `53e25d53` 到本轮 HEAD 的 `backend/`、`packs/` 无差异，故可复核当前代码定义与调用位置；外部文档仓库、运行时动态装配、Unreal 客户端和端到端 siege 不在扫描范围。FactType 合同、候选矩阵与 B 选择集入口见新证据和执行合同。
- 已验证：Information recipient-private 读取、session binding、服务端 authoritative clock、历史 delivery/knowledge 与 checkpoint + tail replay；Morale/Presence unavailable 边界。仅静态：FactType/Owner/scope/visibility/selector/EventSchema 矩阵、生产者/读取方/回放参与者与未覆盖调用方映射、Organization delegation/roster 的历史资格边界。未运行冻结五组选集、全量 backend、Harness all、生产 Gate、部署、Unreal 或完整 siege。
- B 可立即复跑 Information 7 节点正向选择集及 Morale/Presence 5 节点拒绝边界。Morale 仍需 Organization Owner 登记并提供按 `as_of_tick` 重建的历史资格流、状态/有效区间、source stream/revision、连续 revision、durable receipt 与 checkpoint + tail 规则。Presence 仍需 Facility/Production breach/impact 的 FactType、EventSchema、payload、source stream/revision、有效时点，以及 Presence 的 passability/资格合同。M2-2/U7 继续阻塞。
- 本轮仅改证据和协作文档，没有改 runtime、Owner、FactType registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-292 | M2-2 `read_as` 合同当前 tip 复验 | 2026-11-30

- 在 A HEAD `8db0c3cab52d2ea57716f110edb30821617eded1` 重跑 Information recipient-private 选择集与 Morale/Presence unavailable 边界选择集，分别为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings, exit 0` 和 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree，`backend/` 与 `packs/` 相对选择集代码基线差异为 0。
- 原始 pytest、选择集、环境与限定 `rg`/AST 输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-next-batch-current-tip-20261130-01/`；逐项证据追加在 `docs/verification/m2-2-read-as-next-batch-current-tip-20261130.md`。
- 已验证仅包括 Information 两个 recipient-private FactType 的已接入读取、session binding、服务端 authoritative clock、历史 delivery/knowledge、checkpoint + tail replay，以及 Morale/Presence 当前 unavailable reader 的零写入边界。FactType 矩阵与生产者/读取方/回放参与者盘点为限定范围的静态证据。
- B 可直接复跑 Information 7 节点正向选择集和 Morale/Presence 5 节点 unavailable 边界选择集。Morale 正向 reader 仍需 Organization Owner 提供登记后的历史资格流、有效 tick、资格状态、source stream/revision、连续 revision、Owner receipt 与 checkpoint + tail 规则。Presence 仍需 Facility/Production 提供可历史重建的 breach/impact 时间与 source revision，并由 Presence Owner 定义 passability 和主体资格合同。不得推断历史资格来源或生产 Gate 数值。
- 未覆盖：Morale/Presence 正向主体 reader、跨角色/跨阵营历史资格、资格 reader checkpoint + tail、冻结五组选集、全量 backend、Harness all、生产 Gate 参数、部署、实时 Unreal transport 与完整 siege。M2-2/U7 仍阻塞。本次无 runtime 修改。
- 只更新合同验证证据与协调文档；未修改 `integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-293 | M3-1 OwnerCommitBuilder 当前 tip 90 组选集复验 | 2026-11-30

- 在 A HEAD `066ceebc1888d957059b0ae4da0c179686ee535c` 对 `test_owner_commit_builder.py`、Ownership、Credential、Holdings 与 Pool 定向测试得到 `64 passed, 2 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。
- 本地登记的 90 个 JSON 选择集全部退出码 0，共 502 个节点，逐项均为 `problems=0 improvements=0`。这 90 组选集不是冻结五组的替代，本轮未重跑冻结五组或全量 backend。
- 证据：`docs/verification/m3-1-owner-commit-builder-current-tip-20261130.md`。原始 focused、环境、汇总及逐选择集执行证据：`F:/paralls-verification/thread-a/m3-1-all-selections-current-20261130-01/`。
- 已验证范围仅为此共享 builder 的定向消费者回归和登记选择集；U1-U10 不因本证据整体完成。M3-1 仍为 `待门禁`，`integration`、`main` 未修改。

### H-A-294 | M2-2 Organization qualification 候选补查与 A-tip 复验 | 2026-11-30

- 新增 `docs/verification/m2-2-read-as-qualification-candidate-followup-20261130.md`，并将结果补入 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。限定检查 `gameplay.organization.role_assigned`、`gameplay.organization.role_term_recorded` 和 `membership_delegation_recorded@1`；这些已检查生产路径均不能证明主体在 `as_of_tick` 上的 faction/role 资格。未登记新的 Owner、EventSchema 或资格解释。
- 在 A HEAD `6f11333edddf04e8ecfcb186ef8133be8a0bb6ed` 的 Information 7 节点和 Morale/Presence unavailable 5 节点选择集分别为 `selected=7 problems=0 improvements=0`、`selected=5 problems=0 improvements=0`；去重后 `10 passed, 6 warnings, exit 0`。Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 已核实。原始 pytest、选择集和静态扫描输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-source-followup-20261130-01/`。
- 已验证：当前 Information recipient-private 读取及 Morale/Presence unavailable 零写入边界。仅静态：Organization 候选生产路径字段、事件注册与 `as_of_tick` 缺口。仍需 Organization Owner 提供登记后的历史资格事实流，Presence 仍需 Facility/Production 历史 breach/impact 时间和 Presence 资格合同。
- 未运行：冻结五组选集、全量 backend、Harness all、部署、生产 Gate、Unreal transport、完整 siege。M2-2/U7 仍阻塞。未修改 runtime、共同/存储边界、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。

### H-A-295 | M2-2 `read_as` 合同 A-tip 复验 | 2026-12-01

- 在 A HEAD `58555d458dbcbfa7a43aa1bd3ce8842eb3d26b6b` 的干净 detached worktree 运行 Information 7 节点与 Morale/Presence unavailable 5 节点冻结比较选择集，分别为 `selected=7 problems=0 improvements=0` 与 `selected=5 problems=0 improvements=0`，两者退出码均为 0。直接 pytest 分别为 `7 passed, 6 warnings` 和 `5 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向验证 worktree。临时 worktree 已移除。
- 原始输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-01/`。既有执行合同已追加本轮证据。Information 两个 recipient-private FactType 的 reader、session binding、authoritative clock、历史 delivery/knowledge 与 durable checkpoint + tail replay 已验证；Morale/Presence unavailable 零写入边界已验证。资格来源合同和限定范围的生产者/读取方/回放参与者扫描为静态证据。
- Morale 正向 reader 仍需 Organization Owner 登记可按 `as_of_tick` 重建的历史 faction/role 资格流及状态、有效区间、来源 stream/revision、连续 revision、Owner receipt 与 checkpoint/tail 恢复合同。Presence 正向 reader 仍需 Facility/Production 的历史 breach/impact 有效时间与 source revision、Presence 主体 reader 和资格合同。生产 Gate 数值、部署、实时 Unreal transport、完整 siege、冻结五组选集、全量 backend 与 Harness all 未覆盖。M2-2/U7 继续阻塞。
- 本轮仅更新 M2-2 合同证据及协调账本，未改 runtime、FactType registry、EventSchema、存储核心、`integration`、`main` 或外部文档仓库；现有 M3-3 与 `Godot/` 未提交改动保留。
## H-A-296 | M3-3 LifeState case-death durable receipt validation | 2026-12-01

- The A-owned LifeState case-death duplicate path now validates the complete durable receipt against the reconstructed expected event batch before returning a prior commit as successful. The regression suite now also corrupts the transaction's stored payload digest and verifies rejection with zero writes.
- Focused tests returned `22 passed, 2 warnings`; the dedicated selection returned `1/0/0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. All 91 registered selections ran, totaling 503 nodes with zero differences.
- Backend tests returned `10,919 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The same five failing tests reproduced at clean base `eae6bcfe0a3f4ed7a5353c61786435f9fa94cd99`. Repository-root pytest stopped at collection because `jsonschema` is unavailable. These results do not constitute a passing full suite.
- Evidence is in `docs/verification/m3-3-life-state-case-death-replay-20261201.md`. Raw output is under `F:/paralls-verification/thread-a/m3-3-life-state-case-death-followup-20261201-01/`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- M3-3 remains in progress. Production Gate values, deployment, live Unreal transport, and complete siege remain unverified. No project-owner input is needed for this receipt-validation change.

### H-A-297 | M2-2 `read_as` 合同复验与 B 交接 | 2026-12-01

- A 分支当前基线 `6f1834f3bb3e90d7681be00e79055e843ee71d08` 的 Information recipient-private 选择集为 `selected=7 problems=0 improvements=0`、`7 passed, 6 warnings`；Morale/Presence unavailable 边界为 `selected=5 problems=0 improvements=0`、`5 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 在 A worktree。原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-02/`。
- B 可直接使用 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 和 `docs/verification/selection/m2-2-read-as-next-batch.json`。完整 FactType 矩阵、拒绝/资格结果、历史资格要求、测试向量和接线说明见 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`；本轮执行证据与限定 rg/AST 摘要见 `docs/verification/m2-2-read-as-contract-current-tip-20261201.md`。
- 已验证：Information report 与 report_knowledge 私有读取、session binding、authoritative clock、历史 delivery/knowledge、durable checkpoint + tail replay；Morale/Presence 当前 reader-unavailable 边界。仅静态：Owner/FactType/scope/visibility/selector/EventSchema 接线矩阵及有限范围 producer/reader/replay 扫描。
- B 后续正向 Morale reader 需要 Organization Owner 登记按 `as_of_tick` 可重建的资格事实流、事件时间/有效区间、状态、source stream/revision、receipt 与 checkpoint + tail 规则。Presence 需要 Facility/Production 给出 breach/impact 的历史有效时点、source revision 和 passability 输入合同，并由 Presence Owner 明确主体资格与 reader。不得用当前 roster/faction 或缺失时间代替历史资格/状态，也不得猜测 Gate 数值或新增 Owner。
- 未覆盖：Morale/Presence 正向 reader 与其资格历史重建、跨角色/跨阵营/过期资格、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport、完整 siege。M2-2/U7 仍阻塞。本轮仅更新文档，未改 runtime、FactType registry、EventSchema、存储核心、`integration`、`main` 或外部文档仓库。

### H-A-298 | M1-3 Pool/Morale 当前 A-tip 回归复验 | 2026-12-01

- 在 A HEAD `de6d5b97f7ea5cbc4f67a2242c6fa6a338b844d6` 使用 Python `3.12.2`、SQLite `3.43.1`，并确认 `app.__file__` 指向 A worktree。Pool/Morale 定向测试为 `96 passed, 6 warnings`；M1-3 Pool `49/0/0`、Pool Domain Owner `1/0/0`；冻结 Ownership/Modifier/Equipment/Inventory/Shared Replay `24/12/87/56/990`，均 `problems=0 improvements=0`。证据：`docs/verification/m1-3-current-tip-recheck-20261201.md`；原始输出：`F:/paralls-verification/thread-a/m1-3-current-tip-20261201-01/`。
- 已验证范围限于当前 Pool/Morale focused tests 与七组选集。M1-3/U7 主体 `read_as`、完整外部 reader 盘点、冻结迁移探针及依赖 M1-5 的时间调度/生产内容仍未闭环。全量 backend 与 Harness all 未运行，不能据此宣称 M1-3 或 v2 完成。
- 本轮只新增验证记录并同步 A 线协调文档；未修改 runtime、registry、schema、共同/存储边界、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。验证原始输出及临时目录均位于 F 盘。

### H-A-299 | M2-2 `read_as` 合同当前 A-tip 复验 | 2026-12-01

- A HEAD `a6f1244de61fb01ec2dd51b0df0fa43737a64236` 的 Information 7 节点正向选择集为 `selected=7 problems=0 improvements=0`；Morale/Presence 5 节点 unavailable 选择集为 `selected=5 problems=0 improvements=0`；独立 Information durable checkpoint + tail replay 测试为 `1 passed, 2 warnings`。Python `3.12.2`、SQLite `3.43.1`、A worktree `app.__file__` 均已核实。
- B 可直接使用合同 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md` 和两组选择集 `docs/verification/selection/m2-2-information-recipient-read-contract.json`、`docs/verification/selection/m2-2-read-as-next-batch.json`。本轮结果与限定范围 `rg`/AST 证据见 `docs/verification/m2-2-read-as-contract-current-tip-20261201-a6f1244d.md`，原始输出位于 `F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-20261201-03/`。
- 已验证仅包括 Information 两个 recipient-private FactType、bound actor/session 与 authoritative clock、历史 delivery/knowledge、durable checkpoint + tail，以及 Morale/Presence reader-unavailable 边界。FactType/Owner/visibility/schema 合同、候选筛选和调用者盘点为限定范围静态证据。
- 后续正向 Morale 读取需 Organization Owner 登记可按 `as_of_tick` 重建的主体 faction/role 资格事实流、状态/有效区间、source stream/revision、连续 revision、Owner receipt 与 checkpoint/tail 合同。Presence 需 Facility/Production 提供带历史有效时点和 source revision 的 breach/impact 输入，并明确 passability 与主体资格合同。未推断资格来源或生产 Gate 数值。
- 未覆盖正向 Morale/Presence reader 与资格历史重建、跨角色/跨阵营和过期资格正向读取、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport、完整 siege。M2-2/U7 仍部分阻塞。本次仅更新验证与协作文档，未改 runtime、registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或既有 `Godot/`。
- 同一 A HEAD 的 fresh pytest 复核再次得到 Information `7 passed, 6 warnings` 与 Morale/Presence unavailable `5 passed, 6 warnings`。本轮未重跑 selection comparator；新的原始测试日志在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-04/`，既有 `selected=7/5 problems=0 improvements=0` comparator 结果仍对应 `20261201-03`。

### H-A-300 | M2-2 `read_as` 当前 A-tip 合同复验与 B 执行交接 | 2026-12-01

- 在 A HEAD `ffce84c5b36775caad27dc93590406fd8a406473` 使用 F 盘 Python `3.12.2`、SQLite `3.43.1` 复跑 Information 7 节点与 Morale/Presence unavailable 5 节点冻结选择集，结果分别为 `selected=7 problems=0 improvements=0` 和 `selected=5 problems=0 improvements=0`。两个选择集去重后的直接 pytest 为 `10 passed, 6 warnings`。`app.__file__` 指向 A worktree。
- 完整合同与最小验证向量：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。本轮环境、选择集和 `rg`/AST 证据：`docs/verification/m2-2-read-as-contract-current-tip-20261201-ffce84c5.md`。选择集：`docs/verification/selection/m2-2-information-recipient-read-contract.json`、`docs/verification/selection/m2-2-read-as-next-batch.json`。原始日志：`F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-ffce84c5-20261201-03/`。
- 已验证仍仅限 Information 的 report/report_knowledge recipient-private 读取、bound actor/session 与 authoritative clock、历史 delivery/knowledge、durable checkpoint + tail，以及 Morale/Presence reader-unavailable 边界。FactType/Owner/scope/visibility/selector/EventSchema 和调用关系是有限范围静态证据。
- B 可立即以两个已登记选择集重放此基线。正向 Morale reader 仍需 Organization Owner 提供已登记的历史 faction/role 资格事实流、事件/schema、有效 tick 与状态、source stream/revision、receipt 和 checkpoint/tail 合同。正向 Presence reader 仍需 Facility/Production 提供历史 breach/impact FactType、schema、payload、有效时间和 source revision，并由相关 Owner 提供 passability 与主体资格合同。不得以现有 delegation/roster 推断资格，不得从缺失事件时间或当前状态反推历史，也不得猜测 Gate 数值或新增 Owner。
- 未覆盖：Morale/Presence 正向 reader、资格历史重建、跨角色/跨阵营/过期资格正向读取、资格 reader checkpoint + tail、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport、完整 siege。M2-2/U7 仍部分阻塞。本轮只更新证据与协调文档，未改 runtime、registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或既有 `Godot/`。

### H-A-301 | M1-3 Pool/Morale current-tip recheck | 2026-12-01

- At A HEAD `554fae856d07355434084f80e629a4833859863e`, focused Pool/Morale tests returned `96 passed, 6 warnings`. M1-3 Pool and Pool Domain Owner selections returned `49/0/0` and `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m1-3-current-tip-recheck-20261201-554fae85.md`. Raw outputs and comparer exit codes: `F:/paralls-verification/thread-a/m1-3-current-tip-20261201-03/`. An earlier attempt failed before comparison because the caller pre-created the output directory; the fresh-directory rerun above completed successfully.
- M1-3 remains in progress. Subject-facing Pool/Morale `read_as`, complete external reader inventory, frozen migration probe, M1-5 temporal scheduling and production content, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. `integration` and `main` were not modified.

### H-A-302 | M2-2 `read_as` 合同当前 tip 复验与 B 交接 | 2026-12-01

- 在 A HEAD `9ccd407f3d21d73d2354866f61a1fa3e0d57f386` 复跑 Information recipient-private 7 节点与 Morale/Presence unavailable 5 节点选择集，结果分别为 `selected=7 problems=0 improvements=0`、`selected=5 problems=0 improvements=0`。去重定向测试为 `10 passed, 6 warnings in 1.84s`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree，Python 环境与运行输出均在 F 盘。
- 完整合同：`docs/verification/m2-2-read-as-next-batch-contract-20261130.md`；当前 tip 复验证据：`docs/verification/m2-2-read-as-contract-current-tip-20261201-9ccd407f.md`；原始输出：`F:/paralls-verification/thread-a/m2-2-current-tip-20261201-05/`。当前 tip 的 `rg` 日志新鲜生成。AST 静态扫描复用 `ffce84c5` 的扫描结果，因为该 tip 到当前 tip 的 `backend/` 与 `packs/` 差异为空。
- 已验证范围限于 Information 的 report/report_knowledge recipient-private 读取、bound actor/session、authoritative clock、历史 delivery/knowledge、checkpoint + tail，以及 Morale/Presence reader-unavailable 边界。B 可直接运行合同中两个已登记选择集。
- Morale 正向 reader 仍需 Organization Owner 登记历史 faction/role 资格流及事件/schema、有效时点、source stream/revision、receipt 和 replay 合同。Presence 仍需 Facility/Production 的历史 breach/impact 输入与 source revision，以及 Presence 的 passability/主体资格合同。不得从 delegation/roster 推导资格，不得从缺失时间或当前状态推断历史，也不得猜测生产 Gate 参数。
- 未运行冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 或完整 siege。Morale/Presence 正向 reader、资格历史重建及跨角色/跨阵营/过期资格正向读取仍未验证，M2-2/U7 继续阻塞。本次未改 runtime、registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或用户已有 `Godot/`。
### H-A-303 | M2-2 `read_as` 当前 A-tip 合同复验与 B 执行交接 | 2026-12-01

- A 分支代码基线 `02b1d90b4ed38353188f7f5e0d29029072e9b901` 的 Information recipient-private 7 节点选择集为 `selected=7 problems=0 improvements=0`；Morale/Presence unavailable 5 节点选择集为 `selected=5 problems=0 improvements=0`。去重定向 pytest 为 `10 passed, 6 warnings in 1.95s`。Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。
- B 可直接执行 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 和 `docs/verification/selection/m2-2-read-as-next-batch.json`。完整 FactType 合同、接线、结果码与未来正向资格 reader 最小向量见 `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`。当前 tip 的环境、验证结果和 `rg`/AST 证据见 `docs/verification/m2-2-read-as-contract-current-tip-20261201-02b1d90b.md`；原始日志在 `F:/paralls-verification/thread-a/m2-2-read-as-contract-20261201-06/`。
- 已验证范围限于 Information `fact:information:siege:report`、`fact:information:siege:report_knowledge` 的 recipient-private 读取、bound actor/session、authoritative clock、历史 delivery/knowledge、持久 replay 选择集，以及 Morale/Presence 当前 reader-unavailable 边界。FactType 矩阵和生产者/读取方/replay 调用图属于限定范围静态证据。
- 下一批正向 Morale reader 仍需 Organization Owner 登记可按 `as_of_tick` 重建的 faction/role 资格事实流、事件/schema、状态与有效 tick 区间、source stream/revision、连续 revision、receipt 和 checkpoint/tail 恢复合同。Presence 仍需 Facility/Production 给出历史 breach/impact FactType、payload、有效时点和 source revision，并由 Presence Owner 明确 passability 与主体资格合同。不得由 delegation/roster 推导资格，不得从当前状态补历史，不得猜测生产 Gate 参数或新增 Owner。
- 未覆盖：Morale/Presence 正向主体 reader、跨角色/跨阵营/过期资格正向读取、资格 reader checkpoint + tail replay、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 与完整 siege。M2-2/U7 继续阻塞。本轮仅更新验证/协作文档，未修改 runtime、registry、EventSchema、存储核心、`integration`、`main`、外部文档仓库或既有 `Godot/`。

### H-A-304 | M2-2 `read_as` current-tip contract handoff and M5-5 increment | 2026-12-01

- The executable M2-2 contract remains `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`. Current-tip evidence is `docs/verification/m2-2-read-as-contract-current-tip-20261201-28c67e5e.md`.
- Current A worktree verification returned Information `selected=7 problems=0 improvements=0`, Morale/Presence unavailable `selected=5 problems=0 improvements=0`, and deduplicated pytest `10 passed, 6 warnings`. Python 3.12.2, SQLite 3.43.1, and the A-worktree `app.__file__` were verified. Raw output is under `F:/paralls-verification/thread-a/m2-2-current-tip-20261201-28c67e5e/`.
- The contract's positive support list remains the two Information recipient-private FactTypes. Morale and Presence remain gated. B needs Organization's historical qualification stream and Facility/Production's historical breach/impact time and revision contract before positive readers can be opened.
- The M5-5 registry increment adds `owner_no_invariants` and `owner_writes_denied`, with focused tests `15 passed, 2 warnings` and selection `2/0/0`. Evidence is `docs/verification/m5-5-owner-declaration-rules-20261201.md`.
- Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. No `integration`, `main`, external documentation repository, or existing `Godot/` content was modified.

### H-A-305 | M2-2 `read_as` current-tip verification at `767b0c00` | 2026-12-01

- Fresh A-worktree verification used Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` at `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. Information recipient-private selection returned `selected=7 problems=0 improvements=0`; Morale/Presence unavailable boundary returned `selected=5 problems=0 improvements=0`; deduplicated focused pytest returned `10 passed, 6 warnings`.
- Evidence is `docs/verification/m2-2-read-as-contract-current-tip-20261201-767b0c00.md`; raw output is `F:/paralls-verification/thread-a/m2-2-current-tip-767b0c00-20261201-02/`. The executable B contract remains `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`.
- The positive support list remains Information `report` and `report_knowledge`. Morale and Presence remain unavailable until Organization supplies historical faction/role qualification and Facility/Production supplies historical breach/impact time, revision, passability, and subject-qualification contracts. No new Owner, EventSchema, or production Gate value was inferred.
- This verification did not run the frozen five groups, full backend, Harness all, production Gate, deployment, live Unreal transport, or complete siege. `integration`, `main`, the external documentation repository, and existing `Godot/` content were not modified.

### H-A-306 | M2-2 `read_as` current-tip verification at `bc8e6f98` | 2026-12-01

- Evidence: `docs/verification/m2-2-read-as-contract-current-tip-20261201-bc8e6f98.md`.
- Direct A-worktree selection tests passed with Information `7 passed, 6 warnings` and Morale/Presence unavailable `5 passed, 6 warnings`; the four focused runtime files returned `75 passed, 6 warnings`. Python 3.12.2, SQLite 3.43.1, and the A-worktree import path were verified.
- The required comparator against `paralls-merge-baseline-20261119-m` could not compare these nodes because that baseline lacks the selected test files. It returned `passed -> missing`, so the frozen comparator is marked unverified rather than passed.
- The positive support list remains the two Information recipient-private FactTypes. Morale and Presence remain gated on Organization and Facility/Production owner inputs. B can use the two registered selection files for direct current-tip validation, but must not treat the baseline comparator result as a pass.
- Full backend, Harness all, production Gate values, deployment, live Unreal transport, complete siege, and frozen five-group selections remain unverified. `integration`, `main`, external documentation, runtime/storage-core files, and existing `Godot/` content were not modified.
### H-A-307 | M2-2 `read_as` current-tip contract recheck | 2026-12-01

- At A HEAD `2abfd11e4865246990945a2eabcab37312434fdd`, the two registered M2-2 selections were rerun as 10 deduplicated pytest nodes and returned `10 passed, 6 warnings`.
- Evidence: `docs/verification/m2-2-read-as-contract-current-tip-20261201-2abfd11e.md`; raw output: `F:/paralls-verification/thread-a/m2-2-contract-recheck-20261201-02/`.
- The first recheck referenced nonexistent test filenames and collected no tests. That failed attempt is recorded separately and does not count as verification.
- The executable contract remains `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`. Information remains the only positive FactType batch. Morale and Presence remain unavailable until their Owner qualification and temporal source contracts arrive.

### H-A-308 | M2-2 Organization historical qualification input delivered | 2026-12-01

- A delivered the Organization-owned input contract and implementation in `backend/app/gameplay/organization_qualification_runtime.py`, `backend/app/gameplay/organization_qualification_event_schema.py`, `backend/app/gameplay/event_schema_registry.py`, and `backend/tests/test_organization_qualification_runtime.py`. The persisted event is `gameplay.organization.membership_qualification_recorded@1`, with `role:<id>` / `faction:<id>` selectors, half-open effective ticks, `recorded_at_tick`, source stream/revision, predecessor/supersede, complete receipt validation, durable reopen, and fail-closed `unknown` handling.
- The executable contract and U-state record are `docs/verification/m2-2-organization-qualification-20261201.md`; the corrected 31-node selection is `docs/verification/selection/m2-2-organization-qualification.json`. A-tip verification used Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path. Result: `31 passed, 2 warnings`.
- Raw output and static evidence are under `F:/paralls-verification/thread-a/organization-qualification-a-tip-8512c572-20261201-171039/`. The first attempt used stale `tests/...` paths and collected no tests. It is retained as an evidence correction, not counted as a pass. The corrected selection uses `backend/tests/...` paths.
- B can now consume `qualification_at` and the registered event schema when implementing Morale/Presence subject-facing `GameplayReadAs`. B must pin `source_stream_id/source_revision`, preserve session binding and authoritative clock checks, map missing/unknown/denied/expired qualification to `read_as_qualification_unavailable` with zero writes, and verify durable reopen plus checkpoint + tail.
- This does not complete Morale/Presence positive readers or M2-2/U7. Facility/Production breach/impact historical source, passability contract, production Gate values, frozen five selections, full backend, deployment, live Unreal transport, and complete siege remain uncovered. The full-backend AST scan also found one pre-existing BOM in `backend/tests/test_session_input_router.py`; A did not modify it.

## H-A-309 | M2-2 Facility/Production → Presence 历史来源合同 | 2026-12-01

- 状态：已交付合同，待 B 接线与门禁验证。
- 合同：`docs/verification/m2-2-facility-presence-source-contract-20261201.md`。
- 选择集：`docs/verification/selection/m2-2-facility-presence-source-contract.json`，当前 A tip 112 个节点，`112 passed, 6 warnings`。
- A 提供的权威输入包括 `fact:facility:{gate}:integrity`、三层 Facility revision vector、`gameplay.facility.gate_impact_input_received`/`@2`、`gameplay.presence.assessment_input_received`/`@2` 和 Place passability 事件链。合同固定 Owner、scope、visibility、selector、EventSchema、source event/revision、event_time、pinned revisions、拒绝零写入、幂等回放和 durable reopen。
- `event_time` 缺失时不得推断历史时间。当前 `PlacePassabilityAuthority.state()` 只能读取当前态，B 仍需实现主体 `GameplayReadAs` 与 `as_of_tick` reader。
- B 输入：使用 Organization `qualification_at` 作为 role/faction 资格来源，接入 session binding、authoritative clock、FactType registry，并覆盖跨角色、跨阵营、过期资格、持久重开和 checkpoint + tail。
- 已验证：定向运行结果和环境路径。仅静态：调用图、Owner/visibility、Gateway/L5、主体 reader 缺口。未覆盖：正向 reader、生产 Gate 数值、冻结五组选集、全量 backend、Harness all、实时 Unreal transport、完整 siege。

## H-A-310 | M1-3 Pool production scheduler boundary audit | 2026-12-01

- Organization 历史资格合同和 Facility/Production → Presence 历史来源合同均已交付，B 可据此实现正向 `GameplayReadAs`。A 本轮转向 M1-3 的独立边界审计。
- 当前 A tip `900945b0` 的全 backend AST 扫描只发现 `PoolAuthorityService.integrate` 的测试调用，未发现生产 scheduler 或 world-tick dispatch。证据：`docs/verification/m1-3-pool-scheduler-boundary-audit-20261201.md`。
- 没有在缺少 M1-5 temporal process 合同的情况下新增 scheduler。仍需明确 scheduler Owner、world-window cadence、revision/threshold/pause/handoff/version 结算边界、非零 rate-bearing Pool 声明，以及 within-window zero trajectory 是否需要持久采样。
- 已验证：静态调用缺口。仅静态：上述依赖判断。未验证：全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport、完整 siege。M1-3 继续进行中。
### H-A-311 | M2-2 authoritative input contracts delivered | 2026-12-01

- A 已交付 Organization 历史资格合同和 Facility/Production to Presence 历史来源合同。联合当前 tip 定向验证为 82 passed, 6 warnings，环境为 Python 3.12.2、SQLite 3.43.1，app.__file__ 位于本 A worktree。证据：docs/verification/m2-2-input-contracts-current-tip-20261201.md，原始输出位于 F:/paralls-verification/thread-a/m2-2-input-contracts-current-tip-20261201-01/。
- B 需要按合同接入正向 GameplayReadAs，使用 Organization qualification_at 重建 faction/role 资格，固定 Facility/Production 的 source stream/revision 与 event time，并验证跨角色、跨阵营、历史时点、过期资格、拒绝零写入、持久重开和 checkpoint + tail replay。B 不应从 delegation/roster 或缺失 event time 推断历史资格。
- 已验证的是两个输入合同、签名/回放/拒绝零写入和 durable reopen。仅静态的是跨域 reader 接线盘点。M2-2/U7 尚未完成，生产 Gate 数值、全量 backend、Harness all、部署、实时 Unreal transport 和完整 siege 未验证。
- M1-3 仍等待 M1-5 temporal-process 合同，不新增 scheduler 或猜测 cadence、Owner、revision/threshold/pause/handoff/version 边界。
### H-A-312 | M2-2 current A-tip recheck | 2026-12-01

- 在已推送 A tip 5c3c49ecae66e97339d636a3eaeeab36a737ee9d 重跑 Organization、Facility/Production、Place passability 和 signed Presence 输入合同的联合定向测试，结果为 82 passed, 6 warnings in 3.34s，退出码 0。
- 证据：docs/verification/m2-2-input-contracts-current-tip-20261201-5c3c49ec.md；原始输出：F:/paralls-verification/thread-a/m2-2-input-contracts-current-tip-5c3c49ec-20261201-01/。
- 这只确认输入合同在当前 tip 仍成立。B-owned 正向 GameplayReadAs、跨角色/跨阵营、过期资格、资格 checkpoint + tail replay、生产 Gate、全量 backend、Harness all、部署、实时 Unreal transport 和完整 siege 仍未验证。

### H-A-313 | M2-1 读取边界更新与 M2-2 输入合同状态 | 2026-12-01

- A 在当前 tip `f50ec1a2ad106bde5c85fd455b61f56bbf6ed8e8` 更新 `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`，补入 Organization qualification 与 Facility/Production → Presence source 的生产 writer、EventSchema、历史回放、内部 settlement/recovery 读者和主体 reader 缺口的静态分类。
- Organization qualification 和 Facility/Presence source 已交付并联合复验 `82 passed, 6 warnings`。当前生产 `GameplayReadAs` 仍只支持 Information 的两个 recipient-private FactType。A 没有把内部 `qualification_at`、`PlacePassabilityAuthority.state` 或 Pool/Facility projector 当成主体读取接口。
- B 可直接使用 `docs/verification/m2-2-organization-qualification-20261201.md` 与 `docs/verification/m2-2-facility-presence-source-contract-20261201.md` 实现正向 Morale/Presence reader。必须保留 selector、session binding、authoritative clock、source stream/revision、as_of_tick、过期/unknown fail-closed、durable reopen 和 checkpoint + tail replay 语义。
- 已验证：输入合同定向测试和当前 tip 环境。仅静态：读取方调用图和未发现正向 Morale/Presence `read_as(principal)` 的范围。仍未验证：B-owned 正向 reader、生产 Gate 数值、全量 backend、Harness all、部署、实时 Unreal transport、完整 siege。

### H-A-314 | M1-5 Process 当前 tip 合同审计 | 2026-12-01

- 当前 A tip `699d17675ad0616cb218cded75351bccc49010db` 的静态审计见 `docs/verification/m1-5-process-contract-audit-current-tip-20261201.md`。正式规格要求 `tick_policy`、`next_tick`、`exit_condition`、`process_id + scheduled_world_tick` 幂等键，以及由 Process 向 Pool Owner 请求结算的事件边界。
- 当前 `rule_pack_validator.py` 只验证 provisional `temporal_effects` 引用 `process_fact_type_ref`、`pool_fact_type_ref`、`tick_policy_ref`、`exit_condition_ref`。`PoolAuthorityService.integrate` 的全树调用只有 `backend/tests/test_pool_runtime.py:391,393,395`，未发现生产 scheduler 或 world-tick dispatch。`SimulationClock`、`PopulationDriver.current_tick`、现有域 temporal consumer 和 `runtime_process.py` 均未被提升为 v2 Process runtime。
- M1-5 继续阻塞，等待 tick/exit namespace、scheduler Owner/dispatch、world-window identity、revision/threshold/pause/handoff/version 边界、durable process instance/replay、Process EventSchema、package migration、Pool settlement consumer、非零 rate-bearing Pool 内容及零轨迹持久化语义。A 不猜测这些合同，也未新增 runtime、Owner、事件或 scheduler。`pack.migrated` 继续按 L4 平台控制面事件处理。
- 已验证：Python 3.12.2、SQLite 3.43.1、A-worktree `app.__file__`、正式字段/事件词汇、provisional validator 形状和生产 Pool 调用缺口。仅静态：现有时钟/consumer 分类和依赖判断。未运行 pytest、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 或完整 siege。

### H-A-315 | M3-3 LifeState case-death current-tip recheck | 2026-12-01

- 新增证据 `docs/verification/m3-3-life-state-case-death-current-tip-20261201.md`。当前 A tip 定向运行 `27 passed, 2 warnings`，环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。
- `docs/verification/selection/m3-3-life-state-case-death-replay.json` 经冻结比较器返回 `selected=1 problems=2 improvements=0`，唯一节点为 `passed -> missing`，原因是冻结基线没有该测试文件。该项标记为未验证，不得解释为通过。
- 已验证：case-death admission、伪造/损坏 receipt 拒绝、精确/变更重试、stale revision、durable reopen、append response 丢失恢复、terminal-source 检查和 replay reconstruction 的当前 tip 定向测试。
- 仅静态：该结果与更广 M3-3 replay inventory 的映射。未覆盖：冻结等价性、完整 M3-3、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege。M3-3 与 Architecture v2 仍未完成。

### H-A-316 | M2-2 Organization/Presence authoritative input current-tip recheck | 2026-12-01

- 在 A HEAD `7d252d1c44f93acb9a250e822a00d84342614421` 对 Organization qualification、Facility layered input、Place passability、Presence admission 和 replay participant 定向测试复验，`85 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 已核验。
- 原始输出：`F:/paralls-verification/thread-a/m2-2-authoritative-contracts-current-tip-20261201-02/`。首次命令引用不存在的 `test_facility_presence_source_contract.py`，pytest 未收集测试；更正后的命令为唯一计数结果。
- 合同和证据：`docs/verification/m2-2-input-contracts-current-tip-20261201.md`。已验证 A-owned 输入 writer、历史资格/来源、replay 和 durable reopen 的当前 tip 定向行为。仅静态：合同如何接入主体 `GameplayReadAs`。
- B 的正向 reader、跨角色/跨阵营、历史 selector、过期资格、持久重开和 checkpoint + tail 读路径仍未验证。M2-2/U7 未完成。全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 和完整 siege 未运行。

### H-A-317 | M3-3 B public milling fulfillment replay review | 2026-12-01

- 独立审查 B evidence commit `49dbf8013b90d565822c2abb4f84195809b69d19` 与 implementation commit `af68af743633e8bdd28ecc81da755215da462bd5`。A 分支未合并或拣取该交付。
- 在 implementation commit 的 detached worktree 验证定向测试 `7 passed, 2 warnings`、B evidence 选择集 `selected=3 problems=0 improvements=0`、冻结五组选集 `24/12/87/56/990` 全零差异，以及 SQLite durable reopen 对损坏第二事件引用拒绝且快照不变。首次比较因选择集文件只存在于 evidence commit 而未执行，修正后以 evidence commit 中的 JSON 对 implementation commit 重跑，只有修正结果计入结论。
- 证据：`docs/verification/m3-3-b-public-milling-fulfillment-review-20261201.md`。原始输出：`F:/paralls-verification/thread-a/b-m3-3-public-milling-review-20261201-01/`。环境 Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 指向临时 worktree。
- 结论限于该 M3-3 增量。未覆盖完整 backend、Harness all、其他 receipt 损坏分支、生产 Gate 数值、部署、实时 Unreal transport 和完整 siege。临时验证 worktree 含原有未跟踪 `Godot/` 与 `backend/0`，为保留数据而未删除。

### H-A-318 | M2-2 A-owned historical input contracts current-tip verification | 2026-12-01

- At A HEAD `b297ef9b1935d2aa822b2e3cf2448bbe0bc1ac30`, direct focused Pool/Morale, Organization qualification, Facility/Presence, and replay-participant tests returned `130 passed, 6 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m2-2-authoritative-contracts-and-selection-diagnostics-20261201.md`. Raw output: `F:/paralls-verification/thread-a/a-tip-authoritative-contracts-direct-20261201-e132711bb12c/`.
- A-owned Organization qualification and Facility/Production → Presence historical input contracts have been delivered and current-tip tested. B can proceed with the positive Morale/Presence `GameplayReadAs` reader using those contracts.
- The Pool, Facility/Presence, and Organization registered selection comparisons remain unverified because the frozen baseline collection does not contain the selected test nodes (`passed -> missing`). The recorded full-backend attempt stopped during collection under the wrong interpreter path and missing `jsonschema`.
- B-owned positive reader, selector evaluation, cross-role/cross-faction isolation, historical subject-facing reads, and checkpoint + tail reader validation remain outstanding. M2-2/U7 is incomplete.

### H-A-319 | Organization qualification authoritative clock bound | 2026-12-01

- `qualification_at` now requires `authoritative_tick` and returns `unknown` if the requested `as_of_tick` exceeds it or either tick is invalid. This closes the gap between the Organization input contract and its historical reader.
- Added regression `test_as_of_tick_cannot_exceed_authoritative_tick`. The test failed before the implementation with `TypeError: unexpected keyword argument 'authoritative_tick'`; after the fix, `backend/tests/test_organization_qualification_runtime.py` returned `32 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` in the A worktree. Raw output: `F:/paralls-verification/thread-a/organization-qualification-clock-boundary-20261201-01/`.
- Production `backend/app` currently has no `qualification_at` caller. B's `GameplayReadAs` wiring must bind this argument to the authoritative clock and retain fail-closed `unknown` behavior. The test helper's authoritative tick is a fixture value only.
- This validates the A-owned input reader boundary. It does not validate B's positive read path, U7, frozen selections, full backend, production Gate, deployment, live Unreal transport, or full siege.

### H-A-320 | R-B-001 Organization and Presence input delivery confirmed | 2026-12-01

- R-B-001's Organization historical qualification blocker is addressed on A branch at `2d38f92350720aeed0b33af60f889a7acdba1be4`. The Organization stream, historical `qualification_at`, and required `authoritative_tick` bound are documented in `docs/verification/m2-2-organization-qualification-20261201.md`.
- Facility/Production→Presence historical source inputs and passability dependencies are documented in `docs/verification/m2-2-facility-presence-source-contract-20261201.md`. Current-tip direct focused verification ran seven test files and returned `112 passed, 6 warnings`; environment, exact command, and raw output are in `docs/verification/m2-2-input-contracts-current-tip-20261201.md` and `F:/paralls-verification/thread-a/a-owned-input-contracts-final-20261201-2d38f923/`.
- B can proceed with its positive Morale/Presence `GameplayReadAs` reader from this A commit. B still owns selector evaluation, session binding, cross-role/cross-faction isolation, historical subject-facing reads, expired qualification behavior, durable reopen, and checkpoint + tail reader verification. M2-2/U7 remains incomplete.
- M1-5 Process remains blocked on unresolved scheduler ownership, cadence/world-window identity, process-instance persistence/replay, and Pool settlement contracts. No uniform clock, scheduler Owner, event semantics, or production Gate parameters were inferred here.

### H-A-321 | M2-2 A-owned historical input current-tip recheck | 2026-12-02

- At A HEAD `2d38f92350720aeed0b33af60f889a7acdba1be4`, the seven-file focused Organization, Pool/Morale, Facility/Presence, Place and replay-participant run returned `112 passed, 6 warnings` under Python `3.12.2` and SQLite `3.43.1`, with `app.__file__` in the A worktree. Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-input-contracts-current-tip-20261202-2d38f923/`.
- A bounded AST scan parsed 617 files under `backend/app` and found no direct-name production call to `qualification_at`. B must bind the Organization history reader to session identity and the server authoritative clock inside its subject-facing `GameplayReadAs` path.
- The A-owned input contracts are verified at this tip. B-owned positive Morale/Presence reads, selector isolation, historical subject-facing expiry, durable reopen and checkpoint + tail reader tests remain outstanding. M2-2/U7 is incomplete. Frozen five-group selections, full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege were not run.
### H-A-322 | M3-3 LifeState initial-alive receipt boundary | 2026-12-02

- Added `test_initial_alive_owner_rejects_corrupted_duplicate_receipt` in `backend/tests/test_population_activation_presence_service.py`.
- The test corrupts the persisted initial-alive receipt, retries the same command, and verifies `life_state_idempotency_key_reused` with an unchanged snapshot. Focused LifeState/Population tests returned `41 passed, 1 xfailed, 2 warnings` under Python 3.12.2. Evidence: `docs/verification/m3-3-life-state-alive-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-life-state-alive-replay-20261202-2d38f923/`.
- Static review found that the existing `_prior_event` helper already invokes shared `replay_duplicate` for this path. No production runtime change was required. The direct `get_by_idempotency` call is candidate discovery and is followed by complete receipt validation.
- This verifies the reviewed initial-alive corruption case only. The broader M3-3 inventory, frozen comparator for the new node, full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain uncovered. M2-2/U7 positive Morale/Presence reader work remains B-owned.
## H-A-323 | M3-3 Combat lifecycle replay audit | 2026-12-02

- `canonical_combat_authority.py` encounter begin/end paths use `get_by_idempotency` only for prior-receipt discovery, then `_lifecycle_replay` reconstructs the command and delegates integrity checks to `replay_duplicate`.
- Static review confirms transaction, event count/type, command, digest, schema, visibility, exact payload, stream identity and transaction ownership checks. Focused combat authority/lifecycle tests returned `41 passed, 2 warnings`.
- No production change was warranted. This closes only the reviewed combat lifecycle case. M3-3 remains incomplete. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.
## H-A-324 | M3-3 shared Owner replay helper audit | 2026-12-02

- `owner_runtime_base.replay_duplicate` validates the durable idempotency digest, transaction and command identity, principal/key, event count and vector, event identity, optional event types, global sequence range and resulting stream revisions before returning `duplicate_replayed`.
- Existing corruption tests cover missing event id, event-count mismatch and missing transaction. Focused tests returned `4 passed, 2 warnings`.
- No production change was warranted. This closes the shared helper audit only. M3-3 remains incomplete, and full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.

## H-A-325 | M2-2 B Morale read branch delivery audit | 2026-12-02

- Audited `origin/thread-b/m2-2-morale-read` at `8e83b7c6`. The commit changes four documentation paths only and contains no `GameplayReadAs`, selector, session-binding, authoritative-clock, or Morale/Presence reader code.
- Its own evidence covers Information and unavailable boundaries, while leaving positive Morale/Presence reads, historical qualification, expiry, durable reopen, and checkpoint + tail uncovered. No code was cherry-picked into A.
- M2-2/U7 remains blocked on B-owned implementation and verification. A's Organization and Facility/Presence input contracts remain available on the A branch.

## H-A-325 | M2-2 B reader handoff recheck | 2026-12-02

- Rechecked `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The branch tip is documentation-only and has no positive Morale/Presence `GameplayReadAs`, selector, session binding, authoritative clock, or replay-reader implementation. Its own evidence leaves those U7 paths uncovered.
- A's authoritative inputs are ready for consumption. The relevant A history is `dc2add1c` for Organization qualification authority, `900945b0` for the Facility/Production → Presence source contract, and `2d38f923` for the authoritative-tick boundary. These provide role/faction validity intervals, source stream/revision pinning, event time, fail-closed unknown behavior, and durable receipt contracts.
- M2-2/U7 remains blocked on B-owned positive reader wiring and validation for cross-role/cross-faction reads, historical `as_of_tick`, expiry, durable reopen, and checkpoint + tail replay. No A runtime change was made in this recheck. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

## H-A-326 | M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Evidence: `docs/verification/m2-2-a-owned-contracts-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-contracts-recheck-20261202-92c64c9f/`.
- At A HEAD `92c64c9f`, focused Organization qualification, Morale/Pool, Place passability, and Presence source tests returned `79 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path were verified.
- This confirms the A-owned input contracts remain usable for B. It does not provide the B-owned positive `GameplayReadAs` reader. M2-2/U7 remains blocked on selector, cross-role/cross-faction, historical `as_of_tick`, expiry, durable reopen, and checkpoint + tail reader implementation and validation. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

## H-A-327 | M3-3 Organization replay current-tip audit | 2026-12-02

- Evidence: `docs/verification/m3-3-organization-replay-current-tip-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-organization-replay-current-20261202-51ccee42/`.
- The current A tip scan covered Organization/qualification, Facility integrity, Holdings, and package migration duplicate paths. Focused tests returned `60 passed, 2 warnings`. Organization duplicate paths use `replay_duplicate`; the Facility precheck delegates committed replay validation to `apply_delta`; no production change was warranted.
- This is an A-owned slice audit only. M3-3 remains incomplete. Common-boundary, B-owned and unassigned paths, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-326 | M2-2 A-owned input current-tip recheck | 2026-12-02

- A re-ran the Organization qualification, Morale/Pool, Place passability, and Presence source selections at tip `f445eb405d85282af01c34e6269790363f6deb22`. Python 3.12.2, the A-worktree `app.__file__`, and SQLite 3.43.1 were verified. Result: `79 passed, 2 warnings`.
- Evidence is `docs/verification/m2-2-a-owned-contracts-current-tip-20261202-f445eb40.md`; raw output is under `F:/paralls-verification/thread-a/m2-2-a-owned-contracts-recheck-20261202-f445eb40/`.
- The remote `thread-b/m2-2-morale-read-20261129` remains documentation-only at `8e83b7c6`. It does not provide positive Morale/Presence `GameplayReadAs` or replay-reader code, so A did not cherry-pick it and did not repeat Information validation.
- A-owned inputs are ready for B. Remaining B inputs are the positive reader, selector/session/authoritative-clock wiring, cross-role and cross-faction isolation, historical and expired reads, durable reopen, and checkpoint + tail replay validation. M2-2/U7 remains incomplete. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.


## H-A-328 | M3-3 A-owned Credential/LandRight replay current-tip audit | 2026-12-02

A audited the A-owned Credential issue/revoke/supersede and LandRight/Adventure transfer replay paths at `30454b17`. Focused tests returned `42 passed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. Corrupted durable receipts, missing events, transaction/event count mismatches, sequence/revision mismatches, stale commits and checkpoint + tail facade replay were covered. Static call-chain review confirms the reviewed write retries use shared `replay_duplicate`; no production code change was required. Evidence is `docs/verification/m3-3-a-credential-landright-replay-20261202.md`, raw output is under `F:/paralls-verification/thread-a/m3-3-a-credential-landright-replay-20261202-30454b17/`. M3-3 remains in progress and this does not close B-owned, common-boundary, unassigned, production Gate, full backend, Harness, deployment, live transport or complete siege coverage.

## H-A-329 | M3-3 A-owned Owner replay current-tip recheck | 2026-12-02

At A tip `fb93f08f`, the focused shared Owner, OwnerCommitBuilder, Ownership/Bond, Holdings, Pool/Morale and package migration suite returned `85 passed, 2 warnings`. The reviewed A-owned writers continue to route duplicate recovery through `replay_duplicate`; no new direct replay bypass was found and no production change was needed. Evidence: `docs/verification/m3-3-a-owner-replay-current-tip-20261202.md`, raw output under `F:/paralls-verification/thread-a/m3-3-a-owner-replay-current-tip-20261202-fb93f08f/`. M1-3 scheduler remains blocked on missing Process/tick-policy/scheduler/settlement contracts. M3-3 remains in progress.
## H-A-330 | M3-3 Population member-ledger duplicate receipt validation | 2026-12-02

Commit: `fff426ecc1bd746da73eaab3b39048a1b3dcd90d`.

- `WorldContinuityRuntime._prior_member_operation` now validates a persisted idempotency record through shared `replay_duplicate` before returning a duplicate. Missing receipts and incomplete event vectors fail closed; regression tests assert no event-store sequence increase.
- Focused member-ledger tests returned `43 passed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree import path was verified. Evidence: `docs/verification/m3-3-a-population-member-replay-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-population-member-replay-20261202-2e05d906-final/`.
- Frozen `shared-replay` returned `selected=990 problems=0 improvements=0`, exit 0. M3-3 remains in progress. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified. No integration/main or external documentation repository was changed.

## H-A-331 | M2-2 A-owned input contract current-tip recheck | 2026-12-02

- At A tip `8a08736aa2193f33d35e3a4ca00ef83426e7a7db`, the Organization qualification, Facility/Production, signed physical input, Presence/Place, M6-5 and checkpoint replay focused run returned `156 passed, 6 warnings` under Python 3.12.2. `app.__file__` resolved inside the A worktree and SQLite was `3.43.1`. Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-8a08736a.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-tip-8a08736a-20261202/`.
- The remote `origin/thread-b/m2-2-morale-read-20261129` remains documentation-only at `8e83b7c6`, with no `GameplayReadAs`, selector, session-binding, authoritative-clock or replay-reader runtime diff. A has no further input-contract change to supply from the current evidence.
- B can now consume the A-owned Organization and Facility/Production contracts. Remaining B work is positive Morale/Presence reader wiring and U7 validation covering cross-role/cross-faction isolation, historical `as_of_tick`, expiry/revocation/unknown, durable reopen and checkpoint + tail replay. M2-2/U7 remains incomplete.
- Full backend, Harness all, frozen five-group selections, production Gate values, deployment, live Unreal transport and complete siege remain unverified. `integration`, `main`, the external documentation repository and existing untracked `Godot/` and `backend/0` were not modified.

## H-A-332 | M3-3 A-owned replay current-tip audit | 2026-12-02

- A tip `688ded9024f055ac2dcc6738a88524c5239dbe48` was rechecked with the A-owned Owner, Ownership/Bond, municipal certificate, Credential/reference-chain and Pool/Morale replay suite. Result: `64 passed, 2 warnings`, Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` in the A worktree. Evidence: `docs/verification/m3-3-a-owned-replay-current-tip-20261202-688ded90.md`; raw output: `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261202-688ded90/`.
- No production change was needed. A-owned direct idempotency reads either discover a prior record before `replay_duplicate` or are covered by existing receipt validation. `world_runtime/obligations.py`, `batch_settlement.py`, `temporal_migration.py`, `ability_runtime.py` and `construction_production_runtime.py` were classified as unowned or other-domain candidates and were not modified.
- M3-3 remains in progress. M2-2/U7 remains blocked on B's positive Morale/Presence reader and replay validation. M1-5 Process contracts, production Gate values, full backend, Harness all, deployment, live Unreal transport and complete siege remain unverified.
## H-A-333 | M3-3 Population activation replay boundary notice | 2026-12-02
- 文件：`backend/app/population_continuity/activation.py`（BOUNDARIES 未明确归属）。
- 说明：A 发现 `lock`、`release_lock` 及 `_lifecycle` 的旧幂等发现路径需要核对是否完整校验持久 transaction、event vector、result vector。A 将先以最小回归测试复现，再决定是否需要局部修复。此次登记仅覆盖 M3-3 replay 审计，不改变共同存储核心或 B-owned runtime。
- 影响：若损坏 receipt 被直接返回，重试可能产生伪造 `duplicate_replayed` 结果。修复范围限于该文件与其对应测试，完成后补充 evidence 与 daily。

## H-A-334 | M3-3 Population activation replay receipt validation update | 2026-12-02
- `record_pending` 追加纳入 H-A-333 审计范围。它现在校验持久 transaction、事件 payload、事件类型和结果向量，损坏 receipt 返回 `owner_replay_transaction_mismatch` 且零写入。
- 提交 `45af4b6b` 已推送 A 分支。当前定向回归 `59 passed, 2 warnings`，Python `3.12.2`、SQLite `3.43.1`，原始输出 `F:/paralls-verification/thread-a/m3-3-activation-replay-20261202-final2/focused.log`。
- 该增量不解除 M3-3 总体、M2-2/U7、M1-5、生产 Gate 或 Architecture v2 完成状态。
## H-A-336 | M3-3 activation source and resource replay audit | 2026-12-02

- Audited `activation_sources.py` and `activation_presence.py` candidate idempotency reads. Activation source recovery validates the reconstructed transaction, event, receipt, revisions, and sequence. Resource handoff validates the owner's complete receipt and original resource facts/timeline before returning a duplicate.
- Focused tests returned `56 passed, 1 xfailed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. Evidence: `docs/verification/m3-3-activation-source-resource-replay-audit-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-3-activation-source-resource-audit-20261202-final/`.
- No production change was warranted. This closes only the reviewed A-owned candidate paths. M3-3, M2-2/U7, M1-5, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.


## H-A-337 | A tip full backend regression

- At A HEAD `249fa0e46591ef17e82e72bc76e9abab3d97bd9e`, the full `backend/tests` run used Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path.
- The run returned `7 failed, 10964 passed, 2 skipped, 2 xfailed, 227 warnings` with exit code 1. Evidence is `docs/verification/full-backend-current-tip-20261202-249fa0e4.md`; raw output is under `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-249fa0e4/`.
- Failures are recorded individually. They include missing `tokenizers`, two Godot type-resolution failures, two receipt-code expectation mismatches, a missing `resource_bounds` report field, and an invalid inherited `GIT_CONFIG_VALUE_0`.
- This is merged-state evidence for the current A tip and does not establish any single-slice result. No code was changed by this run. M2-2/U7 remains blocked on B positive Morale/Presence reader implementation and validation. M1-5 remains blocked on formal scheduler and settlement inputs. Production Gate values, Harness all, deployment, live Unreal transport and complete siege remain unverified.

## H-A-338 | M3-3 activation pending retry contract

- `ProfileActivationAuthority.record_pending` now distinguishes a changed request payload from a corrupted persisted receipt. Changed payloads return the established `idempotency_key_reused`; missing or inconsistent transaction/event data remains `owner_replay_transaction_mismatch`, with zero writes in both cases.
- Commit pending this evidence update. Focused activation/dehydration/overheated/continuity tests returned `59 passed, 2 warnings` under Python `3.12.2` and SQLite `3.43.1`. Evidence: `docs/verification/m3-3-activation-pending-retry-contract-20261202.md`; raw output: `F:/paralls-verification/thread-a/activation-pending-replay-fix-20261202-3593b9c3/`.
- This closes the two A-owned pending retry assertion failures from the earlier full run only. The full backend evidence remains the pre-fix merged-state result. M3-3, M2-2/U7, M1-5, production Gate values, Harness all, deployment, live Unreal transport, and complete siege remain incomplete or unverified.

## H-A-339 | A tip full backend regression after pending-retry fix | 2026-12-02

- The current A tip `9ad9d7bd` full backend run returned `5 failed, 10966 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1. Evidence: `docs/verification/full-backend-current-tip-20261202-9ad9d7bd.md`; raw output: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-9ad9d7bd/`.
- The two earlier `record_pending` failures are gone after `29fd5697`. Remaining failures are calibration repair, character Task45, population cold-ready, population recovery measurement, and role-presentation adapter.
- This is merged-state evidence only. M3-3, M2-2/U7, M1-5, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain open.

## H-A-340 | M3-3 activation replay current-tip verification | 2026-12-02

- A re-ran the activation replay-focused suite at current tip `1b3f8b55`: `79 passed, 1 xfailed, 2 warnings`, exit code 0. Evidence `docs/verification/m3-3-activation-current-tip-20261202.md`; raw output `F:/paralls-verification/thread-a/m3-3-activation-current-tip-20261202-1b3f8b55/`.
- No additional A-owned replay bypass was found. This closes only the reviewed activation slice and does not complete M3-3 or M2-2/U7.

### H-A-342 | M3-3 A-owned replay audit follow-up | 2026-12-02

- 当前 A tip 为 `e88bdc7e`，此前 H-A-341 的“提交：待提交”已由本条更正为实际提交 `e88bdc7e`，该提交已推送 A 分支。
- 新证据：`docs/verification/m3-3-a-owned-replay-audit-20261202-2.md`；原始输出目录：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-audit-20261202-2/`。
- 新鲜定向验证覆盖 population activation/presence/replay：`41 passed, 1 xfailed, 2 warnings`，退出码 0。静态 `rg` 扫描确认 A-owned gameplay runtime 没有直接 `get_by_idempotency`，已登记的 activation、activation_sources 和 activation_presence 读取均在返回前做完整 receipt/transaction/event/revision 或等价字段校验。
- 本轮没有生产代码改动。M3-3 仍未完成。M2-2/U7 的下一步是 B-owned Morale/Presence `GameplayReadAs`、selector/session/authoritative-clock 接线及历史、过期、unknown、durable reopen、checkpoint + tail replay 验证。A 已交付输入合同 `dc2add1c`、`900945b0`、`2d38f923`，无需重复实现。

### H-A-343 | M1-3 Pool/Morale current A-tip recheck | 2026-12-02

- 当前 A tip `3e8d9173` 的 Pool/Morale/Owner declaration/EventSchema/M6-5 定向测试为 `98 passed, 6 warnings`。登记的 M1-3 Pool 50 节点直接运行结果为 `50 passed, 6 warnings`。
- 冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 比较器结果为 `24/12/87/56/990`，均 `problems=0 improvements=0`。原始输出在 `F:/paralls-verification/thread-a/m1-3-current-tip-20261202-20261202-062525/`，证据为 `docs/verification/m1-3-current-tip-recheck-20261202-3e8d9173.md`。
- 把新增 50 节点选择集交给旧冻结基线会因基线缺少这些测试而报告 `selected=50 problems=52`，该结果记录为基线节点缺失，不计为当前代码失败；当前 tip 的 50 节点已直接通过。
- M1-3 仍依赖 M1-5 Process/tick/scheduler/settlement 合同和非零生产内容。M2-2/U7 仍等待 B 的正向 Morale/Presence `GameplayReadAs`、selector/session/authoritative-clock、历史/过期/unknown、durable reopen 和 checkpoint + tail replay。生产 Gate、全量 backend、Harness all、部署、实时 transport 和完整 siege 未验证。

## H-A-344 | A tip full backend regression recheck

- 当前 A 代码状态对应 `3a87f2d16b1316044ffc203e1909055f73a61ff3`。全量 `backend/tests` 使用 Python `3.12.2`、SQLite `3.43.1` 和 A-worktree import，结果为 `5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings`，退出码 1。
- 证据：`docs/verification/full-backend-current-tip-20261202-3a87f2d1.md`；原始输出：`F:/paralls-verification/thread-a/full-backend-current-tip-20261202-20261202-063853/`。
- 五个失败的环境或基础设施原因已列明。此次运行证明合并状态仍未全量通过，不归因于 M1-3、M2-2 或任何单个切片。没有修改生产代码。
- pytest 使用的 `D:\codex-temp\user-temp\pytest-of-User\pytest-7488` 与其他测试运行共享，归属不足以安全删除或搬移，故保留并报告。
- A-owned Organization 历史资格与 Facility/Production → Presence 输入合同仍可供 B 使用。M2-2/U7 的正向 `GameplayReadAs`、selector/session/authoritative-clock、跨角色/跨阵营、过期/unknown、durable reopen 和 checkpoint + tail replay 仍由 B 完成。

### H-A-345 | M2-2 A-owned input contract current-tip recheck | 2026-12-02

- Fresh A-tip validation at `9bfd5ebc4bce6798a275e9e77d7985ac309d0daf` returned `118 passed, 6 warnings` for the Organization qualification and Facility/Production → Presence input-contract suite.
- Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-9bfd5ebc.md`; raw output: `F:/paralls-verification/thread-a/m2-2-a-owned-input-contracts-current-tip-20261202-9bfd5ebc/`.
- This verifies A-owned inputs only. M2-2/U7 remains with B for positive `GameplayReadAs`, selector/session/authoritative-clock wiring and replay validation across role/faction, historical `as_of_tick`, expiry/revocation/unknown, durable reopen and checkpoint + tail replay.

### H-A-346 | B M2-2 reader delivery audit | 2026-12-02

- A refreshed the remote B references. `origin/thread-b/m2-2-morale-read-20261129` remains documentation and unavailable-boundary tests only, with no positive Morale/Presence `GameplayReadAs` reader or replay implementation.
- A-owned Organization and Facility/Production input contracts are delivered and revalidated. No further A-owned input implementation is justified by current evidence.
- M2-2/U7 remains B-owned for positive reader wiring and validation. M1-5 remains blocked on formal Process/tick/scheduler/settlement inputs.
### H-A-347 | M2-2 A-owned input contract current-tip recheck | 2026-12-02

- At A HEAD `e6ad22d6f54250a47f7228ea3ee81fb42fbcdf0f`, the seven-file Organization qualification, Facility/Production to Presence, Presence admission, replay-participant and checkpoint focused run returned `118 passed, 6 warnings` under Python `3.12.2` and SQLite `3.43.1`. The A-worktree `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Evidence: `docs/verification/m2-2-a-owned-input-contracts-current-tip-20261202-e6ad22d6.md`; raw output: `F:\paralls-verification\thread-a\m2-2-input-contracts-e6ad22d6-20261202-rerun\`.
- This recheck verifies A-owned inputs only. B still owns positive Morale/Presence `GameplayReadAs`, selector/session/authoritative-clock wiring, cross-role/cross-faction historical reads, expiry/revocation/unknown, durable reopen, and checkpoint + tail reader validation. M2-2/U7 remains incomplete. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.

### H-A-348 | A tip full backend regression at bc5de554 | 2026-12-02

- Evidence: `docs/verification/full-backend-current-tip-20261202-bc5de554.md`; raw output: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-bc5de554/`.
- At HEAD `bc5de554255d2e37324119b83bb503b5381dd92e`, the full backend run under Python `3.12.2` and SQLite `3.43.1` returned `5 failed, 10967 passed, 2 skipped, 2 xfailed, 228 warnings`, exit code 1. The A-worktree import path was verified.
- The failures are the known optional `tokenizers` dependency, two local Godot parser/type-resolution failures, missing `resource_bounds` in a population recovery report, and inherited invalid `GIT_CONFIG_VALUE_0`. This is merged-state evidence and is not attributed to a single slice.
- M2-2/U7 still waits for B's positive Morale/Presence `GameplayReadAs` reader, selector/session/authoritative-clock wiring, historical and expired reads, durable reopen, and checkpoint + tail replay validation. M1-5, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain incomplete or unverified.
- The shared D-drive pytest temporary directory was left in place because ownership of its contents could not be established. Existing untracked `Godot/` and `backend/0` paths were preserved.

## H-A-349 | M3-1 OwnerCommitBuilder current-tip revalidation | 2026-12-02

- A revalidated the current tip `c3c6ebb6de22298d093aa098d2277f79b5baa091`. Focused OwnerCommitBuilder, Ownership/Bond, Credential, Holdings and Pool tests returned `64 passed, 2 warnings` under Python 3.12.2 and SQLite 3.43.1. The A-worktree import path was verified.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`. Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261202-c3c6ebb6.md`; raw output: `F:/paralls-verification/thread-a/m3-1-current-tip-20261202-c3c6ebb6/`.
- M3-1 remains `待门禁`. Full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified. M2-2/U7 still waits for B's positive Morale/Presence `GameplayReadAs` reader and replay validation. M1-5 remains blocked on formal Process/tick/scheduler/settlement inputs.

## H-A-350 | M2-2 Organization qualification contract current-tip | 2026-12-02

- A delivered an executable contract for `gameplay.organization.membership_qualification_recorded@1` and revalidated the A-owned Organization, Presence input, Place passability, M6-5 and checkpoint-focused suite at HEAD `42033694a3c5f62832b26e253ec1360a94dd95aa`: `110 passed, 6 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Evidence is `docs/verification/m2-2-organization-current-tip-20261202-42033694.md`; raw output is under `F:/paralls-verification/thread-a/m2-2-organization-current-tip-20261202-42033694/`.
- The contract defines role/faction selectors, half-open effective ticks, source stream/revision, CAS and receipt validation, `as_of_tick` upper bound, and unknown/denied behavior. Static rg evidence found `OrganizationQualificationAuthority.record` and `qualification_at` but no registered production守军名单 writer. Existing membership/delegation/population roster must not be inferred as守军资格.
- B can consume the P0 contract. B still must implement and validate positive Morale/Presence `GameplayReadAs`, session/authoritative-clock wiring, cross-role/cross-faction reads, expiry/revocation/unknown, durable reopen and checkpoint + tail replay.负责人仍需登记守军名单生产者及 source stream/revision. Production Gate values remain unconfigured. M2-2/U7 and Architecture v2 remain incomplete. 未修改 integration。

### H-A-351 | M2-2 Organization qualification contract recheck | 2026-12-02

- A rechecked the delivered `gameplay.organization.membership_qualification_recorded@1` contract at HEAD `00bd5ba23591f25ab2234a11adeda17f065f2c45`.
- Focused command used Python `3.12.2` with `PYTHONPATH` set to this worktree's `backend`. Result: `34 passed, 6 warnings`; SQLite `3.43.1`; `app.__file__` resolved to this A worktree. Raw output: `F:/paralls-verification/thread-a/m2-2-organization-current-tip-00bd5ba2/focused.log`.
- B can consume the existing Organization qualification contract immediately. B still owns positive Morale/Presence `GameplayReadAs`, selector/session/authoritative-clock wiring, historical cross-role/cross-faction reads, expiry/revocation/unknown, durable reopen, and checkpoint + tail replay validation. The fetched B branch remains documentation-only for this reader.
- M2-2/U7 remains blocked on that B-owned implementation and validation. Production Gate values remain unconfigured. No integration or main change was made.
## H-A-352 | M2-2 B reader delivery audit at current A tip (2026-12-02)

- A revalidated the Organization qualification and Morale/Presence unavailable-boundary suite at `bc248b576e35256b142d0d8a1106e534d2989268`: `34 passed, 6 warnings`, Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` inside the A worktree. Evidence is `docs/verification/m2-2-b-reader-delivery-audit-20261202-bc248b57.md`; raw output is `F:/paralls-verification/thread-a/m2-2-b-reader-delivery-audit-20261202-bc248b57/`.
- After `git fetch origin --prune`, `origin/thread-b/m2-2-morale-read-20261129` remains at `8e83b7c6` and contains no positive Morale/Presence `GameplayReadAs` reader, selector/session/authoritative-clock wiring, or checkpoint plus tail replay implementation. A did not merge B code.
- A-owned Organization and Facility/Production inputs are ready for B. M2-2/U7 remains blocked on B's positive reader and validation for cross-role/cross-faction historical reads, expiry/revocation/unknown, durable reopen and checkpoint plus tail replay. Production Gate values remain unconfigured.
### H-A-353 | M2-2 latest B reader status reconciliation | 2026-12-02

- A fetched `origin/thread-b/m2-2-morale-read-20261129` and confirmed it remains at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`, with unavailable-boundary coverage only. No positive Morale/Presence `GameplayReadAs` reader or replay implementation is available.
- A revalidated the delivered Organization qualification and Facility/Production input contracts plus Information reader boundary. The focused run returned `95 passed, 6 warnings` under Python `3.12.2`, SQLite `3.43.1`, with the A-worktree import path verified. Evidence: `docs/verification/m2-2-b-reader-status-20261202-22220607.md`; raw output: `F:/paralls-verification/thread-a/m2-2-b-reader-status-20261202-22220607/`.
- No new A runtime change is justified. Adding another producer would duplicate the existing authority or require an unregistered Owner/source stream. B owns the remaining positive reader, selector/session/authoritative-clock, cross-role/cross-faction, historical, expiry/revocation/unknown, durable reopen and checkpoint + tail replay work.
- M2-2/U7 remains blocked. Production Gate values, full backend, Harness all, deployment, live Unreal transport and complete siege remain unverified.

## H-A-354 | M2-2 Organization input and B reader current-tip reconciliation | 2026-12-02

- A 已在 `gameplay.organization.membership_qualification_recorded@1` 提供 tick-indexed 授予、撤销、到期及 `as_of_tick` 历史资格合同。该流与 Morale 使用的 `gameplay.organization.membership_delegation_recorded@1` 守军 roster 流职责不同，不得互相推断。
- 在 A HEAD `21c7d74ca83ce21e4ad6d95bb6c8340f3ec7f105` 重新验证 6 个聚焦测试文件，结果为 `123 passed, 6 warnings`。Python `3.12.2`、SQLite `3.43.1`、当前 A worktree 的 `app.__file__` 与 F 盘原始输出均已核验，原始输出目录为 `F:/paralls-verification/thread-a/m2-2-organization-reconcile-20261202-21c7d74c/`。证据：`docs/verification/m2-2-organization-input-current-tip-20261202-21c7d74c.md`。
- 静态调用扫描只在测试中发现 `OrganizationQualificationAuthority.record` 与 `qualification_at` 的调用，未发现应用层生产组装点。资格写入 API 和历史读取合同已实现并有测试，应用生产调用仍未验证。
- 新鲜 fetch 的 B 分支 `8e83b7c63a135cf274e00d0220a9f05a802b39ed` 仍未提供 Morale/Presence 正向 `GameplayReadAs`、资格流接线或 checkpoint + tail reader。B 已收到可用的 A-owned Organization 输入合同。
- M2-2/U7 继续由 B 完成正向读取、session/selector/authoritative-clock 接线、跨角色/跨阵营隔离、历史与过期/撤销/unknown、durable reopen 及 checkpoint + tail replay。生产 Gate、完整 U7 与完整 siege 未验证。

## H-A-355 | M2-2 Organization qualification contract status correction | 2026-12-02

- 对 B 关于“需补齐 Organization 权威历史资格合同”的反馈做当前 A-tip 核对。该输入合同已由 `gameplay.organization.membership_qualification_recorded@1`、`OrganizationQualificationAuthority.record` 和 `qualification_at` 提供，覆盖显式授予/撤销/unknown、半开有效 tick 区间、source stream/revision、CAS、receipt 和 `as_of_tick` 加 authoritative tick 上界。此前说合同缺失的 2026-11-30 文档保留为当时状态，已添加状态更正链接。
- 六个聚焦测试在 `21c7d74ca83ce21e4ad6d95bb6c8340f3ec7f105` 为 `123 passed, 6 warnings`。核对确认至 `893dbcf0` 的 `backend/` 无变化，因此运行证据仍适用；本次文档更新未重跑 pytest。当前 `rg` 静态扫描显示 `record`/`qualification_at` 仅由测试调用，没有应用层生产命令组装点。
- `role_assigned` 不含有效 world tick 和撤销生命周期，`role_term_recorded` 是 ISO 时间排班事实。两者均不得自动映射为历史 faction/role 资格。生产命令组装调用仍未验证，Organization 资格事实必须通过显式资格命令产生。
- B 可据此接入正向 reader，仍需提交 selector 映射、`GameplayReadAs`、session/authoritative-clock、跨角色/跨阵营、持久重开和 checkpoint + tail replay。Presence 还依赖已交付的 Facility/Production 输入合同。M2-2/U7 未完成，Production Gate、完整 U7 和完整 siege 未验证。
- 证据：`docs/verification/m2-2-organization-qualification-contract-status-20261202.md`；静态原始扫描：`F:/paralls-verification/thread-a/org-qualification-contract-20261202-893dbcf0/`。

## H-A-356 | M3-3 Population cadence revocation retry audit | 2026-12-02

- B 最新反馈建议补 Organization 历史资格合同。该合同已在 A 提供并有现行状态说明，见 `docs/verification/m2-2-organization-qualification-contract-status-20261202.md`。本轮不重复实现资格输入。
- A 对 `RuntimeCadencePublisher.revoke_cadence` 做只读审计。精确重复路径只比较首个持久事件 payload 后返回 `duplicate_replayed`，没有在调用方使用 `replay_duplicate` 核对完整 receipt、transaction 与 event vector。现有 durable snapshot 加载会校验多项持久一致性，但未覆盖被篡改的内存返回值。
- 定向测试 `test_population_durable_cadence_recovery.py` 与 `test_inventory_cadence_revocation_commit.py` 在 HEAD `1be39679a48c9391637bad4341ecf169f9f86738` 返回 `35 passed, 2 warnings`。Python `3.12.2`、SQLite `3.43.1`、A worktree import 已核验。原始输出：`F:/paralls-verification/thread-a/m3-3-cadence-revocation-audit-20261202-1be39679/`。
- `runtime_publication.py` 不在 BOUNDARIES 的 A-owned 列表。A 未修改代码或测试，等待线程间确认该文件归属后再决定是否补 receipt 验证。证据：`docs/verification/m3-3-population-cadence-revocation-replay-audit-20261202.md`。

## H-A-357 | M3-3 Population cadence revocation receipt follow-up | 2026-12-02

- A 在用户对线程 A 的持续授权下完成该窄路径修复，代码、测试和证据提交为 `45c9bf46`。精确重试通过 `replay_duplicate` 验证 transaction、事件类型和向量、命令 ID 与 stream revision；损坏 receipt 零写入拒绝，payload 改变仍返回 `idempotency_key_reused`。
- 最新定向测试为 `29 passed, 2 warnings`。冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 结果为 `24/12/87/56/990`，各组 `problems=0 improvements=0`。原始日志位于 `F:/paralls-verification/thread-a/cadence-revoke-tdd-20261202-03/`。
- `runtime_publication.py` 仍未在 `BOUNDARIES.md` 明确归属，A/B 双边归属未核实。提交没有改变 `integration` 或 `main`，也不表示 M3-3 完成。
- 仅完成此路径静态审计及既有正向测试。M3-3、M2-2/U7、M1-5、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 与完整 siege 仍未全部完成或验证。

## H-A-357 | M2-2 Organization qualification checkpoint + tail validation | 2026-12-02

- A 在未提交工作区 base HEAD `2e76141dc60402b40e011a8206e2d79e77bcf2cd` 重跑 `test_organization_qualification_runtime.py`，结果 `33 passed, 2 warnings`，Python `3.12.2`、SQLite `3.43.1`、A-worktree `app.__file__` 均已核验。该结果对应含测试改动的工作区状态，不是独立提交验证。证据：`docs/verification/m2-2-organization-qualification-checkpoint-tail-20261202.md`；原始输出：`F:/paralls-verification/thread-a/org-qualification-checkpoint-tail-20261202-rerun-01/`。
- 测试验证授予进入 durable checkpoint、撤销进入 tail、重开后全量与 checkpoint + tail 重建等价，以及 tick 19 allowed、tick 20 denied。
- 静态 `rg` 只发现 runtime 定义与测试调用，没有应用层 `OrganizationQualificationAuthority.record` 命令组装或 `qualification_at` 消费调用。静态结果不代表生产运行时验证。
- 本次只补回放验证，没有补生产组装。A 的下一步若要新增生产组装，需要先明确其可归属的生产命令入口；当前候选入口不在 BOUNDARIES 的 A-owned 路径中。不得从 role assignment、delegation 或 roster 推断资格事实。
- M2-2/U7 仍未完成。B 仍需正向 `GameplayReadAs`、selector/session/authoritative-clock、跨角色/跨阵营、历史/过期/unknown、durable reopen 与 checkpoint + tail reader 验证。全量 backend、冻结选择集、Harness all、生产 Gate、部署、实时 Unreal transport 与完整 siege 未验证。

### H-A-358 | M2-2 Organization qualification input current-tip verification | 2026-12-02

- A revalidated the existing Organization historical qualification input at `55d94b150a9ddb979ed5103b083dc6b324b923f1`. The six-file focused Organization/Presence input and replay run freshly returned `111 passed, 6 warnings`; Python `3.12.2`, SQLite `3.43.1`, and the A-worktree `app.__file__` were verified. Temporary files and bytecode cache were directed to F. Evidence: `docs/verification/m2-2-organization-input-a-tip-55d94b15-20261202.md`; raw output: `F:/paralls-verification/thread-a/m2-2-org-a-tip-55d94b15-rerun-20261202-01/`.
- The available A contract is `gameplay.organization.membership_qualification_recorded@1`, with explicit grant/revoke/unknown state, half-open tick interval, source revision, receipt validation, and `qualification_at(as_of_tick, authoritative_tick)`. It is separate from garrison roster/delegation and work-term facts. Neither `role_assigned` nor `role_term_recorded` can be promoted to historical selector qualification.
- Static `rg` finds no application-level `OrganizationQualificationAuthority.record` or `qualification_at` caller. This is a production command-assembly gap, not a missing event/history contract. No new producer is added because current authoritative role sources do not specify effective world ticks or revocation semantics.
- A fetched `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`; this B branch does not include the A qualification commits in its ancestry. B can consume the pushed A branch delivery after normal integration/coordination. B still owns positive Morale/Presence `GameplayReadAs`, selector/session/clock wiring, cross-role/cross-faction reads, historical/expiry/unknown, durable reopen and checkpoint + tail reader validation. M2-2/U7 remains incomplete.
- No integration or main change was made. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-359 | M3-1 OwnerCommitBuilder current A-tip revalidation | 2026-12-02

- A revalidated M3-1 at `53df9fb21f75c8ec65239ed4b501c9243ada43df`. Five focused OwnerCommitBuilder consumer files returned `64 passed, 2 warnings`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each `problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Temporary files and bytecode cache were directed to F. Evidence: `docs/verification/m3-1-owner-commit-builder-a-tip-53df9fb2-20261202.md`; raw output: `F:/paralls-verification/thread-a/m3-1-current-a-tip-20261202-53df9fb2/`.
- M3-1 remains `待门禁`. Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run. No integration or main change was made.

### H-A-360 | M2-2 Organization qualification issuer decision | 2026-12-02

- 项目负责人确认资格命令只由 Organization authority 显式签发。`OrganizationQualificationAuthority.record` 不接收调用方 principal，并以固定的 `actor_gameplay.organization_domain` 写入资格事实。不得从 `role_assigned`、`role_term_recorded`、membership delegation 或 garrison roster 派生资格。
- 在 A HEAD `e6706ad57bd350d6feeb6c0ca8b50e816cce954e`，`test_organization_qualification_runtime.py` 返回 `33 passed, 2 warnings`。Python `3.12.2`、SQLite `3.43.1`、A worktree `app.__file__` 均已核验。原始输出：`F:/paralls-verification/thread-a/organization-qualification-authority-current-e6706ad5-20261202/focused.log`。
- 静态 `rg` 显示 `record` 和 `qualification_at` 当前只有测试调用，没有应用生产命令组装点。该决定明确了签发 authority，但尚未建立生产调用入口或验证其信任边界。相关文件 `backend/app/main.py` 属共同边界，其他 Organization runtime 文件也未列为 A 独占。按 `BOUNDARIES.md` 完成线程沟通和归属登记前，不把测试 API 报成生产 writer。
- B 可使用现有资格事件与历史读取 API 继续 reader 实现。B 仍需完成 Morale/Presence 正向 `GameplayReadAs`、selector/session/authoritative-clock、跨角色和跨阵营隔离、历史与过期/撤销/unknown、持久重开及 checkpoint + tail reader 验证。M2-2/U7 未完成。
- 证据：`docs/verification/m2-2-organization-qualification-contract-status-20261202.md`。

### H-A-361 | M2-2 Organization qualification current A-tip verification | 2026-12-02

- 在当前 A HEAD `a4ed28b87b47095158093955bcfca2a5b2281504` 重新运行 `backend/tests/test_organization_qualification_runtime.py`，结果 `33 passed, 2 warnings`。Python `3.12.2`、SQLite `3.43.1` 和 A-worktree `app.__file__` 已核验。原始输出：`F:/paralls-verification/thread-a/org-qualification-a4ed28b8-current-tip-20261202-02/`。
- `rg` 静态扫描 `backend/app` 与 `backend/tests`，仍只发现资格 writer/reader 定义和测试调用，未发现应用层生产命令组装或 `qualification_at` 消费者。此结果不代表 Gateway/L5 或外部 transport 的运行时接线。
- 负责人已裁定仅 Organization authority 显式签发资格。生产命令 assembly 及其认证调用上下文仍无实现证据。`main.py` 属共同边界，任何接线需要按 BOUNDARIES 先完成线程沟通和归属登记。M2-2/U7 仍未完成。
- 证据：`docs/verification/m2-2-organization-qualification-a4ed28b8-current-tip-20261202.md`。B 仍负责正向 Morale/Presence `GameplayReadAs`、selector/session/clock、跨角色/跨阵营和 reader checkpoint + tail 验证。

### H-A-362 | M5-5 temporal effects validator current-tip correction | 2026-12-02

- A revalidated the current M5-5 declaration loader and registry behavior at HEAD `51a3831eccc40f8417367fd945a0993507872dff`. The focused validator/FactType registry suite returned `172 passed, 2 warnings`; the frozen temporal-effects and process-kind selections each returned `selected=3 problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Evidence: `docs/verification/m5-5-temporal-effects-current-20261202-51a3831e.md`; raw output: `F:/paralls-verification/thread-a/m5-5-temporal-effects-current-20261202-51a3831e/`.
- Current code loads `temporal_effects` and validates references. Earlier wording that the loader was absent is stale. The provisional declaration does not provide an executable Process contract for tick/exit semantics, scheduler and authoritative clock, durable instances and checkpoint/tail replay, package migration, or Pool settlement. M5-5 remains in progress pending those inputs and runtime ownership.
- No runtime code or external documentation was changed. Full backend, production Gate values, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-363 | M2-2 Organization qualification issuer entry audit | 2026-12-02

- Revalidated the qualification contract at A HEAD `51a3831eccc40f8417367fd945a0993507872dff`: `33 passed, 2 warnings`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified. Evidence: `docs/verification/m2-2-organization-issuer-entry-audit-20261202-51a3831e.md`; raw output: `F:/paralls-verification/thread-a/organization-qualification-issuer-audit-20261202-51a3831e/`.
- The project owner decided that only Organization authority may explicitly issue qualification. Static `rg` found no application-layer writer assembly or authenticated Organization-authority context. The existing `WorldAdminCredentialVerifier` does not establish Organization authority and must not be reused for this command.
- Production wiring touches `main.py` (shared boundary) or Organization government application runtime (not A-exclusive). No route or runtime wiring was added. The missing input is an authenticated Organization-authority identity source and agreed ownership for its production assembly. Existing qualification event/history contracts remain available to B.
- B still owns positive Morale/Presence `GameplayReadAs`, selector/session/clock integration, and reader-side replay validation. M2-2/U7 remains incomplete. Production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-364 | M1-2 Holdings current A-tip verification | 2026-12-02

- At A HEAD `5d1b90954036591d738ecc6e21e53dd09217ef59`, the two focused Holdings test files returned `24 passed, 2 warnings`. The Holdings and Ownership frozen selections returned `selected=24 problems=0 improvements=0` each. Frozen shared-replay returned `selected=990 problems=0 improvements=0` across 25 serial batches. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Evidence: `docs/verification/m1-2-holdings-current-tip-20261202-5d1b9095.md`; raw output: `F:/paralls-verification/thread-a/m1-2-holdings-current-tip-20261202-5d1b9095-fenv-rerun/`.
- This is current merged-state evidence for the focused Holdings slice. M1-2 remains blocked because production migration requires the shared `inventory_runtime.py` boundary. Resolver consumption, production Holdings rules, remaining M1-2 unit requirements, full backend, and Harness all remain unverified. No integration or main change was made.

### H-A-365 | M1-3 Pool current A-tip selection verification | 2026-12-02

- At A HEAD `5d1b90954036591d738ecc6e21e53dd09217ef59`, all 50 node IDs in `docs/verification/selection/m1-3-pool.json` passed when run directly from `backend`: `50 passed, 6 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Evidence: `docs/verification/m1-3-pool-current-tip-20261202-5d1b9095.md`; raw output: `F:/paralls-verification/thread-a/m1-3-pool-current-tip-20261202-5d1b9095-rerun/`.
- The initial invocation used the repository root, so pytest could not resolve the `tests/...` node IDs and executed no tests. The corrected backend-root run passed. This is direct selection execution, not frozen-baseline comparison. M1-3 remains in progress pending M1-5 Process contracts, subject-facing Pool/Morale `read_as`, external reader completeness, and the frozen post-migration probe. Full backend and Harness all were not run.

### H-A-366 | M3-1 OwnerCommitBuilder current A-tip verification | 2026-12-02

- At A HEAD `5c4b628358da9a094b5f6d61510a9ed386f898de`, five focused OwnerCommitBuilder consumer files returned `64 passed, 2 warnings`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each `problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m3-1-owner-commit-builder-a-tip-20261202-5c4b6283.md`; raw output: `F:/paralls-verification/thread-a/m3-1-current-a-tip-20261202-5c4b6283/`.
- This is current merged-state slice evidence. M3-1 remains `待门禁`; full backend, Harness all, production Gate values, deployment, live Unreal transport, complete siege and remaining gate criteria were not run. `integration` and `main` were not modified.

### H-A-367 | A tip full backend regression and Organization issuer decision | 2026-12-02

- At code HEAD `4ff7772339b3b3f08718114e25534a9326e6ebed`, the full backend run returned `5 failed, 10969 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1. Evidence: `docs/verification/full-backend-current-tip-20261202-4ff77723.md`; raw log: `F:/paralls-verification/thread-a/full-backend-current-tip-20261202-4ff77723/full.log`.
- The five failures were missing `tokenizers`, two Godot type-resolution probes, the Population cold-ready resource-bound assertion, and a recovery measurement child process inheriting invalid `GIT_CONFIG_*` values. A focused rerun after clearing those inherited values passed the recovery test; cold-ready still failed because `resource_bounds.passed` was false. No Population runner/runtime change was made.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. This is a merged-state full backend result, not evidence for any single slice. The full frozen selections, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not verified.
- In response to the project owner's latest issuer decision, qualification commands remain issuable only by explicit Organization authority. Static scans and runtime ownership review found no authenticated Organization-authority context and no production command assembly. `main.py` is a shared boundary, and Organization government application runtime is not A-exclusive. World Admin credentials and membership/role/roster data are not accepted as substitutes. No production route was added.
- The remaining M2-2 input is an authenticated Organization-authority identity source and an agreed production assembly ownership path. The existing Organization qualification event/history and checkpoint + tail contracts remain available to B. B still owns positive Morale/Presence `GameplayReadAs`, selector/session/clock integration, and reader-side replay validation. M2-2/U7 remains incomplete.
- `integration` and `main` were not modified. Production Gate values remain unconfigured and unverified. Full Architecture v2 acceptance is not claimed.

### H-A-368 | M1-5 domain-owned Process lifecycle projector | 2026-12-02

- The project owner selected the initiating domain Owner's stream as the persistence authority for Process lifecycle events. A added a pure `ProcessProjector.rebuild(events, event_types)` at `backend/app/gameplay/process_runtime.py`. Domain adapters must provide an explicit mapping for the seven lifecycle operations and persist events through their own EventSchema. Owner authorization, command receipts, idempotency, and input revision vectors remain with the initiating Owner.
- The projector checks schema v1, process and stream identity, start payload, contiguous steps, required receipt references, interruption/resume position, terminal payloads, and post-terminal rejection. It does not append events or write domain facts.
- Exact focused run at the current A worktree state returned `48 passed, 2 warnings` across Process, Ecology lifecycle/replay, Status temporal consumer, and Ecology temporal consumer/participant tests. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Evidence: `docs/verification/m1-5-process-contract-discovery-20261202.md`; raw output: `F:/paralls-verification/thread-a/m1-5-process-delivery-20261202-87c2/`.
- This does not complete M1-5. Still open are authoritative tick namespace, scheduler ownership and dispatch, catch-up/pause/handoff rules, versioned exit-condition inputs, durable temporal instances, package migration, Pool settlement, three concrete domain migrations, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege. No integration or main change was made.

- Final review corrected payload fields to formal `reason`, `outputs`, and `compensations`; formal-schema RED had 5 failures, final focused GREEN has 48 passes. Checkpoint plus tail is explicitly deferred. Frozen selections/full backend/Harness all were not run for this slice.

- H-A-368 code commit `c7b1d69fca2b6fb0405cdd09a9f6390330fd9ae9` contains the first Process projector slice. Focused tests are 48 passed. Domain adapters can use the seven-operation mapping and the formal `reason/outputs/compensations` payload fields. Migration gates remain pending.

### H-A-369 | M1-5 Process checkpoint/tail slice | 2026-12-02

- A added ProcessProjector.create_checkpoint and rebuild(checkpoint=...), reusing existing ProjectionCheckpoint and EventStore persistence. JSON cache recovery validates identity, digest, mapping and typed lifecycle state, then enforces forward tail positions, event ids and revisions.
- Focused final tests returned `71 passed, 2 warnings`; registered Process selection returned `selected=37 problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay returned `selected=24/12/87/56/990`, each `problems=0 improvements=0`. Python 3.12.2, SQLite 3.43.1 and A-worktree import were checked. Raw evidence is `F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/`.
- Independent review found duplicate terminal keys were silently collapsed in cache restoration. Regression was reproduced RED (`1 failed, 36 passed`) and repaired in the final suite. Evidence and U1-U11 status are in `docs/verification/m1-5-process-checkpoint-20261202.md`.
- Code SHA follows in the delivery record. This shared recovery mechanism has fixture-based durable reopen coverage. Production domain writer/EventSchema adapters, authorization/receipt resolution, temporal tick/scheduler, Pool settlement and three migrations remain unimplemented. All registered selections, full backend and Harness all remain pending for this slice.

- H-A-369 delivery follow-up. Code commit `7191eb4415fcd3b16e109d93d48d3d317ebb6cb1` is pushed to A. Its full backend run completed with `4 failed, 11007 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1481.77 seconds. All failures match previously observed nodes and causes (missing tokenizers, two Godot type-resolution probes, Population resource bounds). The recovery test passed with invalid inherited Git configuration removed in the child shell. Raw evidence is `F:/paralls-verification/thread-a/m1-5-process-checkpoint-full-20261202-7191eb44/`. All-unit selections and Harness all remain unrun. M1-5 remains incomplete.
- Next adapter audit is static only. Construction production retry expects one committed event; adding lifecycle sidecars requires a compatibility design and path-ownership notice. Civilization capability declares progression `not_admitted`; no progression writer or authoritative scheduler was inferred. Audit files are linked from the checkpoint evidence.

### H-A-370 | M1-5 registered-selection sweep and A contract path repair | 2026-12-02

- Tested HEAD `433952b592ca16128e780c78eaf463842ea4b35a`. All 95 registered unit selections completed serially, totaling 686 selected node occurrences. Initially 93 exited 0 with zero problems/improvements. Facility/Presence input selection returned `112/115/0`; Organization qualification returned `31/32/0`, both due to nonexistent runner-relative test paths.
- A corrected only the node prefixes in those two selection JSON files. Expected outcomes, failure contracts, historical provenance and node membership are preserved. Fresh comparisons returned `selected=112 problems=0 improvements=0` and `selected=31 problems=0 improvements=0`, both exit 0; all 143 corrected nodes were collected and executed.
- Evidence is `docs/verification/m1-5-all-unit-selections-20261202.md`. Original raw outputs remain under `F:/paralls-verification/thread-a/m1-5-all-unit-selections-20261202-433952b5-r1/`; repair outputs are under `F:/paralls-verification/thread-a/m1-5-selection-path-repair-20261202-433952b5-r1/`. Python 3.12.2, SQLite 3.43.1 and A-worktree imports were checked before each selection.
- Prior frozen five results remain separately recorded. Full backend retains `4 failed, 11007 passed, 2 skipped, 2 xfailed`, exit 1. Harness all remains unrun. M1-5 remains incomplete on domain adapters, production receipts/authorization, temporal scheduling, Pool settlement and three migrations. No new owner decision is required for the metadata repair.

### H-A-371 | M1-5 Production run receipt integrity prerequisite | 2026-12-02

- Base `82526d9911ddaa86e7f331448c7cb484a51f4f2f`. A reused shared `replay_duplicate` for Construction/Production start, finish and failure retries. Corrupted receipts now return a rejected result through the existing path. Current request field comparisons and one-event receipts remain the compatibility contract. Complete request equality needs subsequent design.
- Working-tree evidence is `docs/verification/m1-5-production-run-receipts-20261202.md`. Corrected RED reproduced 15 corrupted-receipt failures; six valid cases passed. Final 19-file suite and fresh precommit rerun each returned `219 passed, 2 warnings`. Frozen five selected `24/12/87/56/990` and all 96 registered selections selected 707 node occurrences, each `problems=0 improvements=0`, exit 0. New receipt selection has 21 nodes.
- Raw output is `F:/paralls-verification/thread-a/m1-5-run-receipts-20261202-82526d99-r1/`. Python 3.12.2, SQLite 3.43.1 and A imports were checked. Manifest and tracked diff were preserved. Independent read-only review found no findings. AST enumerated 121 syntactic calls including five application calls; dynamic invocation completeness remains unverified.
- Construction runtime/tests are unassigned paths notified in comms under user full authorization. No bilateral ownership agreement is claimed. Full backend and Harness all were not run for this repair. Earlier four-failure full result retains its own code SHA.
- U1-U11 statuses and remaining work are itemized in evidence. Actual Process domain adapter, lifecycle EventSchemas, scheduler, Pool settlement and three concrete migrations remain unimplemented. Production Gate values, deployment, live Unreal transport and complete siege remain unverified. Delivery SHA follows after local commit.
- Delivery code SHA `b327ab57e24337e82d58715ef7285b43d068b4bf`. A separate committed-code rerun of 19 files returned `219 passed, 2 warnings`, exit 0 in 4.94s (`committed-focused.log`). Selection results above retain their working-tree provenance. P-1 staged pattern hits zero; `.harness` status unchanged. A-only branch push follows with this documentation update.

### H-A-372 | M1-5 package finish receipt entry | 2026-12-02

- Working-tree base `521f452642a67a61988178b0f62288d38cf93d67`. The package completion retry now validates its original transaction before the existing run/tick checks. Scope was notified under continuing user authorization. Code SHA follows in the delivery record.
- Evidence `docs/verification/m1-5-package-finish-receipts-20261202.md`. Raw output `F:/paralls-verification/thread-a/m1-5-package-finish-receipts-20261202-01/`. Focused final result `107 passed, 2 warnings`, frozen five 1,169 occurrences and all 97 selections 714 occurrences, each `problems=0 improvements=0`. These are working-tree results. Python 3.12.2, SQLite 3.43.1 and A import checked.
- Independent scoped review found no findings. Runtime shape/cardinality remains compatible. Full backend and Harness all were not run. M1-5 remains in progress on actual Production lifecycle adaptation, scheduler, Pool settlement and three families. A recorded the next adapter design and plan under continuing implementation authorization.

### H-A-373 | M1-5 original Production Process attempt | 2026-12-02

- Implements the first concrete family `recipe_production@1` in Production-owned facility streams. Package start/finish/failure commit lifecycle facts atomically with their original result. Legacy singleton runs retain their original path. Exact receipt vectors, committed result references, durable reopen and checkpoint-tail reconstruction are covered. Delivery SHA follows after commit.
- Evidence `docs/verification/m1-5-production-process-adapter-20261202.md`; plan `docs/superpowers/plans/2026-12-02-production-process-adapter-implementation-plan.md`. Raw output `F:/paralls-verification/thread-a/m1-5-production-process-adapter-20261202-01/`. Python 3.12.2, SQLite 3.43.1 and A import verified before pytest.
- Reviewed focused suite returned `123 passed, 2 warnings`. Frozen five returned `24/12/87/56/990`, and all 98 registered selections totaled 732 selected occurrences. All 103 comparisons returned `problems=0 improvements=0`. These results cover the uncommitted combined worktree based on `a89e015b`. Full backend is running separately; its result will be appended before delivery.
- Independent review reproduced a repeated completed Process identity corrupting replay. A failing regression preceded the shared append-boundary fix. Rejection now preserves store snapshot and reconstruction. Seven EventSchemas are discoverable with the Production domain. The complete Production schema bundle remains opt-in. The existing governed @1 allowance expands additively; external catalog snapshots need updating. Full-scan reconstruction performance is unverified. Failure records no compensation unless an actual compensation command committed evidence.
- U1-U11 states and rollback constraints are in evidence. Scheduler, Pool settlement, interruption/resumption/cancellation authoring and two further concrete families remain 未做. Subject read_as, deployment, production Gate values, live transport and complete siege remain 未覆盖. Harness all 未运行 because this execution has no explicit external Godot runtime input. M1-5 remains incomplete.
- H-A-372 follow-up records code SHA `a89e015bb2958198aed4577b9829bf3005a90b95` and committed-code rerun `107 passed, 2 warnings`, separately from its working-tree selection evidence.
- Final full backend returned `5 failed, 11052 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, 1561.85s. Source hashes unchanged. The immutable-family test is newly failing because this unit extended an immutable @1 event vector; isolated exact parent returned `1 passed, 2 warnings`. Four other failures match earlier tokenizers/Godot/resource-bound evidence. G5 未通过.
- Status is 阻塞 under AUTONOMY §二 for unassigned contract-file failure. Proposed resolution preserves @1 and adds a versioned Process production contract/descriptor with explicit admission/migration. Scope resolution requested from the project owner. Source/tests/selection remain uncommitted. This delivery commits documentation evidence only.

### H-A-374 | M1-5 versioned Production Process | 2026-12-03

- Project owner approved independent family and descriptor versioning. Code `17720946` adds explicitly activated `recipe_production@2` with atomic Production-owned lifecycle facts. Cross-version facility/run reuse rejects before writing. Existing @1 package and receipts retain their compatibility contract.
- At `17720946` the frozen five and 98 registered selections had zero differences. Full backend exited 1 with `8 failed, 11056 passed, 2 skipped, 2 xfailed, 228 warnings in 1432.66s`. The original @1 contract regression cleared. Three downstream family/descriptor verification failures reproduced independently, and one transport failure passed in isolation.
- Claim C-A-002 `af6b698c` records scope. Reader repair `491c113eb7b619d6b0bda38d94f87f927888c9fb` preserves the 12-family foundation certification and reports additional admitted versions separately. Targeted verification returned `76 passed, 2 warnings`. Final serial selection/full reruns on the repair are in progress. G5 remains pending.
- Evidence `docs/verification/m1-5-production-process-adapter-20261202.md`. No further owner decision is required for this repair. Deployment must register the Production schema bundle and explicitly activate a @2 package revision. Two further Process families, scheduler and Pool settlement remain 未做.

### H-A-375 | Organization 历史资格输入合并申报 | 2026-12-03

- 申报基线 `810a46c1249918c09b42fa1fe0c12d7d784579d2`。隔离交付分支 `thread-a/organization-qualification-delivery-20261203` 可独立于 A 其余迁移提交，按下列顺序纳入四个提交。
  1. `5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee` 从 207dd8d7 提取可选 `GameplayEvent.event_time` 与持久化测试。涉及共享 `models.py`，由合并执行者核对。
  2. `86255953277080142e7404a10d1548db1f305987` 从 78fa4548 提取 `replay_duplicate` 的事务与回执校验，保留现有调用签名兼容性。
  3. `239d3a96e80201eee0796ec0a5bd39a394601dfb` 汇入 8512c572、2d38f923、bd63a73e 的资格代码及测试，补该事件在 Stormnight factory 的注册、P-3 Organization 域断言和 33 节点选集。
  4. `b6c3e4f768efea021dd1dc64ffa6ea71874f16a6` 将共享回执完整性校验限定在显式传入预期事件、命令或事务的调用。保留既有 Credential 回放错误码。
- 已验证前三个提交组合。资格、持久化和 FactType 三文件定向 `62 passed, 2 warnings in 2.36s`，资格选集 `selected=33 problems=0 improvements=0`。首次共享回放 `selected=990 problems=24 improvements=0`，24 项均为 Credential 原有错误码被通用错误码抢先返回。原始证据 `F:/paralls-verification/thread-a/organization-qualification-integration-20261203-01/`。
- 已验证四片组合。Credential 回放完整性、Organization 资格与事件存储持久化定向 `86 passed, 2 warnings in 3.15s`。以最终提交复跑资格选集 `selected=33 problems=0 improvements=0`，冻结 shared-replay `selected=990 problems=0 improvements=0`，退出码均为 0。Python 3.12.2，SQLite 3.43.1，app 从 F 盘隔离 worktree 导入。原始证据 `F:/paralls-verification/thread-a/organization-qualification-integration-20261203-02/`，见 `focused.log`、`qualification.log`、`shared-replay.log`、`environment.log`、`scope.txt` 和 `p1-delivery.log`。其余冻结选集及全量未运行。
- Morale reader 依赖 `qualification_at(store, organization_ref=..., subject_ref=..., selector=..., as_of_tick=..., authoritative_tick=...)`。持久状态为 granted/revoked/unknown，读结果为 allowed/denied/unknown。历史读使用半开区间和 authoritative tick 上界，保留来源 stream、历史生效 revision 和已验证的 stream head。B 负责把它绑定到会话主体和权威时钟。生产命令装配与 main.py 属独立工作，Presence 仍等待其权威来源与时间合同。
- 提交交付卡时状态为待合并执行者门禁。后续已合入 `integration-2026-12-03`，最终 integration SHA 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。整合提交映射为 `5dedfaf8` → `f3c59c8a`、`86255953` → `a1e835d9`、`239d3a96` → `ee5eef2b`、`b6c3e4f7` → `95b649f7`。该四提交依赖闭包可脱离 A 其余迁移提交独立合入，`models.py` 属共享边界，合并执行者已在整合验证中核对申报的八个路径。
- integration 门禁记录见 `docs/verification/organization-qualification-integration-20261203.md`，原始整合证据位于 `F:/paralls-verification/merge/organization-qualification-20261203/`。本轮在 integration 标签的 detached worktree 复跑资格定向测试，结果 `33 passed, 2 warnings`，`app.__file__` 指向 F 盘验证 worktree；本轮原始输出位于 `F:/paralls-verification/thread-a/orgqual-current-integration-20261203-01/`。
- 全量 backend 与 Harness all 未运行。该交付只提供 Morale reader 的历史资格输入，未完成 B-owned `GameplayReadAs` 正向读取。生产命令装配与 `main.py` 不属于本交付，Presence 仍等待权威来源与时间合同。
- 仅静态核对发现 integration 上有七处既有 `replay_duplicate` 调用，涉及 Contract、Credential、Debt、FixedOffer、Gift、LandRight 和 Ownership。第四片保留未显式声明预期事件、命令或事务的调用的既有行为。调用清单见同一原始证据目录的 `integration-replay-callers.log`。

### H-A-376 | M1-5 temporal Process contract and family boundary | 2026-12-03

- A is advancing the shared temporal Process and Pool receipt contract. Status is the next family candidate. The Status domain lane needs its Owner writer and temporal consumer wired to that contract after the shared input is ready. The test entry points are the existing Status temporal consumer and replay tests.
- Ecology legacy frost and drought obligations already use confirmed time and Ecology authority receipts. The v2 registered Owner list omits Ecology. Before Ecology can be commissioned as a Process family, the project owner needs to identify the registered Owner for those facts or approve the classification through D5. Both legacy expiry paths can continue as regression controls.
- Static evidence and the sequence of implementation are recorded in [the temporal Process plan](../superpowers/plans/2026-12-03-temporal-process.md). Temporal implementation and its acceptance tests are pending.

### H-A-377 | M1-5 shared temporal work selection | 2026-12-03

- Code 5009719d72999a44eb08d50d7a2c5ac7de78582c; selection pinned in 8658c0aca0c22f71da7c9feee6043a40188890ef. The shared Process helper selects caller-resolved, uncompleted tick candidates by confirmed timeline/cutoff and bounded catch-up. It adds no event schema, writer or persisted state.
- Six-file focused suite returned 76 passed, 2 warnings; the new five-node selection passed. Frozen five (1,169 occurrences) and all 99 registered selections (747 occurrences) had zero differences.
- Full backend returned 4 failed, 11065 passed, 2 skipped, 2 xfailed, 227 warnings, exit 1. Its four failing nodes exactly match the immediately prior short-path full run. Source fingerprint was unchanged. Full and selection raw evidence is in F:/paralls-verification/thread-a/m1-5-temporal-process-full-20261203-01/ and F:/paralls-verification/thread-a/m1-5-temporal-process-20261203-02/. Detailed U1–U11 status is in docs/verification/m1-5-temporal-process-20261203.md.
- This shared selection seam does not implement durable next_tick, Owner tick/exit policy resolution, Pool requests/receipts or domain lifecycle writes. Status remains the next candidate, with domain file ownership outside A. Ecology requires a registered Owner decision. M1-5 remains incomplete.

### H-A-378 | M2-2 Organization historical qualification integrated | 2026-12-03

- A 隔离交付最小依赖闭包：`5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee`、`86255953277080142e7404a10d1548db1f305987`、`239d3a96e80201eee0796ec0a5bd39a394601dfb`、`b6c3e4f768efea021dd1dc64ffa6ea71874f16a6`，基线为 `810a46c1249918c09b42fa1fe0c12d7d784579d2`。四片依赖顺序不可打乱。范围仅八个申报路径，包含 optional `GameplayEvent.event_time` 持久化、共享 duplicate receipt 校验、Organization 资格 writer/reader 与事件 schema、Stormnight factory 注册、P-3 可见性断言、测试和 33 节点选择集，以及保持现有 Credential 回放错误合同的修复。该闭包可以不带入 A 的其他迁移提交而独立整合。
- 合并执行者将其重建为 `f3c59c8a`、`a1e835d9`、`ee5eef2b`、`95b649f7` 并整合到 `cd79102589670d64ac8d8b342dd91673c4d710e3`（标签 `integration-2026-12-03`）。最终 integration 上已核对资格 runtime、schema、factory、共享 runtime 和对应测试路径。B 可基于此标签使用 `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)`；历史结果保留 granted/revoked/unknown，公开查询结果为 allowed/denied/unknown。
- 整合验证：Python 3.12.2、SQLite 3.43.1，隔离 worktree import 正确；定向 `94 passed, 2 warnings`；资格选集 33 项与冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 选集 24/12/87/56/990 项均零问题、零差异；`git diff --check` 通过。全量 backend 与 Harness all 未运行。生产命令装配/认证上下文不是本次依赖，未验证；Presence 权威来源及时间合同仍未交付。
- 证据：`docs/verification/organization-qualification-integration-20261203.md`；原始输出位于 `F:/paralls-verification/merge/organization-qualification-20261203/`。由合并执行者负责推进 integration；A 未直接推送或修改 integration/main。

### H-A-379 | M1-5 Pool-to-Process receipt handoff contract verified | 2026-12-03

- Test-only commit: `e304803f44a8dbda5e5b47b2e4457776814c30a8`. The new shared Process contract test composes `PoolAuthorityService.adjust` with the initiating Owner's Process step append. A stale Pool revision leaves Process at step zero; an exact tick retry after durable reopen replays the same Pool transaction and revision; checkpoint + tail equals full Process replay.
- Verification: 63 Process/Pool tests passed; temporal selection `6/0/0`; frozen five 1,169 nodes and all 99 registered selections 748 occurrences each returned zero problems/improvements. Python 3.12.2, SQLite 3.43.1, and A-worktree import were checked. Full backend was not run because this increment adds only test code and selection metadata.
- Evidence: `docs/verification/m1-5-pool-process-handoff-20261203.md`; raw outputs: `F:/paralls-verification/thread-a/m1-5-pool-process-handoff-20261203-01/`.
- This verifies the existing API handoff only. No production Status adapter, durable next_tick source, tick/exit resolver, or authorized domain caller was added. The Status domain lane remains outside A's shared Process files and must be requested before editing its files. M1-5 remains in progress.

### H-A-380 | M1-5 durable temporal next_tick projection | 2026-12-03

- Code commit `8a3c958f8e64772684591d30cb20fa3a3a069981` extends the shared Process projection with optional `next_tick` and per-step `scheduled_world_tick`. Temporal steps must match the projected due tick and advance to a greater tick or `null`. Non-temporal historical events remain compatible; old checkpoints missing the new keys restore them as `None`.
- TDD evidence: the three new tests failed RED because the projector did not preserve or validate temporal state; after implementation the Process file returned 46 passed. Final focused Process/Pool/Status/Ecology suite returned 100 passed, 2 warnings. Updated temporal selection returned `selected=9 problems=0 improvements=0` at the committed code SHA. Frozen five selections returned 24/12/87/56/990, zero problems and improvements. All 99 registered selections returned zero differences across 751 occurrences.
- Full backend was run on the exact code now committed as `8a3c958f8e64772684591d30cb20fa3a3a069981`. It returned `4 failed, 11069 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1408.84s. The same four failures appear in the immediately preceding full run at `8658c0ac`: missing optional `tokenizers`, the two Godot type-resolution probes, and the Population cold-ready resource-bound assertion. Source fingerprints did not change during the run. Full backend is not a pass.
- Full evidence: `docs/verification/m1-5-temporal-next-tick-20261203.md`; raw outputs: `F:/paralls-verification/thread-a/m1-5-next-tick-projection-20261203-01/`, `F:/paralls-verification/thread-a/m1-5-next-tick-projection-20261203-02/`, and `F:/paralls-verification/thread-a/m1-5-next-tick-projection-full-20261203-01/`.
- **Verified**: shared projection progression, mismatched scheduled tick rejection, checkpoint-tail equality, old checkpoint decoding and scoped regressions. **Static only**: no production reader/writer consumes these new fields yet. **Not implemented**: authoritative Owner tick source, temporal EventSchema/payload producer, authorized clock binding, tick/exit resolver, scheduler dispatch, production Pool receipt caller, Status migration and third Process family. M1-5 remains incomplete. `integration` and `main` were not modified.

### H-A-381 | M1-5 Status temporal effect source audit | 2026-12-03

- Formal migration mapping names `status_temporal_consumer.py` + `status_tags.py` as the temporal Process family. Formal Process requires every scheduled effect tick to request settlement from a Pool Owner and use `process_id + scheduled_world_tick` idempotency.
- Current Status implementation only stores modifier templates and expiry. `StatusTemporalConsumer.advance` submits expiry work; no periodic Pool writer or Process lifecycle integration exists. Static `rg` found zero committed `temporal_effects:` package declarations. The `bleeding` declaration exists only as a validator fixture with synthetic references.
- Converting expiry into a Process step would fail the formal Pool settlement contract. A production periodic effect still needs an authoritative target Pool, quantity per tick, tick policy/cadence, and exit condition. No values were found in formal Architecture v2 sources or committed packages. A did not change Status code or invent damage values.
- Evidence: `docs/verification/m1-5-status-effect-source-audit-20261203.md`. This is static evidence only. The `next_tick` shared projection slice is complete and verified in H-A-380. Production Status adoption remains pending the effect definition. `integration` and `main` were not modified.
- Documentation change check: `git diff --cached --check` passed. P-1 scanned five credential-pattern families across 43 added lines and found zero hits; raw output is `F:/paralls-verification/thread-a/m1-5-status-audit-p1-20261203-01/p1-additions.log`. No pytest was run because the update is static-only.

### H-A-382 | M1-5 temporal Process plan status sync | 2026-12-03

- Reconciled `docs/superpowers/plans/2026-12-03-temporal-process.md` with H-A-377 through H-A-380 and their evidence. The shared selector, next-tick projection/checkpoint compatibility, focused/frozen/registered checks, and full-backend execution are marked as completed work. The full-backend gate remains unmet with four failures matching the prior run.
- Still open are an authoritative Owner tick source and policy, production writer/EventSchema/scheduler dispatch, Status domain adapter, production Pool settlement caller, and the third family migration. This documentation update does not close M1-5.
- Documentation diff check passed. P-1 scanned five credential-pattern families with zero hits; raw output: `F:/paralls-verification/thread-a/m1-5-plan-sync-p1-20261203-01/p1-additions.log`. Pytest was not run for this evidence-index update.

### H-A-383 | M3-3 Adventure Basic fixture receipt validation | 待门禁 | 2026-12-03

- Code commit `7e114728d06ba575a26f5593970ae96e1d6460c7` validates the Adventure Basic fixed fixture writer's duplicate through shared `replay_duplicate`, preserving exact replay and rejecting a corrupted result revision vector. RED reproduced the bug. Exact-commit verification returned `37 passed, 6 warnings` across nine Adventure Basic test files. Frozen five selections returned `24/12/87/56/990`, all `problems=0 improvements=0`.
- Registered one-node selection: `docs/verification/selection/m3-3-adventure-fixture-replay.json`, `selected=1 problems=0 improvements=0`. Full backend at the exact commit returned `5 failed, 11069 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Its recovery-measurement failure passed as an isolated node after inherited `GIT_CONFIG_*` variables were removed (`1 passed, 2 warnings`); the full backend was not rerun. Four other failures remain in that full result: missing `tokenizers`, two Godot type-resolution probes, and Population cold-ready missing `resource_bounds`.
- Evidence: `docs/verification/m3-3-adventure-fixture-replay-20261203.md`; raw full output `F:/paralls-verification/thread-a/m3-3-adventure-fixture-full-7e114728-01/full-backend.log`; environment-isolated node output and logs `F:/paralls-verification/thread-a/m3-3-adventure-fixture-git-env-20261203-02/`; RED/focused/frozen/code P-1 outputs are recorded in the evidence file. This fixes a test fixture path only and does not complete M3-3. No integration/main change was made.

### H-A-384 | M3-1 OwnerCommitBuilder current-tip revalidation | 待门禁 | 2026-12-03

- Source SHA `7e114728d06ba575a26f5593970ae96e1d6460c7`; evidence tip `958dc3ddd5b667e0d67fd01a3c6d02a865914a79`. Five focused builder/Ownership/Credential/Holdings/Pool test files returned `64 passed, 2 warnings`. Frozen five selections returned Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all zero differences. All 100 registered selections ran serially at this source SHA, 752 selected occurrences total, every comparison zero difference.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. `GIT_CONFIG_*` variables were removed before pytest. Focused evidence: `F:/paralls-verification/thread-a/m3-1-owner-commit-builder-current-tip-20261203-958dc3dd-01/`; frozen and registered selections: `F:/paralls-verification/thread-a/registered-selection-sweep-20261203-958dc3dd-01/`.
- The same source SHA's full backend result is `5 failed, 11069 passed, 2 skipped, 2 xfailed`, exit 1. The recovery-measurement node passed alone after environment cleanup; the full backend was not rerun. Four failures remain: missing `tokenizers`, two Godot type-resolution probes, and Population cold-ready's missing `resource_bounds`. Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified. Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261203-958dc3dd.md`. No integration/main changes. M3-1 remains `待门禁`.

### H-A-385 | M3-3 Frost due-finish replay receipt validation | 2026-12-03

- Code SHA `4be76d4a5d7ce57b1762063501ef9b105769865f` routes both legacy and canonical Frost due-finish duplicate retries through shared `replay_duplicate`, then checks event provenance against the command. The persisted event schema and normal commit path did not change. The runtime is not assigned in `BOUNDARIES.md`; A recorded the bounded unassigned-path notice in `comms/2026-12-03-thread-a.md` and proceeded under the user's continuing full Thread A authorization. This is not bilateral ownership agreement.
- RED reproduced acceptance of corrupted `resulting_stream_revisions` in both branches. Final focused tests returned `52 passed, 2 warnings`. Registered selection `m3-3-frost-replay-receipts.json` returned `selected=2 problems=0 improvements=0`. Frozen five selections returned `24/12/87/56/990`, each zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m3-3-frost-replay-receipts-20261203.md`. Raw RED, focused and selection outputs are under `F:/paralls-verification/thread-a/m3-3-frost-replay-red-20261203-01/`, `m3-3-frost-replay-final-focused-20261203-01/`, and `m3-3-frost-replay-selections-4be76d4a-20261203-01/`.
- Revert of the code slice is isolated to `git revert 4be76d4a5d7ce57b1762063501ef9b105769865f`. Full backend, Harness all, all malformed receipt vectors, and durable reopen for these two branches were not run. M3-3 remains in progress. Integration and main were not modified.

### H-A-386 | M3-3 Construction maintenance-state replay receipt validation | 2026-12-03

- Code SHA `ef5bb71cea43c89993e10783c049181eae048efd` routes `apply_maintenance_state` duplicate retries through shared `replay_duplicate`, using the existing proposal digest and checking the expected command, transaction and event type. Corrupted receipt failures are rejected; exact retry behavior and persisted event shape remain unchanged. The runtime is unassigned in `BOUNDARIES.md`; A registered this bounded extension in `comms/2026-12-03-thread-a.md` under the user's continuing full authorization. This does not claim bilateral ownership agreement.
- RED reproduced acceptance of a corrupted `resulting_stream_revisions` receipt. Four focused maintenance-state/lifecycle files returned `62 passed, 2 warnings`. Registered selection `m3-3-maintenance-state-replay-receipts.json` returned `selected=1 problems=0 improvements=0`. Frozen five selections returned `24/12/87/56/990`, each zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m3-3-maintenance-state-replay-receipts-20261203.md`. Raw RED, focused and selection output are under `F:/paralls-verification/thread-a/m3-3-maintenance-state-replay-red-20261203-01/`, `m3-3-maintenance-state-replay-final-focused-20261203-01/`, and `m3-3-maintenance-state-replay-selections-ef5bb71c-20261203-01/`.
- The code slice can be independently reverted with `git revert ef5bb71cea43c89993e10783c049181eae048efd`. Full backend, Harness all and other malformed receipt vectors were not run. M3-3 remains in progress. Integration and main were not modified.

### H-A-387 | M3-3 Maintenance obligation open replay receipt validation | 2026-12-03

- Code SHA `534024b2a048bfc02bb8e86831d7711cd0112086` routes `open_maintenance_state_obligation` duplicate retries through shared `replay_duplicate` and verifies the stored obligation event against the retry request. The persisted event and obligation shapes did not change. The runtime is unassigned in `BOUNDARIES.md`; the bounded scope extension is recorded in `comms/2026-12-03-thread-a.md` under the user's continuing full authorization. This does not assert bilateral ownership agreement.
- RED reproduced acceptance of corrupted `resulting_stream_revisions`. Four focused maintenance-state/lifecycle files returned `63 passed, 2 warnings`. Registered selection `m3-3-maintenance-open-replay-receipts.json` returned `selected=1 problems=0 improvements=0`; frozen five selections returned `24/12/87/56/990`, each zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m3-3-maintenance-open-replay-receipts-20261203.md`; raw RED, focused and selection outputs are under `F:/paralls-verification/thread-a/m3-3-maintenance-open-replay-red-20261203-01/`, `m3-3-maintenance-open-replay-focused-20261203-01/`, and `m3-3-maintenance-open-replay-selections-534024b2-20261203-01/`.
- This code slice can be independently reverted with `git revert 534024b2a048bfc02bb8e86831d7711cd0112086`. Full backend, Harness all, other malformed receipt vectors and durable reopen were not run. M3-3 remains in progress. Integration and main were not modified.

### H-A-388 | M3-3 Maintenance obligation settlement replay receipt validation | 2026-12-03

- Code SHA `0a4cf7893c95472b398fc74b28de4004fdcaee2c` routes `settle_maintenance_obligation` retries through `replay_duplicate` before checking the persisted event against the request. Corrupted result vectors now reject with `owner_replay_transaction_mismatch`; exact retry and existing event-level checks remain intact. Persisted event shape is unchanged.
- TDD RED reproduced successful duplicate acceptance with corrupted `resulting_stream_revisions`. Related focused suite: `81 passed, 2 warnings`. Selection `m3-3-maintenance-settle-replay-receipts.json`: `selected=1 problems=0 improvements=0`. Frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A worktree import verified. Raw outputs: RED `F:/paralls-verification/thread-a/m3-3-maintenance-settle-red-20261203-01/`; focused and frozen `F:/paralls-verification/thread-a/m3-3-maintenance-settle-verification-20261203-02/`.
- Evidence: `docs/verification/m3-3-maintenance-settle-replay-receipts-20261203.md`. The code slice is independently revertible with `git revert 0a4cf7893c95472b398fc74b28de4004fdcaee2c`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; this bounded extension uses the user's continuing full Thread A authorization and does not assert bilateral ownership agreement. M3-3 remains in progress. `integration` and `main` were not modified.

### H-A-389 | M3-3 Production completed-work evidence replay receipt validation | 2026-12-03

- Code SHA `3dd6f39b85b0fa94394b38f1295f3c83c680a5ee` routes `record_completed_work_evidence` retries through `replay_duplicate` before the existing source/request checks. Corrupted result vectors reject with `owner_replay_transaction_mismatch`; event payload and request behavior are preserved.
- TDD RED reproduced accepting a corrupted `resulting_stream_revisions` map. Focused production evidence and consumer suite returned `40 passed, 2 warnings`. Selection `m3-3-production-evidence-replay-receipts.json` returned `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified. Evidence `docs/verification/m3-3-production-evidence-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-production-evidence-*`.
- Full backend and Harness all were not run. Other malformed receipt fields and durable reopen for this retry were not exercised. Code is independently revertible with `git revert 3dd6f39b85b0fa94394b38f1295f3c83c680a5ee`. `construction_production_runtime.py` is unassigned in BOUNDARIES; bounded scope notice and continuing user authorization are recorded in comms. This is not a bilateral ownership agreement. M3-3 remains in progress. Integration and main are unchanged.

### H-A-390 | M3-3 Facility acquisition replay receipt validation | 2026-12-03

- Code SHA `33e42a2ea4f7ef6b194ce9b3e9abb1cfa036931f` validates the shared replay receipt before returning a duplicate acquisition. Existing command/cause/correlation and facility/plot checks remain. Persisted event shape is unchanged.
- TDD RED reproduced accepting a corrupted `resulting_stream_revisions` map. Five focused files returned `67 passed, 2 warnings`. Selection `m3-3-facility-acquisition-replay-receipts.json`: `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, A-worktree import verified. Raw outputs: RED `F:/paralls-verification/thread-a/m3-3-facility-acquisition-red-20261203-01/`; focused/frozen `F:/paralls-verification/thread-a/m3-3-facility-acquisition-verification-20261203-01/`; registered selection `F:/paralls-verification/thread-a/m3-3-facility-acquisition-selection-20261203-02/`.
- Evidence `docs/verification/m3-3-facility-acquisition-replay-receipts-20261203.md`. The code slice is independently revertible with `git revert 33e42a2ea4f7ef6b194ce9b3e9abb1cfa036931f`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned by BOUNDARIES; scope notice and continuing user authorization are in comms, without claiming bilateral ownership. M3-3 remains in progress. Integration and main unchanged.

### H-A-391 | M3-3 Public project step replay receipt validation | 2026-12-03

- Code SHA `6044f6266e4cf9263305f53762514e6e09eb8b3d` validates the complete durable receipt before returning a duplicate project-step completion. It preserves retries using a new command ID and maps invalid retries to the existing `public_project_step_idempotency_key_reused` code. Persisted event shape is unchanged.
- TDD RED reproduced acceptance of a corrupted `resulting_stream_revisions` map on the new-command-ID retry path. Public project step and upstream service tests returned `9 passed, 2 warnings`. Selection `m3-3-public-project-step-replay-receipts.json`: `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Raw output: RED `F:/paralls-verification/thread-a/m3-3-public-project-step-red-20261203-01/`; focused/frozen `F:/paralls-verification/thread-a/m3-3-public-project-step-verification-20261203-02/`; registered selection `F:/paralls-verification/thread-a/m3-3-public-project-step-selection-20261203-03/`.
- Evidence `docs/verification/m3-3-public-project-step-replay-receipts-20261203.md`. Code is independently revertible with `git revert 6044f6266e4cf9263305f53762514e6e09eb8b3d`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned by BOUNDARIES; this bounded extension uses continuing user authorization without asserting bilateral ownership. M3-3 remains in progress. Integration and main unchanged.

### H-A-392 | M3-3 Facility repair replay receipt validation | 2026-12-03

- Code SHA `12a10dc1435fc628710a2e2e2f91f29996e4b311` validates the shared durable receipt before returning a duplicate facility repair. Existing semantic event checks and `idempotency_key_reused` rejection remain intact. Persisted event shape is unchanged.
- TDD RED reproduced successful replay with a corrupted `resulting_stream_revisions` map. Focused repair/compensation, maintenance-state and construction tests returned `103 passed, 2 warnings`. Selection `m3-3-facility-repair-replay-receipts.json`: `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, A-worktree import verified. Raw outputs: RED `F:/paralls-verification/thread-a/m3-3-facility-repair-red-20261203-01/`; focused/frozen `F:/paralls-verification/thread-a/m3-3-facility-repair-verification-20261203-02/`; registered selection `F:/paralls-verification/thread-a/m3-3-facility-repair-selection-20261203-03/`.
- Evidence `docs/verification/m3-3-facility-repair-replay-receipts-20261203.md`. Code is independently revertible with `git revert 12a10dc1435fc628710a2e2e2f91f29996e4b311`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. The runtime remains unassigned in BOUNDARIES; this bounded change uses continuing Thread A authorization without claiming bilateral ownership. M3-3 remains in progress. Integration and main unchanged.

### H-A-393 | M3-3 Facility repair compensation replay receipt validation | 2026-12-03

- Code SHA `32f1e98c1a849af1de0acc0a1ee2c0bc8192a162` validates duplicate compensation receipts through `replay_duplicate` before existing semantic event checks. It binds the expected compensation event type, deterministic command and transaction IDs, and retains the existing `idempotency_key_reused` rejection. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` map returning `committed=True, duplicate_replayed`; the repaired path rejects without writes. Nine focused test files returned `160 passed, 2 warnings`. Registered selection `m3-3-facility-repair-replay-receipts.json` returned `selected=2 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Evidence `docs/verification/m3-3-facility-repair-compensation-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-facility-repair-compensation-*`.
- The code/test slice is independently revertible with `git revert 32f1e98c1a849af1de0acc0a1ee2c0bc8192a162`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope is registered in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. Integration and main were not modified.

### H-A-394 | M3-3 Bakery reinforcement replay receipt validation | 2026-12-03

- Code SHA `fede003dca541552dfa48873f059dbad5ceb156e` validates duplicate `reinforce_bakery_facility` receipts through `replay_duplicate` before its existing semantic event checks. It binds the expected transform event type and deterministic command and transaction IDs, preserving `idempotency_key_reused`. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` map returning `committed=True, duplicate_replayed`; the repaired path rejects without writes. Four focused files returned `45 passed, 2 warnings`. Registered selection `m3-3-bakery-reinforcement-replay-receipts.json` returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Evidence `docs/verification/m3-3-bakery-reinforcement-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-bakery-reinforcement-*`.
- The code/test slice is independently revertible with `git revert fede003dca541552dfa48873f059dbad5ceb156e`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope is registered in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. Integration and main were not modified.

### H-A-395 | M3-3 Construction job start replay receipt validation | 2026-12-03

- Code SHA `e1eb866f3a9c9fa69382d0171eeb3f9975962525` validates duplicate `start_construction_job` receipts through `replay_duplicate` before its existing semantic event checks. It binds the expected start event type, command ID and deterministic transaction ID, preserving `idempotency_key_reused`. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` map returning `committed=True, duplicate_replayed`; the repaired path rejects without writes. Five focused files returned `74 passed, 2 warnings`. Registered selection `m3-3-construction-job-start-replay-receipts.json` returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Evidence `docs/verification/m3-3-construction-job-start-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-construction-job-start-*`.
- The code/test slice is independently revertible with `git revert e1eb866f3a9c9fa69382d0171eeb3f9975962525`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope is registered in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. Integration and main were not modified.

### H-A-396 | M3-3 Construction job completion replay receipt validation | 2026-12-03

- Code SHA `f00e05f92faca225682e81405340a7c768867f3e` validates duplicate `complete_construction_job` receipts through `replay_duplicate` before its existing semantic event checks. It binds the expected completion event type, retry command ID and deterministic transaction ID while preserving `idempotency_key_reused`. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` map returning `committed=True, duplicate_replayed`; the repaired path rejects without writes. Five focused files returned `75 passed, 2 warnings`. Registered selection `m3-3-construction-job-complete-replay-receipts.json` returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Evidence `docs/verification/m3-3-construction-job-complete-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-construction-job-complete-*`.
- The code/test slice is independently revertible with `git revert f00e05f92faca225682e81405340a7c768867f3e`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope is registered in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. Integration and main were not modified.

### H-A-397 | M3-3 Construction job failure replay receipt validation | 2026-12-03

- Code SHA `bb9e817b74d907c518372d62808f74df7d5fe42c` validates duplicate `fail_construction_job` receipts through `replay_duplicate` before its existing failure-reason check. It binds the expected failure event type, retry command ID and deterministic transaction ID, preserving `idempotency_key_reused`. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` map returning `committed=True, duplicate_replayed`; the repaired path rejects without writes. Five focused files returned `76 passed, 2 warnings`. Registered selection `m3-3-construction-job-failure-replay-receipts.json` returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import verified. Evidence `docs/verification/m3-3-construction-job-failure-replay-receipts-20261203.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-construction-job-failure-*`.
- The code/test slice is independently revertible with `git revert bb9e817b74d907c518372d62808f74df7d5fe42c`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope is registered in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. Integration and main were not modified.

### H-A-398 | M3-3 Facility operational verification replay receipt validation | 2026-12-03

- Code SHA `1724c7736f303828bcdb228c9a36ff3d2f05e465` validates the complete duplicate receipt for `verify_facility_operationally` through `replay_duplicate`, then retains the existing command/cause/correlation/request-digest checks and `idempotency_key_reused` result. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` receipt returning `committed=True, duplicate_replayed`; the fixed path rejects it with no store snapshot change. The focused test file returned `22 passed, 2 warnings`. The registered selection returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m3-3-facility-operational-verification-replay-receipts-20261203.md`. Raw outputs: RED `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-red-20261203-01/`; focused `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-focused-20261203-01/`; selections `F:/paralls-verification/thread-a/m3-3-facility-operational-verification-selections-1724c773-20261203-01/`.
- The code slice can be independently reverted with `git revert 1724c7736f303828bcdb228c9a36ff3d2f05e465`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope was notified in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. `integration` and `main` were not modified.

### H-A-399 | M3-3 Production output certification replay receipt validation | 2026-12-03

- Code SHA `3abda0b3e0e8ffad28d16f1bcaefa699ddda2b6a` validates the complete duplicate receipt for `settle_production_output_certification` through `replay_duplicate`, then retains the family, correlation and causation checks and `idempotency_key_reused`. Persisted event shape is unchanged.
- TDD RED reproduced a corrupted `resulting_stream_revisions` receipt returning `committed=True, duplicate_replayed`; the fixed path rejects it with no store snapshot change. Six related files returned `75 passed, 6 warnings`. The registered selection returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and detached A-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m3-3-production-output-certification-replay-receipts-20261203.md`. Raw RED `F:/paralls-verification/thread-a/m3-3-production-output-certification-red-20261203-01/`; focused suite, registered selection, and frozen selections `F:/paralls-verification/thread-a/m3-3-production-output-certification-selections-3abda0b3-20261203-01/`.
- The code slice can be independently reverted with `git revert 3abda0b3e0e8ffad28d16f1bcaefa699ddda2b6a`. Full backend, Harness all, other malformed receipt fields and durable reopen were not run. `construction_production_runtime.py` remains unassigned in BOUNDARIES; scope was notified in comms under the user's continuing authorization and does not claim bilateral ownership. M3-3 remains in progress. `integration` and `main` were not modified.
### H-A-400 — M3-3 mill-flour certification replay receipt validation (2026-12-03)

- Code commit `e25679a9051b248ef4db0e8021aae2bc03844445` adds full durable receipt validation to mill-flour output certification retries. It preserves event checks, the existing `idempotency_key_reused` contract, and persisted event shape. The corrupted result revision regression was reproduced before repair and rejects without writes afterward.
- Exact-commit verification returned `76 passed, 6 warnings` across six related test files. The registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and A-worktree import were verified. Evidence: `docs/verification/m3-3-mill-flour-certification-replay-receipts-20261203.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-03/` and `...-04/`.
- P-1 scanned five credential-pattern families with zero hits. The output is `F:/paralls-verification/thread-a/m3-3-mill-flour-replay-e25679a9-20261203-04/p1-scan-final.log`.
- Full backend, Harness all, other malformed receipt fields, and durable reopen for this retry were not run. The Construction/Production runtime remains unassigned in BOUNDARIES. This is a bounded change under continuing user authorization and does not claim bilateral ownership agreement. M3-3 remains in progress.
### H-A-401 — M3-3 facility public-use replay receipt validation (2026-12-03)

- Code commit `49052663bcb47ad198684681d662c3184439ee12` adds full durable receipt validation to `enable_facility_public_use` retries. It preserves `facility_public_use_idempotency_key_reused`, existing event checks and persisted event shape. TDD RED reproduced acceptance of a corrupted result-revision map; the repaired path rejects without writes.
- Exact-commit verification returned `20 passed, 2 warnings` across three related test files. The registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and A-worktree import were verified. Evidence: `docs/verification/m3-3-facility-public-use-replay-receipts-20261203.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-facility-public-use-replay-49052663-20261203-01/` and `...-02/`.
- Full backend, Harness all, other malformed receipt fields, durable reopen, and the separate reinforced-mill public-use command remain untested. Construction/Production remains unassigned in BOUNDARIES. This bounded change is covered by continuing user authorization and does not claim bilateral ownership agreement. M3-3 remains in progress.
### H-A-402 — M3-3 reinforced-mill public-use replay receipt validation (2026-12-03)

- Code commit `a0a5e5a2eb12fe0457d7c33972b04ccad9aefaba` adds full durable receipt validation to `enable_mill_reinforced_public_use` retries. It preserves `facility_mill_reinforced_public_use_idempotency_key_reused`, existing event comparisons and persisted event shape. TDD RED reproduced acceptance of a corrupted result-revision map; the repaired path rejects without writes.
- Exact-commit verification returned `13 passed, 2 warnings` across three related test files. The registered selection returned `1/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and A-worktree import were verified. Evidence: `docs/verification/m3-3-mill-reinforced-public-use-replay-receipts-20261203.md`; raw output is under `F:/paralls-verification/thread-a/m3-3-mill-reinforced-public-use-replay-a0a5e5a2-20261203-01/` and `...-02/`.
- Full backend, Harness all, other malformed receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES. This bounded change is covered by continuing user authorization and does not claim bilateral ownership agreement. M3-3 remains in progress.
### H-A-403 | 回复 R-B-002：Pool 初始化时间输入 | 2026-12-03

- A 已提交 `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`。`PoolAuthorityService.initialize` 接受向后兼容的 `event_time: int | None = None`，校验非负严格整数，将显式时间持久化到初始化事件并加入幂等摘要。未提供时间的旧调用保留原摘要和事件形状。
- 精确提交上的 Pool 定向测试 `22 passed, 2 warnings`；新增两节点选择 `2/0/0`；冻结五组选集 `24/12/87/56/990` 均零差异。SQLite durable reopen、精确重试、同 key 不同时间拒绝和 bool 时间拒绝已覆盖。Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。证据为 `docs/verification/m2-2-pool-initialize-event-time-20261203.md`。
- B 可从 `MoraleRefoldAuthority.initialize` 将时间透传为 `PoolAuthorityService.initialize(..., event_time=...)`。此提交不包含 Morale writer、Gateway/`GameplayReadAs` 装配、session principal、authoritative tick 或 `main.py` 路由；这些仍待实现和验证。R-B-002 只解除 Pool 初始化输入阻塞，M2-2/U7 未完成。
### H-A-404 | 回复 R-B-003：Organization qualification 引用格式 | 2026-12-03

- A 已提交 `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`。资格 key 现接受 `organization:garrison:east@1` 这类由非空冒号分段组成的 Organization ID，保持空白、空段、缺失版本和重复 `@` 格式拒绝。
- 精确提交上的资格 runtime 测试 `40 passed, 2 warnings`，包含 SQLite durable reopen 后按相同引用读取 `allowed`，以及六种 malformed 引用拒绝。新增选择 `1/0/0`；冻结五组选集 `24/12/87/56/990` 均零差异。Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。证据为 `docs/verification/m2-2-organization-hierarchical-ref-20261203.md`。
- R-B-003 的 A-owned格式阻塞已解除。该项不包含 Morale writer 或正向 `GameplayReadAs` 接线。R-B-002 的 Pool 初始化时间输入由 H-A-403 解除，Morale 时间透传、session principal、authoritative clock、Gateway 和 `main.py` route 尚待实现及验证；M2-2/U7 未完成。

### H-A-405 | M2-2 Morale 首次初始化时间透传 | 2026-12-03

- Code commit `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` adds backward-compatible optional `event_time` to `MoraleRefoldAuthority.initialize`. When a casualty refold creates the Pool for the first time, it passes the persisted casualty event time through to `PoolAuthorityService.initialize`. Calls without a time retain the prior behavior.
- RED reproduced the gap as initialization `event_time=None` while the casualty adjustment had `event_time=42`. The exact-commit Morale/Pool suite returned `28 passed, 2 warnings`; `m2-2-morale-event-time` and M1-3 Pool selections returned `2/0/0` and `50/0/0`; frozen five selections returned `24/12/87/56/990`, all zero differences. Evidence is `docs/verification/m2-2-morale-init-event-time-20261203.md`.
- The three A code commits needed for B's Morale input on the current integration baseline are `d2db862ff11fe26b3cada65048e2e96d7dfc30d6` (Pool initialization timestamp API), `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b` (hierarchical Organization reference), and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` (Morale timestamp propagation). Apply `d2db862f` before `7a191ebd`; `7fa0ea22` is independent. The qualification runtime, schema, registry and P-3 integration dependencies were already delivered to integration at `cd791025`.
- These slices do not complete or verify B's positive `GameplayReadAs`, session binding, authoritative clock, production route, or checkpoint + tail reader. Full backend and Harness all were not run. M2-2/U7 remains incomplete. The commits are available on the A branch for the merge executor; this handoff does not modify integration or main.

### H-A-406 | A pushed tip full backend and failure attribution | 2026-12-04

- Exact pushed source HEAD `6a18f5ef982a92299cbdab52966d766c48611df5` full backend returned `5 failed, 11096 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in `1366.48s`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Four failures were missing optional `tokenizers`, two Godot headless type-resolution probes (`CharacterMotor` and `CharacterEmbodimentAssetRegistry`), and Population cold-ready's missing `resource_bounds`. The fifth failure was caused by inherited empty `GIT_CONFIG_VALUE_0`; isolated rerun with all inherited `GIT_CONFIG_*` variables removed returned `1 passed, 2 warnings`. Full logs are in `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-20261203-01/`; clean-environment rerun is in `F:/paralls-verification/thread-a/a-full-current-6a18f5ef-recovery-env-check-20261204-01/`.
- Evidence `docs/verification/a-full-backend-current-tip-20261204-6a18f5ef.md` records all five nodes. The full run remains failed. The four non-environment failures were not changed. Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified. M2-2/U7 and M1-5 remain incomplete. No integration or main changes.

### H-A-407 | M1-5 Process selections at current A tip | 2026-12-04

- At HEAD `891c55c532d3fb2bca254670153aadd81ca6c93b`, the Production Process @2 selection returned `selected=28 problems=0 improvements=0`; the shared temporal Process selection returned `selected=9 problems=0 improvements=0`. Python `3.12.2`, SQLite `3.43.1` and A-worktree import were verified.
- Evidence `docs/verification/m1-5-current-tip-process-selections-20261204-891c55c5.md`; raw output `F:/paralls-verification/thread-a/m1-5-current-tip-891c55c5-20261204-01/`. This revalidates the two Process slices only. It does not run every registered selection and does not close M1-5.
- M1-5 still needs an authoritative Status tick-effect input, three-family migration, production scheduler dispatch and Pool settlement integration. The current-tip full backend is separately recorded as failed in H-A-406. No integration/main changes.

### H-A-408 | M3-3 A-owned replay current-tip recheck | 2026-12-04

- 在代码 tip `6a18f5ef982a92299cbdab52966d766c48611df5`（当前文档 HEAD `69a6f4f4`）复核 Credential、Ownership/Bond、LandRight、Holdings、Pool、package migration、Organization qualification 与 Morale replay 路径。定向 11 文件返回 `144 passed, 2 warnings`，Python `3.12.2`、SQLite `3.43.1`、A-worktree import 已核验。
- AST inventory 在该范围仅发现 Ownership 市政凭证与 Morale casualty refold 两个直接 lookup，均调用 `replay_duplicate` 校验后再返回。证据 `docs/verification/m3-3-a-owned-replay-current-tip-20261204-69a6f4f4.md`，日志目录 `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261204-69a6f4f4-02/`。
- 本条是 A-owned 路径复核，不关闭 M3-3。未重跑全量登记选择集、冻结五组选集、Harness all。最近全量 backend 仍记录为失败。共同边界与未归属 runtime 未纳入修改范围。

### H-A-409 | M3-3 bounded project budget project-step replay receipt | 2026-12-04

- Code/test commit `6b6aab795c986be0a8dfaea494f9f108b9a7a25f` repairs `settle_bounded_project_budget_project_step` duplicate handling. TDD RED reproduced a forged `resulting_stream_revisions` being returned as committed; exact-commit focused suite returned `24 passed, 2 warnings`, new selection `2/0/0`, and frozen five `24/12/87/56/990` with zero differences.
- Evidence `docs/verification/m3-3-bounded-project-budget-step-replay-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-bounded-project-step-committed-6b6aab79-20261204-01/`. Revert with `git revert 6b6aab795c986be0a8dfaea494f9f108b9a7a25f`.
- Event shape and normal replay behavior remain unchanged. Full backend, all registered selections and Harness all were not run for this unit. This closes one R2 branch only; M3-3 remains incomplete. `integration` and `main` were not changed.

### H-A-410 | M3-3 facility identity upgrade replay receipt | 2026-12-04

- Code/test commit `18296cdcd5632d088e5d8abcfd50efb7ce05e2bc` adds shared persisted-receipt validation to `settle_facility_identity_upgrade` duplicate handling. TDD RED reproduced a corrupted `resulting_stream_revisions` map returning committed success; exact-commit focused tests returned `9 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-identity-upgrade-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-20261204-02/`. Revert with `git revert 18296cdcd5632d088e5d8abcfd50efb7ce05e2bc`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run for this unit. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-411 | M3-3 package facility transform replay receipt | 2026-12-04

- Code/test commit `2b1524d006888287e7aa5967825f0053c5794c5a` adds shared complete receipt validation to `transform_facility_from_package` retries. TDD RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-package-facility-transform-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-package-facility-transform-replay-20261204-01/`. Revert with `git revert 2b1524d006888287e7aa5967825f0053c5794c5a`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run for this unit. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-412 | M3-3 mill reinforcement replay receipt | 2026-12-04

- Code/test commit `1c981c30476f1c597f437662c95d45b7aad721db` adds shared complete receipt validation to `reinforce_mill_from_package` retries. TDD RED reproduced a corrupted `resulting_stream_revisions` map returning committed success; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-mill-reinforcement-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-mill-reinforcement-replay-20261204-02/`. Revert with `git revert 1c981c30476f1c597f437662c95d45b7aad721db`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-413 | M3-3 facility lifecycle transition replay receipt | 2026-12-04

- Code/test commit `27613be4a864b3bd165ef1984666ecf0be2a588a` adds shared receipt validation to facility lifecycle transition retries. TDD RED reproduced a corrupted `resulting_stream_revisions` map returning committed success; exact-commit focused tests returned `12 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-lifecycle-transition-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-facility-lifecycle-replay-20261204-02/`. Revert with `git revert 27613be4a864b3bd165ef1984666ecf0be2a588a`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-414 | M3-3 reinforced mill decommission replay receipt | 2026-12-04

- Code/test commit `f2ed3118e0de555200a50e48186eb5b728bd9fee` adds shared receipt validation to reinforced-mill decommission retries. TDD RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `15 passed, 2 warnings`.
- Registered selection returned `2/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-mill-decommission-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-mill-decommission-replay-20261204-02/`. Revert with `git revert f2ed3118e0de555200a50e48186eb5b728bd9fee`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-415 | M3-3 seasonal Ecology maintenance replay receipt | 2026-12-04

- Code/test commit `b06d44adfe9adbda01a313156a150a3a19a0c658` validates seasonal Ecology maintenance duplicate receipts using shared `replay_duplicate`. TDD RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `11 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-seasonal-maintenance-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-seasonal-maintenance-replay-20261204-02/`. Revert with `git revert b06d44adfe9adbda01a313156a150a3a19a0c658`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one M3-3 retry branch only; M3-3 remains incomplete.

### H-A-416 | M3-3 weather-front construction maintenance replay receipt | 2026-12-04

- Code/test commit `4d24908ded9cd36bf0321e022361efa02a663547` validates the single-target weather-front maintenance duplicate receipt using shared `replay_duplicate`. TDD RED reproduced corrupted `resulting_stream_revisions` returning committed success; exact-commit focused tests returned `12 passed, 2 warnings`.
- Registered selection returned `3/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, zero differences. Evidence `docs/verification/m3-3-weather-front-maintenance-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-weather-front-maintenance-replay-20261204-02/`. Revert with `git revert 4d24908ded9cd36bf0321e022361efa02a663547`.
- Full backend, all registered selections, Harness all, other malformed receipt variants and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with bounded scope notice in comms. This closes one retry branch only; M3-3 remains incomplete.

### H-A-417 | M3-3 weather-front construction fanout replay receipt | 2026-12-04

- Code/test commit `fa8089abb80b8b694522453ebba06eeffefc1e1b` applies shared `replay_duplicate` integrity validation to the two-stream fanout retry. It rejects a corrupted result revision map as `idempotency_key_reused` with zero writes, then checks both target events against the runs, obligations, visibility, causal metadata and propagation command.
- Exact-commit focused tests returned `73 passed, 2 warnings`; dedicated selection `2/0/0`; frozen five selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-weather-front-construction-fanout-replay-receipts-20261204.md`; raw outputs `F:/paralls-verification/thread-a/m3-3-weather-fanout-receipt-20261204-03/` and `...-05/`. Revert with `git revert fa8089abb80b8b694522453ebba06eeffefc1e1b`.
- Pool initialization timestamp, hierarchical Organization reference, and Morale first-write timestamp fixes are present in A commits `d2db862f`, `7fa0ea22`, and `7a191ebd`; this exact-commit focused run revalidated their relevant tests. They remain subject to merge execution before B can use them from integration. No change was made to `integration` or `main`.
- Full backend, Harness all, all registered selections, other corrupt receipt fields and durable reopen were not run. Construction/Production remains unassigned in BOUNDARIES with the bounded-scope notice in `comms/`. This closes one retry branch only; M3-3 remains incomplete.

### H-A-418 | M3-3 recipe production start replay validation order | 2026-12-04

- Code/test commit `9df65ab1434e66dc044c9c3756a94a07883e6fd6` fixes the duplicate path in `settle_recipe_production_start` so `_validated_run_replay` checks the complete receipt before any committed event ID is dereferenced. A missing event ID now returns `owner_replay_event_missing` without writes. RED reproduced the earlier escaping `KeyError`.
- Exact-commit focused tests returned `63 passed, 2 warnings`; dedicated selection `2/0/0`; frozen five selections `24/12/87/56/990`, zero differences. Evidence `docs/verification/m3-3-recipe-production-start-replay-order-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-recipe-start-replay-20261204-02/` and `...-red-01/`. Revert with `git revert 9df65ab1434e66dc044c9c3756a94a07883e6fd6`.
- Full backend, Harness all, other malformed receipt fields and complete package Process lifecycle were not run. Construction/Production remains unassigned in BOUNDARIES with the bounded-scope notice in `comms/`. M3-3 and M1-5 remain incomplete. No integration/main changes were made.

### H-A-419 | M3-3 recipe production finish malformed legacy payload replay | 2026-12-04

- Code/test commit `c5da751823e3941a75d05c3f015de87308ad5ca6` fixes `_validated_run_replay` indexing missing `facility_ref` / `run_ref` on a singleton historical transaction before `replay_duplicate` validation. RED reproduced both cases as escaping `KeyError`; repaired behavior returns `owner_replay_transaction_mismatch` with zero writes.
- Exact-commit focused suite returned `61 passed, 2 warnings`; Production Process selection `selected=28 problems=0 improvements=0`; frozen five selections `24/12/87/56/990` with zero differences. Evidence: `docs/verification/m3-3-recipe-finish-malformed-legacy-payload-20261204.md`; raw outputs are under `F:/paralls-verification/thread-a/m3-3-recipe-finish-malformed-payload-red-20261204-01/`, `...-exact-c5da7518-20261204-01/`, and `...-selections-c5da7518-20261204-01/`.
- This is a bounded replay guard in the unassigned Construction/Production runtime under continuing Thread A authorization, recorded in `comms/2026-12-04-thread-a.md`. Full backend and Harness all were not run. M3-3 remains incomplete. `integration` and `main` were not modified.

### H-A-420 | M3-3 Production Process failure malformed payload replay | 2026-12-04

- Code/test commit `b5f262ffe46c9a4d7533be771576f99899e98445` checks Process result identity fields and `run_failed.failure_reason` before event-vector reconstruction. RED reproduced an escaping `KeyError`; repaired behavior returns `owner_replay_transaction_mismatch` without writes.
- Exact-commit `test_production_process_adapter.py` and `test_process_runtime.py` returned `71 passed, 2 warnings`. Production Process selection `28/0/0`, temporal Process selection `9/0/0`, and frozen five selections `24/12/87/56/990` all had zero differences. Evidence: `docs/verification/m3-3-production-failure-malformed-payload-20261204.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-production-failure-payload-red-20261204-02/`, `...-exact-b5f262ff-20261204-01/`, and `...-selections-b5f262ff-20261204-01/`.
- This is a bounded malformed-replay fix in the A-developed Process runtime and unassigned Construction/Production runtime, with scope recorded in `comms/2026-12-04-thread-a.md`. Full backend and Harness all were not run. M3-3 and M1-5 remain incomplete. `integration` and `main` were not modified.

### H-A-422 | M2-2 B Morale input blockers reconciled on A branch | 2026-12-04

- B's R-B-002 Pool timestamp gap is fixed by `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`; Morale forwards event time through `4b2caed10e5edee433f2004cb55761eab4d56b9a` and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31`. B's R-B-003 hierarchical Organization ID gap is fixed by `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`. Each fix is included in remote A.
- Current A code tip `9051bfca2493fbdb63aed9cbae376ed8ebbafff2` combined Pool/Organization focused tests returned `62 passed, 2 warnings`. Exact-commit evidence for each correction and the current-tip rerun are in `docs/verification/m2-2-b-morale-input-blockers-current-tip-20261204.md`; raw current-tip output is `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-01/`.
- Static comparison at current `origin/integration` shows Organization qualification authority, schema, and history read already exist there, with the hierarchical-ref validation change as the remaining runtime delta. Pool and Morale runtimes do not exist there, so the final Pool timestamp commit is not a standalone integration delivery. Merge executor should take `7fa0ea22` for the Organization fix and define/test a coherent Pool/Morale dependency closure. A did not modify or push `integration`/`main`.
- B still owns positive Morale `GameplayReadAs`, selector/session/clock wiring, isolation vectors, durable reopen and checkpoint + tail reader verification. M2-2/U7 is not complete.

### H-A-421 | M3-3 Production Process start missing snapshot replay | 2026-12-04

- Code/test commit `9051bfca2493fbdb63aed9cbae376ed8ebbafff2` validates the `run_started` result's `recipe_snapshot` before constructing Process lifecycle facts. RED reproduced an escaping `KeyError`; repaired behavior returns `production_process_definition_source_missing` without writes.
- Exact-commit `test_production_process_adapter.py` and `test_process_runtime.py` returned `72 passed, 2 warnings`. Production Process and temporal Process selections `28/0/0`, `9/0/0`; frozen five selections `24/12/87/56/990` all had zero differences. Evidence: `docs/verification/m3-3-production-start-missing-snapshot-replay-20261204.md`; raw outputs under `F:/paralls-verification/thread-a/m3-3-production-start-snapshot-payload-red-20261204-01/`, `...-exact-9051bfca-20261204-01/`, and `...-selections-9051bfca-20261204-01/`.
- This is a bounded malformed-replay fix in the A-developed Process runtime and unassigned Construction/Production runtime, with scope recorded in `comms/2026-12-04-thread-a.md`. Full backend and Harness all were not run. M3-3 and M1-5 remain incomplete. `integration` and `main` were not modified.

### H-A-423 | M3-3 identity-upgrade persisted payload replay validation | 2026-12-04

- Code/test commit `1786e7b90bf96b61732b2e95d37eb71b4a0aaa71` extends `settle_facility_identity_upgrade` retries from receipt and partial-field checking to exact payload checking against the admitted transformation contract, requested revisions, current package binding, stream, and visibility. No persisted event shape changed.
- RED consistently altered the stored event and transaction `active_patch_set_revision` while preserving a valid idempotency receipt. Before repair the retry returned `duplicate_replayed`. The repaired path returns `idempotency_key_reused` and performs zero writes.
- Exact-commit focused suite returned `52 passed, 2 warnings`; dedicated selection `4/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-3-facility-identity-upgrade-replay-receipts-20261204.md`; raw output `F:/paralls-verification/thread-a/m3-3-identity-upgrade-payload-exact-1786e7b9-20261204-01/`. P-1 five-family code/test scan returned zero hits.
- Full backend, Harness all, durable reopen and all registered selections were not run. Construction/Production remains unassigned in BOUNDARIES; this is a bounded replay correction under continuing A authorization, not a boundary reassignment. M3-3 remains incomplete. `integration` and `main` were not modified.

### H-A-424 | M3-3 identity-upgrade replay after unrelated activation | 2026-12-04

- Code/test commit `e6f414d4eeaf23c7b73bc574aef8075bcfd822c9` reconstructs retry digest using the original active patch-set revision persisted with the committed event. Exact same-intent retry remains accepted after activating an unrelated package; corrupt persisted payload continues to reject without writes.
- Exact detached A commit: identity-upgrade, Pool and Organization qualification files `73 passed, 2 warnings`; dedicated selection `5/0/0`; frozen selections `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree verified.
- Evidence: `docs/verification/m3-3-facility-identity-upgrade-activation-replay-20261204.md`; raw output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-replay-compat-20261204-01/`.
- This is one bounded M3-3 replay correction. Full backend and Harness all were not run. M3-3 and Architecture v2 remain incomplete. `integration` and `main` were not modified.

### H-A-425 | M1-1 Bond current-tip and Morale input blocker recheck | 2026-12-04

- Validated A code tip `9edbbc17dad6c5a61d6d567f29f475c8fce72216` revalidated the R-B-002 Pool event-time input and R-B-003 hierarchical Organization reference alongside Ownership/Bond and Morale. The focused suite returned `165 passed, 6 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` in this A worktree. Raw output: `F:/paralls-verification/thread-a/a-continuation-20261204-052221/focused-pytest.log`.
- Bond expiry and frozen ownership/modifier/equipment/inventory/shared-replay selections returned `12/24/12/87/56/990`, each with `problems=0 improvements=0`. Evidence: `docs/verification/m1-1-bond-current-tip-20261204-9edbbc17.md`; raw selections: `F:/paralls-verification/thread-a/a-continuation-20261204-052221/`.
- P-1 scanned the staged documentation additions across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/a-continuation-20261204-052221/p1-scan.log`.
- The 2026-11-28 formal delta audit was static-only and is superseded for current behavior: new Bond writes enforce formal type-key constraints, historical extension attributes remain projectable, and cadence assembly registers `OwnershipBondExpiryConsumer`. M1-1 remains pending gate review. Full backend and Harness all were not run at this tip.
- R-B-002/R-B-003 fixes remain on A and are absent from `integration`; no `integration` or `main` ref was changed. Organization reference fix `7fa0ea22` is independently transferable. Pool/Morale needs a coherent dependency closure, not the timestamp commit alone. B still owns positive Morale `GameplayReadAs` and checkpoint + tail reader verification. M2-2/U7 remains incomplete.

### H-A-426 | Current-tip full backend and temporary-path triage | 2026-12-04

- Full backend at source-equivalent tip `9edbbc17` (test run at docs-only commit `ee29275d`) returned `4 failed, 11,113 passed, 2 skipped, 2 xfailed, 228 warnings`, exit 1 in `1372.16s`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified. Evidence: `docs/verification/full-backend-current-tip-20261204-ee29275d.md`; raw effective output: `F:/paralls-verification/thread-a/a-full-current-9edbbc17-shorttemp-20261204-02/full.log`.
- The failures were the missing local `tokenizers` package, Godot's unresolved `CharacterMotor` and `CharacterEmbodimentAssetRegistry` parser probes, and `test_cold_ready`'s resource bound. The latter reproduced under a short F: temp root with rows `394→458`, decode calls `359→423`, payload bytes `277675→341038`, ratio `1.228` against `1.1`. The four failures do not identify a Bond/Ownership/Pool/Organization/Morale regression; the Population cold-ready condition remains a failing whole-backend check.
- The initial full attempt used a long temporary root and had fourteen additional nested-evidence `FileNotFoundError`s. Those same fourteen nodes passed under a short F: temp root, after which full backend was repeated with the short root. Raw diagnostic logs are under `F:/paralls-verification/thread-a/a-full-current-9edbbc17-20261204-01/`; short-root triage and effective full logs are under `F:/paralls-verification/thread-a/a-full-current-9edbbc17-shorttemp-20261204-02/`.
- P-1 staged-addition scan across five credential-pattern families returned zero hits. Raw output: `F:/paralls-verification/thread-a/a-full-current-9edbbc17-shorttemp-20261204-02/p1-scan.log`.
- This full backend result failed. Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run. `integration` and `main` were not modified. The A branch remains pushed at `ee29275d` before these documentation updates.

### H-A-427 | M3-1 OwnerCommitBuilder current-tip revalidation | 2026-12-04

- Source-equivalent code tip `9edbbc17` at A docs commit `a6aaee54` revalidated the shared builder plus Ownership, Credential, Holdings, and Pool consumers: `66 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw focused output is `F:/paralls-verification/thread-a/m3-1-current-tip-a6aaee54-20261204-01/focused.log`.
- The five frozen selections returned `24/12/87/56/990`, each zero problems and improvements. All 129 `docs/verification/selection/*.json` manifests, 801 selection occurrences, also returned zero problems and improvements. Raw outputs are under `F:/paralls-verification/thread-a/m3-1-current-tip-a6aaee54-20261204-01/`.
- P-1 staged-addition scan across five credential-pattern families returned zero hits. Raw output: `F:/paralls-verification/thread-a/m3-1-current-tip-a6aaee54-20261204-01/p1-scan.log`.
- Equivalent-code full backend returned `4 failed, 11,113 passed, 2 skipped, 2 xfailed`, exit 1. The four failures are the missing local `tokenizers` package, two Godot parser probes, and cold-ready resource bounds. Details are in `docs/verification/full-backend-current-tip-20261204-ee29275d.md`. M3-1 remains pending gate review; Harness all, production Gate, deployment, live Unreal transport, complete siege, and remaining G5 criteria were not verified.

### H-A-428 | M1-3 Pool current-tip selection revalidation | 2026-12-04

- At A code HEAD `a526136fe9a24bfc4e535a01a3d2b0835eb78465`, the registered Pool selection returned `50 passed, 6 warnings`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence `docs/verification/m1-3-pool-current-tip-20261204-a526136f.md`; raw output `F:/paralls-verification/thread-a/m1-3-pool-current-tip-a526136f-20261204-01/`.
- Full backend, Harness all, production temporal scheduler, subject-facing Morale/Pool reader, deploy configuration, and complete M1-3 U1–U11 remain unverified or incomplete. M1-3 and Architecture v2 are not complete.

### H-A-429 | M1-5 temporal Process tick identity consistency | 2026-12-04

- Commit `d81a339c980337e360b4d7cc804177dfdd9a5604` rejects `ScheduledWork` when the integer tick in `work_ref` differs from `due_time.step_index`. The RED test demonstrated the prior selector accepted a mismatched candidate. Focused Process/Status/Ecology suite returned `82 passed, 2 warnings`.
- Registered temporal Process selection returned `10/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Exact-commit full backend returned `4 failed, 11,114 passed, 2 skipped, 2 xfailed`, exit 1. The four failures are missing `tokenizers`, two Godot parser probes and Population cold-ready resource bounds, matching prior failure classes. Full log and environment are under `F:/paralls-verification/thread-a/m1-5-process-tick-identity-full-d81a339c-20261204-01/`.
- The full-run pytest basetemp `F:/m5d81-01/pytest` is owned by this run. Cleanup was rejected by the execution environment, so it remains on F:. The detached verification worktree was removed.
- This closes only the shared selector identity consistency case. Scheduler/clock authority, production adapters and dispatch, Pool receipt-driven progress, three Process families, Harness all, production Gate values, deployment and complete siege remain open. M1-5 and Architecture v2 are incomplete.

### H-A-430 | M2-2 B Morale interface blockers current-tip recheck | 2026-12-04

- Fresh test run at A tip `1c0d2d5e`: `test_pool_runtime.py`, `test_morale_refold_runtime.py`, and `test_organization_qualification_runtime.py` returned `68 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Raw output: `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-03/`.
- R-B-002 is implemented by `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`, with Morale time forwarding in `4b2caed10e5edee433f2004cb55761eab4d56b9a` and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31`. R-B-003 is implemented by `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`; its exact-commit suite covers durable reopen/read of `organization:garrison:east@1` and malformed-reference rejection.
- Against the observed `origin/integration`, `7fa0ea22` is the narrow Organization change. Pool and Morale runtimes are absent there, so the three R-B-002 fix commits do not by themselves form a usable integration dependency closure. The merge executor must select the needed Pool/Morale foundation or B must verify on a branch that already contains it. A did not change `integration` or `main`.
- This run verifies A only and did not fetch B's latest remote tip. B still owns the positive Morale `GameplayReadAs` reader and checkpoint + tail reader verification. M2-2/U7 remains incomplete.

### M2-2 B blocker and integration baseline recheck | 2026-12-04

- `origin/integration` was fetched at `cd79102589670d64ac8d8b342dd91673c4d710e3`. The Organization qualification delivery is already present through `f3c59c8a`, `a1e835d9`, `ee5eef2b`, and `95b649f7`; these are the integration-mapped commits from H-A-375. B's statement that the qualification delivery remains only on A is stale against this fetched ref. A B worktree based earlier than this SHA may need a baseline refresh.
- The only R-B-003 delta against this integration tip is `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`. It cherry-picked cleanly in a detached integration worktree, where the qualification suite returned `40 passed, 2 warnings`. Tested cherry-pick SHA `9761ce2f836c134dd838a60f94ba70a301b10d4b`; raw output `F:/paralls-verification/thread-a/orgqual-int-verify-20261204-01/`.
- A current code tip recheck of Pool and Organization qualification returned `62 passed, 2 warnings`. The A-side R-B-002 fix is `d2db862f`, with Morale forwarding in `4b2caed1` and `7a191ebd`. Current integration does not contain `pool_runtime.py` or `morale_refold_runtime.py`, so these commits need a coherent dependency closure before B can use them from a shared baseline.
- Evidence is `docs/verification/m2-2-b-morale-blockers-integration-current-20261204.md`. No integration or main ref was changed. B still owns the positive Morale reader and its end-to-end verification. M2-2/U7 remains incomplete.
- P-1 staged-addition scan returned zero hits across five credential-pattern families; raw output `F:/paralls-verification/thread-a/m2-2-b-morale-blockers-integration-current-20261204/p1-scan.log`.

### H-A-431 | M1-5 checkpoint consistency and B interface blocker status | 2026-12-04

- Code commit `0c865a2934862510cd6002ef38a6ca933075d281` rejects invalid restored Process checkpoint tick histories. Test/selection commit `ebaedfd4972b98fa4de333a94708cd19dcd68547` separates the mixed-schedule-history regression from legacy completed steps carrying `next_tick`. Parent `ee9a2453` reproduced acceptance; current A focused tests returned `117 passed, 2 warnings`, and Process selection returned `12/0/0`. Evidence: `docs/verification/m1-5-checkpoint-schedule-consistency-20261204.md`.
- The full backend result at `0c865a29` was `5 failed, 11114 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Known categories and raw output are recorded in the evidence file. M1-5 remains incomplete.
- B's R-B-002 and R-B-003 are already fixed on A by Pool `event_time` commit `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`, Morale forwarding commits `4b2caed10e5edee433f2004cb55761eab4d56b9a` and `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31`, and Organization reference commit `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`. The current focused run includes Pool persistence/idempotency, Morale time propagation, durable garrison-reference reopen, and malformed-reference rejection.
- These fixes are available on A's branch. At the latest fetched check, `origin/integration` was `cd79102589670d64ac8d8b342dd91673c4d710e3`; it contains the Organization qualification contract but not the Pool/Morale runtime dependency closure for R-B-002. No integration/main ref was changed. B's positive Morale reader and checkpoint + tail replay validation remain its implementation work. No further Organization or Pool input is required from the project owner for these two reported interface issues.

### H-A-432 | M1-5 Production projector receipt source validation | 2026-12-04

- Commit `df69251738f516d199f2ce9c3ee1977daa22fbb6` rejects Process lifecycle observations that match a legacy run without a committed `recipe_production@2` source. RED failed before the code change; exact-commit focused tests returned `118 passed, 2 warnings`.
- Registered Process, checkpoint and temporal selections returned `29/0/0`, `37/0/0`, and `12/0/0`. The frozen five selections returned `24/12/87/56/990`, all zero problems and improvements. The shared-replay rerun used a fresh F: basetemp after the first comparison encountered file-lock cleanup errors.
- Full backend returned `4 failed, 11117 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. All four failing nodes were reproduced at parent `e5aaf5d5` in the correctly rooted detached worktree. One earlier parent comparison collected tests from A while importing the parent and was excluded; both logs are retained with their status in the evidence file.
- Evidence `docs/verification/m1-5-projector-receipt-validation-20261204.md`; raw results are under `F:/paralls-verification/thread-a/m1-5-projector-receipt-*20261204*` and `F:/paralls-verification/thread-a/m1-5-projector-parent-check-20261204-02/`. M1-5 remains in progress. Production Gate values remain unconfigured. No integration or main ref was changed.

### H-A-433 | B Morale interface fixes and integration dependency audit | 2026-12-04

- At A code tip `9925cd325c7724cdebbff831931a541d8dd9f003`, the R-B-002/R-B-003 focused tests returned `68 passed, 2 warnings` under Python `3.12.2`; `app.__file__` resolved inside the A worktree. A documentation-only follow-up is committed as `7fc783bd54f834a1d9c42ee8daa75387bbf44237`. Evidence is `docs/verification/m2-2-b-morale-input-blockers-current-tip-9925cd32-rerun-20261204.md`; raw output is `F:/paralls-verification/thread-a/m2-2-b-blocker-current-tip-20261204-02/`.
- R-B-002 is covered by Pool initialization event-time support `d2db862f`, Morale forwarding `4b2caed1` and `7a191ebd`. R-B-003 is covered by hierarchical Organization-reference validation `7fa0ea22`. These are verified on A, not on `integration`.
- At the freshly observed `origin/integration` `cd79102589670d64ac8d8b342dd91673c4d710e3`, `backend/app/gameplay/pool_runtime.py` and `morale_refold_runtime.py` are absent, and `owner_runtime_base.py` does not define `OwnerCommitBuilder`, which the Pool runtime imports. A detached integration-tree cherry-pick of the historical OwnerCommitBuilder commit also encountered shared-file and historical documentation conflicts and was aborted; no integration ref was changed. This establishes that the Pool time fix alone is not a usable dependency closure. The merge executor must construct and test a scoped code-path closure for the Pool/Morale foundations and required registration before B can verify its positive reader on a common baseline.
- `git ls-remote --heads origin 'thread-b/*'` showed no newer Morale reader branch than `thread-b/m2-2-morale-read-20261129` at `8e83b7c6`. B still owns the positive `GameplayReadAs` reader and checkpoint + tail reader validation. Production Gate values remain unconfigured. No integration/main ref was modified.

### H-A-434 | Current A tip all registered selections | 2026-12-04

- At documentation HEAD `d659781fb15e3c006abb9b15e9b0ee13ec6faaf3` (latest application code commit `df69251738f516d199f2ce9c3ee1977daa22fbb6`), all 129 registered selection manifests completed. The 805 selected-node occurrences returned `problems=0 improvements=0`; 132 batch result files were retained. Python `3.12.2`, SQLite `3.43.1`, A-worktree import, stable HEAD and unchanged application source hashes were verified.
- Evidence: `docs/verification/a-current-tip-all-registered-selections-20261204-d659781f.md`; raw output: `F:/pv/ta/sel-20261204-01/`.
- The latest equivalent-code full backend result remains `4 failed, 11117 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, recorded in `docs/verification/m1-5-projector-receipt-validation-20261204.md`. This sweep does not replace the failed full backend gate or Harness all. M1-5, M2-2/U7 and Architecture v2 remain incomplete.

### H-A-435 | Recipe production failure retry tick identity | 2026-12-04

- Code/test/selection commit `661f2bbf` compares retry `tick` with persisted `run_failed@1.failed_tick`. Before the fix, changed-tick retries returned `duplicate_replayed`; after the fix they return `recipe_production_failure_idempotency_reused` with no writes. Exact-commit focused tests returned `120 passed, 2 warnings`; registered Production Process selection `30/0/0`; frozen five `24/12/87/56/990`, all zero differences.
- Full backend returned `5 failed, 11116 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. A single Population recovery measurement node failed because the inherited shell carried malformed Git config variables, then passed in isolation after those variables were cleared. Four other full-run failures remain as observed: missing `tokenizers`, Godot task45 and task8 parser probes, and Population cold-ready resource bounds. The full suite was not rerun after correcting the environment. Full and clean-environment focused raw outputs are listed in `docs/verification/m3-3-recipe-production-failure-retry-tick-20261204.md`.
- B's R-B-002/R-B-003 fixes are implemented and reverified on A (`120`-test combined run includes Pool, Morale and qualification suites). A fresh fetch still resolves `origin/integration` to `cd79102589670d64ac8d8b342dd91673c4d710e3`: the Organization qualification authority is present there, while the hierarchical-reference fix `7fa0ea22` is absent. `pool_runtime.py` and `morale_refold_runtime.py` are absent, and the integrated `owner_runtime_base.py` lacks `OwnerCommitBuilder`, so the Pool/Morale dependency closure is still required before B can use R-B-002 on that baseline. No integration or main ref was changed. Production Gate values remain unconfigured. This closes one bounded retry case only; M3-3, M1-5, M2-2/U7 and Architecture v2 remain incomplete.
- Evidence: `docs/verification/m3-3-recipe-production-failure-retry-tick-20261204.md`; raw outputs: `F:/paralls-verification/thread-a/m3-3-recipe-failure-tick-*20261204-01/`.

### H-A-436 | R-B-002 / R-B-003 交付与 Morale 正向读取探针 | 2026-12-04

- R-B-003 独立交付 `9761ce2f836c134dd838a60f94ba70a301b10d4b`，已推 `origin/thread-a/organization-qualification-ref-20261204`。父提交为当前 `integration-2026-12-03` 的 `cd79102589670d64ac8d8b342dd91673c4d710e3`。两条路径，资格测试 `40 passed, 2 warnings`。合并执行者可单独处理此提交。
- R-B-002 的 A 修复与 B 本机 reader `e2e79a32` 在 A `0c448e32` 上组合验证，隔离 SHA `9cbacbce7bb8bbc8019b64d772fa03db08f6c8b6`，`72 passed, 2 warnings`。生产写入接口持久化初始化时间，真实资格写入后，SQLite 重开可在有效时点读到士气 100。变更时间的同键重试拒绝且零写入。B 可用 A 基线继续 reader 验证。共同基线仍需单独交付 Pool/Morale 与共享底座。
- 证据见 [组合验证](../verification/m2-2-morale-reader-dependencies-20261204.md)。B 仍负责跨阵营、真实伤亡后的正向读取与 checkpoint + tail reader，M2-2/U7 待验证。

### H-A-437 | Pool 时间底座独立交付 | 2026-12-04

- Pool/OwnerCommitBuilder、生产 EventSchema/P-3 与初始化时间的独立交付为 `9b7999289b4474f81d5802e134efd62f1803842a`，远端 `origin/thread-a/pool-reader-foundation-20261204`，直接基于 `cd79102589670d64ac8d8b342dd91673c4d710e3`。定向 `58 passed, 2 warnings`，冻结五组 `24/12/87/56/990` 各为 `problems=0 improvements=0`。原始日志 `F:/paralls-verification/thread-a/pool-integration-foundation-20261204-02/`。
- 交付有六个路径。共享 helper 增加 Pool 显式启用的回执校验，首次拼装中未开启校验导致损坏回执测试失败。最终提交已复验该用例。测试命令使用 Python 3.12.2、SQLite 3.43.1、隔离检出 backend，下列文件由 pytest 运行：`test_pool_runtime.py`、`test_owner_commit_builder.py`、`test_organization_qualification_runtime.py`。
- 单片待合并执行者门禁。Morale runtime、Organization roster、Resolver 和 GameplayReadAs 仍待独立拼装。本片全量与 Harness all 未运行。

### H-A-438 | Morale 守军名单与 refold runtime 独立交付 | 2026-12-04

- 远端 `origin/thread-a/morale-runtime-delivery-20261204` 基于 `cd79102589670d64ac8d8b342dd91673c4d710e3`。按顺序交付 `9b7999289b4474f81d5802e134efd62f1803842a`（Pool）、`6836bf64a104ad14379d7649640973be2f56f891`（与独立修复 9761ce2f 内容相同，择一取用）、`6ec8a28a903a297b45c567a5112790389c62a7c8`（Organization 守军历史名单）、`ff071185d205a04c5fc695879d0e6d23f43e8561`（Morale refold）。共十二个路径。名单按伤亡事件 global sequence 查找，以 Organization 提交的 lifecycle 和 stream revision 为依据。
- 在上述 tip 使用 Python 3.12.2、SQLite 3.43.1 及隔离 checkout 的 backend。pytest 跑 Morale、Organization roster、Organization qualification、Pool 和 OwnerCommitBuilder 五个测试文件，`80 passed, 2 warnings`。冻结 ownership `24/0/0` 和 shared-replay `990/0/0`（selected/problems/improvements）。原始输出 `F:/paralls-verification/thread-a/morale-runtime-delivery-20261204-02/`。
- 本批覆盖 runtime、伤亡重算及持久重开。Morale Resolver/规则包、Information-backed GameplayReadAs、checkpoint + tail reader、全量和 Harness all 仍待验证。由合并执行者处理共同基线。

### H-A-439 | Morale 历史读取联测与 EventSchema 缺口 | 2026-12-04

- A `0c448e32` 与 B 本机 `e2e79a32` 的隔离组合 `9cbacbce7bb8bbc8019b64d772fa03db08f6c8b6` 已运行正向探针。使用测试夹具提交四名守军的 Organization/LifeState 事件，使用 Morale 初始化和伤亡重算入口、Organization 资格签发与撤销入口写入。SQLite 重开后，tick 41 读到 100（Pool rev 1，事件 tick 5），tick 42 和 49 读到 75（rev 2，事件 tick 42）。tick 9、撤销生效的 tick 50、以及仅持有其他阵营资格的主体均无事实。读取前后快照相等。
- Python 3.12.2、SQLite 3.43.1，已核验隔离检出的 app 路径。运行脚本、SHA 与原始输出在 `F:/paralls-verification/thread-a/morale-historical-read-20261204-02/`。首轮仅用 Stormnight factory 时，守军名单 fixture 的首条 append 被拒绝。复验显式调用已有 `register_organization_government_social_platform_event_schemas`，仓库代码未改。
- 静态核对显示，Stormnight factory 未调用该注册函数。读方 `organization_garrison_roster_at` 依赖 `gameplay.organization.membership_delegation_recorded@1`。共同基线也缺 `FactTypeRegistry.fact_types_for_event`、Information runtime 和 GameplayReadAs。后续交付须覆盖名单写入采用的 registry，以及上述读取依赖。此探针未覆盖生产路由、checkpoint + tail reader 或全量。

### H-A-440 | Stormnight 名单事件 schema | 2026-12-04

- Stormnight 的严格 factory 复用 Organization 名单事件现有 EventSchema。Morale 独立交付新增 `4cd88e5239d1394dbf4613a4262b4c06f9edd9d9`，已推 `origin/thread-a/morale-runtime-delivery-20261204`。原始日志位于 `F:/paralls-verification/thread-a/morale-roster-schema-20261204-01/` 与 `F:/paralls-verification/thread-a/morale-roster-schema-20261204-03/`。
- 基线 f071185 的新增回归用例在 append 的 event_schema 阶段失败。交付 SHA 的定向测试返回 90 passed、3 warnings。回归用例使用 Organization Owner 事件夹具验证严格 schema 下持久提交与 SQLite 重开，并比对领域 bundle 中已有的事件类型、版本和摘要。
- 本批仅验证 Stormnight factory 与存储，未运行本提交的冻结选集、全量或 Harness all。生产名单命令的 Gateway 装配和共同基线 GameplayReadAs 仍待验证。

### H-A-441 | Information 读取依赖子片 | 2026-12-04

- Information runtime、report/knowledge EventSchema 和 Social Delivery schema 已随 `22d86cd49df8cf32136b73923d5d39c517316a40` 推送到 `origin/thread-a/morale-read-dependencies-20261204`，直接父提交为 Morale 名单 schema 交付 `4cd88e52`。
- Python 3.12.2、SQLite 3.43.1，核验隔离 worktree 的 app 路径。定向测试 Information、P5 Social Delivery、Morale refold、Organization qualification 和图 FactType 共 102 passed、2 warnings。原始输出在 F:/paralls-verification/thread-a/information-reader-deps-20261204-02/。
- 本子片验证领域读写与身份隔离。共同基线的 GameplayReadAs、FactType 事件映射和 pack 加载仍需组合验证。原 A 分支的 GameplayReadAs 规则包联测留在后续读取层，Information checkpoint + tail、冻结选集与全量未在本提交运行。共同基线由合并执行者推进。

### H-A-442 | Information 共享读取入口与 FactType 兼容 | 2026-12-04

- Information 的规则包装载、FactType 事件映射与 GameplayReadAs 由 `d948b52887b31b5e00baf2ab8e0c87aaceacfcfe` 交付，应用时需同时取后续兼容修复 `1263ac17aa13e4b1d28d09db65b6344a303cef66`。远端为 `origin/thread-a/morale-read-dependencies-20261204`，直接承接 H-A-441 的 `22d86cd4`。
- 首次 shared-replay 有四项旧 Credential 回归，直接调用 FactTypeRegistry.compile 时没有 identity 字段。修复保留这些直接调用，规则包仍要求显式 identity。修复后的精确提交在 Python 3.12.2、SQLite 3.43.1 和隔离 worktree 导入下，定向 139 passed、2 warnings。冻结 ownership 24/0/0、shared-replay 990/0/0（selected/problems/improvements）。原始输出在 F:/paralls-verification/thread-a/morale-rule-pack-20261204-02/ 与 F:/paralls-verification/thread-a/morale-rule-pack-20261204-04/。
- 定向联测使用实际 Information 包和领域运行时，覆盖 report/knowledge FactType 映射、收件人读取和可见性拒绝。Morale 包与 B reader 的共同基线组合、checkpoint + tail、全量和 Harness all 仍待验证。

### H-A-443 | Morale 规则包与 B reader 组合验证 | 2026-12-04

- A 交付提交 `57f18e7ca89b7cdd182ac767449fb3c137312a13` 已推至 `origin/thread-a/morale-read-dependencies-20261204`。它增加原版 Morale/Presence 1.0.2 包、Facility 父包和两包所需的 Facility 与 Place EventSchema 注册。此前组合在包加载阶段拒绝 latch 与 passability 的 EventSchema 引用。
- B 可将自己的 `e2e79a32b46fef5b5c1932be63a56ba4fec889c9` 应用到该提交。隔离组合 SHA `6c59c0daa8d512979cd9583d8545d66cd8f9a89b` 下，109 项定向通过，2 warnings。F 盘探针复用了 A 的 Resolver 函数和真实规则包，通过独立装配代替 B 测试对生产 siege 模块的导入。SQLite 重开后的历史正向读取为 tick 41 的 100 和 tick 42 的 75。未生效、撤销和其他阵营均无事实，读取零写入。默认 Stormnight factory 即可提交名单夹具。
- Python 3.12.2、SQLite 3.43.1，app 导入来自隔离检出。原始日志和探针位于 `F:/paralls-verification/thread-a/morale-pack-combo-20261204-02/`。B reader、生产 siege/Gateway 装配、checkpoint + tail、最终提交冻结选集和全量仍待各自门禁。

### H-A-444 | Morale 交付基线冻结验证 | 2026-12-04

- 在远端交付 SHA `57f18e7ca89b7cdd182ac767449fb3c137312a13`，Python 3.12.2、SQLite 3.43.1、app 导入来自隔离 worktree，通过 compare_selection.py 串行验证 ownership、modifier、equipment、inventory、shared-replay。实际 selected 为 24、12、87、56、990，每组 problems=0、improvements=0，退出码均为 0。原始日志 F:/paralls-verification/thread-a/morale-pack-frozen-57f18e7c-20261204-01/。
- P-3 探针检查 13 个本批使用的 Pool、Information、名单、Facility machine 与 Place 事件。Stormnight factory 均接受版本 1，图 FactType 注册表均能解析事件并得到域。首轮探针误用了 require 的返回值，第二轮把事件字符串直接传给 domain_for。最终探针按实际 API 调用，输出在 p3-verified.log。
- 基线 cd791025 至交付 tip 的九笔提交可按 git log --reverse cd791025..57f18e7c 核对，共 54 个路径。Organization 层级引用修复 6836bf64 与独立交付 9761ce2f 选其一。109 项组合测试仍对应 H-A-443 的 B 隔离 SHA。全部登记单元选集、全量、Harness all、生产装配及 checkpoint + tail 待验证。

### H-A-445 | Morale 交付登记选集与 LifeState 兼容 | 2026-12-04

- 交付 `5872b12b29d2c005e571fa4acaf9ccdf28c718f0` 已推至 `origin/thread-a/morale-read-dependencies-20261204`。登记选集在前一提交复现 LifeState 12/1/0，修复后 LifeState 12/0/0、Organization qualification 33/0/0。这是该交付树内的全部两份登记选集。定向 60 passed、2 warnings。原始日志位于 `F:/paralls-verification/thread-a/morale-registered-5872b12b-20261204-01/`。
- 规则包校验器兼容旧版 `life_state@1.0.0` 的 `fact:character:*:lifestate` 缺少 schema 引用。显式引用仍经现有 schema 校验，包内容保持原版本。首次失败原始输出位于 `F:/paralls-verification/thread-a/morale-registered-57f18e7c-20261204-01/`。
- H-A-444 的冻结五组证据对应父提交。修复提交的冻结五组、全量、生产装配与 checkpoint + tail 待验证。

### H-A-446 | Morale 交付冻结复验与后端全量 | 2026-12-04

- 验证交付 SHA `5872b12b29d2c005e571fa4acaf9ccdf28c718f0`。Python 3.12.2、SQLite 3.43.1，app 导入来自隔离检出。冻结五组 ownership/modifier/equipment/inventory/shared-replay 为 24/12/87/56/990，均 problems=0、improvements=0，退出 0。此前两份登记选集结果见 H-A-445。
- 从检出根执行 python -m pytest -q -p no:cacheprovider --basetemp <run>/full-tmp backend/tests。结果 10 failed、10525 passed、2 skipped、2 xfailed、227 warnings，耗时 1359.79s，退出 1。日志在 `F:/paralls-verification/thread-a/morale-gate-5872b12b-20261204-01/`。
- 七个嵌套 Harness 用例在长临时路径下无法写报告，改用 F 盘短路径复跑得到 7 passed、33 deselected、2 warnings，日志在 `F:/pv/ta/m5872path/`。其余三个失败为缺少 tokenizers 和两个 Godot 解析探针。用精确 integration 基线 cd791025 复跑，三项同样失败，日志在 `F:/pv/ta/m5872parent/`。短路径下尚未重跑整个套件。
- Harness all、生产装配和 Morale checkpoint + tail 尚待验证。共同基线由合并执行者推进。

### H-A-447 | Morale 交付短路径完整后端复验 | 2026-12-04

- 交付 SHA `5872b12b29d2c005e571fa4acaf9ccdf28c718f0`，从隔离 worktree 根执行 `python -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/m5872full/tmp backend/tests`。Python 3.12.2、SQLite 3.43.1，app 导入来自隔离检出，TEMP/TMP/TMPDIR 指向 `F:/pv/ta/m5872full`。
- 全量结果 3 failed、10532 passed、2 skipped、2 xfailed、227 warnings，1330.44 秒，退出 1。H-A-446 中七项长路径失败在这次完整运行中消失。剩余三项来自缺少 tokenizers 与 Godot task45/task8 解析，均在精确 integration 基线 cd791025 的定向复验中失败。
- 原始输出 `F:/pv/ta/m5872full/full.log`，环境和退出码见同目录。冻结五组与两份登记选集见 H-A-445/H-A-446。Harness all、生产装配、Morale checkpoint + tail 待验证，由合并执行者推进共同基线。

### H-A-448 | Morale 定向联测与持久检查点尾放 | 2026-12-04

- 远端共同基线为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。Organization qualification authority 与事件注册已在该基线。R-B-003 单独取 `9761ce2f836c134dd838a60f94ba70a301b10d4b` 即可；合并执行者若采用 Morale 依赖闭包 `cd791025..5872b12b`，其中已有等价的 `6836bf64`。R-B-002 Pool 底座可单独取 `9b7999289b4474f81d5802e134efd62f1803842a`，完整 Morale reader 还需要后续闭包。远端交付 tip 为 `5872b12b29d2c005e571fa4acaf9ccdf28c718f0`，由合并执行者处理。
- 在交付 tip 隔离应用 B 本机 reader `e2e79a32b46fef5b5c1932be63a56ba4fec889c9`，组合 SHA `844e72b13cc707d8d5462e12e812fa96921a1ca6`。定向 `72 passed, 2 warnings`。探针通过严格 Stormnight EventSchema 提交真实 Pool 初始化、名单与资格，在 SQLite 中保存 11 事件检查点，再提交死亡、士气调减和撤销三条尾部事件。重开后，14 事件全量回放与检查点尾放的状态、revision vector、应用事件 ID、末序号及投影哈希一致。历史读取在 tick 41/42 为 100/75，tick 50 撤销后无结果，其他阵营无结果，读操作零写入。
- 隔离夹具仅替换 B 测试对生产守城装配的导入，使用真实规则包与等价 Resolver。B reader 的 `projection_at` 当前从事件流读历史。证据覆盖持久检查点尾放等价与重开后的历史读，生产入口的 session/clock、完整 U7、Presence 来源及时间合同仍待各自验收。验证记录见 [组合证据](../verification/m2-2-morale-checkpoint-tail-20261204.md)，远端共同基线仍待合并执行者推进。

### H-A-449 | Presence 历史来源的持久恢复验证 | 2026-12-04

- A 测试提交 `386bdd8700b06d73598c441285848b43718a17e2` 扩展现有已登记节点。生产守城 runtime 配合测试输入写入 tick 700 的 Facility breach。没有独立评估时，Place 保持 unknown。评估于 701 持久化，SQLite 重开在模拟 tick 900 恢复 Place 状态，事件仍取 701，且保留 impact、评估来源 ID 和 integrity breach revision。
- 检查点后的评估与 Place 两条事件经尾放后，状态、来源 revision、应用事件 ID 和投影哈希与全量回放一致。恢复重试回放原提交，快照无变化。两窗口的最小复跑向量见 [来源与时间合同](../verification/m2-2-facility-presence-source-contract-20261201.md#9-已验证的分层破口时点与持久恢复)。
- B 可在 A 的现有 runtime 上使用这份输入证据，主体 as-of reader、角色/阵营资格和生产 session/clock 的组合由 B 验收。此测试提交使用 A 上既存的 Facility 与 Presence 实现，尚未在 integration 上验证独立应用，M2-2/U7 保持开放。生产 Gate 参数、实时 Unreal 与完整守城未验证。

- 精确测试提交定向 92 passed、6 warnings；Facility/Presence 与 layered execution 登记选集为 112/0/0、29/0/0，冻结 shared-replay 为 990/0/0。原始输出位于 F:/paralls-verification/thread-a/presence-recovery-checkpoint-20261204-02/。

### H-A-450 | M1-5 Process 从已提交的 next_tick 恢复调度 | 2026-12-04

- 提交 `76a81735d916cdd4bd789817f6782d8b3fc57d7f`。共享选择器在 Process 已记录下一 tick 时，只放行该到期候选。缺少该候选或时序步骤已提交空 successor 时，返回空。旧版候选预算路径继续有效。
- RED 三项均复现选中已完成或未获准的 tick。精确提交定向 136 passed、2 warnings，登记 temporal 选集 15/0/0。见 [验证证据](../verification/m1-5-process-committed-next-tick-20261204.md)。
- U4 局部验证。当前生产代码只有选择器定义，领域 scheduler 和 Pool 正式调用尚未接入。Production 的版本化 @2 writer 已存在；Status 仍需域负责人提供正式 Pool 目标、数量、cadence 和退出条件。Ecology 候选仍需负责人确认登记 Owner，M1-5 保持进行中。

- 冻结五组 24/12/87/56/990 均零差异。代码提交 76a81735 的全量结束，4 failed、11120 passed、2 skipped、2 xfailed、227 warnings，退出 1，源码树一致。四个失败节点与 d81a339c 全量一致，见证据与原始日志 F:/pv/ta/proc76full01/full.log。全部 129 份登记选集、809 次节点执行均零差异，F:/pv/ta/proc76-reg01/。Harness all 待运行。

### H-A-451 | M1-5 Production @2 Frost 终态缺口 | 2026-12-04

- 在 A `a9f14bbd` 使用既有 Ecology 源和 Production 命令复现。两条 Frost 完成路径都允许结束已迁移的 @2 运行，只提交 `run_finished`，精确重试也回放该单事件。随后 `rebuild_production_processes` 返回 `owner_replay_transaction_mismatch`。
- 依 AUTONOMY §二/四，需对领域 writer 与已持久异常终态的处置登记裁定。建议用 Production @2 已有原子追加和重试校验，保留 Frost 的 outbox 与 revision pin，@1 的单事件回执继续可读。共享 semantic writer 是否也可触达 @2 尚未核实，维持独立边界。证据见 [Frost 终态缺口](../verification/m1-5-production-frost-terminal-20261204.md)，原始探针 `F:/pv/ta/prod-frost-src01/`。该子项阻塞，M1-5 继续进行。

### H-A-452 | M1-5 Semantic 终态路径同样可触达 Production @2 | 2026-12-04

- 两条真实 Semantic 结算入口均接受已提交的 @2 运行，并只写 `run_finished`，随后 Process 重建返回 `production_process_receipt_missing`。见 [复现证据](../verification/m1-5-production-frost-terminal-20261204.md)。原始探针 `F:/pv/ta/prod-sem-src02/`。
- Semantic receipt 使用 `authority:semantic`，Process 终态 receipt 要求 Production principal。建议让 @2 终态经 Production Owner 入口原子提交，Frost 和 Semantic 各自保留来源校验与回执绑定。等待跨边界接线及历史异常回执处置裁定。

### H-A-453 | M2-2 Presence 历史来源独立交付 | 2026-12-04

- 只需 Pool 与 Presence 时，合并执行者按 `9b7999289b4474f81d5802e134efd62f1803842a` → `ad4cc2cd47451d188c687a9090468c01a5540cc8` 取依赖。若已采用 Morale 交付 `5872b12b29d2c005e571fa4acaf9ccdf28c718f0`，取 `2647362ee1324fea7e484b92228a2a36c54049ea`。均为 A 的独立远端交付，Presence 两枚提交择一。组合版本解决唯一共享 schema factory 冲突，已核对重复 schema 定义相同。
- 独立、组合分别为定向 37 和 83 项通过、各 2 warnings。登记选集均 15/0/0，覆盖严格 EventSchema、P-3、真实签名输入、破口和评估有效时间、revision、持久重开与尾放。证据在 [独立交付记录](../verification/m2-2-presence-history-delivery-20261204.md)。B 的主体 reader 与生产 session/clock 待验收。组合提交 2647362e 的冻结五组 24/12/87/56/990 及三份登记选集 12/33/15 均零差异。990 节点原始日志在 F:/pv/ta/pres-combo-shared/selection.log。独立交付的冻结五组及两份交付的全量、Harness all 待运行。

### H-A-454 | B 的 Morale 接口阻塞移交 | 2026-12-04

- 远端分支和标签 `integration-2026-12-03` 均核验为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。资格 authority、EventSchema 和注册已由 `f3c59c8a`、`a1e835d9`、`ee5eef2b`、`95b649f7` 合入，可使用 H-A-375 的 `qualification_at` 合同。
- 两项接口增量可独立于 A 其他迁移提交交付。R-B-002 取 `9b7999289b4474f81d5802e134efd62f1803842a`，支持可选初始化时间、事件持久化和幂等摘要，定向 58 passed，原始日志 `F:/paralls-verification/thread-a/pool-integration-foundation-20261204-02/`。R-B-003 取 `9761ce2f836c134dd838a60f94ba70a301b10d4b`，核验层级组织引用的持久重开、同引用读取和非法格式拒绝，定向 40 passed。两枚提交都直接基于当前 integration，本轮 Git 合并树检查无冲突，独立验证见 下方原始日志及 [接口证据](../verification/m2-2-b-morale-blockers-integration-current-20261204.md)。
- 若合并执行者需要直接给 B 完整 Morale 联测底座，按 H-A-448 取 `cd791025..5872b12b`。该范围已经包含 Pool 和等价的组织引用修复 `6836bf64`，增量采用一次即可。与 B reader 的隔离联测为 72 passed，含 11+3 事件检查点尾放。完整闭包和两枚接口增量均已推到各自 A 交付分支，仍待合并执行者推进。生产 session/clock 与 B reader 验收待办，接口闭包不含 `main.py`。

### H-A-455 | M2-3 守城主体获知时间验收 | 2026-12-04

- B 联测源 `e2e79a32b46fef5b5c1932be63a56ba4fec889c9` 的 Morale reader 目前使用 `known_time=event_time`，生产守城 FactType 声明报告渠道。H-A-448 的历史回放结果仍成立；传播时间和最新已送达 revision 的选择待验收。
- [验收合同](../verification/m2-3-siege-known-time-contract-20261204.md) 给 B 提供送达前空结果、伤亡后仍只见旧值、送达后 75、撤销、跨阵营及持久尾放向量。需要 A 核对能绑定来源 revision 与接收主体的生产报告路径。Presence direct 仍须实际观察依据。状态为仅静态，M2-3 待权威输入。

- H-A-455 续：A `4f62ed8d` 独立探针退出 0。真实 Morale Pool 事件 tick 5 经签名 Information 发布，收件人可在 tick 12 获知，原来源 revision 1 保留。直接送达受限 Pool 事实被拒且零写入。SQLite 重开验证时间与主体隔离，日志 `F:/pv/ta/morale-delivery01/probe.log`。现有 writer 可用，仍需生产报告签发、派发触发、收件人选择及 B 的 Morale reader 绑定。

### H-A-456 | Morale 名单严格注册与双报告回放 | 2026-12-04

- 主工作分支 `35588b4d6ffdd8b318de467af8c6e6c0018daff1` 接回交付 `4cd88e52` 中已有的 Stormnight 名单 schema 接线。已有守城调度用例在严格 factory 上 RED，修复后同一用例通过。Organization bundle digest 与图域通过核对。
- 精确提交定向 110 项通过。双报告输入探针验证 tick 12/45 分别解锁 revision 1/2，tick 42–44 仍只看见已送达的 revision 1。持久重开、13+5 尾放、阵营隔离、资格撤销、重试和读取零写入均有证据。B reader 和生产发送仍待接入。见 [合同与输出位置](../verification/m2-3-siege-known-time-contract-20261204.md#双送达与检查点恢复)。

### H-A-457 | Morale 来源复用 Information HTTP 发布 | 2026-12-04

- 在精确代码 `35588b4d` 将现有发布集成测试的来源替换为真实 Morale Pool 事件。1 passed、6 warnings。原 HTTP 路由经服务端测试时钟写入接收者私有报告、送达与 L5 knowledge，验证事件总线、图、其他接收者隔离及 SQLite 重开重复提交。原始结果 `F:/pv/ta/morale-http01/pytest.log`。
- 生产签发方可用既有回执提交精确的 Morale source ID/stream/revision 与收件人和有效窗口。部署签发配置、发布触发、收件人选择、B 的历史可见 revision reader 与 Presence direct 观察待验收。见 [M2-3 证据](../verification/m2-3-siege-known-time-contract-20261204.md#morale-来源进入现有-http-发布链)。

- H-A-457 续：`F:/pv/ta/morale-lookup01/` 验证从真实 Morale revision 推导接收者报告候选，在重开后得到预期可见时点。普通回执允许自选引用，探针的命名是候选约定。B 须将 Information 报告流 revision 与原 Morale revision 区分，生产引用合同及长历史读取成本待验收。

- H-A-457 续：真实 Morale revision 2 提交后，首次发布 revision 1 返回 `information_report_source_stale`，零写入。此前已发布的 revision 1 继续可按原回执重试及历史读取。复现见 `F:/pv/ta/morale-late01/probe.log`。

### H-A-458 | M1-5 exact-code full backend result | 2026-12-04

- Exact code commit `35588b4d6ffdd8b318de467af8c6e6c0018daff1` was tested in `F:/pv/w/mr35`. Python 3.12.2, SQLite 3.43.1, and `app.__file__` resolved inside that detached worktree. Focused suite and probe exited 0. Five frozen selections had zero differences; 129 registered selections executed 809 nodes with `problems=0 improvements=0`.
- Full backend returned `5 failed, 11119 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1322.70 seconds. The failures were the repaired-budget calibration test, task45 headless probe, Population cold-ready, recovery measurement, and task8 headless registry probe. This is a failed full run, not a pass. Raw output is `F:/pv/ta/mr35/full.log`; environment and selection details are in `F:/pv/ta/mr35/environment.log`, `F:/pv/ta/mr35/phase.log`, and [verification note](../verification/m1-5-full-35588b4d-20261204.md).
- Harness `all`, production Gate values, deployment, live Unreal transport, and complete siege flow remain unverified. This does not complete M1-5 or Architecture v2.

### H-A-459 | M1-5 Production @2 terminal Owner receipts | 2026-12-04

- Worktree implementation routes both Frost finish paths and both Semantic finish paths for active Production @2 runs through an atomic Production-owned transaction containing `run_finished`, `process_step_done`, and `process_completed`. It preserves Semantic digest, revision pins, and result-linked outbox; @1 single-event behavior remains. Historical singleton @2 finishes have an explicit additive reconciliation that preserves the original result and validates replay.
- Final focused Production/Semantic/Frost regression: `121 passed, 2 warnings`. The dedicated terminal-owner selection returned `7/0/0`. All 130 registered selections executed 817 nodes with zero problems and improvements. Frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences. Exact logs and environment are in [terminal-owner evidence](../verification/m1-5-process-terminal-owner-evidence-20261204.md).
- Full backend on the verified worktree returned `5 failed, 11127 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1515.00 seconds. The five failed node names match the earlier H-A-458 full-run record at `35588b4d`; no full-suite pass is claimed. Raw output: `F:/pv/ta/m1p5-terminal-owner-full-20261204-02/pytest.log`.
- The full-suite run preceded a mechanical signature-only cleanup in the terminal receipt vector helper. The exact final worktree was rerun through focused, registered, and frozen selections. The full backend was not rerun after that cleanup.
- This closes the specific Frost/Semantic terminal receipt gap at the recorded test depth. M1-5 remains in progress. Broader scheduling, temporal Pool settlement, Status cadence/exit, other domain migrations, Harness `all`, production Gate values, deployment, live Unreal transport, and complete siege flow remain unverified.

### H-A-460 | R-B-002 / R-B-003 integration candidate verified | 2026-12-04
- Current `origin/integration` remains `cd79102589670d64ac8d8b342dd91673c4d710e3`. Its Organization qualification authority/schema/replay closure is already present. The remaining minimal input commits are `9b7999289b4474f81d5802e134efd62f1803842a` for the timestamped Pool foundation and `9761ce2f836c134dd838a60f94ba70a301b10d4b` for hierarchical Organization references. Both commits are directly based on `cd791025` and can be transferred independently.
- Their isolated combined candidate `b8a5a781265643aa19a9f61a6c6120d2a09520a1` passed `test_pool_runtime.py` plus `test_organization_qualification_runtime.py` (`62 passed, 2 warnings`). Pool initialization selection returned `2/0/0`; Organization qualification selection returned `31/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and candidate-worktree `app.__file__` were verified.
- Evidence: `docs/verification/m2-2-b-morale-blockers-integration-candidate-20261204.md`; raw logs and comparison results: `F:/paralls-verification/thread-a/morale-input-mergeverify-20261204-01/`.
- Handoff to merge executor: review and transfer only `9b799928` and `9761ce2f` onto the current integration baseline. Do not use the A branch tip as their substitute. A did not modify or push `integration` or `main`. Full backend and Harness all were not run on this candidate. B's positive `GameplayReadAs` reader and checkpoint-plus-tail acceptance remain outstanding, so M2-2/U7 is not complete.

### H-A-461 | M1-3 Pool current A-tip selection revalidation | 2026-12-04
- At A tip `848a958c2bef27b589e428b3f6f58d942222773a`, the registered Pool selection returned `50/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1 and A-worktree `app.__file__` were verified. Relevant Pool/Morale/Facility/OwnerCommitBuilder code is unchanged since the previous Pool selection evidence at `a526136f`.
- Evidence `docs/verification/m1-3-pool-current-tip-20261204-848a958c.md`; raw output `F:/paralls-verification/thread-a/m1-3-current-tip-848a958c-20261204-01/`.
- This was selection-only revalidation. Separate focused pytest, full backend, Harness all, M1-3/U7 reader, production temporal scheduling/settlement and the remaining M1-3 U1–U11 were not verified. M1-3 remains in progress.

### H-A-462 | M6-5 versioned Facility Gate content | 2026-12-04

- A added `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3` using the approved `gate-03` content: Pool bounds 0–100, initial 100, breach enter/exit 40/45, and battering-ram delta -20. Startup and deployment-archive probes resolve the package before constructing Facility authorities. The tracked `SIEGE_FACILITY_GATE_PROFILES_JSON` setting was removed. The ignored A-worktree `.env` was not edited.
- Evidence: `docs/verification/m6-5-versioned-gate-content-20261204.md`. Using the specified Python 3.12.2 interpreter, focused tests returned `265 passed, 6 warnings`. Eight M6-5 selections returned `5/19/26/3/3/8/29/6`, all zero problems/improvements. Frozen five returned `24/12/87/56/990`, all zero differences. Raw outputs are under `F:/paralls-verification/thread-a/m6-5-gate-focused-20261204-10/`, `m6-5-gate-selections-20261204-15/`, and `m6-5-gate-startup-20261204-14/`.
- Backend full suite returned `5 failed, 11131 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Four failures were the absent `tokenizers` dependency, two Godot type-resolution probes, and Population cold-ready missing `resource_bounds`. The fifth was a Windows `PermissionError` reading `completed.json` in a `goal_proposal` hard-kill recovery test; isolated exact-interpreter retry passed `1 passed, 2 warnings`. Harness `all` stopped at `docs` because `superpowers_specs_have_plans=missing`. Its managed temporary run was created under D: despite F: `TEMP/TMP`; Harness reported cleanup passed and the exact run directory was absent after exit. No later Harness profiles ran.
- This verifies the versioned content and startup/archive composition on A only. Production deployment, live Unreal transport, complete siege flow, and Architecture v2 acceptance remain unverified. `integration` and the `main` branch were not changed.

### H-A-463 | M6-5 versioned Facility Gate content selection closure | 2026-12-04

- Follow-up to H-A-462. The full registered-selection sweep ran all 130 manifests serially. One stale `m2-2-facility-presence-source-contract` test ID was removed when the environment-backed profile setting was retired. That selection returned zero differences on a clean detached parent `4849cb15`; its manifest now selects `test_versioned_facility_content_supplies_the_production_gate_profile`. The corrected 112-node selection returned `problems=0 improvements=0`. The final aggregate is 130 selections / 817 node executions / zero problems and improvements. Frozen five returned `24/12/87/56/990`, all zero differences.
- Focused tests remain `265 passed, 6 warnings`. Full backend remains `5 failed, 11131 passed, 2 skipped, 2 xfailed`, exit 1. Harness `all` stopped at the docs profile with `superpowers_specs_have_plans=missing`. No full-suite pass is claimed.
- Updated evidence `docs/verification/m6-5-versioned-gate-content-20261204.md` records U1–U11 scope, exact rerun lineage and all unverified items. Final raw results are under `F:/paralls-verification/thread-a/m6-5-gate-all-selections-20261204-16/` and `F:/paralls-verification/thread-a/m6-5-gate-final-selections-20261204-18/`.
- This closes only the versioned Gate-content slice at the recorded depth. M6-5 remains in progress pending deployment target, live Unreal transport, and complete siege acceptance. `integration` and `main` are unchanged.
- Docs checker follow-up: the M6-5 spec now matches its renamed `2026-12-04-versioned-facility-gate-content-implementation-plan.md`. Direct evaluation still reports six other unmatched specs, so the previous Harness `all` docs gate remains unresolved outside this slice. Current direct-check JSON is under `F:/paralls-verification/thread-a/m6-5-gate-final-selections-20261204-18/docs-check-current.json`.

### H-A-464 | M6-5 versioned Gate content branch delivery | 2026-12-04

- Commit `9a97a7282d80e94099009fafa14315900f92d444` contains the approved versioned Gate content slice, selection correction, evidence, and coordination records. It is pushed to `origin/thread-a/ownership-bond-followup-20261121`.
- The commit is scoped to M6-5 package validation/startup, tests, the two new content package versions, and evidence. No `integration` or `main` ref was changed. The commit's exact validation results and open M6-5 criteria are recorded in `docs/verification/m6-5-versioned-gate-content-20261204.md`.

### H-A-465 | M1-3 Pool current A-tip verification and remaining inputs | 2026-12-05

- At A code tip `a1111f3b63e0a5899ddbd640785966a601574456`, the focused Process/Production/Pool/Status/Ecology suite returned `136 passed, 2 warnings`. M1-5 temporal, Production adapter, terminal Owner receipt, M1-3 Pool, and Pool domain Owner selections returned `15/30/7/50/1` selected nodes with zero problems and improvements. Frozen selections returned `24/12/87/56/990`, all zero differences.
- The F: raw evidence is `F:/paralls-verification/thread-a/m1-5-current-a1111f3b-20261204-01/`; the report is `docs/verification/m1-3-pool-current-tip-audit-20261205.md`.
- Current `rg` evidence finds `PoolAuthorityService.integrate` only in Pool tests, with no production dispatcher. The remaining M1-3 input is a domain-authoritative rate-bearing Pool fact and its versioned rate, world-window identity/cadence, and close-boundary rules. Existing Facility Gate values are instantaneous adjustments and do not define a continuous rate. M1-5 Status effects likewise still lack an authoritative target Pool, quantity, cadence and exit condition.
- No code, `integration`, or `main` ref changed. Full backend and Harness `all` were not run. M1-3 and M1-5 remain in progress.

### H-A-466 | B Morale interface current A-tip revalidation | 2026-12-05

- At A HEAD `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4`, `backend/tests/test_pool_runtime.py` plus `backend/tests/test_organization_qualification_runtime.py` returned `62 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw output: `F:/paralls-verification/thread-a/morale-interface-current-tip-b96e5f3e-20261205-01/`.
- The current A tree verifies optional Pool initialization `event_time` persistence and idempotency binding, plus valid hierarchical Organization references with malformed-reference rejection and durable historical reads. The minimal independently reviewable integration candidates and their isolated combined verification remain those recorded in H-A-460: `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`.
- This does not establish that those candidates have entered `integration`, and it does not verify B's positive Morale reader, selector/session/clock wiring, or checkpoint-plus-tail reader behavior. No runtime code or shared ref changed.

### H-A-467 | Approved versioned Facility Gate current-tip revalidation | 2026-12-05

- The project owner reconfirmed the existing `gate-03` content values: Pool bounds `0–100`, initial value `100`, breach hysteresis `40/45`, and battering-ram impact `-20`. They are already represented in `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3` from commit `9a97a7282d80e94099009fafa14315900f92d444`.
- At current A HEAD `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4`, the seven-file focused package/Facility suite returned `265 passed, 6 warnings`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified. Raw output: `F:/paralls-verification/thread-a/gate-content-current-tip-b96e5f3e-20261205-01/`.
- This confirms the approved values remain loaded from versioned packages on A. It does not establish their presence on `integration` or deployment, and this revalidation did not run the full backend, all registered selections, Harness `all`, live Unreal transport, or the complete siege flow.

### H-A-468 | M1-3 Pool window integration event-time propagation | 2026-12-05

- Code/test/selection commit `4659e28966bd2104ee0f5f79b94ed7295437d829` adds an optional backward-compatible `event_time` argument to `PoolAuthorityService.integrate` and passes it into the existing adjustment receipt path. No persisted event type or schema changed.
- RED reproduced the missing argument as `TypeError`. The final Pool test file returned `23 passed, 2 warnings`; the M1-3 selection returned `51/0/0`; frozen five returned `24/12/87/56/990`, all zero differences. Environment was Python `3.12.2`, SQLite `3.43.1`, and A-worktree import. Evidence: [Pool integration event-time evidence](../verification/m1-3-pool-integration-event-time-20261205.md).
- The existing projector consumes `gameplay.pool.adjusted`. Exact retry, changed-time idempotency rejection, invalid-time zero-write, persistence, and durable reopen were tested. There is still no production dispatcher for `integrate`, no selected production rate-bearing Owner/FactType, and no complete scheduler window-boundary contract. M1-3/M1-5 remain incomplete.
- Full backend returned `18 failed, 11119 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fourteen nested Population evidence parameterizations failed under the long run temp root and passed when the complete file was rerun with a short F: temp root (`40 passed, 2 warnings`). The remaining four failures are missing optional `tokenizers`, Task45/Task8 Godot type-resolution probes, and Population cold-ready resource bounds. No Pool-specific failure was identified. Raw logs and environment are in the linked evidence file.

### H-A-469 | M3-3 / M1-5 Production finish output replay | 2026-12-05

- A found a duplicate-input gap in unassigned `ConstructionProductionAuthority.settle_finish_run`: validated retries compared run/facility/recipe/tick but omitted persisted output quantity, quality, and optional package provenance. The scoped notice is `comms/2026-12-05-thread-a.md`; the file remains unassigned by `BOUNDARIES.md`.
- Three new cases failed on detached parent `7675d6da` by returning `duplicate_replayed` for changed output inputs. The fix requires exact equality between the committed finish payload and the payload reconstructed from the retry request. Changed inputs now return `idempotency_key_reused` without writes; exact retries return the original receipt. Event type, schema, and storage APIs are unchanged.
- Focused Production/Process tests returned `71 passed, 2 warnings`. Production adapter selection is `33/0/0`. All 130 registered Architecture v2 selections executed 821 nodes with `problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences.
- Full backend returned `5 failed, 11135 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in 1515.55 seconds. The five nodes match H-A-463. The recovery node's inherited `GIT_CONFIG_VALUE_0` failure passed an isolated rerun after clearing the malformed environment variable (`1 passed, 2 warnings`). The other four were not parent-worktree rerun in this increment. Raw full output: `F:/pv/ta/production-finish-replay-full-20261205-01/pytest.log`.
- Evidence: `docs/verification/m3-3-production-finish-output-replay-20261205.md`. This closes only the named replay case. M1-5 and Architecture v2 remain incomplete. No integration/main ref was modified.

### H-A-470 | M1-5 Production start retry input identity | 2026-12-05

- A found that `ConstructionProductionAuthority.settle_start_run` accepted a same-key retry with changed persisted inputs because duplicate validation compared only run, facility, recipe reference, and start tick. The bounded scope is declared in `comms/2026-12-05-thread-a.md`; the runtime remains unassigned in `BOUNDARIES.md`.
- A detached-parent RED at `19e7ffc8f4ff0a2ba171dc1febe65807584b5aba` showed a changed recipe duration returning `duplicate_replayed`. The fix shares one `run_started` payload constructor between initial commit and duplicate validation, then requires complete payload equality. It covers finish tick, recipe snapshot, reservation refs/evidence, worker contributions, due-policy revision, and package provenance. Changed inputs return `idempotency_key_reused` with zero writes. The original three-event Process receipt and exact retry remain valid.
- Focused tests returned `107 passed, 2 warnings`; registered M1-5 Production Process selection returned `39/0/0`; frozen Ownership/Modifier/Equipment/Inventory/Shared Replay returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and current A-worktree import verified. Evidence is `docs/verification/m1-5-production-start-input-replay-20261205.md`; raw output paths are listed there.
- Full backend and Harness `all` were not run. M1-5 remains incomplete. `integration` and `main` were not modified.

### H-A-471 | Morale GameplayReadAs 接线交付 | 2026-12-05

- 当前 A 工作区新增 Morale reader 接线，支持已登记 `fact:unit:garrison-east:morale`。`GameplayReadAs` 要求 `organization_ref`、`role_ref` 和 `authoritative_tick`，通过 Organization `qualification_at` 保留 granted/revoked/unknown 历史语义。资格非 allowed 时返回空事实且零写入。
- `MoraleRefoldAuthority.projection_at` 按 `event_time <= as_of_tick` 重建，并校验 Pool EventSchema 类型、authority-only 可见性、Morale receipt、`morale_refold@1`、输入 revision vector 和持久事务一致性。缺失或乱序 event_time 返回 unknown 读结果。
- `m6_5_siege_runtime.py` 的生产装配已传入 `morale` authority。Information reader 路径保持兼容。未新增 Owner、生产命令或 `main.py` 路由。
- 已验证：`test_morale_read_as.py` 为 `4 passed, 2 warnings`；Morale/Organization/Information 联测为 `72 passed, 2 warnings`。证据 `docs/verification/m2-2-morale-read-as-20261205.md`。
- 仅静态：生产装配位置、FactType registry/schema 映射和资格调用方已核对。未覆盖 B 的正向 selector/session、跨角色/跨阵营完整历史矩阵、持久重开及 checkpoint + tail reader 选择集。全量 backend、Harness all、实时 Unreal、完整 siege 未运行。
- 该变更尚未提交或推送。工作区含无关用户改动和未跟踪目录，提交时需只暂存本项三个 runtime 文件、测试和证据。

### H-A-472 | Morale durable reopen/checkpoint-tail 测试补充 | 2026-12-05

- A 在现有 Morale reader 接线基础上补充了一个综合测试向量，覆盖 Morale 初始化、Organization qualification grant、durable SQLite reopen、qualification revoke、历史 tick 读取，以及 checkpoint + tail replay 与 full replay 的状态、revision vector、event id 等价。
- **已验证：** `D:\python\python.exe -m pytest backend/tests/test_morale_read_as.py backend/tests/test_organization_qualification_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-reader-reopen-checkpoint-tail-20261205-04\pytest-tmp` 返回 `45 passed, 1 warning`，exit 0。Python `3.12.2`、SQLite `3.43.1`、A-worktree import 已核验。证据 `docs/verification/m2-2-morale-reader-reopen-checkpoint-tail-20261205.md`，原始输出 `F:/paralls-verification/thread-a/morale-reader-reopen-checkpoint-tail-20261205-04/`。
- **提交范围：** 仅测试文件和本证据、daily、board、handoff 记录。生产代码没有变化，`integration` 和 `main` 没有修改。
- **仍未覆盖：** B 的完整 selector/session、跨角色/跨阵营 reader 选择集、生产 Gateway、全量 backend、Harness `all`、部署、实时 Unreal transport 和完整 siege。M2-2/U7 与 Architecture v2 仍未完成。

- 本项已提交：`fd7fbdae32ee3891fd56b648a7a500799b16b92f`。该提交只包含 Morale reopen/checkpoint-tail 测试、证据与本项 board/daily/handoff 记录，可单独 revert。推送 A 分支后供 B 按门禁评估；不代表 M2-2/U7 完成。

### H-A-473 | Approved versioned Facility Gate current-tip revalidation

The approved `gate-03` values are now verified on A HEAD `3cb4b0f0ea9e41fbbfb5faa69d1a1de82ba4d176` through the versioned Facility packages. The focused suite returned `265 passed, 6 warnings` under Python 3.12.2 and SQLite 3.43.1. Evidence is `docs/verification/m6-5-versioned-gate-content-current-tip-20261205.md`, with raw output under `F:/paralls-verification/thread-a/gate-content-current-tip-3cb4b0f0-20261205-03/`.

This confirms A-branch content only. `integration`, deployment, full backend, Harness `all`, live Unreal transport and complete siege remain unverified. Earlier entries that said Gate values were unconfigured describe the pre-package state.

### H-A-474 | M2-2 Morale WebSocket session route | 2026-12-05

- A added `morale_read` handling in `backend/app/main.py`, using the existing bound websocket actor, authoritative session world clock and `M6_5SiegeRuntime.read_as`. It supports `fact:unit:garrison-east:morale` through the existing registered definition and preserves Organization granted/revoked/unknown semantics in the delegated reader.
- The route returns `morale_read_result`, rejects malformed input, missing/expired binding, unauthorized actor, future `as_of_tick`, unknown definition and unavailable historical projection. The route performs no writes.
- Verified command returned `63 passed, 5 warnings`, exit 0. Evidence `docs/verification/m2-2-morale-websocket-route-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-route-regression-20261205-02/`.
- This is an A-side session route slice. B still needs its positive selector/session acceptance and shared-baseline verification. Cross-role/faction, production Gateway, full backend, Harness `all`, live Unreal and complete siege remain uncovered. M2-2/U7 is not complete.
- Unrelated worktree files were preserved. No integration or main ref was changed.

### H-A-475 | M2-2 Facility 初始化历史时间传播 | 2026-12-05

- 提交：9f690639a01dae21be1ce24318de7464e4370aeb
- 证据：`docs/verification/m2-2-facility-initialize-event-time-20261205.md`；原始输出：`F:/paralls-verification/thread-a/facility-init-event-time-focused-final-20261205-01/` 与 `F:/paralls-verification/thread-a/facility-init-event-time-selections-20261205-01/`。
- `FacilityIntegrityAuthority.initialize` 与 `FacilityGateLayeredAuthority.initialize` 现在接受可选 `event_time` 并传入现有 Pool 初始化路径。旧调用无需改动，事件类型、payload、Owner 与存储 API 未变化。
- RED 首先复现两个缺少关键字参数的 TypeError。最终定向测试 `32 passed, 5 warnings`。五组选集 `5/29/8/19/6` 均 `problems=0 improvements=0`。Python 3.12.2、SQLite 3.43.1、A-worktree import 已核验。
- 该提交为 A-owned Facility 输入合同窄修复，可供 Presence 历史重建使用。全量 backend、Harness all、部署、实时 Unreal 和完整 siege 未运行。M2-2/U7、M6-5 仍未完成。`integration` 与 `main` 未修改。

### H-A-476 | M2-2 Presence historical GameplayReadAs | 2026-12-05

- 本单元新增 `PlacePassabilityAuthority.state_at`，按 `as_of_tick` 验证完整 Place 事件链、event_time 单调性和 durable source receipt，返回历史 state、event_time、stream_revision；缺失或不完整历史保持 unknown/unavailable。
- `GameplayReadAs` 新增已登记 `fact:place:gate-03:passability` 的 Presence 分支，要求 Organization 历史资格与 faction selector，严格校验 scope、authoritative tick 和 gate-03，成功读取零写入。M6-5 builder 合并 checked siege 与 Information registry，并注入 Presence，修复真实 builder 原先的 `read_as_fact_type_unknown`。
- 定向联测 `145 passed, 5 warnings`。冻结五组选集 `24/12/87/56/990` 全部零差异，本单元 24 节点选集 `24/0/0`。全部登记选集唯一差异是既有 Production durable-reopen start 节点，在本工作区隔离复现，未归因于本单元。证据 `docs/verification/m2-2-presence-read-as-20261205.md`，原始输出 `F:/paralls-verification/thread-a/presence-read-as-selections-20261205-06/`。
- 当前仍未覆盖 Presence WebSocket session route、detached commit 复验、full backend、Harness `all`、部署、实时 Unreal 和完整 siege。该单元待提交，M2-2/U7 未完成。

### H-A-477 | M2-2 Presence historical GameplayReadAs current worktree verification | 2026-12-05

- Current source rerun returned `145 passed, 5 warnings`, exit 0, with Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__`. Raw output: `F:/paralls-verification/thread-a/presence-read-as-doc-review-20261205-07/`.
- Frozen five selections returned ownership/modifier/equipment/inventory/shared-replay `24/12/87/56/990`, each with zero problems and improvements. Presence selection returned `24/0/0`. All 131 registered selections ran; one unrelated Production durable-reopen start node is a reproduced baseline divergence on A. Exact results are in the verification evidence and selection summary.
- Evidence and code remain uncommitted. No integration/main ref was changed. Presence session routing and broad deployment/runtime acceptance remain pending.

### H-A-478 | M2-2 Presence historical GameplayReadAs detached commit verification | 2026-12-05

- Commit `8b2a854339019ac0c0a49a38b2dcc05430b6644f` was checked in a detached worktree. Focused regression returned `145 passed, 5 warnings in 11.33s`; Presence selection returned `selected=24 problems=0 improvements=0`. Python 3.12.2, SQLite 3.43.1 and detached-worktree `app.__file__` were verified.
- Raw logs and environment are in `F:/paralls-verification/thread-a/presence-read-as-detached-8b2a8543-20261205-10/`. Verification record: `docs/verification/m2-2-presence-read-as-20261205.md`.
- Full backend, Harness `all`, production Presence session route, deployment, live Unreal, complete siege and B shared-baseline acceptance remain unverified. `integration` and `main` were not changed.

### H-A-479 | M2-2 Presence WebSocket session route | 2026-12-05

- A added `presence_read` to the shared WebSocket envelope handler. It requires an active binding, limits `actor_ref` to the backend-issued session grant, uses the authoritative session world clock, validates exact Organization/Place scope inputs, and delegates to the existing `fact:place:gate-03:passability` `GameplayReadAs` reader. Invalid input and unavailable historical/authorization cases fail closed. Test asserts the route causes no event-store writes.
- **Verified:** focused regression `146 passed, 5 warnings`; Presence route selection `selected=1 problems=0 improvements=0`; frozen ownership/modifier/equipment/inventory/shared-replay selections `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Evidence `docs/verification/m2-2-presence-websocket-route-20261205.md`.
- Full backend returned `11163 passed, 6 failed, 2 skipped, 2 xfailed, 238 warnings`, exit 1. The six nodes were isolated and all reproduced: missing optional `tokenizers`, two Godot script type-resolution failures, Production durable-reopen start retry mismatch, Population cold-ready missing `resource_bounds`, and recovery fixture blocked by inherited malformed `GIT_CONFIG_VALUE_0`. Raw output `F:/paralls-verification/thread-a/presence-route-full-20261205-01/`; isolated rerun `F:/paralls-verification/thread-a/presence-route-failure-triage-20261205-01/`.
- The 132 registered selections were executed; the existing Production durable-reopen start selection remains the sole divergence, matching the isolated failure above. Detached commit `cfa4911fba6b79f6e54df675e34dee0f41fe28ff` focused route and historical-reader regression returned `25 passed, 5 warnings`. Raw output `F:/paralls-verification/thread-a/presence-route-detached-cfa4911f-20261205-01/`. The route is an A-side candidate for B's positive Presence session acceptance, pending shared-baseline integration and B's own verification.
- Cross-role/faction full end-to-end matrix, Harness `all`, deployment, live Unreal transport, complete siege, and full backend pass remain unverified. M2-2/U7 and Architecture v2 remain incomplete. `integration` and `main` were not modified.

### H-A-480 | M3-1 OwnerCommitBuilder current A-tip revalidation | 2026-12-05

- Tested A tip `b45d37a4730df36c5bc31dee87bdd383e42fdc4f`. Focused suite returned `67 passed, 2 warnings`; frozen five selections returned `24/12/87/56/990`, all zero differences. Python `3.12.2`, SQLite `3.43.1` and A-worktree import were verified.
- All 132 registered selection manifests ran, covering 852 nodes. The sole difference is `tests/test_construction_production_run_receipts.py::test_run_exact_retry_survives_durable_reopen[start]`, failed at the current tip and passed at parent checkpoint `a6aaee54aa540334673af4cedb66069364da07ea`. OwnerCommitBuilder runtime and direct test files are unchanged between these commits, so the failure is not attributed to M3-1. Its exact cause remains unisolated. Construction runtime ownership is unassigned, and no change was made there.
- Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261205-b45d37a4.md`; raw outputs: `F:/paralls-verification/thread-a/m31-current-b45d37a4-20261205-01/` and `F:/paralls-verification/thread-a/m31-current-b45d37a4-20261205-02/`.
- M3-1 remains `待门禁`. Full backend, Harness `all`, deployment, live Unreal transport, complete siege and U1–U10 reassessment were not performed in this revalidation. `integration` and `main` were not modified.

### H-A-481 | R-B-002 / R-B-003 current A-tip revalidation | 2026-12-05

- A revalidated the two Morale input interface fixes on current HEAD `e369013a271e722561fd4f84ffb86585bdf59473`. `PoolAuthorityService.initialize(event_time=...)` is backward-compatible, persists the event time and includes it in the idempotency digest. Organization qualification accepts `organization:garrison:east@1` and preserves malformed-reference rejection and historical durable reopen behavior.
- The exact command used F-drive Python `3.12.2` with this worktree's `PYTHONPATH` and returned `63 passed, 2 warnings`, exit `0`. Evidence is `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205.md`; raw output is `F:/paralls-verification/thread-a/current-rb002-rb003-check-20261205-02/`.
- The minimal independent candidate commits previously recorded for integration review are `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, both based on `cd79102589670d64ac8d8b342dd91673c4d710e3`; combined candidate `b8a5a781` had already passed its scoped verification. They are not ancestors of the current A tip. Current A equivalent implementation commits are `d2db862f` and `7fa0ea22`.
- No integration or main ref changed. B still needs to consume a selected dependency closure and verify the positive Morale reader, selector/session behavior and checkpoint-plus-tail reader. Full backend, Harness `all`, deployment, live Unreal transport and complete siege remain unverified.

### H-A-482 | R-B-002 / R-B-003 current branch-tip rerun | 2026-12-05

- A reran B's two reported Morale input blockers at current branch HEAD `f6bcb191b2c70d73779d0fa7130a3e627e437f3c`. Pool initialization `event_time` and hierarchical Organization reference behavior returned `63 passed, 2 warnings in 0.70s`, exit `0`.
- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. `PYTHONDONTWRITEBYTECODE=1`; pytest temp/output are on F:. The F: venv records base interpreter `D:\python`, but this run wrote no verification or pytest artifacts there.
- Evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-f6bcb191-rerun-20261205-01/`.
- This closes only A's interface implementation and test revalidation. B's positive Morale reader acceptance and the shared integration dependency closure remain unverified. No integration/main ref was changed.

### H-A-483 | Morale input dependency closure for B | 2026-12-05

- Fresh current-A verification at `69c576045f4d4b3578850df2d6e3db573bf633cd`: Pool plus Organization qualification tests returned `63 passed, 2 warnings`, exit `0`. Detached candidate `9b7999289b4474f81d5802e134efd62f1803842a` returned `22 passed, 2 warnings`; detached candidate `9761ce2f836c134dd838a60f94ba70a301b10d4b` returned `40 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and each checkout's `app.__file__` were checked.
- The smallest independently based input-fix set for B's R-B-002/R-B-003 reports is `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b`. Both parent `cd79102589670d64ac8d8b342dd91673c4d710e3`, the observed integration tip. They can be reviewed and cherry-picked independently of A's later migration commits. The Pool foundation's six changed paths form one runtime/schema/OwnerCommitBuilder slice. Organization's qualification schema/runtime baseline already exists on this integration SHA.
- This closes the reported input interfaces only. B SHA `8e83b7c63a135cf274e00d0220a9f05a802b39ed` statically lacks Pool initialization `event_time`, the Organization qualification runtime, and a positive Morale `GameplayReadAs` reader. The two candidates alone do not provide the reader. A's Morale reader and replay tests are broader dependencies and require their own bounded review before establishing a positive-reader shared baseline.
- Detailed paths, commands, raw results, initial pytest temp setup errors, B static inspection, and uncovered scope are in `docs/verification/m2-2-morale-input-dependency-closure-20261205.md`. Successful raw output is under `F:/paralls-verification/thread-a/rb002-rb003-fresh-20261205-03/`, `rb002-pool-20261205-03/`, and `rb003-org-20261205-03/`.
- No `integration` or `main` ref changed. No B reader acceptance, full backend, Harness `all`, deployment, live Unreal transport, or complete siege was run.

### H-A-484 | Morale current A-tip revalidation | 2026-12-05

- A revalidated current HEAD `22ad220284ac5dfe4e76a1d3615fdf1ddfb8d560`. Morale reader, Organization qualification, Pool timestamp, and WebSocket route focused suite returned `81 passed, 5 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence `docs/verification/m2-2-morale-a-tip-revalidation-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-a-tip-20261205-03/focused.log`.
- Fetched B read branch remains `8e83b7c63a135cf274e00d0220a9f05a802b39ed` and has no positive Morale reader. The A reader must be reviewed as a separate dependency closure before B can consume it. Pool and Organization interface candidates remain the independent direct-integration pair recorded in H-A-483.
- This is focused A-side evidence only. B selector/session acceptance, cross-role/faction matrix, checkpoint-tail reader selection, full backend, Harness `all`, deployment, live Unreal transport, and complete siege remain uncovered. M2-2/U7 is incomplete.
- The task-card Python venv under `D:\Temp` was unavailable. The existing `D:\python\python.exe` reported Python `3.12.2`; pytest basetemp and raw output were placed on F:. No integration/main refs changed.

### H-A-485 | Production durable-reopen retry regression isolated and fixed | 2026-12-05

- The M3-1 current-tip registered-selection difference was isolated to `df5291c3`. The durable-reopen start retry passed at parent `19e7ffc8` and failed at `df5291c3` because the exact payload comparison saw an in-memory tuple for `reservation_refs` and a JSON-reopened list. The run-start payload now emits the persisted list representation before commit and comparison.
- Current working-tree verification returned `109 passed, 2 warnings` for Production/Process adapter, Process runtime and durable receipts; `21 passed, 2 warnings` for the durable receipt file; `63 passed, 2 warnings` for Pool and Organization qualification; and `selected=39 problems=0 improvements=0` for the registered Production/Process selection. Evidence `docs/verification/m3-1-production-reopen-regression-20261205.md`; raw outputs are listed there.
- The failure is resolved in the working tree but has not yet been committed. All 132 registered manifests, frozen five selections, full backend, Harness `all`, and U1-U10 reassessment were not run after the fix. M3-1 remains `待门禁`. `integration` and `main` were not modified.

### H-A-486 | Production durable-reopen retry regression post-fix selections | 待门禁 | 2026-12-05

- The run-start payload emits `reservation_refs` as the JSON-persisted list form. Focused Production/Process/OwnerCommitBuilder/Pool/Organization qualification/Morale tests returned `154 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` verified under the A worktree.
- All 132 registered selection manifests (852 node occurrences) returned `problems=0 improvements=0`. Frozen ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Evidence `docs/verification/m3-1-production-reopen-regression-20261205.md`; raw outputs under `F:/paralls-verification/thread-a/m31-postfix-20261205-01/` and `m31-postfix-target-20261205-02/`.
- Construction/Production runtime remains unassigned in BOUNDARIES. This bounded M3-1/M1-5 replay fix is covered by the user's continuing full Thread A authorization and is reported in `comms/2026-12-05-thread-a.md`; no bilateral ownership reassignment is claimed. Full backend, Harness `all`, U1-U10 reassessment, deployment, live Unreal transport and complete siege remain unrun. M3-1 remains `待门禁`. `integration` and `main` were not modified.

### H-A-487 | R-B-002 / R-B-003 current A-tip verification | 2026-12-05

- A reran B's two reported Morale input blockers at HEAD `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec`. Pool initialization accepts optional `event_time` with persisted/idempotent timestamp semantics, and Organization qualification accepts `organization:garrison:east@1` while retaining malformed-reference rejection and durable historical reads.
- The exact F-drive Python 3.12.2 run returned `63 passed, 1 warning` in `0.66s`; `app.__file__` resolved under the A worktree. Evidence is `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-50d65c27.md`; raw output is `F:/paralls-verification/thread-a/rb002-rb003-current-50d65c27-20261205-01/`.
- For integration review, the minimum candidate set is unchanged: `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b`, both direct children of `cd79102589670d64ac8d8b342dd91673c4d710e3`. They can be cherry-picked without taking the A tip. A did not modify integration or main.
- This verifies A-side interfaces only. B's positive Morale reader, cross-role/faction and selector/session matrix, checkpoint-plus-tail acceptance, integration application, full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified.

### H-A-488 | B Morale reader status correction and A input fixes | 2026-12-05

- A read-only inspection found B Morale reader implementation at `e2e79a3241a233e3cf7f9e9b92255c71e62f6316` in `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127`. This supersedes only the historical statement that B had no reader at `8e83b7c6`.
- A's R-B-002/R-B-003 current-tip verification remains `63 passed, 1 warning` at `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec`, with evidence `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-50d65c27.md` and raw output under `F:/paralls-verification/thread-a/rb002-rb003-current-50d65c27-20261205-01/`.
- The B reader slice still has open integration and acceptance work. Positive production assembly, full selector/session and cross-role/faction checks, checkpoint + tail reader acceptance, full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified. No integration or main ref changed.

### H-A-483 | R-B-002 / R-B-003 current A-tip rerun | 2026-12-05

- Re-ran the A-side interface tests at `76f8f0c52beebf5a301cfb6a9ebd77e7aa6d9f59` with Python `3.12.2`, SQLite `3.43.1`, and A-worktree import. Result: `63 passed, 2 warnings`, exit `0`.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-76f8f0c5.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-20261205-76f8f0c5-rerun-01/`.
- Merge executor should review only `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b` for the minimal integration closure. This rerun does not authorize changing `integration` or `main`.
- B still needs positive Morale/Presence reader acceptance, complete selector/session and replay validation. Full backend, Harness `all`, deployment, live Unreal transport, and complete siege remain unverified.

### H-A-489 | R-B-002 / R-B-003 current A-tip revalidation at 0660c885 | 2026-12-05

- At A HEAD `0660c885f2c64ddf937b5870694caa63e6f9d698`, the Pool initialization event-time path, Organization hierarchical reference path, and Morale initialization/read consumers returned `74 passed, 2 warnings` under Python `3.12.2` and SQLite `3.43.1`; `app.__file__` resolved under the A worktree.
- Frozen ownership and shared-replay selections returned `selected=24 problems=0 improvements=0` and `selected=990 problems=0 improvements=0`.
- Relevant A implementation commits are `d2db862ff11fe26b3cada65048e2e96d7dfc30d6` and `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`. Both are ancestors of the current A tip. Integration inclusion is not asserted. Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-0660c885.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-0660c885-20261205-02/` and `F:/paralls-verification/thread-a/rb002-rb003-selections-0660c885-20261205-01/`.
- This addresses the two named input interface reports on A. B's complete Morale reader/session/selector/checkpoint-tail acceptance, full backend, Harness `all`, deployment, live Unreal and complete siege remain open. No integration or main ref changed.

### H-A-490 | R-B-002 / R-B-003 current A-tip revalidation at 7d9f7f8e | 2026-12-05

- At A HEAD `7d9f7f8e26fbb144f3b6a7305906c7ba9ea7d482`, focused Pool, Organization qualification, Morale refold and Morale `GameplayReadAs` tests returned `74 passed, 2 warnings`, with Python `3.12.2`, SQLite `3.43.1`, and A-worktree import verified.
- Frozen ownership/shared-replay selections returned `selected=24 problems=0 improvements=0` and `selected=990 problems=0 improvements=0`. Raw output is `F:/paralls-verification/thread-a/rb002-rb003-current-7d9f7f8e-20261205-01/`; evidence is `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-7d9f7f8e.md`.
- This is A-side interface evidence only. It does not establish integration inclusion or B's complete Morale reader acceptance. The narrow candidate pair remains `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b` for merge-executor review. Full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified. No integration or main ref changed.

### H-A-491 | B R-B-002 / R-B-003 blocker reconciliation at current A tip | 2026-12-05

- Fresh A-tip focused verification at `ae26c7a18d11cd5ed23744a70c5e4e2c354a818e` returned `74 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` inside the A worktree. Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-ae26c7a1.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-ae26c7a1-20261205-01/`.
- A-side fixes are present. A read-only fetch resolved `origin/integration` to `cd79102589670d64ac8d8b342dd91673c4d710e3`, which does not contain the minimal transfer candidates. The merge executor should review `9b7999289b4474f81d5802e134efd62f1803842a` (Pool foundation, including `initialize(event_time=...)`) and `9761ce2f836c134dd838a60f94ba70a301b10d4b` (hierarchical Organization references). Both are direct children of that baseline and avoid taking the A branch tip.
- No integration/main ref changed. Until transfer, B's remaining R-B-002/R-B-003 blocker is shared-baseline availability. This does not establish B's full Morale reader acceptance, full backend, Harness `all`, deployment, live Unreal transport or complete siege.

### H-A-492 | R-B-002 / R-B-003 current A-tip verification | 2026-12-05

- A revalidated B's two reported input issues at HEAD `3f85333d338c1a66be81a0442b7f37c7b48224b9`. `PoolAuthorityService.initialize(event_time=...)` remains optional and backward-compatible, stores the timestamp and binds it into idempotency. Organization qualification accepts `organization:garrison:east@1` while rejecting malformed references and preserving durable historical reads. Result: `63 passed, 1 warning`, exit `0`, Python `3.12.2`, SQLite `3.43.1`, A-worktree `app.__file__` verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261205-3f85333d.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-3f85333d-20261205-01/focused.log`.
- Earlier independent integration candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`. Earlier evidence identifies their base as `cd79102589670d64ac8d8b342dd91673c4d710e3`; this turn did not fetch or revalidate those refs. B must consume the transferred dependency closure and run its reader matrix before these two interface fixes can be considered accepted on B.
- No integration or main ref changed. Full backend, Harness `all`, deployment, live Unreal, and complete siege were not run.

### H-A-493 | M3-1 current A-tip focused revalidation | 2026-12-05

- At A HEAD `f636e1b85c70fdf313b8fa405316cbdda4d01f08`, the focused OwnerCommitBuilder, Ownership, Credential, Holdings, Pool, Organization qualification and Production Process receipt suite returned `105 passed, 1 warning` with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree.
- Evidence is `docs/verification/m3-1-owner-commit-builder-current-tip-20261205-f636e1b8.md`; raw output is `F:/paralls-verification/thread-a/m31-current-f636e1b8-20261205-01/`.
- The previous post-fix exact-code selection record at `50d65c27` covers all 132 registered manifests (852 occurrences) and frozen selections `24/12/87/56/990`, all zero differences. This turn did not rerun those selections at the documentation-only tip. Full backend, Harness `all`, U1-U10 reassessment, deployment, live Unreal and complete siege remain unverified. M3-1 remains `待门禁`.
- R-B-002/R-B-003 remain implemented and revalidated. No integration or main ref changed.

### H-A-494 | Current A-tip full backend result | 2026-12-05

- Full backend ran on A HEAD `8aab4ee18bcafcec202498dd764e7011fa2742c5` with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree. Result: `4 failed, 11165 passed, 2 skipped, 2 xfailed, 226 warnings`, exit `1`, duration `1780.45s`.
- The failures were the optional-tokenizer calibration test, Godot `CharacterMotor` and `CharacterEmbodimentAssetRegistry` type-resolution probes, and the Population cold-ready resource-bound assertion. This run did not compare a parent, so it does not prove the failures are pre-existing or related to Architecture v2.
- Evidence `docs/verification/full-backend-current-tip-20261205-8aab4ee1.md`; raw log and environment `F:/paralls-verification/thread-a/a-full-backend-8aab4ee1-20261205-01/`.
- This combined-worktree result is not per-slice evidence. Frozen selections, Harness `all`, deployment, live Unreal, and complete siege were not run. No integration/main ref changed.

### H-A-495 | Morale input dependency candidate for R-B-002 / R-B-003 | 2026-12-05

- The minimal implementation SHA set is `9b7999289b4474f81d5802e134efd62f1803842a` (timestamped Pool initialization) plus `9761ce2f836c134dd838a60f94ba70a301b10d4b` (hierarchical Organization references). Both are direct children of `cd79102589670d64ac8d8b342dd91673c4d710e3`. Candidate branch `thread-a/morale-input-dependencies-20261205` assembles only those commits, with tip `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. Its diff from the baseline is limited to Pool/Organization qualification runtime, schema registry and their tests, including the shared Owner commit-builder dependency required by Pool.
- Candidate focused verification: `62 passed, 1 warning`, exit `0`, Python `3.12.2`, SQLite `3.43.1`, candidate-worktree `app.__file__`. Evidence `docs/verification/m2-2-morale-input-transfer-candidate-20261205.md`; raw output `F:/paralls-verification/thread-a/morale-input-transfer-81776b2b-20261205-01/`.
- The candidate branch has been pushed to the A remote namespace for merge-executor review. It can be reviewed and applied independently of the A branch tip. No integration or main ref was changed.
- B can use the shared-baseline candidate to proceed with Morale reader verification after the merge executor accepts it. B still owns positive `GameplayReadAs`, selector/session, historical/expired qualification, durable reopen and checkpoint + tail acceptance. A-side input tests do not establish those results.
- The current A-tip full backend run at `8aab4ee18bcafcec202498dd764e7011fa2742c5` returned `4 failed, 11165 passed, 2 skipped, 2 xfailed, 226 warnings`, exit `1`. The run did not compare the parent, so failure baseline status is unknown. Full backend is not reported as passing. Harness `all`, deployment, live Unreal and complete siege remain unverified.

### H-A-496 | R-B-002 / R-B-003 current A-tip revalidation after B blocker report | 2026-12-05

- At A HEAD `b82f74ee768c2cf4fd3dd916ddd672303113bb5b`, `D:\python\python.exe -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py` returned `63 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under this A worktree were verified before the run.
- The tested paths confirm that `PoolAuthorityService.initialize(event_time=...)` remains optional and backward-compatible, persists the timestamp, and includes it in the idempotency digest. Organization qualification accepts `organization:garrison:east@1`, rejects malformed references, and preserves durable historical reads.
- Fresh `git fetch origin --prune` resolved `origin/integration` to `cd79102589670d64ac8d8b342dd91673c4d710e3`. The candidate commits `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, and assembled tip `81776b2b95aa6e8c970fe001b3efb7c7e489450d`, are not ancestors of that integration tip. The shared-baseline blocker therefore remains with the merge executor.
- Evidence is `docs/verification/m2-2-rb002-rb003-current-a-tip-b82f74ee.md`; raw output is `F:/paralls-verification/thread-a/morale-blockers-current-b82f74ee-20261205-01/focused.log`. No integration or main ref changed. B's complete reader matrix, full backend, Harness `all`, deployment, live Unreal transport and complete siege remain unverified.

### H-A-497 | Morale input blockers revalidated and M3-1 status reconciled | 2026-12-06

- At A HEAD `4408f33a084f6d0db87828f028c737d67d64fea3`, Pool initialization event-time, Organization hierarchical references, and Morale reader regression returned `68 passed, 2 warnings`, exit `0`, using F-drive Python `3.12.2`, SQLite `3.43.1`, and A-worktree import. Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261206-4408f33a.md`; raw output: `F:/paralls-verification/thread-a/current-morale-blockers-4408f33a-20261206-8f0cf59a7d5a471fa326b422e18e9f3c/`.
- The initially recorded interpreter path `F:\paralls-g0-py312\Scripts\python.exe` was absent and that invocation ran no tests. The successful run used `F:/codex-temp/thread-a-python312/Scripts/python.exe`.
- The durable-reopen mismatch previously reported against M3-1 is fixed by ancestor `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec`. A tip has no backend diff after that fix. Post-fix evidence records 132 registered selection manifests / 852 node occurrences plus frozen five selections with zero differences. The stale board finding is corrected while M3-1 remains open for its remaining gates.
- Integration remains `cd79102589670d64ac8d8b342dd91673c4d710e3`; the bounded R-B-002/R-B-003 candidates `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b` still await merge-executor review. No integration or main ref changed.
- Full backend, Harness `all`, deployment, live Unreal transport and complete siege remain unverified. These interface tests do not establish B's complete M2-2/U7 acceptance.
### H-A-498 | R-B-002/R-B-003 current A-tip verification and M3-1 frozen selections | 2026-12-06

- At A HEAD `ae1218a3b62657f92eadd5d1730ca39e36b2846a`, focused Pool initialization, Organization qualification and Morale reader tests returned `74 passed, 2 warnings`, exit `0`, with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree.
- The checks confirm optional timestamped Pool initialization, hierarchical Organization references including `organization:garrison:east@1`, malformed-reference rejection and durable qualification history. R-B-002 and R-B-003 are implemented and verified on A. B still needs the dependency closure on its shared baseline and its own positive reader acceptance.
- Frozen ownership/modifier/equipment/inventory/shared-replay selections returned `24/12/87/56/990`, each with zero problems and improvements. A first shared-replay process did not produce a summary and was excluded. A fresh run completed successfully.
- Evidence: `docs/verification/m2-2-rb002-rb003-and-m3-1-current-tip-20261206.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-ae1218a-20261206-2bfef92008cd4f98bb4d66b655cba2a4/` and `F:/paralls-verification/thread-a/m31-frozen-current-ae1218a-20261206-fe452844ac184fa7a48eb51021ed3c62/`.
- No integration/main ref changed. Full backend, Harness `all`, all 132 registered manifests, deployment, live Unreal, complete siege and B acceptance remain unverified. This does not complete M2-2/U7, M3-1 or Architecture v2.

### H-A-499 | B R-B-002/R-B-003 status against fetched reader branch | 2026-12-06

- Freshly fetched `origin/thread-b/m2-2-morale-read-20261129` remains at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. Direct source inspection confirms `PoolAuthorityService.initialize` has no `event_time` parameter and the branch has no `organization_qualification_runtime.py`. This independently confirms B's two reported blockers on that branch revision.
- A's compatible fixes and Morale consumer regression are verified at A code ancestor `ae1218a3b62657f92eadd5d1730ca39e36b2846a`: focused suite `74 passed, 2 warnings`; frozen selections `24/12/87/56/990`, all `problems=0 improvements=0`. Evidence `docs/verification/m2-2-rb002-rb003-and-m3-1-current-tip-20261206.md`.
- Minimal shared-baseline transfer remains `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b`, each based directly on integration `cd79102589670d64ac8d8b342dd91673c4d710e3`. They are for merge-executor review only. A did not modify integration or main.
- Remaining: B must consume the shared-baseline fixes and complete positive reader acceptance, including selector/session, cross-role/faction, durable reopen and checkpoint + tail. Full backend and Harness `all` remain unverified. M2-2/U7 and Architecture v2 remain incomplete.

### H-A-500 | A HEAD 04e2b574 全量 backend 与短路径失败复验 | 2026-12-06

- A HEAD `04e2b574e07005c8d10fe58d955e19268a8e04aa` 的合并状态全量 backend 结果为 `11157 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`，退出码 `1`。原始输出：`F:/paralls-verification/thread-a/full-backend-04e2b574-20261206-01/pytest.log`。
- 短 F 盘临时根复跑同一 12 项为 `7 passed, 5 failed, 2 warnings`。七个嵌套 Population harness-evidence 节点通过，确认长临时路径导致的失败。剩余五项为本机 `tokenizers` 缺失、Task45/Task8 Godot 类型解析、Population `cold_ready` 资源边界和 recovery 测量。
- 证据：`docs/verification/full-backend-04e2b574-20261206.md`，短路径原始输出：`F:/paralls-verification/thread-a/full-backend-failure-recheck-04e2b574-20261206-01/recheck.log`。
- 此结果只代表当前合并状态全量，不能计入任何单个切片通过。Harness `all`、部署、实时 Unreal、完整 siege 和 B 的完整 M2-2/U7 验收仍未覆盖。没有修改 `integration` 或 `main`。

### H-A-501 | A current-tip registered selection and Morale input revalidation | 2026-12-06

- At A HEAD `dbb56728e7ab603512d625c00c8ad9be7d101b81`, the focused Pool, Organization qualification and Morale refold/read suite returned `74 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- All 132 registered selection manifests (852 selected-node occurrences) ran serially. Every comparer returned exit `0`, `problems=0 improvements=0`. Evidence: `docs/verification/m3-1-current-tip-registered-selections-20261206-dbb56728.md`; raw output: `F:/paralls-verification/thread-a/m31-current-tip-dbb56728-20261206-01/`.
- R-B-002 and R-B-003 are implemented on A and covered by the focused tests. Their bounded transfer remains `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled at `81776b2b95aa6e8c970fe001b3efb7c7e489450d`, for merge-executor review. The candidate is independent of the A branch tip. `integration` remains `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- The full backend result remains the separate failed run at `04e2b574`: `11157 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. Harness `all`, B's full reader acceptance, integration application, deployment, live Unreal transport, and complete siege remain unverified. No integration or main ref changed.

### H-A-502 | R-B-002 / R-B-003 current A-tip verification | 2026-12-06

- A HEAD `2c12c9a64b32b7fb0cd4dd2a3bc88e5f7652e63e` freshly passed Pool initialization, Organization qualification, and Morale reader regression tests: `68 passed, 2 warnings in 1.14s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were checked.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-tip-20261206-2c12c9a6.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-2c12c9a6-20261206-02/`.
- Minimal shared-baseline dependency closure remains `9b7999289b4474f81d5802e134efd62f1803842a` plus `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled at `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. It awaits merge-executor review. No integration/main ref changed.
- B still needs to consume the closure and complete positive reader acceptance, including selector/session, cross-role/faction, historical qualification, durable reopen, and checkpoint + tail. Full backend, Harness `all`, deployment, live Unreal, and complete siege remain unverified.

### H-A-503 | M1-5 Production Process current A-tip revalidation | 2026-12-06

- At A HEAD `09eb8e783680a660c999115aaf9b3043e719542c`, the focused Process adapter suite returned `183 passed, 2 warnings in 3.55s`, exit `0`. The registered Process selection collected 39 nodes and returned `selected=39 problems=0 improvements=0`, exit `0`.
- Evidence: `docs/verification/m1-5-process-current-tip-20261206-09eb8e78.md`; raw output `F:/paralls-verification/thread-a/m1-5-process-current-tip-20261206-01/`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- The manifest actually collected 39 nodes despite earlier descriptions of 28. This record uses the raw collected count. M1-5 still needs authoritative tick/exit namespaces, scheduler ownership/dispatch and policies, durable domain instances, package migration, Pool settlement and remaining domain lifecycle adoption. Status still needs an authoritative Pool target, cadence and exit inputs. No full backend or Harness `all` run was performed.

### H-A-504 | M6-5 approved versioned Gate content current A-tip revalidation | 2026-12-06

- At A HEAD `09eb8e783680a660c999115aaf9b3043e719542c`, focused Facility integrity/layered Gate, siege, Information wiring, Owner declaration, rule-pack and package migration tests returned `267 passed, 6 warnings in 12.81s`, exit `0`.
- The approved values remain Pool bounds `0–100`, initial `100`, breach enter/exit `40/45`, and battering-ram delta `-20`, packaged as Facility `1.0.1` with Morale/Presence `1.0.3`.
- Evidence: `docs/verification/m6-5-versioned-gate-content-current-tip-20261206.md`; raw output `F:/paralls-verification/thread-a/m6-5-gate-current-tip-20261206-01/`. This was a focused A-branch check. Registered selections, full backend, Harness `all`, deployment, live Unreal transport and complete siege were not run. M6-5 and Architecture v2 remain incomplete.

### H-A-505 | M6-5 approved versioned Gate content registered selections | 2026-12-06

- Tested A tip `d6f4c81d9a4cf4d72ca29565d07966e2697660a9`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Backend and packs source are unchanged from `09eb8e78`.
- Eight M6-5 selections returned `selected=5/19/29/26/3/3/8/6`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`. All 13 comparers exited `0` with `problems=0 improvements=0`.
- Evidence: `docs/verification/m6-5-versioned-gate-content-current-tip-selections-20261206.md`; raw logs `F:/paralls-verification/thread-a/m6-5-current-tip-selections-20261206-01/`.
- This is A-branch registered-selection evidence. Full backend, Harness `all`, deployment, live Unreal, complete siege, integration activation and M6-5/Architecture v2 completion remain unverified. No integration/main ref changed.
### H-A-507 | R-B-002/R-B-003 verification and B-branch EventSchema conflict | 2026-12-06

- At A HEAD `04ad9e7235992e2283ed292b4f83e42d8984a65e`, Pool initialization time, hierarchical Organization references and Morale consumers returned `74 passed, 2 warnings in 1.31s`, exit `0`, under Python `3.12.2` and SQLite `3.43.1`; `app.__file__` resolved inside A. `backend/` and `packs/` are unchanged from the 132-selection code state `dbb56728`.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-tip-20261206-04ad9e72.md`; raw run: `F:/paralls-verification/thread-a/rb002-rb003-recheck-20261206-02/`.
- The independently based candidate commits remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, each parented by integration `cd79102589670d64ac8d8b342dd91673c4d710e3`. Applying the Pool candidate to B reader tip `8e83b7c6` conflicted in `event_schema_registry.py`, `owner_runtime_base.py`, `pool_runtime.py`, and `test_pool_runtime.py`. These overlap with B's Package lifecycle/EventSchema work, OwnerCommitBuilder/replay changes, and its Pool foundation. Pytest collection at the earlier unresolved candidate exited `4` on a conflict marker. This is an integration conflict, not a product test failure. Raw diagnostic: `F:/paralls-verification/thread-a/b-morale-candidate-check-20261206-01/`.
- The merge executor must reconcile the overlapping Pool and OwnerCommitBuilder/replay implementations, resolve EventSchema registration and Pool tests, then rerun the combined suite. A did not change B-owned files or modify `integration`/`main`. B's positive Morale reader acceptance and M2-2/U7 remain incomplete.


### H-A-508 | R-B-002 / R-B-003 direct B-baseline compatibility delivery | 2026-12-06

- **已验证：** 在 B 当前基线 `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` 复现了 `PoolAuthorityService.initialize(event_time=...)` 缺失和 `organization:garrison:east@1` 被拒绝。最小修复提交为 `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`，父提交就是该 B 基线，已推送 `origin/thread-a/morale-b-compat-20261206`。
- **实现：** Pool 初始化新增向后兼容的可选非负整数 `event_time`，持久化并参与幂等摘要。Organization qualification 接受非空分层组织引用并继续拒绝空段、缺失/重复版本分隔符和空白。
- **验证：** B 基线隔离工作区两个完整测试文件 `60 passed, 2 warnings`，exit `0`。Python `3.12.2`、SQLite `3.43.1`、`app.__file__` 均已核验。原始输出 `F:/paralls-verification/thread-a/rb002-rb003-b-compat-20261206-01/`。初始失败复现日志 `F:/paralls-verification/thread-a/rb002-rb003-b-baseline-20261206-01/pytest.log`。
- **交付范围：** B 可只 cherry-pick `aed65fda` 到 `5252b2cf`。该提交脱离 A 其他提交独立成立。没有修改 integration/main，也没有改 B 工作区。
- **未覆盖：** B 正向 Morale reader、selector/session、跨角色/跨阵营、历史/过期/unknown、durable reopen、checkpoint + tail、全量 backend、Harness `all`、部署、实时 Unreal、完整 siege。M2-2/U7 和 Architecture v2 仍未完成。

### H-A-509 | M3-1 OwnerCommitBuilder U11 selection registration and A-tip verification | 2026-12-06

- Added `docs/verification/selection/m3-1-owner-commit-builder.json` with seven nodes covering the builder's output contract, explicit/omitted read revisions, and migrated Owner retry/rejection behavior.
- At code tip `04ad9e7235992e2283ed292b4f83e42d8984a65e`, the focused OwnerCommitBuilder and migrated-consumer suite returned `202 passed, 2 warnings`, exit `0`. Frozen comparison returned `selected=7 problems=0 improvements=0`, exit `0`.
- Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261206-04ad9e72.md`; raw outputs `F:/paralls-verification/thread-a/m31-ownerbuilder-current-20261206-01/` and `F:/paralls-verification/thread-a/m31-ownerbuilder-selection-20261206-01/`.
- The earlier 132-manifest comparison at `dbb56728` covers identical `backend/` and `packs/` trees, but was not rerun in this increment. Full backend remains failed at `49a900dd`; Harness `all`, complete U1-U10 reassessment, deployment, live Unreal and full siege were not run. M3-1 remains pending gate review, and no integration/main ref changed.

### H-A-510 | M3-1 U11 fresh verification and R-B-002/R-B-003 delivery reminder | 2026-12-06

- M3-1 U11 at A HEAD `04ad9e7235992e2283ed292b4f83e42d8984a65e` was freshly verified with `202 passed, 2 warnings` and dedicated selection `selected=7 problems=0 improvements=0`.
- Evidence: `docs/verification/m3-1-owner-commit-builder-current-tip-20261206-04ad9e72.md`; raw output `F:/paralls-verification/thread-a/m31-final-20261206-7b57d9be/`.
- The B-reported R-B-002/R-B-003 fixes remain available as the independent B-baseline child `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`, with `60 passed, 2 warnings` on B baseline `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`. It is pushed at `origin/thread-a/morale-b-compat-20261206` and does not modify integration/main.
- The first comparer attempt hit an existing output-directory collision and was rerun in a unique directory. No product failure is attributed to that setup issue.
- Full backend, Harness `all`, integration application, deployment, live Unreal, complete siege, and full M2-2/U7 acceptance remain unverified. Architecture v2 is not complete.

### H-A-511 | R-B-002/R-B-003 A-tip revalidation | 2026-12-06
- **证据：** `docs/verification/m2-2-rb002-rb003-a-tip-20261206-3ab4ff52.md`；原始输出 `F:/paralls-verification/thread-a/rb002-rb003-current-a-3ab4ff52-20261206-01/`。
- **已验证：** A HEAD `3ab4ff5264810058481fceaadefdc4a74b894796` 的 Pool 初始化事件时间与 Organization 层级引用测试 `63 passed, 2 warnings`。`organization:garrison:east@1` 可接受，非法格式继续拒绝，历史资格可重开读取。
- **B 可用交付：** `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` 直接基于 B `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`，可单独 cherry-pick。它没有进入 integration/main。
- **未覆盖：** B 共享基线上的正向 Morale reader、完整 selector/session 与跨角色/阵营矩阵、checkpoint + tail reader 验收、部署、实时 Unreal、完整 siege。此前 `9b799928` + `9761ce2f` 的 A 依赖闭包仍待合并执行者解决重叠冲突并复验。
- **独立交付复验：** 在 B 基线子提交 `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` 重新运行 Pool 与 Organization qualification 两个完整测试文件，结果 `60 passed, 2 warnings`，exit `0`。原始输出 `F:/paralls-verification/thread-a/morale-b-compat-final-20261206-02/pytest.log`。首次尝试因 pytest 临时目录父目录未建立而出现 fixture setup errors，修正后重跑结果如上。

### H-A-512 | M3-1 OwnerCommitBuilder U1–U10 applicability audit | 2026-12-06

- Added `docs/verification/m3-1-owner-commit-builder-u1-u10-audit-20261206.md` to classify U1–U10 against the shared batch-construction mechanism. It records direct builder callers from `rg`, distinguishes builder evidence from domain acceptance, and leaves U5/U6 partial and U9 with the full-backend failure visible.
- Verification reuses exact-code evidence: focused builder/consumer tests `202 passed, 2 warnings`; dedicated selection `7/0/0`; all 132 registered manifests (852 occurrences) `problems=0 improvements=0`; frozen selections `24/12/87/56/990` with zero differences. The raw records are referenced in the audit.
- Full backend at the same implementation tree remains failed: `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`. This is combined worktree evidence, not an individual M3-1 slice pass. Harness `all`, deployment, live Unreal and complete siege remain unrun.
- M3-1 remains `待门禁`; the audit closes the missing applicability review only. No runtime, integration, or main branch changed.

### H-A-513 | R-B-002 / R-B-003 current A-tip revalidation after B feedback | 2026-12-06

- At A HEAD `974c8c28f737563881432dca4019a52523aa6780`, focused Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.30s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. The backend/packs code tree matches `04ad9e72`; subsequent commits are documentation-only.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-20261206-974c8c28.md`; raw output root `F:/paralls-verification/thread-a/rb002-rb003-current-a-20261206-01/`.
- The first test invocation used a nonexistent Morale test filename and exited `4` before collection. The corrected command used `test_morale_read_as.py` and passed. Both logs are retained, with only the corrected run counted as verification.
- Fresh fetch confirms B reader branch `origin/thread-b/m2-2-morale-read-20261129` remains at `8e83b7c6`. The independent compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` remains available as a direct child of B baseline `5252b2cf`, validated at `60 passed, 2 warnings`. B must consume this delivery or an equivalent shared-baseline resolution before reader acceptance.
- This closes only A-side R-B-002/R-B-003 interface verification. B's positive selector/session, cross-role/faction, historical grant/revoke/expiry/unknown, durable reopen and checkpoint + tail reader acceptance remain unverified. No integration/main ref changed; M2-2/U7 and Architecture v2 remain incomplete.

### H-A-514 | Current A-tip R-B-002/R-B-003 and M3-1 revalidation | 2026-12-06

- A HEAD `e16e9b8dbef8311219f12c6b3811e5723a5cbe88` passed the corrected focused run with `74 passed, 2 warnings`. The first invocation only failed because the new F: evidence parent directory did not exist. Raw evidence retains both attempts at `F:/paralls-verification/thread-a/m3-1-current-e16e9b8d-20261206-01/`.
- Registered selection results were `m3-1=7`, `pool=51`, `read_as=5`, `organization qualification=31`, `organization hierarchical ref=1`, `morale replay=1`, `information=3`, and `presence=24`, all with `problems=0 improvements=0`.
- Fresh B fetch is `8e83b7c6`. It still lacks `PoolAuthorityService.initialize(event_time=...)` and `organization_qualification_runtime.py`. The independent `aed65fda` fix is valid only against B parent `5252b2cf`, with its own `60 passed, 2 warnings` evidence. It cannot be represented as already applied to the fetched reader tip. Prior candidate application conflicts remain a merge-executor issue in EventSchema, OwnerCommitBuilder/replay and Pool files.
- This is an A-side interface and selection revalidation. B positive Morale reader, full M2-2/U7, integration application, full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified. No integration/main ref changed.

### H-A-515 | M1-3 current A-tip selections and B Morale baseline compatibility | 2026-12-06

- At A HEAD `d88e1770ef9f9b1c9c9facf7562a73d561dee06f`, Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Focused Pool, Organization qualification and Morale refold/read tests returned `74 passed, 2 warnings`, exit `0`.
- The M1-3 Pool selection returned `selected=51 problems=0 improvements=0`; Pool domain-owner returned `1/0/0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences, exit `0`.
- Evidence is `docs/verification/m1-3-current-tip-20261206-d88e1770.md`. Raw logs are under `F:/paralls-verification/thread-a/rb002-rb003-current-A-d88e1770-20261206-01/`, `F:/paralls-verification/thread-a/m1-3-current-tip-d88e1770-20261206-02/`, and `F:/paralls-verification/thread-a/m1-3-current-tip-d88e1770-20261206-03/`.
- Git ancestry confirms `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` is a direct child of B base `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`. The reported reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed` does not descend from that base and has no qualification runtime or tests. Applying `aed65fda` there adds the Pool changes but presents the qualification source/tests as delete/add conflicts because those paths are absent at that tip. Therefore the commit can be consumed independently on `5252b2cf`, but it is not directly applicable as a complete cherry-pick to `8e83b7c6`; the merge executor must establish a common baseline or port the small compatibility change onto the reader history.
- A did not modify B reader files or `integration`/`main`. B positive reader acceptance, integration application, full backend, Harness `all`, deployment, live Unreal and complete siege remain unverified. M1-3 and M2-2/U7 remain incomplete.

### H-A-516 | R-B-002/R-B-003 current A-tip interface recheck | 2026-12-06

- A HEAD `841cb67c7f4554e87bec1f2a7f6cef6cc91134c8` passes `backend/tests/test_pool_runtime.py` and `backend/tests/test_organization_qualification_runtime.py`: `63 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-tip-20261206-841cb67c.md`; raw output: `F:/paralls-verification/thread-a/morale-input-current-a841-20261206-01/pytest.log`.
- `PoolAuthorityService.initialize(event_time=...)` persists event time and includes it in the idempotency digest. Organization qualification accepts `organization:garrison:east@1` and rejects malformed references. Focused tests cover durable reopen and checkpoint + tail reconstruction.
- The independent compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` targets B baseline `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`, while B's reported reader branch is `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The reader branch does not descend from that baseline and lacks the qualification module. Prior application encountered overlapping Pool, EventSchema, and Owner replay changes. A-side validation does not resolve this integration conflict or establish B reader acceptance.
- B still needs the bounded compatibility change applied to its actual baseline, followed by positive Morale `GameplayReadAs` validation. No B-owned files or integration/main refs changed. Full backend, Harness `all`, deployment, live Unreal, and complete siege were not run.

### H-A-517 | R-B-002/R-B-003 current A-head revalidation | 2026-12-06

- At A HEAD `23362ad32fae15b669fb2123eb3af09ab08b82df`, Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.35s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-head-20261206-23362ad3.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-current-head-23362ad3-20261206-01/`.
- The B-baseline compatibility commit remains `aed65fda7f47e7d6ae6e97b184da7b2602838c6e`, based on `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`, with its prior isolated result `60 passed, 2 warnings`. B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed` diverges from that base. B reader positive acceptance and the merge-executor baseline resolution remain open.
- This verification did not change B-owned paths or `integration`/`main`. Full backend, Harness `all`, deployment, live Unreal, complete siege, and Architecture v2 completion remain unverified.
### H-A-518 | R-B-002/R-B-003 current A-head revalidation | 2026-12-06

- At A HEAD `f0476c04aaa757a72b903f39068c707d6d57bc5b`, Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 1 warning`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import were verified.
- Evidence: `../verification/m2-2-rb002-rb003-current-a-head-20261206-f0476c04.md`; raw logs `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-20261206-03/`.
- A-side conclusion: R-B-002 is satisfied by optional `PoolAuthorityService.initialize(event_time=...)`, with timestamp persistence and idempotency binding. R-B-003 is satisfied by hierarchical Organization-reference acceptance with malformed-reference rejection and durable history reads.
- B compatibility boundary: `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` remains a separately verified child of B base `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` (`60 passed, 2 warnings`). Fetched B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed` diverges from that base. B needs a merge-executor baseline reconciliation or bounded port. A did not edit B-owned code or `integration`/`main`.
- Unverified: B positive Morale reader acceptance, full backend, Harness `all`, deployment, live Unreal, complete siege, and Architecture v2 completion.
### H-A-519 | R-B-002/R-B-003 current F-only A-tip verification | 2026-12-06

- At A HEAD `23362ad32fae15b669fb2123eb3af09ab08b82df`, Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 3.97s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` inside the F-only A worktree were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-fonly-tip-20261206-23362ad3.md`; raw output: `F:/paralls-verification/thread-a/rbb002-rb003-current-fonly-23362ad3-20261206-01/`.
- A has the timestamped Pool initialization and hierarchical Organization-reference fixes. Compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` is independently verified on its B parent `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`. B's reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed` is divergent, so this commit is not yet present there. The merge executor must resolve the common-baseline or bounded-port path before B reader acceptance.
- This A-side check does not verify B's positive reader, full M2-2/U7, integration application, full backend, Harness `all`, deployment, live Unreal or complete siege. No B-owned path or integration/main ref changed.

### H-A-520 | R-B-002/R-B-003 current A-head verification after B feedback | 2026-12-06

- At A HEAD `063c6f859ee250b7d45b2dd9b65107e622993f2d`, `test_pool_runtime.py`, `test_organization_qualification_runtime.py`, `test_morale_refold_runtime.py`, and `test_morale_read_as.py` returned `74 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` inside the A worktree were verified.
- Evidence: `docs/verification/m2-2-rb002-rb003-current-a-head-20261206-063c6f85.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-063c6f85-20261206-01/`.
- R-B-002 is covered by backward-compatible optional Pool initialization `event_time`, persistence, and idempotency binding. R-B-003 accepts `organization:garrison:east@1`, rejects malformed references, and preserves durable qualification reads. No additional Organization or Pool input is required for these two fixes.
- B's positive Morale reader acceptance remains unverified. Compatibility commit `aed65fda7f47e7d6ae6e97b184da7b2602838c6e` targets B base `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4`, while the reported reader tip is `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The merge executor must reconcile the baseline or apply a bounded port. A changed no B-owned paths and did not modify `integration` or `main`.
- Full backend, Harness `all`, deployment, live Unreal, complete siege, and full M2-2/U7 remain unverified.
### H-A-521 | M1-5 current A-tip Process selection revalidation | 2026-12-06

- At A code HEAD `de976c75bf32f6b3d0cb4fa8a6526e7396cf818b`, the focused Process suite returned `160 passed, 2 warnings`, exit `0`. The registered M1-5 adapter selection returned `selected=39 problems=0 improvements=0`, exit `0`.
- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. `PYTHONPATH` targeted this worktree's backend.
- Evidence: `docs/verification/m1-5-process-current-a-tip-20261206-de976c75.md`; focused raw output `F:/paralls-verification/thread-a/m1-5-process-current-head-de976c75-20261206-01/focused.log`; selection logs `F:/paralls-verification/thread-a/m1-5-process-current-tip-de976c75-20261206-02/`.
- The selection manifest is `head=working-tree`; it is current-tree evidence, not isolated commit verification. No runtime code changed. No integration/main ref changed.
- M1-5 remains incomplete. Authoritative tick/exit namespace, scheduler ownership and dispatch, temporal policy, durable temporal instances, package migration, Pool settlement, and additional domain adoption remain unfinished. Status still lacks its authoritative Pool target, cadence, and exit inputs.
- Frozen five selections, all registered selections, full backend, Harness `all`, deployment, live Unreal, and complete siege were not run in this revalidation.
### H-A-522 | R-B-002/R-B-003 and all registered selections at current A tip | 2026-12-06

- At A HEAD `c246f195057f789ba6438eeeeed5af180203a25b`, Pool, Organization qualification, Morale refold and Morale read tests returned `74 passed, 2 warnings in 1.31s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and the F-drive A-worktree import were verified.
- The A tree includes backward-compatible `PoolAuthorityService.initialize(event_time=...)`, event-time persistence and idempotency binding. Organization qualification accepts `organization:garrison:east@1` and continues to reject malformed references. This directly addresses B's R-B-002/R-B-003 feedback on A.
- All `133` registered selection manifests, totaling `859` selected-node occurrences, were compared serially at the current A code tip. Each comparer exited `0` with `problems=0 improvements=0`.
- Evidence: `docs/verification/m2-2-rb002-rb003-and-registered-selections-current-a-tip-20261206-c246f195.md`; focused raw output `F:/paralls-verification/thread-a/rb002-rb003-current-c246f195-20261206-01/`; selection raw output `F:/paralls-verification/thread-a/m31-all-registered-current-c246f195-20261206-01/`.
- This confirms A-side input behavior only. B reader branch `8e83b7c6` does not descend from compatibility commit `aed65fda`'s B base `5252b2cf`. B positive Morale reader acceptance still requires the merge executor to reconcile the shared base or apply a bounded port, followed by B's reader tests. Full backend, Harness `all`, integration application, deployment, live Unreal and complete siege remain unverified. No B-owned path or integration/main ref changed.

### H-A-523 | R-B-002/R-B-003 current A-head revalidation | 2026-12-06

- A HEAD `8986d88cac8a4af66389c695a70b1abc815bf013` revalidated Pool initialization, Organization qualification, Morale refold and Morale read with `74 passed, 2 warnings in 1.32s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import were verified.
- Evidence: `../verification/m2-2-rb002-rb003-current-a-head-20261206-8986d88.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-current-a-head-8986d88-20261206-04/`.
- The A-side contracts are implemented and reverified. B reader positive acceptance and shared-baseline reconciliation remain outside this evidence. Full backend, Harness `all`, deployment, live Unreal, complete siege and M2-2/U7 remain unverified. No B-owned path or integration/main ref changed.

### H-A-525 | B compatibility delivery relationship correction | 2026-12-06

- The bounded R-B-002/R-B-003 code commit is `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, whose parent equals B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The evidence/documentation follow-up is `8bf965e3c34dea987427596bfa1d9fc091d96e75`.
- This direct-child delivery is available for B to consume. B must still rerun positive Morale `GameplayReadAs` acceptance, including selector/session, cross-role and cross-faction, expiry/unknown, durable reopen, and checkpoint + tail behavior. No B-owned path, `integration`, or `main` was modified.
### H-A-526 | M3-1 current-tip revalidation and Morale compatibility SHA | 2026-12-06

- A current tip `889cb2b60c39ae20b6b9b40fea7c27048798ba39` passes the M3-1 focused suite with `202 passed, 2 warnings` and M3-1 selection with `selected=7 problems=0 improvements=0`. Python 3.12.2, SQLite 3.43.1, and A-worktree import were verified.
- Evidence: `docs/verification/m3-1-and-morale-compat-current-a-tip-20261206-889cb2b6.md`; raw output roots `F:/paralls-verification/thread-a/m31-current-889cb2b6-20261206-01/` and `F:/paralls-verification/thread-a/m31-current-889cb2b6-20261206-02/`.
- B can consume the minimal R-B-002/R-B-003 code commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`. Its parent is B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`; its paths are Pool runtime/tests and Organization qualification runtime/schema/registry/tests. The SHA is directly applicable without bringing in A's other migrations.
- B reader acceptance remains its responsibility after consuming the SHA, including selector/session, cross-role/faction, historical revocation/expiry/unknown, durable reopen and checkpoint + tail. M3-1 remains pending its full gate. Full backend remains failed at code-equivalent `49a900dd` with `5 failed, 11164 passed, 2 skipped, 2 xfailed`; Harness `all`, integration application, deployment, live Unreal and complete siege remain unverified. No B-owned paths or integration/main refs changed.

### H-A-527 | R-B-002/R-B-003 isolated direct-child verification | 2026-12-06

- Independently checked exact commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`. Its parent is B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`; it contains only the Pool timestamp and Organization qualification dependency closure needed for the two reported blockers.
- In a detached worktree at that SHA, the complete Pool and Organization qualification test files returned `60 passed, 2 warnings in 1.08s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and worktree-local `app.__file__` were verified. Evidence `../verification/m2-2-rb002-rb003-b-direct-child-20261206.md`; raw output `F:/paralls-verification/thread-a/rb002-rb003-a94f98bb-20261206-02/pytest.log`.
- The specified `D:\Temp` interpreter path no longer exists. Verification used the same Python 3.12.2 installation at `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`; artifacts remained on F:.
- This confirms an A-provided compatibility commit for B to consume. It does not establish B reader acceptance. Selector/session, cross-role/faction, history and checkpoint + tail reader coverage remain B-owned. No B files, `integration`, or `main` were modified.

### H-A-528 | M3-1 registered and frozen selection verification | 2026-12-06

- At documentation tip `51bee5560b3ab02f1ab1fc670e5963a0260989ce`, with `backend/` and `packs/` unchanged from tested code tip `04ad9e72`, all 133 registered manifests ran serially. The 859 selected-node occurrences all returned exit `0` with `problems=0 improvements=0`.
- Frozen selections returned ownership `24`, modifier `12`, equipment `87`, inventory `56`, and shared-replay `990`, all with zero problems/improvements. Total frozen selection depth was 1,169 nodes.
- Evidence `../verification/m3-1-registered-and-frozen-selections-20261206-51bee556.md`; raw roots `F:/paralls-verification/thread-a/m31-registered-20261206-51bee556-01/` and `F:/paralls-verification/thread-a/m31-frozen-20261206-51bee556-01/`.
- This is selection evidence only. The full backend remains the recorded `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`; focused M3-1 evidence, Harness `all`, integration application, deployment, live Unreal, complete siege, B's positive Morale reader, M2-2/U7 and Architecture v2 remain unresolved. No B-owned path, `integration`, or `main` was modified.
### H-A-529 | M3-3 A-owned replay audit and R-B-002/R-B-003 recheck | 2026-12-06

- A-owned migrated paths in Credential, Ownership, LandRight, Pool, Organization qualification, package migration, and Production Process were statically enumerated. Each inspected retry path delegates receipt validation to `replay_duplicate` or adds a domain-specific source-transaction validation before append. No additional independently repairable A-owned replay defect was found.
- Fresh focused tests for Pool and Organization qualification returned `63 passed, 2 warnings`, exit `0`, with Python 3.12.2, SQLite 3.43.1, and A-worktree `app.__file__` verified. Evidence `docs/verification/m3-3-a-owned-replay-audit-20261206-33b2c423.md`, raw output `F:/paralls-verification/thread-a/rb002-rb003-a-head-33b2c423-20261206-02/`.
- R-B-002 and R-B-003 remain A-side verified. B still owns positive Morale reader acceptance after consuming the minimal compatibility closure `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`.
- M1-2 remains blocked by the shared `inventory_runtime.py` boundary. M1-5 remains open for authoritative temporal contracts. M3-3 remains incomplete for shared, B-owned, and unassigned replay paths. No integration or main ref changed.

### H-A-530 | M3-1 current A-tip focused, registered-selection and frozen-selection verification | 2026-12-06

- At A tip `33b2c423a68670963dc1bab09c72f0cd451a99ff`, focused OwnerCommitBuilder and migrated-consumer tests returned `202 passed, 2 warnings in 4.92s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- All 133 registered selection manifests ran serially: 859 selected-node occurrences, each exit `0` with `problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all zero differences.
- Evidence `../verification/m3-1-owner-commit-builder-current-a-tip-20261206-33b2c423.md`; raw logs `F:/paralls-verification/thread-a/m31-a-head-33b2c423-20261206-01/`.
- The latest full backend run at code ancestor `04e2b574` returned `11157 passed, 12 failed, 2 skipped, 2 xfailed`, exit `1`. This is combined-worktree evidence and is separate from the selection results. No full backend rerun was done at the documentation tip.
- M3-1 remains `待门禁`. Harness `all`, complete U1-U10 reassessment, integration application, deployment, live Unreal transport, complete siege, B's positive M2-2/U7 reader acceptance and Architecture v2 remain unverified. No integration/main ref changed.
### H-A-531 | R-B-002/R-B-003 live A-tip verification | 2026-12-06

- Rechecked A HEAD `d20a28b614b4c33f612e2def676c33281e95a70c`. The complete Pool and Organization qualification test files returned `63 passed, 2 warnings in 0.70s`, exit `0`, under Python `3.12.2` and SQLite `3.43.1`; `app.__file__` resolves inside the A worktree.
- Evidence: `../verification/m2-2-rb002-rb003-live-tip-d20a28b6-20261206.md`; raw output: `F:/paralls-verification/thread-a/rb002-rb003-live-20261206-01/`.
- The bounded input delivery `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` is the direct child of B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. A has no further input code required for R-B-002/R-B-003. B still owns positive reader acceptance for selector/session binding, cross-role/faction isolation, historical states, durable reopen, and checkpoint + tail.
- No B-owned paths, `integration`, or `main` refs changed. Full backend, Harness `all`, integration application, deployment, live Unreal, and complete siege were not verified in this run.

### H-A-532 | M2-2 read_as A-tip selection and B handoff | 2026-12-06

- A HEAD `dd2067b5c7bd8e408e4bedc055cf3c0e09663bd7` ran `docs/verification/selection/m2-2-read-as-next-batch.json` with `selected=14 problems=0 improvements=0`, exit `0`. Evidence `docs/verification/m2-2-read-as-current-a-tip-20261206.md`; raw output `F:/paralls-verification/thread-a/m22-read-as-current-a-20261206-02/`.
- A-side evidence covers Information recipient-private reads, Morale/Presence historical qualification boundaries, durable reopen, checkpoint + tail reconstruction, and bound actor/authoritative-clock route tests. The manifest is current-tree evidence and is not per-slice evidence.
- B's independent Morale reader report is not present in A's worktree. B must deliver the exact applied baseline and reader SHA, then report production transport/session binding, selector isolation, cross-role/faction isolation, historical granted/revoked/expired/unknown behavior, durable reopen, checkpoint + tail reader equivalence, and whether checkpoint-backed Pool projection is required. B should keep U9 and broader gates separate.
- No B-owned path, `integration`, or `main` was modified.

### H-A-534 | M6-5 composition current A-tip focused revalidation | 2026-12-06

- At A HEAD `8d21eed4ee3ccaf44d0e6815dcd487d1cf386386`, seven focused siege/Facility/Presence/Information/Morale test files returned `120 passed, 6 warnings in 9.33s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Evidence: `../verification/m6-5-composition-current-a-tip-20261206-8d21eed4.md`; raw output `F:/paralls-verification/thread-a/m6-5-composition-a-head-8d21eed4-20261206-02/`.
- This verifies A's focused composition paths. It does not verify complete siege initialization-to-reader, B's positive Morale `GameplayReadAs` reader, full backend, Harness `all`, deployment activation, or live Unreal. M6-5 remains in progress.
- B still owns its reader-side acceptance. It should apply the bounded input dependency `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` (direct child of reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`) and report the applied base and reader SHA, selector/session binding, cross-role/faction isolation, historical granted/revoked/expired/unknown behavior, durable reopen, checkpoint + tail equivalence, and checkpoint-backed Pool projection scope.

### H-A-533 | M3-2 StoreReadSnapshot current A-tip revalidation | 2026-12-06

- At A HEAD `06bf78ba66f5f491faa4c8152cca24a907b2942a`, the M3-2 focused suite returned `37 passed, 2 warnings in 1.48s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Registered M3-2 selection returned `7/0/0`; frozen selections returned ownership `24/0/0`, modifier `12/0/0`, equipment `87/0/0`, inventory `56/0/0`, and shared-replay `990/0/0`.
- Evidence `../verification/m3-2-store-read-snapshot-20261122.md`; raw outputs `F:/paralls-verification/thread-a/m3-2-current-tip-06bf78ba-20261206-01/`.
- This is focused and selection evidence. Full backend and Harness `all` were not run. M3-2 remains `待门禁`. No runtime files, B-owned paths, `integration`, or `main` changed.

### H-A-535 | M3-2 StoreReadSnapshot current A-tip revalidation | 2026-12-06

- At A HEAD `33d75978a44bf388e7ba780914841c0ec8ec21fe`, the focused suite returned `37 passed, 2 warnings in 1.61s`, exit `0`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- Registered M3-2 selection returned `7/0/0`; frozen ownership/modifier/equipment/inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements.
- Evidence `../verification/m3-2-store-read-snapshot-20261122.md`; raw output `F:/paralls-verification/thread-a/m3-2-current-tip-33d75978-20261206-01/`.
- Full backend, Harness `all`, deployment, live Unreal, complete siege and integration application were not run. M3-2 remains `待门禁`. No runtime files, B-owned paths, `integration`, or `main` changed.

### H-A-536 | M2-2 B Morale reader report reconciled with current A route | 2026-12-06

- A HEAD `61fb15e502ea433db3cdee803474168bbde72eec` revalidated the focused Morale/Pool/Organization/replay/M6-5/Information/WebSocket tests: `177 passed, 6 warnings in 9.08s`, exit `0`. The A 14-node read-as selection returned `selected=14 problems=0 improvements=0`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` are recorded in `docs/verification/m2-2-morale-b-acceptance-reconciliation-20261206.md`; raw logs are under `F:/paralls-verification/thread-a/morale-b-slice-current-a-tip-61fb15e5-20261206-01/` and `F:/paralls-verification/thread-a/morale-read-as-selection-a-tip-61fb15e5-20261206-01/`.
- B report at `5d5f25660303ea785dae9bed4e3d20786180b07e` reports `176 passed`, reader selection `9/0/0`, and frozen selections `24/12/87/56/990`, plus durable reopen and generic checkpoint-plus-tail/full replay equivalence. Its statement that `main.py` has no Morale route describes the B baseline. Current A has `morale_read` from `74ffd8eae35eea22ba1f8e8385143cfc1b29aa4c`, and the route has bound actor/session/clock test coverage.
- **B follow-up:** reconcile onto a shared test baseline containing both A's bound `morale_read` route and B's reader assembly. Verify the combined production message-to-reader path and publish exact baseline/reader SHA plus the selector/session, role/faction, grant/revoke/expiry/unknown, reopen and checkpoint-tail vectors run. Do not reimplement the A route solely because it is absent from B's old commit. Existing evidence covers generic checkpoint-tail replay and full-stream Morale reconstruction, not checkpoint-backed Pool projection. Keep U9 and broader gates separate.
- **未验证：** shared-baseline combined route + reader, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and M2-2/U7 closure. No B-owned files, `integration`, `main`, or external documentation repository changed.

### H-A-537 | M6-5 current A-head composition and selection revalidation | 2026-12-06

- At A HEAD `01d1347b7037e1fa839c1f5f3288f5c49984a732`, the focused composition suite returned `138 passed, 6 warnings in 11.00s`, exit `0`. The eight registered M6-5 selections returned `5/19/29/26/3/3/8/6`, and frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`; every comparison had zero problems and improvements.
- Evidence `../verification/m6-5-composition-current-a-tip-20261206-01d1347b.md`; raw output `F:/paralls-verification/thread-a/m6-5-current-a-head-01d1347b-20261206-01/`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under this A worktree were confirmed. The previously specified `D:\Temp\paralls-g0-py312\Scripts\python.exe` was absent, so the existing `D:\python\python.exe` Python 3.12.2 interpreter was used. All created output and temporary files were placed on F:.
- This verifies the focused A-side composition and registered/frozen selections only. Complete siege, B's combined production Morale reader acceptance, full backend, Harness `all`, deployment activation, live Unreal, and U9 remain unverified. M6-5 remains in progress. No runtime source, B-owned path, `integration`, or `main` changed.
### H-A-538 | A-side casualty-to-Morale production reader composition | 2026-12-06

- At A code base `fead5d835619f6ab4a40f9110f7fd61e72156b42` plus a test-only change, the real M6-5 runtime now has a single production composition regression: four rostered defenders, one committed casualty, L5 dispatch/refold, then bound-session `morale_read` returns `75.00` at tick 8 from event time 7.
- Verification: WebSocket test file `13 passed, 6 warnings`, exit `0`; M6-5 production-wiring selection `selected=6 problems=0 improvements=0`, exit `0`. Environment and raw evidence are in `docs/verification/m6-5-casualty-to-morale-read-20261206.md` and `F:/paralls-verification/thread-a/morale-route-casualty-20261206-01/`.
- **B deliverable:** on a shared baseline containing A's production route and B's reader assembly, provide exact base/reader SHAs and run selector/session, cross-role/faction, historical grant/revoke/expiry/unknown, durable reopen and checkpoint + tail reader vectors. State whether checkpoint-backed Pool projection is required. A has verified the composition path; it has not verified B's reader matrix.
- Full backend, Harness `all`, deployment, live Unreal, complete siege, U9, M2-2/U7 remain unverified. No B-owned source or `integration`/`main` refs were changed.
### H-A-539 | M3-1 current A-tip verification and B handoff | 2026-12-06

- A HEAD `5fbc60411155b5bad02e1e3ec101065b75fe8b71` passed the focused OwnerCommitBuilder/migrated-consumer suite with `202 passed, 2 warnings`; the dedicated M3-1 selection returned `selected=7 problems=0 improvements=0`. Evidence `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261206-5fbc6041.md` and raw output under `F:/paralls-verification/thread-a/m31-current-5fbc6041-20261206-02/` and `...-03/`.
- The current-tip full backend returned `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`. Failures are outside the focused M3-1 scope by test ownership and were not fully bisected. Full-backend evidence is `F:/paralls-verification/thread-a/m31-full-current-5fbc6041-20261206-01/`.
- B's outstanding deliverable remains a shared baseline containing A's bound `morale_read` route and B's reader assembly. B must publish exact base/reader SHAs and verify production message-to-reader transport, selector/session binding, cross-role/faction isolation, historical granted/revoked/expired/unknown behavior, durable reopen, checkpoint + tail equivalence, and whether checkpoint-backed Pool projection is needed. B should not claim M2-2/U7 closure from its prior isolated report.
- No B-owned files, `integration`, or `main` refs were modified. Existing untracked files were left untouched.

### H-A-540 | M3-1 registered and frozen selections at current A source | 2026-12-06

- At tested code SHA `5fbc60411155b5bad02e1e3ec101065b75fe8b71`, all 133 registered selection manifests covered 868 selected nodes and reported `problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences.
- Current A HEAD `8ee7cc515b762ddf59a49eb33203f1fb25492d00` has identical `backend/`, `packs/`, and selection manifests. Evidence `../verification/m3-1-current-tip-registered-frozen-selections-20261206-5fbc6041.md`; raw output `F:/paralls-verification/thread-a/m31-all-selections-current-5fbc6041-20261206-04/`.
- This is combined-worktree selection evidence, not independent slice evidence. The full backend remains failed at `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`; M3-1 remains `待门禁`. No `integration` or `main` ref changed.

### H-A-541 | M2-2 Morale reader report reconciliation at A tip | 2026-12-06

- A HEAD `f441ace467b4364a57bd97411a7ef5dfd718eb36` ran the registered A read-as selection with `selected=14 problems=0 improvements=0`, exit `0`. Environment and A import are recorded in `docs/verification/m2-2-morale-b-report-reconciliation-a-tip-20261206.md`; raw output is `F:/paralls-verification/thread-a/morale-b-report-reconciliation-a-f441ace-20261206-01/`.
- B's separate report records reader `5d5f25660303ea785dae9bed4e3d20786180b07e`, dependency `89e9e5f7`, focused `176 passed`, Morale selection `9/0/0`, and frozen `24/12/87/56/990` zero-difference results. Those results remain attributed to B's checkout.
- **B required:** run one shared baseline containing A's bound `morale_read` route and B's reader assembly, and publish exact base/reader SHAs plus production transport, session/actor, selector, cross-role/faction, historical grant/revoke/expiry/unknown, durable reopen, and checkpoint-tail results. No new A dependency is currently identified.
- **未覆盖：** combined route-plus-reader checkout, checkpoint-backed Pool projection, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and M2-2/U7 closure. No B-owned path or integration/main ref changed.
### H-A-542 | M2-2 current A-tip Morale/read-as verification | 2026-12-06

- A HEAD `948c3aa194c53963807d31cb64f0d1c6256b25f0` ran the nine-file Morale/Pool/Organization qualification/event persistence/Information replay/M6-5/WebSocket combination with `177 passed, 6 warnings`, exit `0`.
- The M2-2 read-as selection returned `14/0/0`; eight M6-5 selections returned `3/5/3/8/19/29/26/6`, and frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all with zero problems and improvements. Python `3.12.2`, SQLite `3.43.1`, and A-worktree import are recorded in the evidence.
- Evidence `docs/verification/m2-2-morale-current-a-tip-20261206-948c3aa1.md`; raw output `F:/paralls-verification/thread-a/morale-b-current-a-tip-20261206-03/`.
- B's `5d5f2566` reader and `89e9e5f7` dependency remain separately attributed. A shared checkout containing A's bound route and B's reader is still required. The previous `75` versus `75.00` failure is retained as a historical correction, not counted as a current failure.
- **已验证：** A-side focused behavior and all listed selections. **仅静态/分支边界：** B result attribution and exact shared-baseline composition. **未覆盖：** checkpoint-backed Pool projection, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, Presence source completion, M2-2/U7 closure.

### H-A-543 | M2-2 Morale reader and bound route on A source | 2026-12-06

- B 的 Morale reader 测试复制到 F 盘临时目录，仅将 fixture 的设施父包引用从 `1.0.0` 对齐到 A 当前 `M6_5_PACK` 使用的 `1.0.1`，未修改任何源代码。与 A 的 bound WebSocket route 测试合计 `21 passed, 6 warnings`，exit `0`。
- 环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。证据 `docs/verification/m2-2-morale-reader-a-route-20261206.md`，原始输出 `F:/paralls-verification/thread-a/morale-b-reader-a-route-20261206-03/`。
- 未对齐的原始复制运行在 fixture 初始化阶段以 `pack_parent_unknown` 失败，因为 B 测试固定 `county_siege_facility` `1.0.0`，A 当前 M6-5 包固定 `1.0.1`。该日志保留在 `F:/paralls-verification/thread-a/morale-b-reader-isolated-20261206-01/`，归因为版本合同不一致，不计作 reader 行为失败。
- 这验证了 B reader 向量可在 A 当前源上运行，并不证明 B 提交 `5d5f25660303ea785dae9bed4e3d20786180b07e` 已进入 A Git 历史。B 仍需提供共享基线 reader SHA，或由合并执行者建立该 checkout。checkpoint-backed Pool projection 仍未验证。
- B 所需下一项是精确共享基线 SHA、生产 transport/session/actor/selector、跨角色/阵营、历史资格状态、持久重开和 checkpoint-tail 结果，并明确 checkpoint-backed Pool projection 是否属于合同。U9、全量 backend、Harness `all`、部署、实时 Unreal、完整 siege、Presence 来源和 M2-2/U7 仍未闭合。

### H-A-544 | M2-2 A-side isolated composition with B reader | 2026-12-06

- A-based isolated worktree applied B reader `5d5f25660303ea785dae9bed4e3d20786180b07e` while retaining A's existing overlapping compatibility and registry wiring. Directly applying B dependency `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f` produced the expected Pool context overlap because that closure is already in A source.
- Combined focused tests for Morale reader, M6-5 siege runtime, and WebSocket context returned `64 passed, 6 warnings`, exit `0`. Evidence `docs/verification/m2-2-morale-shared-baseline-20261206.md`; raw output `F:/paralls-verification/thread-a/morale-shared-reader-a-route-20261206-01/pytest.log`.
- This is an isolated composition result without a committed shared SHA. B must establish and report a committed baseline containing the A bound route and reader assembly, then rerun production transport, selector/session, cross-role/faction, historical qualification states, durable reopen, and checkpoint-tail vectors. Checkpoint-backed Pool projection remains out of scope unless the contract changes.

### H-A-545 | M3-1 full-backend failure attribution | 2026-12-06

- Exact-parent recheck of the recorded M3-1 full-run failures reproduced missing `tokenizers` and the two Godot type-registration parse failures. A fresh hard-kill recovery rerun passed `1 passed, 2 warnings`; the previous failure was shared-run interference. Recovery measurement still fails because the child inherits empty `GIT_CONFIG_VALUE_0`. The cold-ready node's original run failed with missing `report[resource_bounds]`; its exact-parent retry stopped at an invalid missing output-parent setup and is recorded as static attribution only.
- Evidence `../verification/m3-1-failure-attribution-20261206.md`; raw directories `F:/paralls-verification/thread-a/m31-full-current-5fbc6041-20261206-01/`, `F:/paralls-verification/thread-a/m31-parent-failures-20261206-02/`, and `F:/paralls-verification/thread-a/m31-current-hardkill-recheck-20261206-01/`.
- M3-1 focused tests and selection remain passing, but the combined full backend remains `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`. The external calibration, Godot, and harness/environment failures are outside A ownership and were not modified. No integration or main ref changed.

### H-A-546 | M2-2 B Morale reader acceptance update | 2026-12-06

- B report `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/docs/verification/m2-2-b-morale-read-as-20261206.md` records reader commit `5d5f25660303ea785dae9bed4e3d20786180b07e`, dependency `89e9e5f7`, focused `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen selections `24/12/87/56/990`, all zero differences. These results are attributed to B's checkout.
- B has verified role/faction isolation, historical grants, expiry/revocation, SQLite reopen, and generic checkpoint + tail equivalence. It explicitly has not verified production WebSocket `morale_read` session/actor binding. A's bound route exists and its route/composition tests pass, but no committed shared A-route + B-reader baseline has been accepted end to end yet.
- **B next input:** provide the exact composite base and reader SHA (or reproducible temporary composition), then run the Morale read vectors through the production bound route, including session/actor and authoritative-clock binding, and report selector, cross-role/faction, grant/revoke/expiry/unknown, durable reopen, and checkpoint + tail outcomes on that same composition. No new A code dependency is identified.
- The Pool projector consumes complete EventStore streams and does not accept a checkpoint. Generic checkpoint + tail replay is verified; checkpoint-backed Pool projection is not an established M2-2 contract and is not required absent a spec change. M2-2/U7 remains open pending shared route-reader acceptance and other applicable gates. No B-owned files or integration/main refs changed.

### H-A-547 | M2-2 Morale route + reader composition revalidation | 2026-12-06

- A HEAD `c94af88dff45042f5d7929a1335ec0bcfdecac78` ran B's Morale reader vectors from an F-drive temporary copy together with A's Morale, Pool, Organization qualification, replay, Information, M6-5 and WebSocket tests. Aligning the temporary fixture from Facility parent `1.0.0` to A's registered `1.0.1` yielded `180 passed, 5 warnings`, exit `0`.
- Evidence `docs/verification/m2-2-morale-route-reader-compose-a-20261206.md`; raw output `F:/paralls-verification/thread-a/m22-morale-route-reader-compose-a-20261206-02/`.
- The unadapted fixture produced `8 failed, 172 passed` at `pack_parent_identity_mismatch`. This is a version-contract mismatch in the copied fixture. No source was changed.
- **B required:** publish a committed composite base and reader SHA containing A's bound `morale_read` route and B's reader assembly, then run the production message-to-reader matrix with session/actor and authoritative-clock binding, selector, role/faction, historical qualification states, durable reopen and checkpoint-tail vectors. The temporary composition is evidence of compatibility only and cannot substitute for a shared commit.
- U9, full backend, Harness `all`, deployment, live Unreal, complete siege, Presence source completion and M2-2/U7 remain unverified.

### H-A-548 | M2-2 B Morale reader result reconciliation | 2026-12-06

- B's report records reader commit `5d5f25660303ea785dae9bed4e3d20786180b07e`, dependency commit `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`, focused `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen selection sizes `24/12/87/56/990`, all zero differences. It covers selector, cross-role/faction isolation, historical grant/revoke/expiry, SQLite reopen, and generic checkpoint + tail replay. These are B-checkout results.
- B explicitly leaves production WebSocket `morale_read` session/actor binding unverified. A source contains the bound route with session, actor and authoritative-clock checks. A's temporary adapted reader-vector composition with A's route and adjacent runtime tests returned `180 passed, 5 warnings`, exit `0`, as recorded in H-A-547.
- Evidence: `docs/verification/m2-2-morale-b-result-reconciliation-a-20261206.md` and `docs/verification/m2-2-morale-route-reader-compose-a-20261206.md`; raw A output `F:/paralls-verification/thread-a/m22-morale-route-reader-compose-a-20261206-02/`.
- **B next delivery:** provide the exact committed checkout SHA that includes the production Morale route and reader assembly, then run the message-to-reader matrix on that checkout for session/actor binding, authoritative clock, selector, role/faction, historical grant/revoke/expiry/unknown, durable reopen, and checkpoint + tail. A has no additional input dependency for this Morale reader path.
- M2-2/U7 remains open pending that shared-baseline production matrix and applicable remaining gates. Pool checkpoint-backed projection is not part of the established contract. U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and Presence source completion remain unverified. No integration or main ref changed.

### H-A-549 | Committed Morale reader and component WebSocket acceptance | 2026-12-07

- A supplies acceptance checkout `1cb44bec81ec021ae1a551397741885cf51033fe` with test dependency `71e1b639f615a6d41acf2cabe68a940f88a12d6a` over A `c94af88d`. The earlier request that B first create a committed A-route/B-reader composition is superseded for this component acceptance path.
- The B vector provenance is `5d5f25660303ea785dae9bed4e3d20786180b07e` and `89e9e5f7`. A retained its existing runtime and registered Facility parent `1.0.1`. The new commits contain tests and selection metadata and need A's pre-existing runtime closure when applied elsewhere.
- Verified on A `1cb44bec` with Python 3.12.2 and SQLite 3.43.1, focused `74 passed, 6 warnings`, exit 0. Selection `selected=24 problems=0 improvements=0`, exit 0. Evidence `docs/verification/m2-2-morale-component-websocket-a-20261207.md`; raw `F:/paralls-verification/thread-a/morale-component-websocket-a-tip-20261207-01/`.
- Ten new cases exchange actual ASGI WebSocket frames through `component_app /ws`, including trusted binding and qualification/clock rejection. Production `main.app` owns a separate spawn child. That lifespan/IPC Morale matrix remains A-owned work. The initial wrong-app setup failure and scope correction are preserved in the evidence.
- B can consume the exact A checkout and compare its reader acceptance. No new Morale input contract is requested from B. Presence needs a separate exact-SHA review of the existing A Facility/Presence source-time contract. M2-2/U7, U9, broader gates, deployment and full siege remain open.

### H-A-550 | Morale production spawn-child acceptance | 2026-12-07

- A acceptance commit `0928778e5d20bff533a955f8d1dfe715acfe1df7` adds tests and selection metadata over `92aa86aa`. It requires A's existing runtime dependency closure if transplanted onto another branch.
- Exact-commit focused result `92 passed, 6 warnings in 47.28s`, exit 0. Updated selection `selected=25 problems=0 improvements=0`, exit 0. Real production child, HTTP enrollment, WebSocket binding, actor/role/faction rejections, authoritative clock and durable reopen across two lifespans are covered.
- Evidence `docs/verification/m2-2-morale-production-spawn-a-20261207.md`; raw `F:/paralls-verification/thread-a/morale-production-committed-0928778e-20261207-01/`. Initial setup failed because the seed ledger carried a limited schema registry, blocking DailyRhythm startup. A fresh diagnostic and the production-matching fixture correction are preserved.
- No additional Morale input is required from B for this path. Presence review will use the existing A source/time contract and reader/route commits. M2-2/U7, complete U9, frozen/remaining selection gates, full backend, Harness all, deployment, live Unreal and full siege remain open at this revision.

### H-A-551 | Presence production spawn-child acceptance | 2026-12-07

- A acceptance commit `4fe19acbfb3b3a44f13a5666dd4de5927b44a39d` adds a test and two selection updates over `1d978ca5`. It requires A's existing runtime dependencies. Independent applicability of a minimal runtime closure remains unverified.
- Exact-commit focused result `128 passed, 6 warnings in 23.65s`, exit 0. All 133 registered manifests cover 881 selected-node executions, problems 0 and improvements 0. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay separately cover `24/12/87/56/990`, all zero differences.
- Executed authority-seeded production ASGI lifespans with real spawn-child IPC, HTTP enrollment and WebSocket binding. Signed impacts produce layered Facility breach, then an independently signed Presence assessment produces linked passability. Reads cover actor/organization/place/faction rejection and durable reopen across two lifespans. Approved Gate profiles are consumed by this acceptance test.
- Evidence `docs/verification/m2-2-presence-production-spawn-a-20261207.md`; raw summary `F:/paralls-verification/thread-a/presence-production-all-registered-4fe19acb-20261207-01/aggregate-summary.json`. Corrected PYTEST_ADDOPTS path parsing and the earlier failed run are recorded separately. Automatic approval review blocked owned-temp cleanup before execution. Temporary directories remain on F.
- B can review exact A checkout `4fe19acb` using existing Organization qualification and Facility/Presence source-time contracts. No additional Morale input is requested from B. Full backend/Harness all, complete EventSchema factory coverage, TCP deployment, live Unreal, complete siege and U9 remain unverified. U7/M2-2 remain open.


### H-A-552 | Presence schema audit, full backend and shared docs gate | 2026-12-07

- Tested checkout `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` with dirty evidence documentation. Seven declared event versions resolve in the production factory, discovery and graph registry. Focused `95 passed, 2 warnings`, exit 0.
- Full backend `5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Fresh causes include missing tokenizers, two Godot probe type-resolution failures and two Git source-identity failures caused by inherited missing GIT_CONFIG_VALUE_0. Exact-parent comparison was not run. Ownership attribution outside Architecture v2 remains static.
- Harness all exit 1 at docs, later profiles unexecuted. Six plans exist with filenames unrecognized by `_specs_without_plans`. Shared-checker maintainer action requested to review the six pairs in the evidence report and add explicit `SPEC_PLAN_COVERAGE` mappings. AUTONOMY section two prohibits A from assuming ownership of that checker. This gate remains blocked while independent A work may continue.
- Evidence `docs/verification/m2-2-presence-schema-full-a-20261207.md`. Raw roots `F:/paralls-verification/thread-a/m22-presence-schema-audit-2fc0e3bf-20261207-01/`, `m22-full-current-2fc0e3bf-20261207-01/` and `m22-harness-all-2fc0e3bf-20261207-01/` under the same thread-a parent.
- Inherited TMPDIR caused a temporary D Harness root despite F TEMP/TMP. Runner cleanup passed and the D root was explicitly absent afterward. All future commands set TMPDIR/TEMP/TMP to F. Prior review-rejected owned cleanup remains unexecuted.
- No further Morale input is requested from B. U7 partial, U9 failed. TCP deployment, child writer dispatch, advancing-world child history, live Unreal, complete siege and complete graph projection remain unverified.


### H-A-553 | Morale production historical qualification clock | 2026-12-07

- Acceptance `55e38cd46c05648cadcd9013a221e9fbc038aaf5`, parent `34446ff1`, adds three historical qualification cases and registration. Existing A runtime, approved Organization qualification and production world cadence are exercised over two real spawn-child lifespans with HTTP enrollment and WebSocket binding.
- Exact-commit focused `98 passed, 6 warnings in 37.49s`, exit 0. Registered 133 manifests / 884 selected-node executions, problems 0/improvements 0. Frozen five `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1, A import and existing F temp directory verified.
- Evidence `docs/verification/m2-2-morale-production-history-a-20261207.md`; raw `F:/paralls-verification/thread-a/m22-morale-clock-committed-55e38cd4-20261207-01/`. Fixture/invocation failures retained. A precommit attempt fell back to C temp because F temp directory did not exist. Final run verifies F isolation. No unidentified C data deleted.
- No new Morale input needed from B for this path. Transplanting tests needs A runtime dependencies. Independent runtime closure unverified. U7 partial, prior full/Harness failures retained under H-A-552. Current full/Harness, TCP/deployment, production Pool checkpoint consumption, live Unreal/full siege unverified. Next unit is loopback TCP acceptance.


### H-A-554 | Morale actual loopback TCP acceptance | 2026-12-07

- Acceptance `58fb5ff2e47bcdc514fdeae7700020e0ff436211` uses actual production Uvicorn HTTP/WebSocket and a real spawn child twice with durable reopen. Covers trusted enrollment, binding, allowed reads, actor/role isolation, future rejection and protected-stream zero writes. Existing approved authority inputs are reused.
- Exact-commit focused `99 passed, 10 warnings in 45.35s`, exit 0. Registered 133 manifests / 885 selected-node executions, problems 0/improvements 0. Frozen five `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1, A import and F tempfile verified. Source identity unchanged.
- Evidence `docs/verification/m2-2-morale-production-tcp-a-20261207.md`; raw `F:/paralls-verification/thread-a/m22-morale-tcp-committed-58fb5ff2-20261207-01/`. The TCP node needed no fixture correction. Prior historical-clock corrections remain attributed to their original evidence.
- No additional Morale input required from B. Historical revoke/expiry/unknown and cross-faction coverage in this matrix uses adjacent TestClient cases. Remote deployment, Pool checkpoint consumption, child writer dispatch, complete graph projection, live Unreal and full siege remain unverified. Current full backend/Harness all were not repeated. Earlier failures and shared-checker escalation H-A-552 stay open. M2-2/U7/U9 remain open.


### H-A-555 | Presence actual loopback TCP acceptance | 2026-12-07

- Acceptance `695ca21b5dfb29c66f3467c7287ba7ae17421204`, parent `6eb957da`, adds test-only actual production Uvicorn HTTP/WebSocket acceptance over two real spawn-child lifespans and durable reopen. Approved signed impacts produce layered Facility breach. An independent signed assessment produces linked Presence passability. Trusted enrollment, binding, allowed reads, actor/qualification/faction/organization/place/future rejections, protected-stream zero writes and clean shutdown are exercised.
- Exact-commit focused `118 passed, 14 warnings in 54.93s`, exit 0. Registered 133 manifests / 887 selected-node executions, problems 0/improvements 0. Frozen five `24/12/87/56/990`, all zero differences. Python 3.12.2, SQLite 3.43.1, A import and existing F temp verified. Source HEAD and backend/packs/selection identity unchanged.
- Evidence `docs/verification/m2-2-presence-production-tcp-a-20261207.md`; raw `F:/paralls-verification/thread-a/m22-presence-tcp-committed-695ca21b-20261207-01/`. Precommit focused `2 passed, 12 warnings` and adjacent `118 passed, 14 warnings` are separately attributed. No fixture/invocation correction in this unit.
- No new B input required for this reader path. The new TCP test uses tick 0. Historical revoked/expired/unknown transitions retain adjacent component coverage. Advancing-world Presence child history is the next A verification gap. Pool checkpoint consumption, production child writer dispatch, complete graph projection, deployment, live Unreal and full siege remain unverified. Current full backend/Harness all were not repeated. H-A-552 broad failures remain open. M2-2/U7/U9 remain open. Independent transplantation of the runtime dependency closure remains unverified.


### H-A-556 | Presence TCP historical qualification acceptance | 2026-12-07

- Acceptance `61ed5c8e8aa1d476516b962d25ce0eb7ea5275f4` adds three test cases for revoked, expired and unknown historical qualification over actual production TCP, persisted cadence and two real spawn-child lifespans. The 86400 expiry boundary is exclusive. Allowed historical reads, session/actor/faction isolation, durable reopen, protected-stream zero writes and child shutdown are exercised.
- Exact-commit focused `121 passed, 26 warnings in 80.95s`, exit 0. Registered 133 manifests / 893 selected-node executions and frozen five `24/12/87/56/990`, all problems 0/improvements 0. All 138 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import and F tempfile verified. Source identity unchanged.
- Evidence `docs/verification/m2-2-presence-production-tcp-history-a-20261207.md`. Raw `F:/paralls-verification/thread-a/m22-presence-tcp-history-committed-61ed5c8e-20261207-01/`. No additional B input is required for this reader path. Independent runtime dependency closure is unverified.
- U1 static, U2 verified, U3 exhaustive schema audit not repeated, U4-U6 verified within this matrix, U7 partial, U8 migration not performed, U9 focused/selections verified with broad failures retained, U10 evidence registered, U11 both updated selections exercised. Current full/Harness, production Pool checkpoint consumer, deployment/live Unreal/full siege remain unverified. H-A-552 remains open. Next independent unit is M2-1 static read-boundary inventory reconciliation.


### H-A-557 | Current production reader inventory reconciliation | 2026-12-07

- Snapshot `6075fa655a48d329fe729c9c1f5f69ac07b3e14a` has four principal-facing production read_as callers in main.py for Information report, knowledge, Morale and Presence. Appended a dated current-state section to `docs/verification/g2-visibility-budget/m2-1-ownership-credential-read-paths-20261122.md`, preserving historical snapshots.
- Static evidence parses 1136 backend/app and scripts Python files and enumerates 15 candidate calls. Raw rg and AST evidence `F:/paralls-verification/thread-a/m21-read-boundary-static-6075fa65-20261207-01/`. Dynamic dispatch and other Owner projection inventories remain unverified. Runtime/schema/test changes and new pytest execution were not performed.
- Current read paths reuse session/actor binding, authority clock, FactType registry, recipient validation or Organization historical qualification. Existing TCP/historical acceptance remains attributed to `58fb5ff2`, `55e38cd4` and `61ed5c8e`. B needs no additional input for the accepted Morale path.
- U1-U4/U6 static, U5/U8 implementation not performed, U7 bounded and partial, U9 prior exact-commit evidence with broad failures retained, U10 registered, U11 manifest changes not performed. Pool checkpoint consumption, complete U7/U9, deployment/live Unreal/full siege remain open. H-A-552 still needs shared-checker ownership resolution.


### H-A-558 | U9 Population empty Git configuration reproduction | 阻塞，待 Population/harness 文件归属 | 2026-12-07

- At A `533c814a00d7da810404495036deef434abd0f3a`, the two Population cold-ready/recovery nodes reproduced with `2 failed, 2 warnings in 12.73s`, exit 1. Python 3.12.2, SQLite 3.43.1, A import and F-only temp verified.
- A fresh synthetic-config probe establishes that full `os.environ.update(dict(os.environ))` leaves an empty Git value in Python while dropping it from the inherited native environment. Git transitions 0 to 128. Updating only actual Population overrides preserves Git exit 0. Explicit subprocess env=dict(os.environ) also preserves it. No inherited Git configuration values were logged or removed in the actual pytest run.
- Static source path is scripts/verification/verify_population_long_session_recovery.py lines 329, 620, 626, 685 and 747. The failing full-environment update sits between successful and failing source-identity reads. Proposed bounded repair is changed-only Population environment initialization, subject to the script owner's implementation and regression test.
- Evidence `docs/verification/u9-population-git-environment-a-20261207.md`. Raw reproduction `F:/paralls-verification/thread-a/u9-population-git-env-533c814a-20261207-01/`; minimal probe `F:/paralls-verification/thread-a/u9-population-env-minimal-533c814a-20261207-01/`.
- This script has unresolved ownership under BOUNDARIES, so AUTONOMY section two escalation applies. No Population/runtime source fix was made. Project lead or Population/harness owner must assign and verify it. Remaining A-owned work can proceed. Full backend and Harness all remain failed/incomplete under their separately recorded results. No new B reader input is needed.


### H-A-559 | M2-3 committed-source report discovery | 待门禁 | 2026-12-07

- Implementation ef2ca8bdee28e226845539bce43471ed57d8b0c8 plus required binding fix a2e7c8c0cf27682d970dfaa9e81d0957d10a0b40 add InformationAuthority.read_report_for_source. Both commits are required. Arbitrary report references, recipient isolation, delivery/expiry, source time and canonical candidate stream/revision are checked through the existing recipient reader. Reads write nothing.
- Exact a2e7c8c0 focused 41 passed, 2 warnings in 0.89s, exit 0. Registered 134 manifests / 906 selected-node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0. All 139 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import and F temp verified. HEAD/runtime/pack/selection diff checks passed.
- Adversarial candidate borrowing reproduced 2 failures before the fix. The initial ef2ca8bd matrix was stopped after 26 comparisons and is incomplete. Evidence docs/verification/m2-3-information-source-report-a-20261207.md. Raw corrected run F:/paralls-verification/thread-a/m23-source-report-committed-a2e7c8c0-20261207-01/.
- B may consume this source-discovery API under docs/verification/m2-3-siege-known-time-contract-20261204.md. Report source_revision/event_time identify the report stream/submission. Domain revision/event_time must come from the original source and matching domain projection. A next adds exact Morale source revision projection for same-tick histories. B principal propagation filtering remains pending. Presence observation authority and production publication trigger/recipient configuration remain open.
- U1/U3 static; U2/U4 verified in this matrix; U5 bounded no-write/reopen, complete R1/R2/R3 audit not repeated; U6 rg/AST plus 13 nodes, API-specific checkpoint-tail not run; U7 partial; U8 migration not performed; U9 focused/selections verified, current full/Harness not run; U10/U11 registered. Prior full/Harness failures H-A-552 and unassigned Population fix H-A-558 remain open. Long-history scan performance, deployment/live Unreal/full siege unverified. Independent transplant closure and actual revert not tested.


### H-A-560 | M2-3 exact Morale source revision projection | 待门禁 | 2026-12-07

- Implementation b403ada96a870ba6b00a2bc6a0e4972ab095e07f adds optional source_revision to MoraleRefoldAuthority.projection_at. Same-tick initialization 100 and casualty 75 remain independently readable. Missing/future revision returns None. Invalid revision raises morale_read_revision_invalid. Existing tick-only callers retain their contract. Committed receipts and zero-write reads are exercised.
- Exact-commit focused 59 passed, 2 warnings in 1.96s, exit 0. Registered 135 manifests / 915 selected-node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0. All 140 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import and existing F tempfile verified. HEAD/runtime/pack/selection invariance checks passed.
- Evidence docs/verification/m2-3-morale-source-revision-a-20261207.md. Raw F:/paralls-verification/thread-a/m23-morale-revision-committed-b403ada9-20261207-01/. Initial GREEN fixture failure 1 failed/58 passed is retained. The fixture attempted first publication after a newer source existed. Correcting chronology under the existing source_stale contract yielded 59 passed. Existing assertions were preserved.
- B consumes ef2ca8bd plus mandatory a2e7c8c0, then b403ada9 on a baseline containing existing Morale/Information/Organization dependencies. Independent cherry-pick closure is unverified. Check qualification_at, choose the latest source actually delivered by as_of_tick through read_report_for_source, and pass that original Morale stream_revision to projection_at. Domain revision/time/value/vector come from the domain projection. Report known_time/freshness describe delivery. InformationReportView.source_revision/event_time belong to the report stream/submission.
- No additional B factual input is needed for these APIs. B delivery-aware GameplayReadAs integration remains pending. Production publication trigger/recipients/issuer configuration, Presence direct observation authority, API-specific checkpoint-tail, long-history performance, current full backend/Harness all, deployment/live Unreal/full siege remain open. Prior broad failures H-A-552 and unassigned Population fix H-A-558 remain recorded.
- U1/U3 static; U2/U4 verified in scope; U5 bounded zero-write/reopen, complete R1/R2/R3 audit not repeated; U6 rg/AST and 9 new nodes; U7 partial; U8 migration not performed; U9 focused/registered/frozen verified; U10/U11 recorded. M2-3, M2-2/U7/U9 and Architecture v2 remain open. Actual revert and isolated transplantation were not executed.


### H-A-561 | M2-3 source APIs durable checkpoint recovery | 待门禁 | 2026-12-07

- Acceptance 7d60bf766dbde51d9590a75c9d13fa5016d705d2 adds two test-only checkpoint boundaries before/after first delivery. Real Morale revisions 1/2 at tick 42 yield 100/75 with report delivery 43/45. SQLite reopen, nonempty tail, source revision/time/vector, recipient isolation, expiry and zero-write reads are exercised. Generic checkpoint + tail state/vector/event IDs equal full replay. Source APIs rebuild from persisted events and receipts. Pool checkpoint consumption remains unimplemented.
- Exact-commit focused 61 passed, 2 warnings in 2.13s, exit 0. Registered 135 manifests / 917 selected-node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0. All 140 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import and existing F temp verified. HEAD/runtime/pack/selection invariance checks passed. First worktree run 61 passed, 2 warnings in 2.18s is recorded separately. Existing test assertions and runtime code were unchanged.
- Evidence docs/verification/m2-3-source-recovery-a-20261207.md. Raw F:/paralls-verification/thread-a/m23-source-recovery-committed-7d60bf76-20261207-01/. Static rg/AST records 27 definitions/calls over the three stated files. Dynamic and external caller completeness remains unverified.
- B consumes ef2ca8bd plus mandatory a2e7c8c0 and b403ada9 on its existing Morale/Information/Organization baseline. 7d60bf76 supplies recovery vectors. Independent transplant closure is unverified. B should implement qualification-aware selection of the latest actually delivered original source revision, passing that exact revision to projection_at and using the report's known_time/freshness. These A APIs need no new B factual input. Principal GameplayReadAs propagation/session composition remains B work.
- U1/U3 static; U2/U4 verified in scope; U5 bounded zero-write/reopen with complete R1/R2/R3 audit not repeated; U6 two checkpoint boundaries/nonempty tail plus rg/AST; U7 partial; U8 migration not performed; U9 focused/registered/frozen verified; U10/U11 recorded. Production publication trigger/recipient/issuer configuration, Presence direct observation authority, long-history performance, full backend/Harness all, deployment/live Unreal/full siege remain open. Prior broad failures H-A-552/H-A-558 remain recorded. Actual revert and independent transplantation were not executed. M2-3, M2-2/U7/U9 and Architecture v2 remain open.


### H-A-562 | M2-3 source helper scaling measurement | 已测量，后续归因 | 2026-12-07

- Measured exact source HEAD 5b62b713f7fb2b9edb3d0ade0857c7ae28a3dff8 with 1/16/64/256 normally published same-source reports, memory and SQLite reopen, 3 warmups and 25 samples per call. Both runs exit 0 with expected outputs, zero-write snapshot equality and HEAD invariance.
- At 256 reports / 521 events, source-discovery p95 memory 36.770/36.634 ms and SQLite 60.884/53.493 ms across two runs. Direct report p95 memory 0.203/0.180 ms, SQLite 0.214/0.226 ms. These helper measurements do not establish formal D6 budget acceptance. Precise bottleneck attribution remains unverified.
- Evidence docs/verification/m2-3-source-read-scaling-a-20261207.md and reproducible docs/verification/measure_information_source_reads.py. Raw F:/paralls-verification/thread-a/m23-source-read-scaling-20261207-01/ and m23-source-read-scaling-rerun-20261207-01/. No runtime/schema/test assertion changes. Pytest, registered/frozen selection, full backend and Harness all were not rerun for this measurement-only unit.
- U1/U3 static, U2/U4/U5 bounded helper verification, U6 recovery unchanged, U7 partial, U8 not performed, U9 two measurements, U10 recorded, U11 no migration/test node change. B needs no additional factual input for existing source APIs. Its principal propagation integration remains separate. Production publication configuration, Presence observation authority, full U7/U9 and prior H-A-552/H-A-558 remain open.


### H-A-563 | M3-2 Information source-read attribution | 已归因，缓存实施未做 | 2026-12-07

- Source HEAD 822f2cba8390baef15d92a48f6abc43c0f240bd9 contains the pushed two-run scaling evidence. Read-only cProfile on its 256-report/521-event SQLite history completed exit 0. All three paths ran ten times with exact output, snapshot and HEAD assertions. Python 3.12.2, SQLite 3.43.1, A import and existing F temp verified.
- Ten source reads took 0.5846073 instrumented seconds, including 2560 recipient-reader calls (0.5319008 cumulative seconds, about 91%) and 5120 transaction reads (0.2905587 nested cumulative seconds). All read_events contributed 0.052659 cumulative seconds, about 9%. These times overlap and are not p95. Snapshot-only adoption has limited measured scope. No runtime, schema, Owner or existing assertion change was made.
- Evidence docs/verification/m3-2-information-source-profile-a-20261207.md. Raw F:/paralls-verification/thread-a/m23-source-read-profile-20261207-01/ contains exact runner, profiles, summary and environment. No pytest, registered/frozen selection, full backend or Harness run for this profiling-only unit.
- U1/U3 static, U2/U4/U5 bounded read/reopen verification, U6 unchanged, U7 partial, U8 not performed, U9 profiling only, U10 recorded, U11 unchanged. B needs no extra factual input for the existing APIs. Principal propagation and its total source-query fanout remain unverified. M3-2 runtime optimization and complete M2-3/U7/U9 remain open. Production configuration, Presence observation authority and existing H-A-552/H-A-558 still require their recorded inputs/owners.

### H-A-564 | M3-2 Ownership stable-head event tuple reuse | 定向已验证，U9 阻塞 | 2026-12-07

- Runtime `bc13e207e5dfabca61885d3fd67151d04a914b17` uses existing StoreReadSnapshot at 12 Ownership whole-event read sites. Real memory/SQLite tests verify own/external append invalidation, duplicate receipts, zero-write rejection and durable reopen. Existing projector and persisted event contracts remain in place.
- Exact-commit focused result `38 passed, 2 warnings`. All 136 registered manifests / 919 selected-node executions plus frozen five `24/12/87/56/990` returned problems 0 / improvements 0, 141 comparisons exit 0. Tracked runtime identity stayed fixed. Evidence `docs/verification/m3-2-ownership-snapshot-a-20261207.md`.
- Correct root full command returned `19 failed, 11201 passed, 2 skipped, 2 xfailed, 245 warnings`, exit 1. Short F temp targeted comparison returned 14 passed / 5 failed on both current and direct parent `4ccccf59`. Current long-temp replay reproduces all 14 nested evidence failures, attributable to runner path choice. Five remaining failures reproduce in parent, covering missing tokenizers, two Godot probes and two Population probes. The fresh parent Godot import state differs from existing A. Parent temporary worktree was removed cleanly.
- Harness all exit 1 at docs missing recognized spec/plan mappings under H-A-552. Subsequent profiles unexecuted, cleanup passed. Broader Harness identity includes existing unrelated untracked paths. An earlier full invocation from backend cwd stopped with 54 collection errors, exit 2. Corrected full and targeted attribution have separate raw records.
- Raw roots `F:/paralls-verification/thread-a/m32-ownership-committed-bc13e207-20261207-01/`, `m32-ownership-full-corrected-bc13e207-20261207-01/`, `m32-failure-attribution-bc13-20261207-01/`. Future A temporary paths use short F roots. Local 256-event SQLite fragment p95 2.8265 to 1.5394 ms, memory rejection p95 worsened 2.1327 to 2.4414 ms. D6 and 4096-event performance unverified.
- U1/U3 static, U2/U4 bounded verified, U5/U6 bounded verified, U7 partial, U8 not performed, U9 blocked, U10 recorded with revert/transplant static only, U11 registered/executed. B needs no additional factual input for this unit. Complete M3-2/U7/U9, H-A-552/H-A-558 responsible-party decisions, production configuration, deployment/live Unreal and full siege remain open.


### H-A-565 | M3-2 Ownership long-history helper measurement | 已测量，D6 与 U9 待门禁 | 2026-12-07

- Source `b166255b52419802e8a6c40824672b692bcff040`, runtime `bc13e207e5dfabca61885d3fd67151d04a914b17`. Normal grants generate memory/SQLite histories of 256/1024/4096 events, SQLite reopened at each size. Twelve rows / 300 samples and four ten-call profiles completed exit 0 in 331.01 seconds. Exact output, wrong-holder rejection, complete persistent snapshot equality and source identity were asserted. Python 3.12.2, SQLite 3.43.1, A import and existing short F temp verified.
- At 4096 events fragment median/p95 is memory 34.3775/102.4891 ms and SQLite 33.6834/70.0249 ms. Rejection median/p95 is memory 33.3877/101.0551 ms and SQLite 33.7985/70.9228 ms. Profiles attribute most cost to projector rebuild, including digest. Tail spike causes, before/after 4096 and D6 session budgets remain unverified. No new runtime or assertion changes.
- Evidence `docs/verification/m3-2-ownership-long-history-a-20261207.md`. Raw `F:/paralls-verification/thread-a/m32-ownership-long-history-b166-20261207-01/`. This measurement-only unit did not rerun pytest, registered/frozen selections, full backend or Harness all. Prior exact-runtime acceptance and full/Harness failures remain under H-A-564 with their own SHA.
- U1/U3 static, U2 bounded verified, U4/U6 reopened helper behavior only, U5 bounded zero-write verified, U7 partial, U8 not performed, U9 measurement only with prior gates blocked, U10 recorded and revert static, U11 unchanged. No additional B factual input required. M3-2, complete U7/U9, H-A-552/H-A-558, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open.


### H-A-566 | M3-2 Credential issuance captured inventory revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Runtime acceptance `73a27cee9a1299faa25d25919fa619d347c40805`, parent `0771c7ea89eeff9d6cfb69477439ee3defb20845`. Inventory validation and its revision pin now use the same captured events. Six regression cases cover v1/v2/v3 with memory/SQLite. RED six failed as expected, GREEN file 20 passed. No persisted schema, event or existing baseline assertion changed.
- Exact-commit focused `204 passed, 6 warnings in 11.68s`, exit 0. Registered 137 manifests / 925 selected-node executions and frozen five `24/12/87/56/990`, all problems 0 / improvements 0. All 142 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import, short F tempfile and fixed tracked source identity verified.
- Full `5 failed, 11221 passed, 2 skipped, 2 xfailed, 245 warnings in 1657.68s`, exit 1. All five node/signature failures reproduce under direct parent, covering missing tokenizers, two Godot probes and two Population probes. Fresh parent Godot import state differs. Harness all exit 1 at H-A-552 docs mappings, later profiles unexecuted, cleanup passed. Existing H-A-558 remains open. Broader Harness identity includes inherited unrelated untracked paths.
- Evidence `docs/verification/m3-2-credential-issue-snapshot-a-20261207.md`. Exact raw `F:/paralls-verification/thread-a/m32-credential-issue-committed-73a27cee-20261207-01/`, attribution `F:/paralls-verification/thread-a/m32-credential-issue-attribution-73a27cee-20261207-01/`. Parent detached worktree was checked clean and removed normally. Protected integration/main refs stayed fixed.
- U1/U3 static, U2/U4/U5 bounded verified, U6 final durable reopen only, U7 partial, U8 not performed, U9 blocked, U10 recorded with actual revert/transplant untested, U11 six regression nodes registered/executed. The zero-write fixture pre-provisions v2 authority fences. First-use lazy registration, reopening between rejection and retry, API-specific checkpoint-tail, full U7/U9, deployment/live Unreal/full siege remain unverified. B needs no additional factual input for this unit. Production configuration and Presence observation authority retain their existing open inputs.


### H-A-567 | M3-2 Credential conflict rejection reopen before retry | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Acceptance `30e386104c75ce15d502f93431d821440f9c971c` adds three SQLite reopen-before-retry cases for schema v1/v2/v3 while preserving the original six node IDs and assertions. No runtime or persisted schema change. The matrix verifies a real Inventory conflict, unchanged complete persisted state, immediate close/reopen, same-key retry, duplicate receipt and final-state recovery. The v2 authority fences are pre-provisioned.
- Exact-commit focused `207 passed, 6 warnings in 11.79s`, exit 0. Registered 137 manifests / 928 selected-node executions and frozen five `24/12/87/56/990`, all problems 0 / improvements 0. All 142 comparisons exited 0. Python 3.12.2, SQLite 3.43.1, A import, existing short F temp and fixed tracked source/protected refs verified.
- Evidence `docs/verification/m3-2-credential-conflict-reopen-a-20261207.md`. Exact raw `F:/paralls-verification/thread-a/m32-credential-conflict-reopen-committed-30e38610-20261207-01/`. Precommit focused `207 passed, 6 warnings in 11.97s` is retained separately under `m32-credential-conflict-reopen-20261207-01`.
- U1/U3 static, U2/U4/U5/U6 bounded verified, U7 partial, U8 not performed, U9 focused/registered/frozen verified with broad gates blocked, U10 recorded with actual revert/transplant untested, U11 three added nodes registered/executed. Full backend and Harness all were not rerun for this test-only commit. Earlier full `5 failed, 11221 passed, 2 skipped, 2 xfailed` and Harness docs failure belong to `73a27cee`, H-A-552/H-A-558 remain open.
- First-use lazy fence registration, API-specific checkpoint-tail, complete U7/U9, production session budgets, deployment/live Unreal/full siege remain unverified. This unit requires no additional B factual input. Production publication configuration and Presence observation authority retain their existing open inputs.
- Prior automatic approval review rejected owned cleanup under `F:/t/a-ci1207` before execution. Cleanup remains unexecuted. This unit's `F:/t/a-cr1207` and exported evidence are retained on F. Existing unrelated untracked paths were preserved.


### H-A-568 | M3-2 Credential issuance captured Ownership revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Runtime acceptance `10c35d91a65e1f4e21a6c7d6e10eb80f420d557e`, parent `0baca959a4d85efe592e6dc2b17b2f4427380a91`. v1/v2 issuance pins the Ownership revision validated from captured events. Nine cases cover v1/v2/v3 and memory/SQLite/immediate reopen before retry with a real title transfer. RED 6 failed/3 passed, GREEN 216 passed. Existing authority fences are pre-provisioned for the bounded zero-write matrix.
- Exact focused `216 passed, 6 warnings in 12.66s`, exit 0. Registered 138 manifests / 937 executions and frozen five `24/12/87/56/990` all zero problems/improvements. All 143 comparisons exit 0. Python 3.12.2, SQLite 3.43.1, A import, short F temp and fixed runtime/tests/packs/selection identity verified.
- Full backend `5 failed, 11233 passed, 2 skipped, 2 xfailed, 245 warnings in 1665.81s`, exit 1. The five signatures match earlier inventory-snapshot evidence. Current direct-parent attribution was unexecuted. Earlier parent reproduction belongs to `73a27cee` against `0771c7ea`. Harness all exit 1 in docs under H-A-552, later profiles unexecuted, cleanup passed. H-A-558 remains open. Broader Harness identity includes evidence edits and inherited unrelated untracked paths.
- Evidence `docs/verification/m3-2-credential-ownership-snapshot-a-20261207.md`. Exact raw `F:/paralls-verification/thread-a/m32-credential-ownership-committed-10c35d91-20261207-01/`; RED/GREEN/static evidence in `m32-credential-ownership-snapshot-20261207-01/`. Static AST found the direct issuer call in `adventure_basic_reference.py:778`. Dynamic/indirect caller completeness remains unverified.
- U1/U3 static, U2/U4/U5/U6 bounded verified, U7 partial, U8 unperformed, U9 blocked, U10 rollback/transplant unexecuted, U11 nine registered/executed nodes. No additional B factual input required. First-use lazy provisioning, API-specific checkpoint-tail, Pool checkpoint consumption, full U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege retain their recorded gaps. Current owned temp remains on F pending safe cleanup, prior cleanup rejection remains respected.


### H-A-569 | M3-2 Credential captured own-stream revision | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Runtime acceptance `5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501`, parent `f08991bc9ecdaca451f319d856ef29becc7c3f2d`. Legacy v1 issue/revoke CAS now pins the validated Credential projection revision. Twelve cases cover issue/revoke, v1/v2, memory/SQLite/reopen-before-retry with real competing commands. RED 6 failed/6 passed. Precommit GREEN 228 passed. Existing v2 authority fences are pre-provisioned.
- Exact focused `228 passed, 6 warnings in 13.01s`, exit 0. Registered 139 manifests / 949 executions and frozen five `24/12/87/56/990` all problems 0 / improvements 0. All 144 comparisons exit 0. Python 3.12.2, SQLite 3.43.1, A import, short F temp, fixed tracked source identity and protected refs verified.
- Full backend `5 failed, 11245 passed, 2 skipped, 2 xfailed, 245 warnings in 1674.75s`, exit 1. All five signatures match prior evidence. Current direct-parent attribution was unexecuted. Earlier parent reproduction belongs to `73a27cee` against `0771c7ea`. Harness all exit 1 in docs under H-A-552, later profiles unexecuted, Harness-owned cleanup passed. H-A-558 remains open.
- Evidence `docs/verification/m3-2-credential-own-stream-snapshot-a-20261207.md`. Exact raw `F:/paralls-verification/thread-a/m32-credential-own-stream-committed-5b14cf71-20261207-01/`. RED/GREEN/static raw `F:/paralls-verification/thread-a/m32-credential-own-stream-20261207-01/`. Static AST finds direct issuer in `adventure_basic_reference.py:778`, no direct member revoke call in scanned backend/app and scripts. Dynamic/indirect callers remain unverified.
- U1/U2 static contract preservation, U3 existing schemas static plus registered selections, U4 bounded verified, U5 conflict/snapshot equality/semantic retry/duplicate verified with pre-provisioned v2 fences, U6 static callers and durable reopen verified in matrix, U7 partial, U8 unperformed, U9 blocked, U10 source paths classified and actual revert/transplant unexecuted, U11 twelve registered/executed nodes. Persisted event contracts retain their existing formats. Corrupted historical data repair and first-use lazy registration are unimplemented here.
- B local checkout is clean at `8600f7f3`; its 176-test result and nine-node reader acceptance were read from B evidence and not rerun here. Its morale-read-as upstream still names A. Publication remains a B action. No extra B factual input is required for this Credential unit. Pool checkpoint consumption, principal propagation, complete U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open.
- Automatic approval review rejected removal of current owned `F:/t/a-cs1207` before execution with reason blocked by policy. The directory remains on F, alternative deletion/retry unexecuted. Earlier `F:/t/a-ci1207` rejection remains respected. Exported Harness cleanup passed independently. Evidence and inherited unrelated files remain retained.


### H-A-570 | M3-2 Information source candidate ordering | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Runtime `24f7e68ded917ff38d48207012a4c2b4a6b6774d`, parent `725bfe6da1d4eeb540da6137c75f8901b6d75992`. Per-call canonical delivery ordering reduces repeated validation while the complete recipient validator retains authority. Eight new real-store nodes cover fanout, lexical ties, expiry/revocation, historical queries, newly earlier delivery, damaged same-head receipt and snapshot equality. No persisted schema/Owner/FactType change.
- Exact focused `77 passed, 6 warnings in 6.47s`. Registered 140 manifests / 957 executions and frozen five `24/12/87/56/990` all problems=0 improvements=0. All 145 comparisons exit 0. Python 3.12.2, SQLite 3.43.1, correct A import, tracked source identity and protected refs verified.
- Full backend `6 failed, 11252 passed, 2 skipped, 2 xfailed, 245 warnings in 1693.62s`, exit 1. Five signatures match prior evidence and current direct-parent attribution for those five was unperformed. The additional Population capture PermissionError failed in this full run. Isolated current and direct parent probes both returned 1 passed / 2 warnings. Root cause remains unresolved and is escalated under H-A-558 plus this entry. The unowned Population collector was not changed. Harness all docs failed under H-A-552, later profiles unexecuted, Harness-owned cleanup passed. U9 stays blocked.
- Evidence `docs/verification/m3-2-information-source-ordering-a-20261207.md`, plan adjacent. Exact raw `F:/paralls-verification/thread-a/m32-information-ordering-committed-24f7e68d-20261207-01/`, attribution `m32-information-ordering-attribution-24f7e68d-20261207-01/`, precommit measurements `m32-information-ordering-20261207-01/`. Parent normal worktree removal returned 128 due to owned untracked pytest temp. Automatic approval review rejected subsequent owned cleanup before execution with reason blocked by policy. All current temps and the detached parent remain on F, alternative cleanup unexecuted. Earlier a-cs/a-ci cleanup rejections remain respected.
- Dirty helper measurements at 256 reports reduce p95 memory 37.2527 to 3.3270 ms and reopened SQLite 52.7478 to 11.0784 ms. Ten source reads invoke ten complete validators / twenty receipt reads. One-report and other-recipient rows show small regressions. Production D6 and end-to-end principal propagation remain unverified. Discovery remains scan-and-sort and invalid candidates can still repeat validation.
- U1/U2 static, U3 selected compatibility verified, U4 existing mechanism reused, U5 bounded regression verified, U6 static caller inventory and durable reopen verified, U7 partial, U8 unperformed, U9 blocked, U10 actual revert/transplant unexecuted, U11 eight registered/executed nodes. No additional B factual input needed for this source helper. B publication/delivery-aware principal propagation remain assigned to B. Pool checkpoint consumption, full U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open.

### H-A-571 | M1-3 Pool checkpoint consumption | 定向与选集已验证，U9 阻塞 | 2026-12-07

- Source `e6702a1424ac4926f039c3be178fb9215f5f0d6c`, parent `abe9d3aec04b4de1ab7e592e5dafd9400ee7544e`. Five source/test/selection paths,508 insertions21 deletions. Explicit checkpoint creation, full canonical prefix comparison, exact intermediate Decimal state and tail fold are consumed by Pool and Morale projection reads. Normal writer and historical qualification contracts remain in force. Prefix reconstruction still reads the complete eligible source. Automatic production snapshot scheduling is unimplemented and runtime performance is unmeasured.
- Fixed-source focused `154 passed, 2 warnings in 4.28s`, exit0. Registered141 manifests /974 selected-node executions and frozen five24/12/87/56/990 all problems0 improvements0,146 comparisons exit0. Python3.12.2, SQLite3.43.1 and current A app import verified before pytest stages. Fixed source identity and protected refs verified. Selection m1-3-pool-checkpoint.json registers17 nodes.
- Full backend `5 failed, 11270 passed, 2 skipped, 2 xfailed, 245 warnings in 1600.46s`, exit1. Failures are calibration tokenizers, Godot CharacterMotor, Population resource_bounds, nested GIT_CONFIG_VALUE_0 and Godot CharacterEmbodimentAssetRegistry. All five nodes/signatures appear in prior24f7e68d evidence. Current direct-parent attribution is unperformed. Earlier Population capture PermissionError is absent here and its root cause remains open under H-A-558/H-A-570. Harness all exit1 at docs under H-A-552, subsequent profiles unexecuted, Harness cleanup passed.
- Evidence `docs/verification/m1-3-pool-checkpoint-a-20261207.md`, plan adjacent. Exact raw `F:/paralls-verification/thread-a/m13-pool-checkpoint-committed-e6702a14-20261207-01/`. RED/GREEN/review/static raw `F:/paralls-verification/thread-a/m13-pool-checkpoint-20261207-01/`. Static AST scans1136 files, inventories six external candidate calls and direct Facility/casualty folds. Dynamic/indirect/external completeness remains unverified.
- U1/U2 static preservation, U3 existing schema selected compatibility, U4 bounded verified, U5 bounded real-writer retry/rejection/rebuild/deletion equivalence, U6 static callers plus bounded reopen, U7 partial historical qualification, U8 unperformed, U9 blocked, U10 five paths classified with actual revert/transplant unperformed, U11 seventeen registered/executed nodes. No new B factual input required. B can reuse its Morale reader after normal baseline integration. Its176-test evidence remains separate and B publication stays B-owned. Complete U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open.
- Automatic approval review rejected owned cleanup of F:/t/a-pc1207 and F:/t/a-pca1207 before execution, reason blocked by policy. Both retained on F and no retry occurred. Prior rejected cleanup paths remain retained. Protected refs retain their recorded SHAs. External delivery.json records documentation commit and A-only remote publication after push.

### H-A-572 | A plan filename repair | docs 已验证，U9 环境阻塞 | 2026-12-07

- Source `637bcf2b2fb29365026532709721be94f726835d`, parent `679645a8`. Six existing A plans moved to canonical implementation-plan filenames, with committed blob identity preserved and five explicit reference files repaired. Old-to-new map is in `docs/verification/docs-plan-names-a-20261207.md`. External old-path links require this map.
- Parent docs tests 1 failed / 3 passed. Committed-source tests 4 passed in 0.22s. Harness docs six checks proved, exit0. H-A-552 docs discovery defect resolved. Harness all passed docs/boundaries/drift/backend-contract/godot-project, then character-agent-execution blocked before execution because Godot executable was not found. Remaining profiles unexecuted, all exit1, cleanup passed. Full backend and registered/frozen selections not rerun for this docs-only unit. Earlier full failures retain their source SHA.
- Harness revision `637bcf2b2fb29365026532709721be94f726835d+dirty:83b9e4c75c902999576cbb691da9e5c3880031fd0b27760d7361bbe280b36289` includes inherited untracked files. Tracked source clean during acceptance. Raw `F:/paralls-verification/thread-a/docs-plan-names-a-20261207-01/`. Four docs nodes and exact profile outcomes recorded there.
- U1/U2/U3 static preservation, U4/U5 out of scope, U6 bounded verified, U7/U8 not performed, U9 partial and environment blocked, U10 actual revert/transplant unperformed, U11 documentation-only. No new B factual input needed. Production configuration, Presence observation authority, full U7/U9 and Process policy inputs retain separate limits. No character-agent changes made.
- Automatic approval review rejected removal of owned F:/t/a-dn1207 before execution with blocked by policy. It remains on F with no retry. Source and evidence publication use only A branch and external delivery.json records final SHA and protected-ref equality.

### H-A-573 | Explicit Godot Harness all | 13 profiles verified, U9 failed | 2026-12-07

- Executed at tracked-clean `d7eb59318a07b8a014283379cfde4db3c30be9b9` with inherited untracked paths retained. Harness revision includes `+dirty:83b9e4c75c902999576cbb691da9e5c3880031fd0b27760d7361bbe280b36289` as fully recorded in the evidence report. Explicit existing Godot `D:/godot/Godot_v4.6.3-stable_win64_console.exe`, version `4.6.3.stable.official.7d41c59c4`, resolves the previous executable-discovery precondition. Python3.12.2, SQLite3.43.1 and current A app import verified. Runtime and exports use F.
- Harness all exit1, 13 profiles passed, profile14 harness-embodied-task failed, 66 profiles unexecuted. Its focused pytest log reports79 passed6warnings in6.41s. Nested session authority/outbox/privacy checks proved, but Godot runtime consumer received session_access_unavailable and verified=false. Parent attribution unperformed. This outside-A role/Godot verification requires its owning maintainer to examine session access setup and the failure aggregation. Existing U9 remains failed.
- Evidence `docs/verification/harness-godot-a-20261207.md`. Raw `F:/paralls-verification/thread-a/harness-godot-a-20261207-01/`, run56642eaeab274654aa232f3a2e95c81f. Harness internal cleanup passed. Top-level owned F:/t/a-hg1207 remains. No deletion attempted for it. Prior policy-rejected cleanup paths remain retained.
- U1/U2/U3 static preservation, U4/U5 outside this diagnostic, U6 bounded live transport evidence with consumer rejection, U7 partial, U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 documentation-only. No new B factual input. Current full backend and selections were not rerun for this diagnostic. Complete deployment/live Unreal/full siege unverified. Source receipt d7eb5931 and external delivery.json prove H-A-572 publication.

### H-A-574 | Pool checkpoint bounded measurement | 已验证，生产预算未验收 | 2026-12-07

- Published evidence SHA `0ed91230b608bea64a9f47914f087a7d81b164cf`, A remote equality verified.

- Measured source7e24e9afb24bce870634466b3b2bde3cca948d15. Normal-writer memory/SQLite256/1024-event histories,75% prefix checkpoints. Four cases,400 timed reads,48 warmups and20 profiled reads complete with exact projection equality and zero-write snapshot equality. SQLite reopen before baseline and after saved checkpoint verified. Four corrupt checkpoints rejected with pool_checkpoint_source_conflict.
- Store median full/checkpoint ms memory 256 = 1.4123/1.5150, memory 1024 = 9.2613/10.4136, SQLite 256 = 2.7717/2.9274, SQLite 1024 = 15.7995/16.3356. Fixed-order single-run measurements have uncontrolled background/order effects. Current adapter reads full history and regenerates canonical prefix. Production D6 budget,4096-event behavior and automatic scheduling remain open.
- Evidence docs/verification/m1-3-pool-checkpoint-measurement-a-20261207.md, plan adjacent. Raw F:/paralls-verification/thread-a/m13-pool-checkpoint-measurement-7e24-20261207-01/ retains script/samples/profiles/databases. Python3.12.2/current A import/SQLite3.43.1 verified, all outputs on F. Docs-only delivery, complete U7/U9 and full Morale/transport measurement remain unperformed. No new B input needed.
- U1/U2 static, U3 no schema change/new check unperformed, U4 bounded measured, U5 exact replay/zero-write/corruption bounded verified, U6 adapter/reopen bounded verified, U7/U8 unperformed, U9 measurement verified with prior broad failures remaining, U10 docs paths classified/actual revert unperformed, U11 existing17-node selection retained. External delivery.json records documentation SHA/publication. F:/t/a-pm1207 retained.

### H-A-575 | M3-2 Credential durable recovery acceptance | 定向与选集已验证，整体 U9 仍阻塞 | 2026-12-07

- Test commit `89588d310556a4430fc89b937242a00847b8de86`, parent b90d83c2. Six added SQLite vectors cover legacy-v1/right-v2/bond-v3 and generic checkpoints before/after issue. Normal competing Inventory commit, stale issue zero writes, immediate reopen and unchanged retry, active/expired/revoked presentation, nonempty checkpoint tail, durable duplicate receipts and fresh rejected revoke are verified. Existing runtime/schema/assertions have no changes.
- Exact-source focused 97 passed, 2 warnings in 3.55s. Registered142 manifests /980 selected-node executions and frozen five24/12/87/56/990 all problems=0 improvements=0. All147 comparisons exit0. Python3.12.2/current A app import/SQLite3.43.1, fixed source fingerprint and protected refs verified. First workspace six-vector result is recorded separately.
- Evidence docs/verification/m3-2-credential-recovery-a-20261207.md, plan adjacent. Raw F:/paralls-verification/thread-a/m32-credential-recovery-committed-89588d31-20261207-01/, precommit m32-credential-recovery-20261207-01/. Generic checkpoint replay and domain event-log reads are independently verified. Credential domain checkpoint consumption, first-use lazy fences and corrupted-history repair remain uncovered.
- U1/U2 static, U3 unchanged schema with selected compatibility, U4 existing mechanism bounded verified, U5 recovery/retry bounded verified, U6 reopen/generic checkpoint-tail verified with fresh complete caller audit unperformed, U7/U8 unperformed, U9 focused/selections verified but current full/Harness unperformed and broad failures remain, U10 actual revert/transplant unperformed, U11 six registered/executed nodes. No new B input required. B publication and propagation reader remain B-owned. Production configuration/Presence observation authority/full U7/U9 retain separate gaps.
- Owned F:/t/a-crc1207 removed after verification,844 files/39916732 bytes, exists_after=false. Inherited and previously rejected cleanup paths retain their previous handling. External delivery.json records evidence SHA and A-only remote publication.

### H-A-576 | M2-4 Credential domain checkpoint consumption | 定向与选集已验证，U9 失败 | 2026-12-07

- Source `35655f2214eba85b18684f2612b2b8c7e1f5a222`, parent ead2c4fd. Six paths, 514 insertions and 12 deletions. Canonical domain checkpoints restore links, item holders and source revisions before tail folding. Authority, presentation, reference-chain and land-right consume eligible captured-history checkpoints. Full canonical prefix validation remains required. Automatic scheduling and performance improvement are unimplemented.
- Exact-source focused 135 passed, 2 warnings in 6.33s. Registered 143 manifests / 1011 node executions and frozen five 24/12/87/56/990 all problems=0 improvements=0, 148 comparisons exit 0. Python 3.12.2, SQLite 3.43.1 and current A app import verified. Source fingerprint 6d9e7af97e76a800e67eea8b1dea9d36dce616d2ef3b22ba4ab46d5caf20be74.
- First full invocation used backend cwd and failed collection with 54 errors, exit 2. Corrected root-cwd full is 4 failed, 11308 passed, 2 skipped, 2 xfailed, 257 warnings in 1626.96s, exit 1. Direct parent reproduces missing tokenizers, resource_bounds and nested GIT_CONFIG_VALUE_0 failures, with 3 failed / 1 passed. Process-generation PermissionError occurred in full, while parent/current isolated runs both passed. Its cause remains unresolved and requires the role-process/harness maintainer.
- Harness all exit 1, 13 profiles passed, harness-embodied-task failed, 66 profiles unexecuted. Focused profile pytest 79 passed / 6 warnings. Godot session_access_unavailable leaves the live consumer at zero events / verified=false. Owning role/Godot maintainer input is required for U9. Current direct-parent Harness attribution is unperformed.
- Evidence docs/verification/m2-4-credential-checkpoint-a-20261207.md, adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-checkpoint-committed-35655f22-20261207-01/. Static/RED/GREEN raw m24-credential-checkpoint-tdd-20261207-01/. Static AST scans 620 app files with 12 candidate calls. Dynamic/aliased/external completeness remains unverified.
- U1/U2 static preservation, U3 selected compatibility with complete fresh P-3 audit unperformed, U4 checkpoint restoration bounded verified, U5 corruption/zero-write/deletion equivalence verified with first-use fences uncovered, U6 actual consumers and reopen bounded verified, U7/U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 31 registered/executed nodes. No new B factual input required. B publication and delivery-aware principal propagation remain B-owned. Production configuration, Presence observation authority, full U7, deployment/live Unreal/full siege retain separate gaps.
- Publication and owned-temp disposition are recorded in the evidence and external delivery.json. Broad Architecture v2 work remains active.
- Documentation checks 4 passed in 0.31s. Automatic approval review rejected current-unit owned cleanup before execution with reason blocked by policy. Five F:/t directories and the detached parent with its pytest directory remain on F, recorded in cleanup.json. Alternative cleanup and retry were unexecuted. .harness status was clean and retained contents inspected.

### H-A-577 | M2-4 Ownership domain checkpoint consumption | 定向与选集已验证，U9 失败 | 2026-12-07

- Source d7137b62ff9da70c086cd60d9001cf107bcc0bc5, parent b31be1b5. Seven paths, 641 insertions and 18 deletions. Ownership lifecycle/index/Bond checkpoints restore immutable state before tail folding, with type-sensitive canonical validation. Twelve Ownership authority sites and A-owned Credential, reference-chain and land-right consumers use captured-history checkpoints. Full source prefix validation remains required. Automatic scheduling and performance improvement are unimplemented.
- Exact-source focused 148 passed, 2 warnings in 6.63s. Registered 144 manifests /1051 selected-node executions plus frozen five24/12/87/56/990 all problems=0 improvements=0, 149 comparisons exit0. Python3.12.2, SQLite3.43.1, current A app import and fixed runtime/packs/selection identity verified.
- Full backend 3 failed,11349 passed,2 skipped,2 xfailed,257 warnings, exit1. Missing tokenizers, resource_bounds and nested Git GIT_CONFIG_VALUE_0 match failures reproduced on earlier ead2c4fd. Current direct-parent b31be1b5 attribution is unperformed. Earlier Process PermissionError did not recur and its cause remains unresolved.
- Harness all exit1,13 profiles passed, harness-embodied-task failed,66 unexecuted. Aggregate five checks are missing. Literal focused log separately reports79 passed6warnings. Nested session reports godot_runtime_verified=false. Owning role/Godot Harness maintainer must handle live consumer/evidence aggregation. Internal cleanup passed. Direct-parent Harness attribution unperformed.
- Evidence docs/verification/m2-4-ownership-checkpoint-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-ownership-checkpoint-committed-d7137b62-20261207-01/. TDD/static raw m24-ownership-checkpoint-tdd-20261207-01/. AST620 files/42 candidate calls is static, aliased/dynamic/external completeness unverified. Retained full-rebuild callers and temporary paths are listed in evidence.
- U1/U2 static preservation, U3 selected compatibility/fresh complete P-3 enumeration unperformed, U4/U5/U6 bounded verified, U7/U8 unperformed, U9 failed, U10 actual revert/transplant unperformed, U11 forty registered nodes executed. No new B factual input required. B publication and principal propagation remain B-owned. Confirmed Credential checkpoint numeric-type corruption is the next bounded A correction. Source/evidence A-only publication is recorded in external delivery.json.

### H-A-578 | M2-4 Credential checkpoint numeric-type validation | 定向与选集已验证，U9 失败 | 2026-12-07

- Source be9b3cd113f337a53c6a62c5e27c83884c726e67, parent cf1717b3. Four paths, 127 insertions and one deletion. Existing canonical JSON digest comparison rejects persisted integer-to-float revision corruption before restoration. Six v1/v2/v3 memory/SQLite reopen vectors verify valid integer restoration and corrupted reads with zero writes. Existing event/Owner/storage contracts apply.
- RED 6 failed /31 deselected /2 warnings. Development GREEN 154 passed /3 warnings. Exact-source focused 154 passed /2 warnings in5.74s. Registered145 manifests /1057 selected-node executions and frozen five24/12/87/56/990 all problems=0 improvements=0,150 comparisons exit0. Python3.12.2, SQLite3.43.1, exact A app import, F-drive temp and fixed source fingerprint verified.
- Full backend 3 failed,11355 passed,2 skipped,2 xfailed,257 warnings in1760.85s,exit1. The three nodes match the prior d7137b62 run. Static source comparison to parent cf1717b3 has only evidence/coordination Markdown changes. Fresh detached-parent attribution remains unperformed. Missing tokenizers, resource_bounds and nested Git configuration remain owner/environment gaps. Process PermissionError did not recur and its cause remains unresolved.
- Harness all exit1 after68.86s,13 profiles passed,harness-embodied-task failed,66 unexecuted. Aggregate five embodied checks missing. Literal focused log79 passed6warnings. Nested live consumer verified=false with session_access_unavailable. Role/Godot Harness maintainer input is required. Internal cleanup passed. Fresh direct-parent Harness attribution unperformed.
- Evidence docs/verification/m2-4-credential-checkpoint-types-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-types-committed-be9b3cd1-20261207-01/. Development raw m24-credential-checkpoint-types-20261207-01/. rg reader evidence is static, dynamic/aliased/external completeness unverified.
- U1/U2/U3 static preservation, U4/U5/U6 bounded committed verification, U7/U8 unperformed,U9 failed,U10 actual revert/transplant unperformed,U11 six registered/executed vectors. This correction requires no new B input. B branch publication and principal propagation remain B-owned. Production configuration, Presence observation authority, full U7, live Unreal/deployment/full siege retain separate gaps. A-only publication is recorded in external delivery.json.

- Housekeeping verified documentation checks 4 passed in0.23s. Three current-unit F:/t temporary directories were removed, reclaiming 1017648909 bytes. cleanup.json records exists_after=false for each. .harness status clean. Earlier retained paths keep their prior disposition.

### H-A-579 | Credential numeric-type correction scoped U10 rollback | 实际回退与重新应用已验证，发布 tip 需文档冲突处理 | 2026-12-07

- Source be9b3cd1, published tip ef3b2e4c. Source actual revert148passed/3warnings, reapplied154passed/3warnings. Complete trees equal source parent and original source respectively. Temporary commits2ee524e6/4a45dd6b are outside A delivery history.
- Published-tip plain revert failed with one modified/deleted historical-plan conflict. Keeping that exact HEAD plan explicitly and continuing the temporary revert yields148passed/3warnings. Revert-of-revert restores the exact tip tree with154passed/3warnings. Temporary commits83b38dfa/4f7e9122 remain verification-only. Conflict-free tip revert is unverified. Manual resolution is documented, never implied automatic.
- Evidence docs/verification/m2-4-credential-checkpoint-types-u10-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m24-credential-types-u10-20261207-01/. Python3.12.2/SQLite3.43.1/current temporary app import verified for every pytest. Protected refs unchanged during verification. Both owned temporary paths removed, cleanup.json retained.
- U10 bounded verified for this correction. U1/U2/U3 inherited static preservation,U4/U5/U6 original committed evidence plus focused reruns,U7/U8 unperformed,U9 focused only with original full/Harness failures retained,U11 six registered vectors reapplied/executed. Independent integration transplant and whole-migration rollback unperformed. No new B input is required. Publication receipt is external delivery.json.


- Documentation checks4passed in2.98s,exit0. Its owned F-drive temp directory was also removed. No further full, Harness or selection runs were made for this evidence-only unit.

### H-A-580 | M3-3 shared R2 persisted JSON type consistency | 定向与选集已验证，U9 失败 | 2026-12-07

- Ordered source pair cc3081c9ba2331fa12eb87dbd172af61983d0507 then a8d12a2e1f348f7ef04d7265db79f78b9bfdd05a. First-source Process missing-event regression was found by registered selection and corrected in the second commit. Deliver both together. Shared replay now rejects different persisted JSON numeric types through the existing mismatch error. Sixteen normal Bond writer corruption vectors and four compatibility controls cover memory, SQLite reopen and zero writes.
- Corrected committed focused147passed/2warnings. Registered146 manifests/1078 node executions and frozen five24/12/87/56/990 total151 comparisons, all problems=0 improvements=0. Unit manifest21nodes. Python3.12.2/current A app import/SQLite3.43.1/F-drive temp and pinned source fingerprint verified.
- Full backend3failed/11375passed/2skipped/2xfailed/257warnings in1542.69s,exit1. Direct parent f2521972 reproduces the same three nodes and primary errors,3failed/2warnings. Missing tokenizers, Population resource_bounds and nested Git GIT_CONFIG_VALUE_0 require their owning environment/domain maintainers. Complete parent full suite unperformed.
- Current and direct-parent Harness each13profilespassed,harness-embodied-taskfailed,66unexecuted,exit1,cleanup passed. Literal focused logs each79passed/6warnings. Nested live consumer receives0events and verified=false. Role/Godot Harness owner input is required. Current dirty revision and clone checkout/origin differences are recorded in evidence.
- Actual source-pair revert restores exact parent tree with127passed/2warnings. Reapplication restores exact corrected tree with147passed/2warnings. Temporary Git commits stay outside A history. Independent integration transplant and publication-tip rollback remain unperformed.
- Evidence docs/verification/m3-3-r2-json-types-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m33-r2-json-types-committed-a8d12a2e-20261207-01/ and development m33-r2-json-types-20261207-01/. AST620files/120calls/36modules is static and alias/dynamic/external completeness remains unverified.
- U1/U2/U3static preservation,U4/U5bounded verified,U6static plus executed paths,U7/U8unperformed,U9failed,U10scoped actual revert/reapply verified,U11registered/executed. This unit requires no new B input. B should publish its own Morale branch and supply the exact SHA. Whole U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege remain open. A-only publication and current-unit temp disposition are recorded in external delivery.json and cleanup.json.


### H-A-581 | M5-5 independent registry diagnostics | 定向与选集已验证，U9 失败 | 2026-12-07

- Source 0e2a1ca6ea6a39e879a647251fc810c16055367d, direct parent e2e482f5f3c6e43e5e3c2ab7294f9cb4a6238389. A-owned load_pack now collects independent registry violations after schema/hash errors. Existing schema resolver runs before reference indexing so list/dict references retain structured rejection. Handlers remain unevaluated. Full structured report, dependent folding, phase ordering and 200-item limit remain separate M5-5 work.
- TDD expected RED4failed/2passed, rejected intermediate1failed/184passed, corrected185passed, review RED2failed/6deselected, final187passed. Exact-source focused187passed/2warnings in5.93s. Registered147manifests/1086node executions plus frozen five24/12/87/56/990 total152comparisons all problems=0 improvements=0. Python3.12.2/SQLite3.43.1/exact checkout import/Ftemp and pinned source fingerprint verified.
- Full backend3failed/11383passed/2skipped/2xfailed/257warnings in1588.40s,exit1. Exact direct-parent failed nodes3failed/2warnings reproduce missing tokenizers, Population resource_bounds and nested Git GIT_CONFIG_VALUE_0. Current/parent Harness each13profilespassed,harness-embodied-taskfailed,66unexecuted,exit1,internal cleanup passed. Literal focused logs each79passed/6warnings. Complete parent full unperformed. Owning character-agent/Population/Godot Harness maintainers retain those environment/domain gaps.
- Actual isolated source revert restores exact parent tree,179passed/2warnings. Revert-of-revert restores exact corrected tree,179passed/2warnings plus complete five-file187passed/2warnings. Independent integration transplant and final-tip rollback remain unperformed. Temporary verification commits stay outside A history.
- Evidence docs/verification/m5-5-independent-diagnostics-a-20261207.md and adjacent plan. Raw F:/paralls-verification/thread-a/m55-independent-diagnostics-committed-0e2a1ca6-20261207-01/. Development raw m55-independent-diagnostics-tdd-20261207-01/. rg/AST caller inventory and B delivery overlap are static. Current A already carries B initialize and eight Morale reader test function ASTs. B acceptance176nodes was not rerun here and its branch still needs correct publication.
- U1/U2static,U3static plus selected registration,U4/U5bounded verified,U6static plus executed paths,U7unverified,U8unperformed,U9failed,U10scoped actual rollback/reapply verified,U11eight registered/executed nodes. No new B input required for this correction. Whole U7/U9, production configuration, Presence observation authority, live Unreal/deployment/full siege remain open. Final A-only publication, documentation checks and owned-temp disposition are recorded in external delivery.json/cleanup.json.

Documentation checks report 4 passed. Automatic approval rejected the current-unit cleanup command with blocked by policy before execution. Eight owned temporary paths remain on F as recorded in cleanup.json. Final publication result is recorded in external delivery.json.
### H-A-582 | M5-5 `(code, target)` 诊断去重 | 待门禁 | 2026-12-07

- Source `14e8321be9818c179709204bc5a7627491f25775`, parent `cb47f33dfe573b327137e2da6de9470f5f4269bc`. Existing loader rejection diagnostics now retain one deterministic first-source entry per `(code, target)` and retain distinct codes/targets.
- Exact focused `192 passed, 2 warnings`; 148 registered manifests / 1,091 selected-node executions; frozen five `24/12/87/56/990`, 153 comparisons, all `problems=0 improvements=0`. Evidence `docs/verification/m5-5-diagnostic-dedup-a-20261207.md`; raw `F:/paralls-verification/thread-a/m55-diagnostic-dedup-committed-14e8321b-20261207-01/`.
- Full backend failed `3/11388/2/2/257` with the same three failures on parent. Parent Harness reproduced 13 passed, embodied-task failed, 66 unexecuted. Failures belong to Character-agent tokenizers and Population/Harness resource/Git environment gaps.
- Isolated real revert `19886255209f6417730d8ddd5698d0843c9eaa4a` and reapply `2117c635df85e5cff628a1697f98a07cbf0fcf0b` completed with restored tree. Temporary commits are verification-only.
- This does not complete M5-5. Phase-priority sorting, dependency folding, structured report and 200-item cap/counts remain separate. Integration transplant, deployment, live Unreal and complete siege remain unverified. No new B input is required for this bounded unit.
### H-A-582 | M5-5 phase-priority sorting | 2026-12-07

- A completed the independent phase-ordering unit at source `c9003924` with `rule_pack_validator.py` and `test_rule_pack_diagnostic_order.py`. The commit is `1bd070ee`.
- Diagnostics retain the earliest source for duplicate `(code, target)` and then sort by `parse`, `schema`, `reference`, `semantic`, `suggestion`.
- Focused tests were `15 passed, 1 warning` and the existing validator suite was `144 passed, 1 warning`. Frozen selections `24/12/87/56/990` all reported `problems=0 improvements=0`.
- This does not complete M5-5. Dependency folding, structured report, 200-item cap/counts, full U7/U9, and existing environment/domain failures remain open. No new B input is required for this unit.

### H-A-583 | M5-5 dependency folding | 已完成本单元，待门禁 | 2026-12-07

- Source changes are currently in the A worktree after `d8306b0f`. The unit adds backward-compatible `Violation.suppressed` and `suppressed_codes`, explicit dependency folding, and independent schema/identity diagnostics.
- Focused validator set: `162 passed, 1 warning`. Frozen selections at `F:/paralls-verification/thread-a/m5-5-dependency-folding-20261207-01` are `24/12/87/56/990`, each `problems=0 improvements=0`.
- Evidence: `docs/verification/m5-5-dependency-folding-a-20261207.md`. Full backend and Harness all were not rerun. M5-5 structured report and 200-item cap/counts remain open. No new B input is required.

### H-A-584 | M5-5 structured report and 200-item cap | 2026-12-07

- A added compatible `RegistrationRejected.report()`. It returns `pack_resolution`, `result`, `counts`, `truncated`, and formal violation fields, with pre-cap counts and stable 200-item visible output. Existing `.violations` and exception text remain compatible.
- Evidence: `docs/verification/m5-5-structured-report-a-20261207.md`. Focused validator tests are `165 passed, 1 warning` under Python 3.12.2, SQLite 3.43.1 and the A worktree import.
- This unit needs no B code or factual input. B's remaining Morale publication/session/Pool-checkpoint acceptance stays B-owned. Presence still waits on Facility/Production authority and time contract.
- Exact-commit frozen selections were subsequently rerun at `F:/paralls-verification/thread-a/m55-structured-report-frozen-20261207-01/`: `24/12/87/56/990`, all `problems=0 improvements=0`. Full backend, Harness all, U7/U9, integration transplant, deployment and live Unreal remain unverified. This does not claim M5-5 or Architecture v2 completion.

### H-A-585 | A-tip merged-state full backend regression | 2026-12-07

- A tip `d6fecdfa89311b4b65eb00c67a0712cc903778c3` ran `D:\python\python.exe -m pytest -q backend/tests` with the A worktree on `PYTHONPATH`.
- Result: `11396 passed, 3 failed, 2 skipped, 2 xfailed, 244 warnings`, exit 1, in 1656.79s. Raw log: `F:/paralls-verification/thread-a/full-backend-current-d6fecdfa-20261207-01/pytest.log`.
- Failures are the external `tokenizers` dependency, Population `resource_bounds` report field, and inherited empty `GIT_CONFIG_VALUE_0` causing Git exit 128. They match existing H-A-558/environment-domain gaps and do not establish a failure in M5-5 structured reporting.
- This is merged-state full evidence only. It is separate from the exact-commit M5-5 slice verification. Harness all, U7/U9 completion, deployment, live Unreal, complete siege, and integration transplant remain open. No new B input is required.
- Evidence: `docs/verification/full-backend-a-tip-d6fecdfa-20261207.md`.

### H-A-586 | B Morale reader handoff closure | 2026-12-07

A 侧当前可交给 B 的 Morale 组合依赖为 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`、`b403ada96a870ba6b00a2bc6a0e4972ab095e07`、`7d60bf766dbde51d9590a75c9d13fa5016d705d2` 和 `e6702a1424ac4926f039c3be178fb9215f5f0d6c`。其中最后一项接通 Pool 与 Morale 的 checkpoint 消费，前两项提供资格兼容和按原始 Morale stream revision 读取，`7d60bf76` 提供持久 checkpoint + 非空 tail 恢复向量。A 尚未证明这四个提交能脱离 A 其他迁移提交独立移植，B 合入时需按实际父链核对并记录选择性合入范围。

B 不需要再提供 Organization qualification 事实。B 仍需在共享基线上完成生产 session/actor binding、delivery-aware principal propagation、Pool 全事件流与 checkpoint+tail reader 等价性、历史资格状态和隔离矩阵、持久重开、重复读取与拒绝零写入，并回传最终组合 SHA、原始测试结果和冻结选择集证据。Presence 的 Facility/Production breach 来源、event_time 和 source revision 合同仍未由 A 或 B 代替解决。

### H-A-587 | Morale dependency transplant audit | 2026-12-07

我在临时 detached worktree `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` 中按 `a94f98bb`、`b403ada9`、`7d60bf76`、`e6702a14` 进行选择性 cherry-pick。`a94f98bb` 可生成临时提交 `aab34ecc`，`b403ada9` 在 `morale_refold_runtime.py`、`board.md` 和已删除的 `m2-3-siege-known-time-contract-20261204.md` 产生冲突，随后已 abort 并移除临时 worktree。冲突原始输出见 `F:/paralls-verification/thread-a/morale-dependency-transplant-20261207-01/conflicts.txt`。

因此先前“可交给 B 的最小依赖闭包”需要修正为“功能相关 SHA 集，独立拣取未证实”。B 应在共享基线上选择性整合代码差异，解决文档冲突后提供新的组合 SHA 并重跑 Morale reader 验收。A 未修改 B 或 integration。

### H-A-588 | Presence A-tip focused rerun | 2026-12-07

- A completed a focused rerun of the existing Presence breach/passability input and bound historical-read path. Result was 6 passed, 22 deselected, 5 warnings in 3.16s, exit 0.
- Evidence is docs/verification/m2-2-presence-a-tip-rerun-20261207.md, with raw output under F:/paralls-verification/thread-a/m22-2-presence-a-tip-rerun-20261207-01/.
- The result is narrow-path evidence. It does not provide the missing formal production Gate configuration or complete Presence U7. Presence still needs its complete producer/Gateway/L5 and shared-baseline acceptance.
- B has no further Organization qualification input dependency for Morale. B's remaining delivery is shared-baseline composition plus production session/actor binding, delivery-aware principal propagation, Pool full-stream and checkpoint+tail equivalence, and final selection evidence.

### H-A-589 | M3-2 Information source snapshot reuse | 2026-12-07

A added the existing `StoreReadSnapshot` to Information source discovery and visibility-revocation reads. The snapshot refreshes when the store global head changes. Focused source/siege tests passed `44 passed, 1 warning` at `F:/paralls-verification/thread-a/m32-information-snapshot-20261207-01/pytest3`. Registered and frozen selections, full backend, Harness all and production performance budgets remain unverified. B still owns session/actor binding, delivery-aware principal propagation and final Morale composition.

### H-A-590 | M2-3 current-tip closure check | 部分验证，待门禁 | 2026-12-07

- Current A HEAD `f51a3af4eeeb64fba38a10f095ff2bcc5d81029e` retains the M2-3 source-report, Morale source-revision and source-recovery implementations.
- Focused M2-3 suite returned `75 passed, 1 warning` under Python 3.12.2 (`D:\python\python.exe`), SQLite 3.43.1 and the A worktree import.
- Information source-report selection `13/0/0`, Morale source-revision selection `11/0/0`, and frozen Ownership/Modifier/Equipment/Inventory selections `24/12/87/56` all returned zero problems and improvements. Raw output: `F:/paralls-verification/thread-a/m23-current-tip-20261207-01/`.
- Shared-replay was started but the live runner produced no result after approximately 90 seconds and was stopped. It is unverified for this run.
- Evidence: `docs/verification/m2-3-current-tip-a-20261207.md`. B-owned session/actor binding and delivery-aware principal propagation, Pool full-stream consumption, complete U7/U9, production configuration, Presence direct authority, deployment and full siege remain open.

### H-A-591 | M2-3 Pool/Morale current-tip validation | 2026-12-07

- A current tip `f5a7b0d4` verified `test_pool_checkpoint.py`, `test_morale_refold_runtime.py`, `test_morale_read_as.py`, and `test_morale_websocket_read.py`: `42 passed, 5 warnings` in `8.06s` with Python 3.12.2, SQLite 3.43.1 and the current A import.
- Coverage includes Pool checkpoint splits, conflict rejection, SQLite reopen, non-empty tail folding, post-reopen writer idempotency, exact Decimal preservation, Morale refold, read-as and the existing WebSocket reader contract.
- Raw output: `F:/paralls-verification/thread-a/m2-3-pool-morale-current-20261207-01/`. Evidence: `docs/verification/m2-3-pool-morale-current-20261207.md`.
- This is bounded current-tip evidence. It does not establish B shared-baseline session/actor binding, delivery-aware principal propagation, complete Pool reader integration, full U7/U9, Presence production authority, Gate configuration or Architecture v2 completion. No new B factual input is required for this A-owned validation.

### H-A-592 | B Morale reader acceptance report | 2026-12-08

B reports Morale reader acceptance at compatibility SHA `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, reader SHA `5d5f2566`, and evidence/documentation SHA `8600f7f30b5cdaed94707ca2a6362a489633b5f0`. The reported focused result is `176 passed, 6 warnings`, with a nine-node Morale selection and frozen `24/12/87/56/990` selections showing zero problems and improvements. The report covers positive reads, role/faction isolation, historical qualification, expiry/revocation, SQLite reopen, and generic checkpoint plus tail replay.

A has not independently verified this B branch composition. B still needs production WebSocket session/actor binding, delivery-aware principal propagation, complete Pool event-stream and checkpoint-backed projection consumption, and the remaining U7/U9 evidence. B also reports an incorrect upstream and no push to the intended remote, so the reported SHA set is not yet a shared-baseline delivery. A does not require further Organization qualification facts for this path. Presence remains a separate Facility/Production authority and timing dependency.

### H-A-593 | M1-5 current A-tip bounded verification | 2026-12-08

A recorded bounded Process evidence at A tip `bd0f8000`. The focused suite passed `95` tests with `2 warnings`; production and temporal registered selections returned `39/0/0` and `15/0/0` for `selected/problems/improvements`. Evidence is in `docs/verification/m1-5-current-a-tip-20261208.md`, with raw output under `F:/paralls-verification/thread-a/m1-5-current-a-tip-20261208-01/`.

This does not complete M1-5, U7, U9 or Architecture v2. Open M1-5 inputs are the authoritative production tick and exit namespaces, scheduler ownership, catch-up/pause/handoff policy, durable temporal instances, Pool settlement and remaining domain lifecycle adoption. No new B factual input is needed for this bounded verification. A did not modify integration, main or the B branch.

### H-A-594 | M3-1 OwnerCommitBuilder current A-tip verification | 2026-12-08

- Current A tip `8f0f15df09cec3f4336e195702c55c9fa990cb0b` ran the focused OwnerCommitBuilder, migrated-owner retry, Pool retry and Process suite with `59 passed, 2 warnings`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import were verified.
- Registered selection `docs/verification/selection/m3-1-owner-commit-builder.json` returned `selected=7 problems=0 improvements=0`, exit `0`. Because the manifest declares `head: working-tree`, this is current-tree selection evidence and does not establish an exact-commit slice.
- The same focused suite was rerun in a detached temporary worktree at exact commit `8f0f15df` and returned `59 passed, 2 warnings in 1.84s`, exit `0`. This establishes exact-tip focused evidence, while the registered selection retains its working-tree scope.
- Evidence `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208.md`; raw output `F:/paralls-verification/thread-a/m3-1-current-a-tip-20261208-01/`.
- M3-1 remains bounded and pending gate review. U7/U9, full backend, Harness all, deployment, live Unreal, complete siege, authoritative scheduling policy, Pool settlement and remaining lifecycle adoption remain open. No new B factual input is required. A did not modify integration, main or the B branch.

### H-A-595 | M1-3 Pool current-tip bounded verification | 2026-12-08

A verified the current A tip `ec90764c1177571221c30e4ddcc95c8d7f6c4c17` with 81 focused tests passing and both registered Pool selections clean: `m1-3-pool` 51/0/0 and `m1-3-pool-checkpoint` 17/0/0. Evidence is `docs/verification/m1-3-pool-current-tip-20261208.md`; raw outputs are under `F:/paralls-verification/thread-a/m13-pool-current-tip-20261208-02/`, `m13-pool-selection-20261208-03/` and `m13-pool-checkpoint-selection-20261208-03/`. This does not complete M1-3 or U7/U9. B needs no new Organization input, but still needs a correct shared Morale composition SHA and remaining production/session and Pool projection evidence. Presence remains separately blocked on its Facility/Production authority and timing contract.

### H-A-596 | M5-5 H1–H12 覆盖审计 | 2026-12-08

A 对正式 H1–H12 做了覆盖矩阵。当前 tip `c743a5ac30044894d4c828a2de3451698192e38c` 的规则包定向套件为 `165 passed, 1 warning`，证据 `docs/verification/m5-5-rule-coverage-a-20261208.md`，定向 pytest 原始输出 `F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-02/`，静态清单 `F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-01/rg-evidence.log`。H1–H6、H8–H10 已有 validator 级证据。H7、H11、H12 仅完成静态入口核对，分别仍需 EventSchema/principal 提交、事件版本回放和补偿追加生产路径证据，不能由本次 validator 结果替代。B Morale 报告尚未在共享基线独立复验，不作为本单元 H11/H12 或 M5-5 完成证明。A 已在 `4fe19acb` 提交 Facility/Production Presence breach 来源、时间和生产 spawn reader 验收；完整 M2-2/U7 仍按各自记录跟踪。全量、Harness、U7/U9、部署、实时 Unreal、完整 siege 仍未覆盖。

### H-A-597 | 当前 Gate 内容与 B Morale 报告对账 | 2026-12-08

- `gate-03` 数值已获项目负责人批准，并由 A 提交 `9a97a7282d80e94099009fafa14315900f92d444` 纳入 `county_siege_facility@1.0.1` 与 `county_siege_morale_presence@1.0.3`。准确状态为内容已批准并版本化，部署加载与生产环境执行尚未验证。更早的“生产 Gate 数值仍未配置”记录属于历史状态。
- B 报告的 Morale reader 提交为 `5d5f2566`，证据提交为 `8600f7f3`，报告聚焦 `176 passed`、Morale 选择集 9 项及冻结五组选集 `24/12/87/56/990` 零差异。A 尚未在该完整组合/共同基线上独立复验。需要 B 提供正确远端/upstream、完整 SHA 父链，以及 session/actor binding、delivery-aware principal、Pool 完整事件流和 checkpoint + tail 的最终组合证据，以便与 A 已有生产绑定和 checkpoint 接线记录逐项对账。
- A 不需要 B 再提供 Organization qualification 输入。上述对账不关闭 M2-2/U7、U9、部署、实时 Unreal 或完整 siege 门禁。

### H-A-598 | M5-5 H11/H12 replay 与补偿追加定向证据 | 2026-12-08

- A 源 HEAD `9098620a08ce3b4d316b5bf2fe8ff1211f03b1da`，使用 Python 3.12.2、SQLite 3.43.1 和 A worktree import。replay/schema registry 为 `24 passed, 1 warning`，Facility repair/compensation 为 `15 passed, 1 warning`，两项退出码均为 0。
- H11 有通用 replay 的未知版本拒绝、连续 upcast、历史不变、schema digest 与 durable registry gate 证据。H12 有 Facility repair compensation append、精确重复、零写入拒绝及 full/checkpoint-tail replay 等价证据。详细矩阵在 `docs/verification/m5-5-h11-h12-a-20261208.md`，原始日志在 `F:/paralls-verification/thread-a/m55-h11-replay-a-20261208-01/pytest.log` 和 `F:/paralls-verification/thread-a/m55-h12-compensation-a-20261208-01/pytest.log`。
- 证据限于通用 replay/schema-registry 机制和一个 Facility compensation 生产路径。各域事件版本历史完整性与全仓禁止删除语义仍未完成动态调用图证明。H7、M5-5、U7/U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 不因此关闭。

### H-A-599 | B Morale reader 共享基线交付清单 | 2026-12-08

B 的 Morale 报告包含正向读取、历史资格、主体隔离、SQLite 重开及通用 checkpoint + tail 选择集，但 A 尚未在共享基线独立复核完整组合。A 不再要求 B 补 Organization qualification 输入。B 后续交付应提供正确远端/upstream、完整父链和最终组合 SHA，并验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流与 checkpoint + tail 等价、历史 granted/revoked/expired/unknown、跨角色/跨阵营隔离、重开、重复读取和拒绝零写入。证据需含定向原始输出及冻结 `24/12/87/56/990` 选择集数字。该项不把 B 分支报告直接计入 M2-2/U7。

### H-A-600 | M5-5 H7 principal 强制边界审计 | 2026-12-08

A 静态核对发现 `EventSchemaRegistration` 仅登记 event type、schema version 和 digest，没有允许提交的 principal。注册表启用的 `GameplayEventStore.append_batch` 只检查事件类型/版本是否登记，不按 EventSchema 校验 transaction principal。各 Owner runtime 固定 principal 的自有调用不能证明直接调用 append 的事实事件无法绕过 Owner。正式 BOUNDARIES 将 `event_store.py`、`models.py` 列为存储核心，线程 A 不得修改。仅补 registry 字段无法达成 H7 强制效果。需先通过共同协议/claim 明确 append 校验与持久注册合同的归属，再实现原始提交入口拒绝路径。当前结论为仅静态，未修改代码，未运行新测试，H7 仍阻塞。

### H-A-601 | M5-5 H11/H12 current A-tip 复验 | 2026-12-08

A 当前 tip `2190b0fd1dd604a6f9cfd1acdea15a35c8dee86e` 的 replay/schema-registry 与 Facility compensation 合并定向套件返回 `39 passed, 1 warning`，退出码 0。Python 3.12.2、SQLite 3.43.1 和 A worktree import 已核验。证据 `docs/verification/m5-5-h11-h12-current-a-20261208.md`，原始日志 `F:/paralls-verification/thread-a/m55-current-h11-h12-20261208-01/pytest.log`。这复验 H11/H12 的所选机制路径，不关闭 H7、M5-5 整体、U7/U9 或全量/Harness/部署/完整 siege 门禁。

### H-A-602 | M5-5 current-tip registered and frozen selections | 2026-12-08

A 在 tip `e2eb345298438664809c03f57832ddc2042f612f` 运行七份登记 M5-5 选择集，结果分别为 `5/0/0`、`38/0/0`、`8/0/0`、`2/0/0`、`6/0/0`、`3/0/0`、`3/0/0`。冻结五组选集结果为 Ownership `24/0/0`、Modifier `12/0/0`、Equipment `87/0/0`、Inventory `56/0/0`、shared-replay `990/0/0`。Python 3.12.2、SQLite 3.43.1 和当前 A import 已核验。证据 `docs/verification/m5-5-current-tip-selections-20261208.md`，原始输出位于 `F:/paralls-verification/thread-a/m55-current-tip-selections-20261208-02/` 与 `F:/paralls-verification/thread-a/m55-frozen-five-current-tip-20261208-01/`。

这只证明当前 tip 的登记/冻结选择集无新增差异，不关闭 H7、完整 M5-5、U7/U9、全量 backend、Harness all、部署、实时 Unreal 或完整 siege。B Morale 报告仍等待可达的组合提交 SHA，A 不需要额外 Organization qualification 输入。

### H-A-603 | M2-2 Morale A-tip compatibility recheck | 2026-12-08

A ran the focused Morale reader, production WebSocket route, Pool checkpoint and Organization qualification suites at tip `570cf04b`. Result `71 passed, 9 warnings`, exit `0`; Python `3.12.2`, SQLite `3.43.1`, and current A import were verified. Evidence is `docs/verification/m2-2-morale-a-tip-compatibility-20261208.md`, raw output `F:/paralls-verification/thread-a/morale-a-tip-combined-20261208-01/`.

B's `89e9e5f7` cannot be cherry-picked wholesale because its Pool change is based on the pre-checkpoint implementation and conflicts with A's checkpoint-consuming projector. A already contains the equivalent event-time, hierarchical Organization-reference, and checkpoint-backed read behavior. This run does not publish B's branch or close M2-2/U7.

B needs to supply a reachable combined SHA with the complete parent chain and correct upstream, and independently verify production WebSocket session/actor binding, delivery-aware principal propagation, full Pool event-stream plus checkpoint/tail equivalence, historical granted/revoked/expired/unknown qualification, cross-role/faction isolation, durable reopen, duplicate reads, zero writes on denied/unknown reads, and frozen `24/12/87/56/990` selection evidence. No additional Organization qualification input is required from A. Presence remains separately dependent on Facility/Production authority, event time, source revision and Gateway/L5 evidence.

### H-A-604 | M2-2 Presence current A-tip verification | 2026-12-08

A re-ran the focused Presence/Facility/WebSocket/Morale production suite at A source `26fb92ff81b798fa96f3c9f4841b5d03a43661f9`: `136 passed, 25 warnings`, exit 0. Presence selections returned `29/0/0`, `1/0/0`, `112/0/0` and `2/0/0`; frozen selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0` and `990/0/0`. Evidence is `docs/verification/m2-2-presence-current-a-tip-20261208.md`; raw output is `F:/paralls-verification/thread-a/presence-current-a-tip-20261208-01/`.

This is bounded current-A-tip verification. Full backend, Harness all, production deployment, live Unreal, complete siege, complete U7/U9 and integration transplant remain unverified. A did not change `integration`, `main` or the B branch. B's Morale branch remains unverified by A until a reachable combined SHA and full parent chain are provided.

### H-A-605 | B Morale reader delivery requirements refreshed | 待 B 组合验收 | 2026-12-08

- 远端核对确认 `5d5f25660303ea785dae9bed4e3d20786180b07e`（reader）及 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`（证据）可达，但仅位于 `thread-b/morale-read-as-20261203`，不在 A 当前 HEAD `247cc7cdb6f758dacfddc79eed4dedb7eca81a1f`，也不是可直接计入共享基线的最终组合。
- B 需要提供正确 upstream、完整父链和最终组合 SHA，并在该组合上重新验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流读取、checkpoint + tail 与全量重放等价、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、SQLite 重开、重复读取和拒绝/unknown 零写入。
- 验证交付需包含定向 pytest 原始输出及冻结选择集 `24/12/87/56/990` 的 `selected/problems/improvements`。A 不再需要 B 提供 Organization qualification 输入。Presence、M5-5 H7、部署和生产环境执行仍是独立事项。

### H-A-606 | B Morale reader remote reachability recheck | 待 B 发布可复现组合 | 2026-12-08

- A 在当前远端重新执行 `git ls-remote --heads origin "thread-b/*"`。可见的 Morale 相关引用为 `thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`。B 报告的 reader `5d5f2566` 与证据 `8600f7f3` 对象可在本地对象库读取，但当前远端没有以它们为 tip 的可复现组合引用。
- `8e83b7c6` 只记录早期合同核验文档，不等于 B 报告的 176 项 reader 验收组合。A 不把该报告计入共享基线，也不将 `8600f7f3` 作为可选择性合入范围。
- B 需要在正确 upstream 发布完整父链和最终组合 SHA，并在该组合上补齐 production WebSocket session/actor binding、delivery-aware principal、Pool 全事件流与 checkpoint + tail 等价、历史资格状态、隔离、重开、重复读取、拒绝/unknown 零写入及冻结 `24/12/87/56/990` 证据。
- A 不再需要 Organization qualification 输入。Presence 的 Facility/Production authority、event time、source revision 和 Gateway/L5 证据仍是独立事项。
### H-A-607 | B Morale reader next delivery contract | 2026-12-08

B 当前不需要 A 再提供 Organization qualification 输入。B 报告的 Morale reader 结果尚未成为可复现共享基线，原因是报告 SHA 没有以最终组合引用发布，且 upstream 指向错误。B 下一次交付需提供正确 upstream、完整父链和最终组合 SHA，并在该组合验证生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 完整事件流读取、checkpoint + tail 与全量重放等价、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、SQLite 重开、重复读取、拒绝和 unknown 零写入。证据必须包含定向 pytest 原始输出、冻结 `24/12/87/56/990` 选择集的 `selected/problems/improvements`，以及干净 checkout 的重放命令。A 不会整提交拣取旧 Pool 提交 `89e9e5f7`，因为它基于 checkpoint 前实现并与 A 当前投影冲突。Presence 来源与 M5-5 H7 仍独立跟踪，M2-2/U7、U9 尚未关闭。

### H-A-608 | Morale casualty refold uses Pool checkpoint consumer | 2026-12-08

- A-side change at source parent `c2dbd22eefa0749f2ced34b5a4395135896be97b`: `MoraleRefoldAuthority.refold_after_casualty` now gets the current projection through `self.projection`, which uses the checkpoint-aware `PoolProjector.rebuild_from_store`. A regression saves a Pool checkpoint, triggers a later casualty refold and verifies the checkpoint reaches the first projection call.
- Focused verification: `19 passed, 2 warnings`, exit 0. Checkpoint selection: `selected=18 problems=0 improvements=0`, exit 0. Evidence `docs/verification/m1-3-pool-checkpoint-consumer-20261208.md`; raw logs `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-20261208-01/pytest.log` and `F:/paralls-verification/thread-a/m1-3-pool-checkpoint-consumer-selection-20261208-02/`.
- B no longer needs A to supply the Pool checkpoint consumer mechanism for this Morale refold path. B still owns publishing a reachable final reader combination and verifying production session/actor binding and delivery-aware principal propagation. This does not close M1-3, M2-2/U7, U9 or Architecture v2.

### H-A-609 | M2-2 A-tip compatibility rerun | 定向已验证，共享基线与 U7/U9 仍开放 | 2026-12-08

- A 当前 tip `ecfabc1bd026d22c3dffbcdb07ad8fe544a4a837` 的 Morale/Presence/Pool/Organization/M6-5 定向组合返回 `179 passed, 25 warnings`，退出码 `0`。环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向 A worktree。
- 命令、原始输出与环境记录见 `docs/verification/m2-2-a-tip-compatibility-20261208.md` 和 `F:/paralls-verification/thread-a/morale-followup-20261208-01/pytest.log`。
- 这是 A-owned 当前树证据。B 的 `5d5f2566` reader 与 `8600f7f3` 证据尚未以可复现的最终组合发布到当前远端，不能由本次运行代替。B 仍需提交正确 upstream、完整父链、最终组合 SHA，并验证生产 session/actor binding、delivery-aware principal、Pool 全事件流及 checkpoint + tail 等价。
- 全量 backend、Harness all、部署、实时 Unreal、完整 siege、U7/U9 和 integration transplant 未运行或未验证。A 未修改 integration、main 或 B 分支。

### H-A-610 | M2-1 current-tip read-boundary refresh | 聚焦已验证，通用门禁仍待处理 | 2026-12-08

- A tip `75ab6c8230b06aa7f78bf80b8552c9e9d77132ad` was scanned across 1,136 Python files. The scan found 12 bounded candidates and the same four principal-facing `main.py` routes for Information report, Information knowledge, Morale, and Presence. No new principal-facing caller was found since the prior audit.
- Focused current-tip read contract tests returned `99 passed, 26 warnings`, exit `0`, using Python `3.12.2`, SQLite `3.43.1`, and the A worktree `app.__file__`. Raw output is under `F:/paralls-verification/thread-a/m21-read-boundary-refresh-20261208-01/`.
- One initial command referenced nonexistent `backend/tests/test_read_as.py` and exited `4`. It was corrected without changing source. Both the failed command and corrected result are retained in the evidence directory.
- This is A-owned static reconciliation plus bounded runtime evidence. Generic selector enforcement, dynamic/external caller completeness, automatic Pool checkpoint scheduling, complete U7/U9, deployment, live Unreal, and full siege remain open. No integration, main, or B branch was modified.
### H-A-611 | M3-1 evidence correction and B Morale request | 2026-12-08

- A corrected `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208.md` to A tip `27e3b3887fb93897303a3d66fa0c18072390b3b3`. The exact-tip focused result is `7 passed, 2 warnings`, and the registered selection is `selected=7 problems=0 improvements=0`. The earlier `59 passed` value had no matching raw log in the named evidence directory and is not reused.
- B does not need more Organization qualification input. B's next Morale delivery must publish a reachable final combination SHA with correct upstream and complete parent chain, plus reproducible evidence for production WebSocket session/actor binding, delivery-aware principal propagation, full Pool event-stream consumption, checkpoint plus tail equivalence to full replay, historical `granted/revoked/expired/unknown`, cross-role and cross-faction isolation, SQLite reopen, duplicate reads, and zero writes on denied or unknown reads. Include raw focused pytest output and frozen selections `24/12/87/56/990`.
- Presence authority, M5-5 H7, deployment and production environment execution remain separate A-side items.

### H-A-612 | M2-4 Ownership checkpoint current-tip verification — 2026-12-08

- Current A HEAD `039c025cb3fd7c9ee8a15910bc767abc97e6496e` was rechecked without source changes. `test_ownership_checkpoint.py` returned `40 passed, 2 warnings`.
- Frozen Ownership selection returned `selected=24 problems=0 improvements=0`; frozen shared-replay returned `selected=990 problems=0 improvements=0`.
- Evidence: `docs/verification/m2-4-ownership-checkpoint-current-a-tip-20261208.md`. Raw outputs are under `F:/paralls-verification/thread-a/m24-ownership-checkpoint-current-a-tip-039c025c-20261208-04/`, `...-07/`, and `...-08/`.
- The first selection attempt pre-created the output directory and was rejected by the script. That diagnostic is retained separately and is excluded from the passing results.
- This closes only the current-tip verification record. Full backend, Harness all, U7/U9, deployment, live Unreal, complete siege, automatic checkpoint scheduling and production D6 budget remain open. B Morale still needs a reachable combined delivery SHA and shared-baseline proof for production binding, principal propagation and Pool checkpoint-tail composition.

### H-A-626 | B Morale reader 当前 A 父包合同复核 — 2026-12-08

- A 当前 HEAD `e2c0c878ffc6cf1946dc7e70bd7c219c9f28b6d6` 的 Morale/Presence/Pool/Organization/WebSocket 组合定向测试为 `196 passed, 10 warnings`。原始输出位于 `F:/paralls-verification/thread-a/m22-a-current-e2c0-composition-20261208-01/`。
- 将 B reader 测试差异叠加到 A 当前代码后，B 的 9 项 Morale reader 选择集为 `selected=9 problems=9 improvements=0`。全部失败根因是 `pack_parent_unknown`，因为 B 测试要求 `county_siege_facility@1.0.0`，A 当前 `M6_5_PACK 1.0.3` 已登记并使用 `county_siege_facility@1.0.1`。
- 该结果说明 B reader 与 A 当前规则包版本合同尚未形成共享组合，不要求 A runtime 为旧父包回退或增加兼容分支。A 已登记的 `1.0.1` 合同保持不变。
- 请 B 交付基于 A 当前 `county_siege_facility@1.0.1` 的 reader 测试和规则包完整父链，使用正确远端 upstream 发布，并提供清洁检出重放命令。复验需包含生产 WebSocket session/actor binding、delivery-aware principal propagation、Pool 全事件流与 checkpoint+tail 等价性、历史 `granted/revoked/expired/unknown`、跨角色/跨阵营隔离、持久重开、重复读取和拒绝/unknown 零写入。
- A 当前已验证自身生产 route/session/actor/clock 和 Pool checkpoint 机制，但这些结果不能替代 B reader 的共享组合验收。M2-2/U7、U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 仍未验证。未修改 integration、main 或 B 分支。

### H-A-613 | B Morale reader result reconciliation — 2026-12-08

- B supplied a Morale reader report for local tip `8600f7f30b5cdaed94707ca2a6362a489633b5f0`, based on `89e9e5f7` and `5d5f2566`. The report states `176 passed, 6 warnings`, Morale selection `selected=9 problems=0 improvements=0`, and frozen selections `24/12/87/56/990`, all with zero problems and improvements. Evidence path supplied by B is `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/docs/verification/m2-2-b-morale-read-as-20261206.md`, with raw logs under `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/`.
- A inspected the local objects and branch refs. The reported tip is not published on an origin B ref. The local B branch has upstream `origin/thread-a/ownership-bond-followup-20261121` and reports ahead 5/behind 333. Origin currently exposes `thread-b/information-replay-20261127` at `e185cfa8` and `thread-b/m2-2-morale-read-20261129` at `8e83b7c6`, which do not reproduce the reported final composition. A therefore records this as B-owned reported evidence, not a shared-baseline acceptance.
- B still needs to publish the final composition under the correct B upstream with its complete parent chain, then provide a clean-checkout replay command. The final composition must cover production WebSocket session/actor binding, delivery-aware principal propagation, Pool full-stream versus checkpoint-tail equivalence, historical `granted/revoked/expired/unknown`, cross-role/faction isolation, durable reopen, duplicate reads, and denied/unknown zero writes. A does not need additional Organization qualification input.
- A-side current evidence remains separate. Production route and Pool checkpoint consumer are verified in their own A records, while U7/U9, full backend, Harness all, deployment, live Unreal and complete siege remain open.
### H-A-614 | M5-5 规则包诊断 current-tip 复验 | 2026-12-08

- A 当前 tip `4072a3d5a6cdc8942bbc67c023fa24ce659ef57c` 的规则包诊断定向套件为 `21 passed, 1 warning`，退出码 `0`。环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 指向当前 A worktree。
- 证据：`docs/verification/m5-5-diagnostic-current-a-tip-20261208.md`。原始输出：`F:/paralls-verification/thread-a/m55-current-tip-rerun-20261208-02/pytest.log`。
- 该结果只覆盖规则包诊断链路。M5-5 H7、M5-5 整体、U7/U9、全量 backend、Harness all、integration 移植、部署、实时 Unreal 和完整 siege 未由本次验证证明。
- B Morale reader 仍需按 H-A-613/H-A-607 提供正确远端 upstream 下的最终组合 SHA、完整父链、干净 checkout 重放命令及生产绑定、principal、Pool 全流/checkpoint-tail 和历史资格证据。A 不需要额外 Organization qualification 输入。

### H-A-615 | M5-5 H7 principal fail-closed 共同边界升级 | 2026-12-08

- 当前 A tip `db2706eb`。静态检查确认 `EventSchemaRegistration` 仅登记 `event_type`、`schema_version`、`schema_digest`，`GameplayEventStore.append_batch` 仅检查事件类型/版本是否登记，不能证明直接调用原始提交入口的事实事件均带有已登记 L3 principal。
- 该缺口涉及共同存储核心 `backend/app/gameplay/event_store.py` 与 `backend/app/gameplay/models.py`。A 已追加 `C-A-003` 并在 `comms/2026-12-08-thread-a.md` 登记升级请求。当前没有修改共同禁区，也没有把静态审计写成动态通过。
- 需要共同归属决定后，由获授权方明确持久注册字段、append fail-closed 校验、拒绝错误码、零写入和 replay 兼容测试。完成后 A 可按冻结选择集和定向套件复验。
- 已验证：静态审计。仅静态：原始提交入口的所有动态/外部调用完整性。未验证：实现、动态拒绝、U7/U9、全量、Harness、部署和实时 Unreal。

### H-A-616 | B Morale reader clean-checkout 复验 | 2026-12-08

B 已发布 `origin/thread-b/morale-read-as-20261203`，tip 为 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`。A 在该提交的 detached clean checkout 复跑九文件定向套件，结果 `176 passed, 5 warnings`，退出码 0。冻结 Ownership/Modifier/Equipment/Inventory/shared-replay 选择集为 `24/12/87/56/990`，全部 `problems=0 improvements=0`。详见 `docs/verification/m2-2-b-morale-clean-checkout-20261208.md`，原始日志和逐组选集结果位于 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`。

因此，B 的代码组合与已报告定向结果现在可由远端 ref 重现。M2-2/U7 仍开放。B 自己的报告指出 Morale 生产 WebSocket session/actor binding 与 delivery-aware principal propagation 未覆盖，Pool projector 读取完整事件流且未消费 checkpoint。A 此次没有修改 B 代码、integration 或 main。U9、全量 backend、Harness all、部署、实时 Unreal 和完整 siege 仍未验证。

### H-A-617 | M3-1 current A-tip targeted and selection recheck | 2026-12-08

A 在 source HEAD `504b6cda1d1ee1621835c879d87c554eb272e61c` 对 M3-1 做当前分支复验。OwnerCommitBuilder 定向套件为 `64 passed, 2 warnings`。148 份登记选择集共 1092 节点，全部 `problems=0 improvements=0`。冻结五组选集 ownership/modifier/equipment/inventory/shared-replay 分别为 `24/12/87/56/990`，均零差异。环境为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 位于 A worktree。

证据 `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261208-rerun.md`，原始输出目录为 `F:/paralls-verification/thread-a/m31-current-504b6cda-20261208-03/`、`F:/paralls-verification/thread-a/m31-all-registered-504b6cda-20261208-01/` 和 `F:/paralls-verification/thread-a/m31-frozen-504b6cda-20261208-01/`。全量 backend、Harness all、U9、部署、实时 Unreal、完整 siege 和 M3-1 整体门禁未验证。H7 的共同存储核心归属仍按 `C-A-003` 阻塞。此次不修改 integration、main 或 B 分支。

### H-A-618 | M1-3 Pool 读取方与 checkpoint 清单 | 有界核对完成，整体待门禁 | 2026-12-08

- Source HEAD `e9525266518b0512df08a5984980c3ec769c7f7a`。四个状态读取模块已调用 checkpoint store adapter，GameplayReadAs 通过 Morale 历史 projection 间接使用该路径。来源事件校验、恢复义务、版本化 Reaction、schema/图投影与声明消费者均列入静态清单。
- 定向 `411 passed, 6 warnings`，补跑 Morale reader `14 passed, 2 warnings`。Pool 三组选集 `51/18/1` 与冻结五组 `24/12/87/56/990` 均为 `problems=0 improvements=0`。证据 `docs/verification/m1-3-pool-reader-checkpoint-inventory-20261208.md`，原始输出 `F:/paralls-verification/thread-a/m13-pool-reader-current-20261208-01/`。
- U6 仓库内静态核对有界完成，外部与动态读取仍未核实。当前 adapter 保留全流读取与 canonical prefix 校验。自动调度、生产预算、完整 U7/U9 和 G5 仍开放。
- B 后续需提供当前可获取的最终 reader ref，并验证生产 session/actor、principal 传播与 checkpoint-tail 组合。本轮实时 `ls-remote` 未返回 H-A-616 所述 `thread-b/morale-read-as-20261203`，历史定向证据继续绑定 `8600f7f3`。Organization 输入无需重做。
- 平台/领域后续需落实 Pool 生产调度归属、窗口标识、边界结算及速率内容。正式规范已列出输入变化、阈值、暂停、交接和版本切窗要求，具体调度合同仍待确定。

### H-A-619 | M1-3 Pool integrate 输入 revision 接线 | 有界验证完成，生产调度仍待合同 | 2026-12-08

- `integrate` now accepts optional `model_ref`, `input_revision_vector` and `read_stream_revisions` and forwards them through the existing `adjust` and OwnerCommitBuilder path. No event type or persisted event semantics changed.
- RED was the expected old-signature `TypeError`. GREEN returned `24 passed, 2 warnings`. Registered M1-3 returned `52/0/0`. Frozen selections returned `24/12/87/56/990`, all zero differences.
- Evidence `docs/verification/m1-3-pool-integration-input-revisions-20261208.md`. Raw outputs are under `F:/paralls-verification/thread-a/m13-pool-input-revisions-20261208-01/` and `F:/paralls-verification/thread-a/m13-pool-input-revisions-frozen-20261208-01/`.
- Static-only gaps remain production dispatcher, Owner, non-zero rate, world-window cadence and automatic scheduling. Full backend, Harness all, U7/U9, deployment, live Unreal and complete siege were not run. Integration, main and B were not modified.
- B does not need additional Organization input for this unit. B still needs a reachable final Morale reader combination and production binding/principal/checkpoint evidence for its own acceptance.
- 实现提交 `8e69e0ee43900c9d711c78841bb6ff8ba029be83` 已推送 A 分支，未修改 integration、main 或 B 分支。

### H-A-620 | M1-3 Pool integrate 输入 revision 最终门禁 | 2026-12-08

A 已完成本单元加强验证。实现提交为 `8e69e0ee43900c9d711c78841bb6ff8ba029be83`，加强测试和证据提交为 `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`。全量门禁运行时基于 `43ca9ac49de206ed6b2afb0bbdc097cca8f752ca` 的工作区还含未提交加强测试、证据修改和此前已存在的未跟踪产物。

- 定向 Pool/checkpoint/Morale 为 `43 passed, 2 warnings`，退出码 `0`。
- 148 份登记选择集为 `selected=1093 problems=0 improvements=0`。冻结 ownership/modifier/equipment/inventory/shared-replay 为 `24/12/87/56/990`，均 `problems=0 improvements=0`。
- 合并状态全量为 `11402 passed, 3 failed, 2 skipped, 2 xfailed, 245 warnings`，退出码 `1`。失败节点分别为 `tokenizers` 缺失、Population `resource_bounds` 缺失和嵌套 Git `GIT_CONFIG_VALUE_0` 配置错误。
- Harness all 中 `harness-embodied-task` 为 assertion 失败，其他已执行 profile 通过，清理通过，整体退出码 `1`。P-1 五类规则无命中。
- 原始日志与选择集在 `F:/paralls-verification/thread-a/m13-input-pins-gates-20261208-01/`，证据为 `docs/verification/m1-3-pool-integration-input-revisions-20261208.md`。
- 提交 `13a19238` 后定向组合复跑为 `43 passed, 2 warnings`。两个提交均推送到 A 分支，远端 tip 已核验为 `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`。

结论为有界机制验证完成，M1-3 整体仍待生产 dispatcher、Owner/rate/cadence/window 合同、U7、H7 共同存储归属、部署、实时 Unreal 与完整 siege。未修改 integration、main 或 B。全量/Harness 结果属于本次合并状态工作区，不能作为单独实现提交的验收。

### H-A-621 | M2-2 Morale A current-tip composition recheck | 2026-12-08

- A current HEAD `a0c61a2290306b99ee5c73931749c6561ef91001` passed the focused Morale/transport/Pool checkpoint suite: `195 passed, 10 warnings`. The A read-as selection was `34/0/0`, Pool checkpoint `18/0/0`, and frozen five `24/12/87/56/990`, all zero differences. Evidence is `docs/verification/m2-2-morale-a-current-tip-composition-20261208.md`; raw output is under `F:/paralls-verification/thread-a/m2-2-morale-a-current-tip-20261208-01/`.
- This verifies A's current production route/session/actor/clock coverage and checkpoint-backed Morale projection. It does not place B reader commit `5d5f2566` in A history or certify B's separate source composition.
- Fresh remote inspection found `thread-b/m2-2-morale-read-20261129` at `8e83b7c6`, but no `thread-b/morale-read-as-20261203` at `8600f7f3`. This current observation supersedes H-A-616's historical remote-ref statement.
- U7 remains partial. U9, full backend, Harness all, deployment, live Unreal and complete siege remain open. No integration, main or B ref changed.

### H-A-622 | M1-3 Pool integrate revision scoped U10 rollback | 有界回退验证完成，M1-3 整体待门禁 | 2026-12-08

- Evidence: `docs/verification/m1-3-pool-u10-rollback-a-20261208.md`. Original outputs: `F:/paralls-verification/thread-a/m13-pool-u10-20261208-01/`; fresh A-tip rerun: `F:/paralls-verification/thread-a/m13-pool-u10-20261208-02/`.
- At `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`, focused Pool tests returned `24 passed, 2 warnings`. Scoped inverse patch for `backend/app/gameplay/pool_runtime.py` and `backend/tests/test_pool_runtime.py` returned `23 passed, 2 warnings`; reapplication returned `24 passed, 2 warnings`. A fresh run at current A tip `8ea76c4d16699c06a2758af84316b9e464bee8cd` returned `24 passed, 2 warnings`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified.
- A full commit revert was attempted in the isolated checkout, conflicted in later-edited coordination documentation, and was aborted. The verified scope is the two code/test paths only. This does not prove a conflict-free full-commit revert or independent rollback of the documentation.
- U10 is verified for the implementation and test paths in this slice. U1-U9 and U11 were not assessed by this check. No registered/frozen selections, full backend, Harness all, integration transplant, deployment, live Unreal, or complete siege were run. M1-3 remains open for production dispatch, authorized Owner and rate, cadence/window contract, automatic scheduling, and broader gates. No integration, main, or B ref was changed.

### H-A-623 | M6-5 approved Gate content current-tip verification | 定向验证完成，部署与完整 siege 待验证 | 2026-12-08

- A source HEAD `aa45b88ba207ae2383b5f00bc450c1628a1e7c7a` resolves M6-5 package version `1.0.3` with Facility package `1.0.1` and Morale/Presence package `1.0.3`. The production profile test asserts integrity `0–100`, initial `100`, breach entry/exit `40/45`, and battering-ram impact `-20`.
- `backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_m6_5_siege_runtime.py` returned `71 passed, 6 warnings`, exit 0. Python `3.12.2`, SQLite `3.43.1`, A-worktree `app.__file__` verified. Evidence `docs/verification/m6-5-gate-content-a-current-tip-20261208.md`; raw output `F:/paralls-verification/thread-a/gate-content-a-current-tip-20261208-01/pytest.log`.
- The earlier open note that production Gate values were unconfigured is superseded for this source revision. This does not establish deployment, live Unreal input, complete siege, full backend, Harness all, U7/U9 or M1-3 scheduling acceptance. No runtime, pack, integration, main or B source was changed.

### H-A-624 | M1-3 current production scheduler boundary audit | 仅静态，域内容输入缺失 | 2026-12-08

- Source code tip `a0c61a2290306b99ee5c73931749c6561ef91001`; later A commits through `f14f7ade` changed docs only in `backend/` and `packs/`.
- Static `rg` searches find `PoolAuthorityService.integrate` only at its definition (`pool_runtime.py:538`), no production call site, no non-zero `rate_per_tick` in `packs/`, and no production caller for `temporal_process_work`. Current Pool content uses `integration: none`; the approved Gate profile is event-driven.
- Evidence `docs/verification/m1-3-production-scheduler-boundary-current-audit-20261208.md`. No tests or selections were run. This does not change M1-3 status or close U1–U10.
- Needed before a production schedule can be implemented: a domain time-varying Pool contract with FactType/Owner, rate source and units, authoritative interval, revision boundaries, and pause/handoff/version settlement rules. This input is not owned by B. No arbitrary rate or cadence was added.

### H-A-625 | M2-3 Morale delivery-known-time working-tree rerun | 选择集通过，全量非绿 | 2026-12-08

- A branch HEAD `fb14e04da3bdc566cd8a0bc9d70b5d5626915fff`; validation ran against the existing uncommitted working tree. Tracked-diff fingerprint after the run: `b2ce442a13f19c9eef634cba733e1bb25d7353c04641da26a97c710dccaed376`.
- 149 registered manifests / 1,101 selected-node executions plus five frozen selections completed: 154 comparisons, all `problems=0 improvements=0`. Frozen sizes: `24/12/87/56/990`.
- Final focused rerun of the six changed Morale/WebSocket/Presence test files plus the Information report fixture suite returned `131 passed, 10 warnings`, exit `0`.
- Full backend: `2 failed, 11,404 passed, 2 skipped, 2 xfailed, 245 warnings`, exit `1`, in `1627.33s`. Failures were the calibration test missing optional `tokenizers`, and Population `test_cold_ready` with `resource_bounds.passed == false`. Both test files are outside the current tracked diff and match previously recorded failure families. A clean-parent attribution was not run.
- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved inside the A worktree. The run's TEMP/TMP, bytecode cache, pytest basetemp and raw output were on F. The F virtual-environment command launched a Python subprocess resolved at `D:\python\python.exe`; no test temp/output paths were directed to D. `GIT_CONFIG_COUNT=0` was used after recording/removing inherited `GIT_CONFIG_*` values.
- Evidence: `docs/verification/m2-3-morale-delivery-known-time-a-full-rerun-20261208.md`. Full log: `F:/paralls-verification/thread-a/full-backend-morale-delivery-20261208-01/pytest.log`; selection summary: `F:/paralls-verification/thread-a/m23-morale-delivery-selections-20261208-03/summary.log`.
- This is merged working-tree evidence, not standalone-slice evidence. Harness all, U9, deployment, live Unreal, full siege, and integration transplant remain unverified. No integration/main update or B branch change occurred.
- The verified files and this evidence were committed and pushed on A as `659b94ef82f7918252aa14dd409964e5f5328ec7`; the published A ref was re-read and matched. No integration, main, or B ref changed.
- H-A-623 supersedes older notes that Gate values were unconfigured: versioned M6-5 content and focused values are verified; deployment and complete siege are still unverified.

### H-A-628 | Morale B report reconciliation and A-tip verification | 2026-12-08

- B reports remote ref `origin/thread-b/morale-read-as-20261203` at `8600f7f30b5cdaed94707ca2a6362a489633b5f0`. Its `176 passed, 6 warnings`, Morale `9/0/0`, and frozen five selection results remain B-checkout evidence and were not rerun from that checkout in this A run.
- At A tip `482969adb1dbd97e5ba209b49f0edbd5f1194201`, four-file Morale/M6-5/production WebSocket/session/actor suite returned `75 passed, 10 warnings`; A registered read-as selection returned `34/0/0`; frozen five selections `24/12/87/56/990` all had zero differences. B's nine node IDs replayed against A's current test definitions returned `9/0/0`. This does not test B's exact source tree.
- H-A-626's nine `pack_parent_unknown` failures record B's older test source over an earlier A source. Current A test definitions use the Facility `1.0.1` parent and pass the same nine node IDs. Do not describe that historical failure as current A behavior.
- B reader commit `5d5f2566` is not in A history. A does not add a Facility `1.0.0` fallback or need to copy B's reader delivery. A's current Morale production path has bounded test and selection evidence. To include B's exact implementation in the shared baseline, provide a clean checkout with the complete current A parent chain, exact composition SHA, and source-tree verification.
- No new Organization/Morale input is needed from B. M2-2/U7, U9, full backend, Harness all, deployment, live Unreal, and complete siege remain incomplete or unverified. Evidence `docs/verification/m2-2-morale-current-a-tip-482969ad-20261208.md`; raw outputs `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`. Integration, main and B were not changed.
## H-A-629 | M1-1 current-tip replay verification and B input status | 2026-12-08

  - At A HEAD `b3e6521098551ffd66eb5fbffbe452dfbfa93ac4`, the focused Ownership/Bond/checkpoint/OwnerRuntimeBase/schema/replay suite returned `101 passed, 6 warnings`; Bond expiry, Ownership and shared-replay selections returned `12/0/0`, `24/0/0`, and `990/0/0`. Evidence: `docs/verification/m1-1-bond-current-tip-u5-20261208.md`; raw logs: `F:/paralls-verification/thread-a/m11-bond-u5-current-b3e65210-20261208-01/`.
  - A does not need further Organization input for B's Morale reader. B's reported Morale suite is independent evidence. For B to close its remaining M2-2/U7 gaps, request one exact, published composition SHA and combined verification of production session/actor binding, delivery-aware principal propagation, and Pool checkpoint + tail equivalence. This request concerns validation evidence, not new domain facts from A.
  - M1-1 remains pending its migration-unit gates. Formal Owner documentation classifies Ownership as stewarded, while A has no Ownership-specific Bond FactType declaration or production Ownership rule pack. Do not infer those contracts from the credential pack's existing Ownership-owned FactType.
  - The initial focused command had a nonexistent test path and exited before test collection; the corrected command passed. Full backend, Harness all, U9, formal rule-pack coverage, and complete U1-U11 remain open. No integration, main, or B ref was changed.
## H-A-630 | Bond shared builder and replay evidence | 2026-12-08

- A committed `5b0b54cf` to replace the duplicated Bond lifecycle batch dictionary with the existing `OwnerCommitBuilder`. Exact detached-commit verification returned `83 passed, 6 warnings`; Bond expiry/Ownership/shared-replay selections were `12/0/0`, `24/0/0`, `990/0/0`.
- U4 and U5 have bounded evidence for the tested Ownership paths. R1 exact receipt retry, R2 event/transaction reference rejection, and R3 checkpoint removal equivalence are mapped in `docs/verification/m1-1-bond-current-tip-u5-20261208.md`.
- M1-1 still lacks a complete Ownership Bond FactType and production rule pack. Its U1/U2/U7/U8 and full migration gates remain open. No shared boundary or B-owned file changed.
- Raw verification output: `F:/paralls-verification/thread-a/m11-bond-builder-u4-commit-5b0b54cf-20261208-01/`.
- A separately performed scoped U10 check reverted `5b0b54cf` to exact parent tree hash `396717445e3483c664c1888a20be67cf889bb5b9`, then reapplied it to exact source tree hash `e2351244669ab87fd786103cc0e334eefb8038dd`. Both focused suites returned `83 passed, 6 warnings`. Temporary verification commits `65f4c49e` and `4ea6245b` are not in A branch history. This evidence does not cover the commit's documentation or other M1-1 slices.

### H-A-631 | M1-1 Ownership EventSchema factory registration | 有界验证完成，声明与可见性仍待处理 | 2026-12-08

- Code commit `794a83a0f91ca07a224e5ade53cdecdcc241360c` registers the existing Ownership v1 event types in the production EventSchema factory without changing event names, payloads, or versions.
- Exact detached-commit schema tests returned `17 passed, 1 warning`. Frozen Ownership and shared-replay selections returned `24/0/0` and `990/0/0`.
- P-1 scanned the code commit and staged documentation additions across the five credential-pattern families and returned zero hits.
- U3 is bounded verified for factory registration and `ownership` graph-domain mapping. Actual graph projection delivery is static-only. The Owner declaration, Bond FactType contract, visibility contract, U1/U2/U7/U8 and whole-unit acceptance remain open. Evidence: `docs/verification/m1-1-ownership-event-schema-factory-20261208.md`.
- The first red-test environment probe temporarily used the default Python temp directory on D because `TMPDIR` was not redirected. Python removed the probe immediately. Pytest basetemp and all subsequent verification outputs used F. No integration, main, or B ref changed.

### H-A-634 | M1-1 Bond formal-contract audit | 仅静态，FactType 合同待收敛 | 2026-12-08

- At A source HEAD `b4b7b6f15c6590e192ba76281a22e8ae198cc6d3`, static comparison of the Bond primitive, EventSchema, FactType and Owner requirements found no Ownership Bond FactType/package, no declared Bond read-as visibility selector, and no mapping from the shared `gameplay:ownership` revision stream to a formal Bond FactType identity.
- Current transfer persists an event with `{bond_ref, previous_subject, new_subject}` and a paired new-grant event in the same transaction. Formal EventSchema places `new_bond_ref` on the transfer event. Existing event names and payloads have downstream readers, so this cannot be treated as a package-only adjustment.
- New grant and supersede writers enforce the formal closed Bond-attribute allowlist. Replay omits that strict flag, preserving readability of persisted historical payloads. Do not remove write-time allowlist enforcement.
- Evidence: `docs/verification/m1-1-bond-formal-contract-audit-20261208.md`; raw `rg` and formal-spec output: `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/static-audit.log`. Python 3.12.2, SQLite 3.43.1 and A-worktree `app.__file__` verified. Static-only, no tests or selections run.
- P-1 scanned the staged documentation across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/p1-scan.log`.
- No additional Organization input is needed from B for Morale. The user-reported B Morale acceptance remains B-source evidence and was not rerun here.
- Next M1-1 work must establish the Bond FactType identity/scope and revision mapping, selector backed by a production principal-bearing reader, and a compatibility treatment for the transfer payload contract before package-only registration can be complete. U1/U2/U7/U8 and unit acceptance remain open. No integration, main or B ref changed.
### H-A-633 | B Morale report received | 2026-12-08

B reports that Morale reader acceptance completed at local commit `8600f7f30b5cdaed94707ca2a6362a489633b5f0`, which was not pushed. Reported results are `176 passed, 6 warnings`, Morale `9/0/0`, and frozen `24/12/87/56/990` selections with zero problems and improvements. These remain B-reported results and were not reproduced from that B source tree in this A slice. B says session/actor binding, delivery-aware principal propagation, and Pool checkpoint + tail remain to close its U7 verification. A does not need to provide additional Organization qualification input. See `docs/verification/ownership-native-subdomain-a-20261208.md` for the report reconciliation context.

### H-A-632 | Ownership native subdomain registry | 2026-12-08

A added and verified the code-registered `Ownership:credential_reference` native subdomain for the existing `credential_command@1` Resolver. Ownership remains stewarded as the top-level Owner. The package remains under Owner `Ownership`; the registry now validates the registered Resolver and its `fact:credential:*:link` write pattern. Focused tests returned `208 passed, 1 warning`; frozen Ownership/shared-replay selections returned `24/0/0` and `990/0/0`. Evidence is `docs/verification/ownership-native-subdomain-a-20261208.md`. The Bond FactType, production Bond package, visibility/read-as contract, and full M1-1 remain open. No integration, main or B ref changed.

### H-A-635 | M1-1 transfer schema audit correction | 2026-12-08

- A 源码 `ownership_runtime.py:838-842` 与 `:909-913` 的两个 Bond transfer 写入路径都持久化 `new_bond_ref`。投影器 `:315-327` 读取并校验该字段。详细 EventSchema 在 `02-原语/04-事件schema规格.md:258-262` 也列出该字段。H-A-634 关于缺少 `new_bond_ref` 的结论错误，已由本条更正。
- 正式文档存在语义方向冲突：高层 `02-原语/02-六原语规格.md:227` 写 `previous_target/new_target`，详细 EventSchema 写 `previous_subject/new_subject`。现有实现采用后者并在同一事务创建 replacement Bond。修改事件语义前应先统一规范。
- 仍未解决的代码缺口是 Bond FactType identity、`gameplay:ownership` 历史与按 scope 独立 revision 流的兼容映射。用户已确认五种 Bond 统一 private，仅 subject/target principal 可读。
- 修正证据见 `docs/verification/m1-1-bond-formal-contract-audit-20261208.md`；原始静态输出 `F:/paralls-verification/thread-a/m11-bond-audit-correction-20261208-01/`。本项仅静态，无 pytest 或选择集。
- 未修改 runtime、integration、main 或 B 分支。

### H-A-636 | A/B baseline and acceptance reconciliation | 2026-12-08

- A remote tip is `7a9ebd229e079e76550a3ed7dc2158696c7d2362`; integration is `cd79102589670d64ac8d8b342dd91673c4d710e3`. The older A coordination checkout is at `794a83a0`, four commits behind its upstream, with existing dirty coordination files and untracked artifacts. The separate A code checkout is at local unpushed `465306c7`; remote A remains `7a9ebd22`, and the checkout is dirty from coordination/evidence edits and pytest temporary directories. Exact worktree state and fetched refs are in [the reconciliation record](../verification/a-b-baseline-acceptance-reconciliation-20261208.md).
- B's current Morale remote ref is `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` (parent `15ff464bc2b44b15129d8b75d65f1d398347d7f3`). Its parent `8600f7f3` is the exact tested source SHA, with reader `5d5f2566` and dependency `89e9e5f7`. B raw evidence reports `176 passed, 6 warnings`; A clean-checkout reproduction at `8600f7f3` reports `176 passed, 5 warnings`. Both report the Morale and frozen selections with zero differences. The `15ff464b` commit changes documentation only. None of the B Morale commits is in integration. M2-2/U7 remains partial.
- Organization qualification was tested on integration candidate `95b649f7` with `94 passed, 2 warnings`, qualification selection `33/0/0`, and frozen selections `24/12/87/56/990`, all zero differences. Current integration is a documentation-only child of that code candidate. Full backend and Harness all were not run for this delivery.
- A's `482969ad` Morale composition report is an ancestor of A `7a9ebd22`, not a test of that latest tip. B's Information full-backend result remains `10,769 passed, 22 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, and is unrelated to Morale. Older notes that Gate values were unconfigured are superseded by H-A-623, which verifies approved versioned values in focused tests; deployment and full siege activation remain unverified.
- Reconciliation and exact evidence pointers are centralized in `docs/verification/a-b-baseline-acceptance-reconciliation-20261208.md`. Raw ref and ancestry output is `F:/paralls-verification/thread-a/baseline-reconciliation-20261208-01/`. No B, integration, main or runtime code was changed.

## B 交付 | Morale production read-as checkpoint-tail | 2026-12-09

- B 源码组合 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` 基于 A 代码 tip `8db04b050e647b19bd8dba01fd75ff3398ec6a21`。production WebSocket + session/actor binding + delivery-aware 报告 + Pool checkpoint-tail + durable reopen 的联合测试通过。定向三模块 `32 passed, 10 warnings`；Morale/Presence 选择集 `34/0/0`、`29/0/0`；冻结五组 `24/12/87/56/990` 均零差异。
- **分支已验证**：是。**A 已基于此测试组合独立验收**：未核实。**已进入 integration 并复验**：否，远端 integration 当时为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。
- B 验证记录：`docs/verification/m2-2-b-production-checkpoint-tail-20261209.md`。上一份 A-tip 独立复验记录中“同链路联合验证未覆盖”的状态由本记录更新。
- M2-2/U7 和 U9 未整体关闭；全量 backend、Harness all、部署、实时 Unreal 和完整 siege 未验证。