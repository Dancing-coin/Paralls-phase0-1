# Architecture v2 六原语当前 A 工作区覆盖

## 基线与验证范围

- A 分支 HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。本记录中的 Machine 实现和测试仍是未提交工作区改动。
- 正式依据只读核对了文档仓库的 `docs/architecture-v2/02-原语/02-六原语规格.md`、`02-原语/04-事件schema规格.md`，以及 `docs/superpowers/specs/2026-11-22-architecture-v2-migration-spec.md`、`docs/superpowers/plans/2026-11-22-architecture-v2-migration.md`。迁移计划于 2026-12-10 增列 M1-6 Machine，并要求通用 Machine 与 LifeState/Gate 域实现分别验收。
- Python `3.12.2`；`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。所有本轮 pytest 临时目录和原始输出均位于 F 盘。
- Machine 合同测试先在当前 A 基线上运行。缺少运行时模块的第一次收集失败记于 `F:/paralls-verification/thread-a/machine-generic-tdd-20261210-01/pytest-red.log`。排除该新模块导入后的 RED 运行发现 13 个预期失败、192 项通过，原始结果在 `pytest-red-contract.log`。实现后四文件定向套件为 `213 passed, 1 warning`，原始结果在 `pytest-green.log`。
- 新登记的 `m1-6-machine` 选择集为 `selected=23 problems=0 improvements=0`。包含六原语既有路径和 Machine 新机制的组合定向套件为 `472 passed, 5 warnings`，退出码 0。原始输出为 `F:/paralls-verification/thread-a/six-primitives-current-a-20261210-01/pytest.log`。
- 合入 Contract R2 工作区差异后复跑 Machine runtime 与 EventSchema registry 两个测试文件，`26 passed, 2 warnings`，退出码 0。原始输出为 `F:/paralls-verification/thread-a/contract-r2-selective-a-integration-20261210-01/machine-focused.log`。
- 本轮未运行全量 backend 或 Harness all。没有测试 Machine 通用事件的生产持久写入、自动 revision 触发、checkpoint 重建或跨域组合。

## 六原语状态

| 原语 | 状态和 A 侧已验证范围 | 仍需输入或未覆盖 | 现有证据 |
|---|---|---|---|
| Machine 通用原语 | **工作区定向与选择集已验证，v2 EventSchema 接线有界验证**。`rule_pack_validator` 校验状态集合、终态、合法转移和显式终态重入。`evaluate_machine_transition` 接收已判定的三值条件，生成 transitioned、pending、locked 或 unchanged 决策草案；通用 transitioned 输出 schema version 2，Facility v1 注册保留。 | 未实现通用持久 writer、replay/checkpoint 消费或条件 revision 变化自动重评。领域 Owner 需提供 FactType、事实流、condition ref/version、输入 FactType/revision vector、authoritative tick 与写入 principal；世界时钟方需提供 revision-change 触发合同。LifeState 与 Gate 的域规则不替代这些通用验收。Machine v1 冲突的裁定和剩余 replay 证明见下文。 | 本记录、本轮 Machine v2 focused log、`selection/m1-6-machine.json` 及原始选择集输出。Gate 域值与事件路径另见 [Gate 内容复验](m6-5-gate-content-a-current-tip-20261208.md)。 |
| Pool | **机制有界验证**。Pool 有界值、预留/消费、threshold hysteresis、event time、输入 revision pins 和 checkpoint/tail 消费已有测试。 | 生产 rate、单位、时间基准、模型版本和输入 source revision 由具体域 Owner 给出；世界时钟/调度方给出 authoritative tick、cadence、窗口 identity、追赶策略及输入 revision、阈值、pause、handoff、版本切换时的结算边界。没有依据时继续保持 `integration: none`，不猜 rate。 | [Pool 当前 tip](m1-3-pool-current-tip-20261208.md)、[revision 接线](m1-3-pool-integration-input-revisions-20261208.md)、[scheduler 边界审计](m1-3-production-scheduler-boundary-current-audit-20261208.md)。 |
| Holdings | **原语自身有界验证**。数量守恒、reservation、transfer、split/merge、capacity、replay 和旧事件读取有测试。数量归 Holdings，质量变化归 Pool；历史 `quality` 字段继续可读。首批生产范围已裁定为无跨 tick 在途的原子转移，范围内 `in_transit=0`。 | `inventory_runtime.py` 是共同边界。本线可继续维护 Holdings 自身 runtime、FactType 和固定向量，不改共享 Inventory 写路径。Inventory 域 Owner 和合并执行者需确定 item/container identity、数量单位、reservation/在途来源切换、质量 Pool FactType/source revisions，以及双域写入原子边界。真实运输区间需单独版本化，不纳入首批。 | [Holdings 当前组合](m1-2-holdings-unified-a-20261210.md)、[Holdings 历史 tip](m1-2-holdings-current-tip-20261202-5d1b9095.md)、`selection/m1-2-holdings.json`。 |
| Process | **机制有界验证**。生命周期 projector、scheduled tick identity、catch-up 不合并 tick、interrupted/terminal suppression、checkpoint/tail 路径有测试。已接受的归属是启动 Process 的领域 Owner 在其自己的流持久化 Process 事件。 | 世界时钟/调度方需给 scheduler dispatch、authoritative tick namespace、backlog/catch-up 与 pause/resume/handoff 语义。领域 Owner 需给 exit-condition ref/version、读取 revision vector 和 terminal effect。Pool Owner 需给 settlement request/receipt 字段、单位和 `process_id + scheduled_world_tick` 幂等合同。Process 不直接改 Pool 数值。 | [Process 当前 tip](m1-5-current-a-tip-20261208.md)、[Process tick 与结算审计](m1-5-process-contract-audit-current-tip-20261201.md)、[Process checkpoint](m1-5-process-checkpoint-20261202.md)。 |
| Place | **静态合同核对，部分域路径验证**。Gate passability 有基于证据的确认和 unknown 路径；raw actor-zone 输入当前只更新 L1 snapshot，不能证明持久 actor movement history。 | Presence/Movement Owner 需提供 occupancy/departure/arrival/reroute/intercept 的事件名、stream、effective tick、source revision、occupancy CAS 和 path revision/history；空间注册表方需给 place/zone identity 与 authority。移动提交点须明确 departure 与 arrival 是否分步持久化。没有可信通行性事实时保持 unknown。不得将 Gate Presence 判定提升为通用 Place 权威。 | [Place 合同审计](m1-4-place-contract-audit-20261127.md)、[Presence 当前 tip](m2-2-presence-current-a-tip-20261208.md)、[Gate 内容复验](m6-5-gate-content-a-current-tip-20261208.md)。 |
| Bond | **生命周期、服务读取及共同 WebSocket handler 有界验证进行中**。保留详细 EventSchema 与已持久事件解释。`bond.transferred` 记录 `bond_ref`、`previous_subject`、`new_subject`、`new_bond_ref`，旧契结束、新契引用；target 保持不变。 | 正式六原语摘要 §四已补齐新契引用和 target 保持不变的解释，与详细 EventSchema §4.4 一致。负责人已授权 A 修改共同 `main.py`，新增 route 复用 session binding 和 authoritative clock；仍需验证生产 WebSocket endpoint、U7 与整体迁移门禁。 | [Bond 当前组合](m1-1-bond-unified-a-composition-20261210.md)、[Bond 历史回放证据](m1-1-bond-current-tip-u5-20261208.md)、[共享 builder 与回退证据](../v2-coordination/handoff.md#h-a-630)。 |

## 接续队列与责任

1. M1-6 当前仅完成声明验证、纯 transition decision 草案和 EventSchema/图发现接线。下一步需要把 condition evaluator、持久 writer/replay 与 revision-triggered reevaluation 接入明确的领域 Owner 流。没有已登记 Owner 和权威条件输入时，不创建新 Owner，也不写通用事实。
2. M1-2 在 `inventory_runtime.py` 之外继续保持可独立；共享写路径由 Inventory 领域负责人和项目负责人明确边界后再接线。
3. M1-3 与 M1-5 共用权威 tick/调度输入，但 Pool rate 和 Process exit/settlement 仍由各事实域提供。两项不得从 Gate 示例值推导。
4. M1-4 等待 Presence/Movement 和空间注册表输入。当前缺失不阻止 A 继续完成其余原语的独立机制验收。
5. M1-1 继续沿用详细 Bond EventSchema。此前登记的 transfer 摘要差异已由正式文档澄清，下一项为生产读取入口的共同边界裁定及迁移验收。

## 状态边界

- 本轮 A 工作区代码已验证，不等于有提交、已推送或已进入 integration。
- 组合定向测试不等于全量回归、Harness、M1 单元 DoD 或 Architecture v2 完成。
- 旧 board/handoff 数字保持历史观测；当前有效六原语状态以 A board 的 2026-12-10 统一快照和本记录为准。

## A 主工作区接续后的定向复验

Machine、Holdings、Pool、Process、Bond lifecycle 与 Place passability 的六个 runtime 测试文件合计 `156 passed, 2 warnings`，退出 0。Place 本次只计 passability。复验使用 Python 3.12.2 与 A 主工作区 import。原始结果见 [primitives.log](/F:/paralls-verification/thread-a/a-unified-remaining-intake-20261210-01/primitives.log)，同一组合的五组冻结比较见 [接续证据](a-unified-b-delivery-intake-20261210.md#选择集与文档检查)。

## 2026-12-10 Holdings 持久重开续验

新增 `backend/tests/test_holdings_durable_reopen.py` 覆盖 SQLite 持久重开后精确幂等重放。当前 A 混合工作区中，Holdings runtime、FactType 与 durable reopen 定向测试为 `25 passed, 2 warnings`，M1-2 选择集为 `selected=25 problems=0 improvements=0`。Python `3.12.2`、SQLite `3.43.1` 与 `app.__file__` 均核验指向 A 工作区；原始输出见 `F:/paralls-verification/thread-a/a-m12-unified-durable-20261210-02/`。这项证据不代表单个提交或 integration。

同一合同核对确认六原语 H1 的 `in_transit` 与 H2 的原子转移要求尚无一致的持久化生命周期定义。详细 Holdings EventSchema 只定义原子 `holdings.transferred`，当前 projector 没有 `in_transit`。建议把首批生产切换限制为无跨 tick 在途的原子转移。若领域需要在途区间，负责人须先裁定版本化生命周期事件、Owner、时间、来源 revision、数量单位、持有方和幂等字段。裁定前不改变事件语义。

## 2026-12-10 当前 A 工作区复验

- 复验命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-six-primitives-recheck-20261210-01\pytest-temp backend/tests/test_machine_runtime.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_process_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_place_passability_runtime.py`。
- 结果：`156 passed, 2 warnings in 3.72s`，退出码 `0`。Python `3.12.2`，SQLite `3.43.1`；`app.__file__` 指向当前 A worktree 的 `backend/app/__init__.py`。`PYTHONPATH` 指向当前 A worktree 的 `backend`。`TEMP`、`TMP` 与 pytest basetemp 均在 F 盘。
- 原始输出：`F:/paralls-verification/thread-a/a-six-primitives-recheck-20261210-01/pytest.log`、`python-version.log`、`environment.log`、`exit.txt`。本次只复验上述六个 runtime 测试文件，不代表全量 backend、Harness、生产 Gateway、Machine 持久 writer 或 M1 单元 DoD 已通过。

## 2026-12-10 接续复核：当前工作区与可独立推进范围

### 新鲜验证范围

- A 当前本地 HEAD 仍为 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`，分支为 `thread-a/ownership-bond-followup-20261121`。本轮保留了既有 tracked 与 untracked 改动，没有创建提交或移动分支指针。
- Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH` 指向当前 A `backend`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。`TEMP`、`TMP`、`TMPDIR`、pytest basetemp 与原始输出均位于 F 盘。
- 六个 runtime 测试文件的新鲜结果为 `156 passed, 2 warnings`，退出码 `0`。命令与原始输出见 `F:/paralls-verification/thread-a/a-six-primitives-continuation-20261210-01/pytest.log`、`environment.log`、`exit.txt`。
- Holdings runtime 与 FactType registry 的补充定向结果为 `24 passed, 2 warnings`，退出码 `0`。M1-2 Holdings 选择集 `selected=24 problems=0 improvements=0`；M1-6 Machine 选择集 `selected=23 problems=0 improvements=0`。日志与逐组比较输出在同一目录的 `holdings-focused.log`、`m1-2-holdings-selection.log`、`m1-6-machine-selection.log` 及对应子目录。
- 本轮没有运行冻结五组选集、全量 backend 或 Harness all。新结果只覆盖上述测试文件与两个登记选择集。

### 六原语核对与下一步边界

| 原语 | 当前分类 | 当前确认的合同与实现 | 仍需的权威输入、责任方与字段 | 可独立推进项 |
|---|---|---|---|---|
| Machine | 有界已验证；领域实现分开计 | 通用声明校验、true/false/unknown 决策草案、终态重入检查及 pending/locked EventSchema/发现接线通过上述有界验证。LifeState/Gate 的域规则不能代替通用验收。 | 领域 Owner 提供 fact type、Owner 流、condition ref/version、输入 FactType 与 revision vector、写入 principal；世界时钟/调度方给 authoritative tick 和 revision-change 触发合同。 | 可维护声明及纯决策向量。没有 Owner 流和条件输入时，不添加通用持久事实或自动重评写入器。 |
| Pool | 机制有界已验证；生产调度待外部输入 | 已有固定范围/阈值、event time、revision pins、重放和 checkpoint/tail 消费路径。 | 具体领域 Owner 提供 rate 的事实来源、数值、单位/量纲、方向、模型 ref/version、起始生效点及来源 stream/revision。世界时钟/调度方提供 tick namespace、权威 tick、cadence/window identity、迟到与 catch-up 规则。Owner 与调度方共同明确输入 revision 变化、阈值跨越、pause、handoff、resume 和模型版本切换时窗口如何结清及幂等身份。字段或数值缺失时不配置生产 rate，维持 `integration: none`。 | 可继续无 rate 假设的接口/历史兼容测试和 checkpoint 验证。生产积分与自动调度等待上述合同。 |
| Holdings | runtime/选择集有界已验证；生产接线待共同边界 | 数量守恒、可用/预留分区、拆并/转移、容量、旧 v1 读取和质量字段兼容属于 A 自有 Holdings 层；数量归 Holdings，质量变化归 Pool。正式 `reserve` 将 reservation_ref 定为幂等键，当前 runtime 另收独立 idempotency_key，键作用域/旧 receipt 兼容待裁定，见 [Holdings 合同差异](m1-2-holdings-unified-a-20261210.md#2026-12-10-正式-reserve-幂等键与运行时接口差异)。 | Inventory Owner 提供 item/definition/container 到 lot/FactType 的映射、数量单位/规格、reservation 与在途语义、重量/体积/槽位容量和历史切换 revision。Pool 事实 Owner 提供 lot 质量 FactType、单位、source stream/revision。`inventory_runtime.py` 是共同边界，旧 writer 停写、双写原子性和提交边界由 Inventory Owner 与负责人确认。 | 在不触碰 `inventory_runtime.py` 的前提下继续 Holdings runtime、FactType、固定向量和重放测试。前次续核为 24/0/0；之后的 SQLite durable reopen 续验为 25/0/0，见下文。 |
| Process | projector/tick/checkpoint 机制有界验证；生产调度待外部输入 | 已有生命周期投影、每个 scheduled tick 独立 catch-up、终止/中断抑制与 checkpoint/tail 测试。既定归属是启动 Process 的领域 Owner 在自己的流持久化 Process 事件。 | 世界时钟/调度方提供 scheduler dispatch、authoritative tick namespace、到期顺序、backlog/catch-up budget、pause/resume/handoff 与 next-tick 规则。领域 Owner 提供 exit-condition ref/version、输入 revision vector、terminal effect。Pool Owner 提供结算 request/receipt 字段、数量单位、来源 revision 与 `process_id + scheduled_world_tick` 幂等合同。 | 可继续 projector/replay、重复 tick 拒绝和 checkpoint 一致性测试。不得用通用 Process 直接写 Pool 数值。 |
| Place | 合同静态核对；passability 域路径有界验证 | 已有 Gate/Presence 的证据型 passability 与 unknown 路径。它不构成通用占用或移动权威。 | Presence/Movement Owner 提供占用、departure、arrival、reroute、intercept 的事件名、stream、effective tick、source revision、occupancy CAS、path revision/history，以及移动提交点。空间注册表 Owner 提供 place/zone identity 与 authority。任何必要来源缺失时通行性保持 unknown。 | 可继续对现有 passability unknown/拒绝路径做有界验证。没有上述事件合同不实现通用 occupancy/movement writer。 |
| Bond | 生命周期/读取路径有界验证；摘要语义保留审计记录 | 详细 EventSchema 与当前实现按 subject 转移解释：旧契结束，新契由 `new_bond_ref` 指明，target 保持不变。历史审计记录曾指出六原语摘要和事件合同方向不一致；当前正式摘要增加了按详细 schema 的澄清。既存 v1 事件解释不改变。 | 若未来更改语义，需正式规格负责人先定版本化迁移与历史读取策略。Gateway/L5 生产读取仍触及共同 `main.py` 边界，需负责人裁定后执行。 | 继续服务层历史/当事方隔离与回放验证；不改 persisted event name、payload、version 或语义。 |

### A 侧接续顺序

1. M1-2 的 A 自有 Holdings runtime、FactType 与固定选择集可继续独立补齐；生产 Inventory 切换须等共同边界和域输入。
2. M1-6 仅继续无领域写入的通用声明/决策/replay 检查。持久 writer 与 revision 自动重评需要明确 Owner 流和世界时钟输入。
3. M1-3 Pool 与 M1-5 Process 的生产调度共用权威 tick，但 rate、exit condition、结算和边界政策分别由领域 Owner 提供，不从 Gate 演示值推导。
4. M1-4 Place 等待 Presence/Movement 与空间注册表合同。
5. M1-1 Bond 保持详细 EventSchema 事件含义。生产 Gateway/L5 接线等待共同边界裁定。

以上列明静态输入合同，不代表相关输入已交付。任何测试数值都不扩展为 production Gate、rate 或 scheduler 规则。

## Machine transitioned v1 持久合同冲突

**状态：冲突已由负责人裁定，A 工作区实施与 replay 验证进行中。** 当前 A 工作区通用 Machine evaluator 和 Facility Gate 曾共用 v1 事件，但字段名不兼容。通用 transitioned 现在输出 schema version 2，Facility 持续使用 v1。

| 来源 | 证据 | 观察 |
|---|---|---|
| 正式 EventSchema | 文档仓库 `docs/architecture-v2/02-原语/04-事件schema规格.md` §4.2，Machine schema 行 181–187 | `fact_type`、`from_state`、`to_state`、`condition_ref`、`condition_revision`、`evidence_refs` |
| 通用 Machine evaluator | A `backend/app/gameplay/machine_runtime.py:90-97`，测试 `backend/tests/test_machine_runtime.py:27-36` | 产出相同事件类型，字段使用 `from_state`、`to_state` 和完整正式字段 |
| Facility Gate writer | A `backend/app/gameplay/facility_gate_layered_runtime.py:26, 286-289` | `GATE_LATCH_EVENT` 指向相同事件类型，payload 使用 `from`、`to`、`condition_ref`、`condition_revision` |
| Facility Gate reader | A `backend/app/gameplay/facility_gate_layered_runtime.py:353-362, 403-406` | replay 按 `from`、`to` 读取，不能读取通用 evaluator 的 `from_state`、`to_state` |
| Facility Gate schema | A `backend/app/gameplay/facility_gate_event_schema.py:6, 11` | Facility 专用 digest 为 `sha256:facility:machine-transitioned:v1`，事件名仍为共享 transitioned v1 |
| Registry | A `backend/app/gameplay/event_schema_registry.py:318, 322` | 注册 `gameplay.machine.transitioned@1` 到 `gameplay.machine.transitioned` v1 |

本次仅核对 schema、writer、reader 和 registry 的源码，没有执行专门的持久兼容性测试。Machine 定向测试验证的是通用决策 payload，Facility Gate 的既有测试验证其 `from`/`to` replay。不能据此声称两类 payload 已可被同一 v1 schema 验证或互相 replay。

负责人已采纳版本化处理。A 工作区保留 `gameplay.machine.transitioned@1` Facility digest 和 reader，新增 `gameplay.machine.transitioned@2` 注册；通用 evaluator 明示 schema version 2，字段沿用正式 `from_state`/`to_state` 合同。当前 focused 测试覆盖 registry 中 v1/v2 共存、版本引用解析和 evaluator 输出版本。

尚未完成的验证包括：持久 EventStore 同时接受两版本，Facility v1 历史 replay 维持原结果，通用 v2 replay 按 state 字段重建，以及 Factory/FactType 持久写入路径采用新 schema version。通用 Machine 仍无持久 writer；因此本轮没有声称其 replay 生产接线完成。不得改写 Facility v1 持久 payload。

## 2026-12-10 当前 A 工作区冻结五组选集复验

- 输入为本地 A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 与既有未提交改动组合。Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 与 `app.__file__` 均指向当前 A worktree。TEMP/TMP/TMPDIR 使用 F 盘短路径 `F:\pt\aufive1210`。
- 串行命令入口为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection <冻结选择集> --output F:\paralls-verification\thread-a\a-unified-frozen-five-20261210-01\<name>`。
- 五组结果全部与冻结基线一致：Ownership `24/0/0`，Modifier `12/0/0`，Equipment `87/0/0`，Inventory `56/0/0`，shared-replay `990/0/0`。总计 1,169 节点，逐组均为 `problems=0 improvements=0`。
- 原始命令日志、分批结果与环境记录位于 `F:/paralls-verification/thread-a/a-unified-frozen-five-20261210-01/`。
- 这是当前混合 A 工作区的冻结选择集结果，不是单个切片或 integration 验证，也不抵消全量 backend 的两项父提交可复现失败。全量结果见 `a-unified-current-full-20261210.md`。Harness all 未运行。

## 2026-12-10 当前 A 工作区全部登记选择集复验

- 当前 A 混合未提交工作区共有 155 份 `docs/verification/selection/*.json`。逐份串行执行冻结比较器，登记节点执行总数为 1,163，跨清单去重后涉及 997 个测试节点。155 份比较均退出码 `0`，各组 `problems=0 improvements=0`。
- 每个清单都使用独立且此前不存在的输出目录。原始汇总为 `F:/paralls-verification/thread-a/a-unified-all-registered-selections-20261210-01/summary.log`，逐批 `results.json` 与比较输出在同目录各清单子目录。环境记录为 `environment.log`。
- 命令入口为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection <manifest> --output F:\paralls-verification\thread-a\a-unified-all-registered-selections-20261210-01\<manifest-name>`。Python `3.12.2`、SQLite `3.43.1`、`PYTHONPATH` 和 `app.__file__` 均核验指向当前 A worktree，TEMP/TMP/TMPDIR 均位于 F 盘。
- 这是当前 A 混合未提交工作区的登记选择集验证，不是单个切片或 integration 验收。全量 backend 仍为 `2 failed, 11457 passed, 2 skipped, 2 xfailed`，退出码 `1`，两项失败在父提交复现，详见 `a-unified-current-full-20261210.md`。Harness all 未运行。

## 2026-12-10 Harness all 尝试结果

- 命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B scripts/verification/harness.py --profile all --python-exe F:\codex-temp\paralls-g0-py312\Scripts\python.exe --export-evidence F:\paralls-verification\thread-a\a-unified-harness-all-20261210-01`。Harness run ID `c1c29b52af9a47e79f26fd09145f4a4b`，revision `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+dirty:28d108f4a974dcf3c197c69b316df5021a55b239b5d915a714056f37a0043030`。
- `all` 在首个 `docs` profile 失败并停止。唯一失败是 `superpowers_specs_have_plans=missing`，具体为 `docs/superpowers/specs/2026-12-08-ownership-native-subdomain-design.md` 没有匹配 checker 规则的 `*-implementation-plan.md`。现有配套计划 `docs/superpowers/plans/2026-12-08-ownership-native-subdomain.md` 存在，但 checker 不按它当前文件名匹配。其他五项 docs 检查均 proved。此问题涉及共享 docs checker 的匹配合同，未在本轮修改 checker 或用户文档。
- `overall_harness_passed=false`，退出码 `1`，`cleanup_status=passed`。后续 79 个 profiles 均未执行。证据导出在 `$evidence`，包括 docs JSON/Markdown、失败摘要、命令日志、run report 和 manifest。`.harness/` 没有新增或修改文件。
- 本结果与 155 份选择集的零差异分别记录。全量 backend 仍有父提交可复现失败。Harness all 不通过，不报告整体门禁通过。

## 2026-12-10 六原语生产接线静态调用审计

对当前 `backend/app/**/*.py` 解析 Python AST，并用 `rg` 复核具体生产调用。AST 命中位置保存在 `F:/paralls-verification/thread-a/a-unified-all-registered-selections-20261210-01/callsite-ast.log`。

| 原语 | 当前生产调用证据 | 可确认边界 |
|---|---|---|
| Machine | `evaluate_machine_transition` 在 `backend/app` 中 0 个调用；runtime 定义位于 `machine_runtime.py:27`。`packs/life_state`、Facility Gate 和 Information 有 Machine 声明，但声明未调用通用 evaluator。 | 通用 transition 仍是未接入生产的纯决策函数。需要领域 Owner 的输入流、condition ref/version、revision vector、principal，以及权威 tick/重评触发方。 |
| Pool | `PoolAuthorityService` 有 3 个生产构造点，分别位于 `facility_gate_layered_runtime.py:110`、`facility_integrity_runtime.py:62`、`morale_refold_runtime.py:71`。 | 当前消费者是 Gate/Facility/Morale 域写入路径。未发现通用 cadence/rate 调度器；生产 rate、量纲和结算合同仍不能从 Gate 内容推导。 |
| Holdings | `HoldingsAuthorityService` 在 `backend/app` 中 0 个调用；仅服务及 projector 定义于 `holdings_runtime.py`。 | Holdings 自身有持久 writer 与 projector 测试，但没有生产构造方，且不在共同 `inventory_runtime.py` 接线。 |
| Process | `ProcessProjector` 在 `production_process_runtime.py:283` 与 `:452` 被用于重建/恢复生产 Process 投影。 | 有 Construction 生产读路径与 checkpoint 重建接线。该证据不证明通用 scheduler、catch-up dispatch、pause/handoff 或 Pool settlement。 |
| Place | `PlacePassabilityAuthority` 的生产调用位于 `m6_5_siege_runtime.py:546` 和 `place_passability_runtime.py:224`。 | 当前是 M6-5 Gate 通行性评估，不是通用占用/移动事实写入器。未知输入继续返回 unknown。 |
| Bond | `OwnershipBondExpiryConsumer` 在 `main.py:859` 被调用，Bond `GameplayReadAs` 包装在 `m6_5_siege_runtime.py:641` 创建；`main.py` 的 M6-5 route 清单没有 Bond 读取分支。 | 过期消费和服务层读取已有组合证据，生产 WebSocket/session Bond read route 仍需共同 `main.py` 授权。 |

此表为静态 AST/rg 证据，不等于运行时链路验证。路径和行号对应 A 当前混合工作区，变更后需重新核对。

## 2026-12-10 Holdings 未声明容量回归

- H4 明确只有“若声明”的容量才产生上限。新增 `test_undeclared_capacity_does_not_limit_holdings_quantity`，验证 `capacity=None` 时两批次合计数量 15 且 stream revision 连续。首次执行通过，未改 runtime。
- Holdings runtime、FactType registry 与 durable reopen 定向 `26 passed, 2 warnings`，M1-2 当前修改版 manifest `selected=26 problems=0 improvements=0`。从 A HEAD 读取的 24 节点清单结果仍为 `24/0/0`，只作为冻结预期对照；本地当前 manifest 额外包含 durable reopen 与未声明容量节点，head 字段未更新，比较器不校验该字段。
- 原始输出 `F:/paralls-verification/thread-a/a-m12-undeclared-capacity-verify-20261210-01/`。验证对象为 A 当前混合未提交工作区。

## 2026-12-10 当前 A 工作区组合复验刷新

- 命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-unified-six-primitives-refresh-20261210-01\pytest-temp backend/tests/test_machine_runtime.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_process_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_place_passability_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_holdings_durable_reopen.py`。
- 结果：`160 passed, 2 warnings in 4.02s`，退出码 `0`。Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH` 与 `app.__file__` 均指向当前 A worktree。
- M1-2 工作区修改版 manifest `26/0/0`，从 A HEAD 读取的冻结 manifest `24/0/0`；M1-6 选择集 `selected=23 problems=0 improvements=0`，各自退出码 `0`。26 项比较使用当前已修改的登记清单预期；24 项比较使用从 A HEAD 读取的提交版 manifest；M1-6 使用其登记清单。三项实际节点执行都在当前混合未提交工作区进行。
- 原始日志：`F:/paralls-verification/thread-a/a-unified-six-primitives-refresh-20261210-01/`，包括 `environment.log`、`pytest.log`、各选择集日志与 results。未运行全量 backend、Harness all、冻结五组选集、integration 或干净检出。
- 这是八个测试文件和两组选集的当前工作区结果，不代表任一单提交通过。


## 2026-12-10 当前架构切片组合复验

- 定向运行六原语 runtime、Holdings FactType 与 durable reopen、Morale 生产 WebSocket 和 reader 共十个测试文件，结果 `182 passed, 10 warnings in 50.92s`，退出码 `0`。Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH` 和 `app.__file__` 指向当前 A worktree。
- 当前 A 工作区登记选择集 M1-2 `26/0/0`、M1-6 `23/0/0`、M2-2 `34/0/0`、M2-3 `8/0/0`，各退出码 `0`。比较器结果为 selected/problems/improvements。
- 原始输出位于 `F:/paralls-verification/thread-a/a-unified-current-architecture-slices-20261210-01/`，包括环境、pytest、四组 selection 日志和分批 `results.json`。这是当前混合未提交工作区组合，不代表单提交、干净检出、integration 或完整 U7 验收。全量 backend、Harness all、冻结五组选集本轮未运行。

## 2026-12-10 Machine v2 与 Bond 私有 route 接续复验

- 验证对象为 A 混合未提交工作区，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，`app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。pytest basetemp 位于 `F:\paralls-verification\thread-a\a-machine-bond-route-refresh-20261210-01\pytest-temp`。
- 定向命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-bond-route-refresh-20261210-01\pytest-temp backend/tests/test_machine_runtime.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_ownership_bond_read_as.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_ownership_bond_fact_type_stream.py backend/tests/test_ownership_bond_temporal_consumer.py backend/tests/test_websocket_connection_context.py backend/tests/test_morale_production_websocket.py`。结果 `119 passed, 10 warnings in 50.10s`，退出码 `0`。原始日志 `F:/paralls-verification/thread-a/a-machine-bond-route-refresh-20261210-01/pytest.log`，环境 `environment.log`，版本 `python-version.log`，退出码 `exit.txt`。
- M1-6 Machine 选择集 `selected=23 problems=0 improvements=0`，M1-1 Bond private-read route 选择集 `selected=5 problems=0 improvements=0`，均退出码 `0`。原始命令日志为同一目录下 `m1-6-machine-selection.log` 与 `m1-1-bond-private-read-route-selection.log`；比较输出分别在 `selections/m1-6-machine/` 与 `selections/m1-1-bond-private-read-route/`。
- Machine 已验证范围包括 evaluator 的 transitioned schema version 2、registry 的 v1/v2 共存解析、Facility Gate v1 既有 reader 测试，以及下面 H-A-671 记录的 SQLite EventStore 双版本持久接纳/原样读取。Machine 通用持久 writer 和语义 projector 尚不存在；Facility v1 历史解释与通用 v2 状态字段的投影重建尚未覆盖。不得以持久保存原始事件推断双版本投影 replay 完成。
- Bond 已验证范围包括 SQLite durable reopen 后的历史/当前读取、subject/target 允许与 outsider 拒绝、revoke 后历史点、future tick、未绑定 session、非法 payload 与读零写。九文件组合中 `test_ownership_bond_production_websocket_read_is_private_and_historical` 经真实 `/ws` 和 HTTP enrollment 覆盖了生产 route 与 reopen；其独立复跑记录见下节 H-A-672。
- 结果绑定混合未提交 A 工作区，不是单提交、干净检出或 integration 验收。本轮未运行全量 backend、Harness all、冻结五组选集。Machine 持久事件的 projector replay 和通用 Machine writer/checkpoint 仍未验证。

## 2026-12-10 Machine transitioned v1/v2 SQLite 双版本持久接纳

- 在同一个 `gameplay:machine:gate-east` stream 中，使用 production EventSchema factory 先提交 `gameplay.machine.transitioned@1` payload `{from, to}`，再提交 `@2` payload `{from_state, to_state}`。关闭并重新打开 SQLite DurableGameplayEventStore 后，`read_stream` 返回两条原始事件，版本与字段值保持原样。该测试覆盖 Store schema gate、持久提交和重开读取。
- 新增测试 `backend/tests/test_gameplay_event_schema_registry.py::test_machine_transition_v1_and_v2_survive_durable_reopen`，结果 `1 passed, 2 warnings in 0.26s`，退出码 `0`。原始日志、环境和退出码位于 `F:/paralls-verification/thread-a/a-machine-durable-dual-version-20261210-01/pytest.log`、`environment.log`、`python-version.log`、`exit.txt`。
- 单测命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-durable-dual-version-20261210-01\pytest-temp backend/tests/test_gameplay_event_schema_registry.py::test_machine_transition_v1_and_v2_survive_durable_reopen`。Registry、Facility Gate 与通用 Machine 三文件复验命令是同一入口加 `backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_machine_runtime.py`，结果 `56 passed, 6 warnings in 3.65s`，退出码 `0`，日志 `related-tests.log`，退出码 `related-exit.txt`，同目录下 `related-temp/`。
- M1-6 Machine 选择集复跑结果 `selected=23 problems=0 improvements=0`，退出码 `0`。命令日志 `m1-6-selection.log`，比较产物位于 `m1-6-selection/`。
- 验证对象是 A 混合未提交工作区，Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 与 `app.__file__` 均指向 A worktree。此测试没有调用任何 Machine projector；Facility v1 与通用 v2 的语义 replay、通用 Machine 持久 writer/checkpoint 仍未验证。

## 2026-12-10 Bond 生产 WebSocket route 独立复验

- 测试 `backend/tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical` 使用 `TestClient(main.app)` 实际连接 `/ws`，先验证未绑定请求被拒，再通过 HTTP trusted-local enrollment 绑定 session。随后验证 subject 与 target 可读、outsider 不可读、撤销后的当前点不可读、future tick 不可读，并在 durable store 重开后确认读取过程未改变已提交事件。
- 命令为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-bond-live-ws-route-20261210-01\pytest-temp backend/tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical`。结果 `1 passed, 6 warnings in 4.22s`，退出码 `0`。Python `3.12.2`、SQLite `3.43.1`，`PYTHONPATH` 与 `app.__file__` 指向 A worktree。原始日志在 `F:/paralls-verification/thread-a/a-bond-live-ws-route-20261210-01/`。
- 这是 A 混合未提交工作区的真实 `/ws` route 测试，不是单提交、干净检出或 integration 验收。

## 2026-12-10 通用 Machine transitioned/pending/locked 纯回放

- 在 `machine_runtime.py` 添加 `replay_machine_events(events, *, machines, initial_states)`。调用方明确传入已校验机器定义和 authoritative initial states。该函数按 global sequence 折叠通用 `transitioned@2`，验证当前态、合法边、终态重入、condition revision 与 evidence refs；`pending@1` 和 `locked@1` 保持状态不变。遇到 `transitioned@1` 返回 `machine_replay_schema_version_unsupported`，Facility v1 `{from,to}` 继续由 Facility reader 解释。
- TDD RED：两项新回放测试在未实现时因 `ImportError: cannot import name 'replay_machine_events'` 失败。初次 GREEN 有一项错误码断言不符，调整实现后复跑 Machine 文件为 `10 passed, 2 warnings`；随后补充 pending、不改状态和 Facility transitioned v1 拒绝向量。
- 最终命令：`F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-replay-20261210-01\pytest-temp-final backend/tests/test_machine_runtime.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_authority_graph_projection.py`，结果 `98 passed, 6 warnings in 3.69s`，退出码 0。
- 更新 M1-6 selection 加入回放用例后，`compare_selection.py --repo . --selection docs/verification/selection/m1-6-machine.json --output F:\paralls-verification\thread-a\a-machine-replay-20261210-01\m1-6-selection` 返回 `selected=27 problems=0 improvements=0`，退出码 0。Python `3.12.2`；`app.__file__` 是 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。selection helper 的 TEMP/TMP 指向该 run 目录下 F 盘 `system-temp`。
- 原始日志：`pytest-red.log`、`pytest-green.log`、`pytest-green2.log`、`pytest-machine-final.log`、`pytest-combination-final.log`、`m1-6-selection.log`、`python-version-final.log`、`import-path-final.log` 以及各 exit 文件均位于 `F:\paralls-verification\thread-a\a-machine-replay-20261210-01\`。
- 这是 A 混合未提交工作区验证，不是提交、干净分支或 integration 验收。没有通用持久 writer、checkpoint/tail API 或 revision-change 自动重评。初始态由 caller 传入，正式 Owner source、FactType stream/revision 映射还待明确；M1-6 仍未完成。未运行全量 backend 或 Harness all。

### 2026-12-10 Machine pure replay 后 full backend

- Full backend 在 A 混合工作区运行 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -v -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-replay-full-backend-20261210-01\pytest-temp backend/tests`，结果 `3 failed, 11470 passed, 2 skipped, 2 xfailed, 245 warnings in 1286.43s (0:21:26)`，退出码 1。
- 三项失败为 calibration 缺 Python `tokenizers`、Population cold-ready `resource_bounds.passed=false`，及 recovery 子进程继承无效 `GIT_CONFIG_VALUE_0`。清除 `GIT_CONFIG_*` 后，recovery 节点单独复验通过；cold-ready 仍因资源门 `passed=false` 失败。详见 [full backend evidence](a-machine-replay-full-backend-20261210.md) 和 `F:/paralls-verification/thread-a/a-machine-replay-full-backend-20261210-01/`。
- 这是全量 backend 测试，不是 Harness all、integration 或 M8 验收。未改动这三项外域测试/运行时。

## 2026-12-11 M1-6 current selection and focused refresh

Fresh A mixed-worktree command:

    D:\python\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-machine-goal2-refresh-20261211-01\pytest-temp backend/tests/test_machine_runtime.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_authority_graph_projection.py

Raw result: 98 passed, 5 warnings in 3.68s, exit 0. The current M1-6 selection JSON contains 27 tests and fresh compare returned selected=27 problems=0 improvements=0, exit 0. The earlier board snapshot's 23/0/0 is retained as historical evidence and superseded for the current selection file by this 27-node refresh.

Python 3.12.2, SQLite 3.43.1, and app.__file__ under the A worktree were verified with PYTHONPATH set to the A backend. Exact logs and exit files are in F:/paralls-verification/thread-a/a-machine-goal2-refresh-20261211-01/ (pytest.log, pytest-exit.txt, selection.log, selection-exit.txt, python-version.log, import-environment.log). This is mixed-worktree evidence only. Generic Machine durable writer, checkpoint/tail replay, domain initial-state authority and revision-triggered re-evaluation remain open. Full backend, Harness all and integration were not run for this refresh.

## 2026-12-11 LifeState and Facility Gate domain classification refresh

The generic Machine results above remain separate from these domain implementations.

| Scope | Current A-worktree state | Verification and remaining gap |
|---|---|---|
| Generic Machine | Declaration validation, tri-state transition decisions, versioned event discovery, pure v2 event replay and raw v1/v2 durable event acceptance have bounded evidence. | Current focused run `98 passed, 5 warnings`; selection `27/0/0`. There is still no generic durable writer or checkpoint/tail consumer, no authoritative initial-state mapping, and no revision-change reevaluation trigger. |
| LifeState | The Owner declaration is stewarded with no Resolver. Its Pack state edges use the Machine definition and generic evaluator. The legacy Python adapter and existing persisted v1/v2 event meanings remain in place. | H-A-726 focused suite `210 passed, 2 warnings`; LifeState selection `13/0/0`; M5-3 migration `23/0/0`; shared-replay `990/0/0`. Evidence is `a-lifestate-stewarded-machine-worktree-20261211.md`, raw outputs under `F:/paralls-verification/thread-a/lifestate-stewarded-machine-*-20261211-*`. Authority-scope fields were inferred from current code and still need contract review. Generic writer/replay completion, LifeState source migration, private production reads and existing-reader migration remain open. |
| Facility Gate | Production `facility_impact` is registered as a native subdomain and activated only for M6-5 package 1.0.3. Package archives resolve the Owner-domain override by exact `PackageRef`, preserving earlier package mappings. Gate content remains versioned. | H-A-724 focused registry/M6-5/package-migration suite `84 passed, 6 warnings`; production wiring, M5-3 and Bond private-read selections `6/0/0`, `23/0/0`, and `5/0/0`. Evidence is `a-production-native-subdomain-worktree-20261211.md`. Production top-level Owner declaration/invariant closure and Presence's authoritative cross-fact invariant remain open. |

All results in this refresh bind the mixed A worktree. They are not independent-commit, clean-branch or integration verification. The full backend remains failed as recorded in H-A-722, Harness all and M8 were not verified.

## 2026-12-12 consolidated status after H-A-799 through H-A-807

The rows above preserve their original dated scope. This table records the latest bounded A-worktree evidence and separates generic primitive verification from domain closure. All runtime/test results remain bound to the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` unless a row says static-only.

| Primitive | Current status | Verified evidence | Remaining dependency or gap |
|---|---|---|---|
| Machine | **Generic mechanism worktree-verified; domain closure incomplete.** Caller-input durable writer, generic checkpoint/tail projector, durable reopen, invalid checkpoint and revision-gap fail-closed behavior have focused coverage. | Machine checkpoint suite `236 passed, 6 warnings`; M1-6 selection `43/0/0`; frozen shared-replay `990/0/0`. LifeState/consumer combination most recently `270 passed, 1 xfailed, 6 warnings`; LifeState selection `20/0/0`. See [Machine checkpoint evidence](a-machine-checkpoint-tail-current-a-20261211.md), [LifeState evidence](a-lifestate-machine-reader-migration-20261211.md), H-A-802 and H-A-805. | Authoritative LifeState tick semantics and producer tick source await ruling/input. Revision-triggered reevaluation is not connected. No production terminal-death writer or authoritative terminal source was found. Domain initial-state/stream bindings and complete consumer closure remain open. |
| Pool | **Mechanism bounded-verified; production integration static-audited and awaiting domain/platform input.** | Pool/runtime/checkpoint, Gate, Morale and EventSchema suite `97 passed, 6 warnings`. See [Pool integration contract audit](a-pool-time-integration-contract-audit-20261212.md), H-A-799. | No application caller of `integrate` was found and current Pool packs specify `integration: none`. Domain Owner must supply Pool FactType, quantity/rate units, versioned rate source, source revisions and valid interval. Platform clock/scheduler must supply tick, cadence, pause/handoff and boundary settlement. No rate was invented. |
| Holdings | **Primitive bounded-verified; production Inventory closure static-audited and incomplete.** | Existing runtime/durable-reopen suite and Holdings selection `26/0/0` are recorded in H-A-736. The production closure audit finds no `HoldingsAuthorityService` construction in `backend/app`. See [Inventory/Holdings closure](m1-2-inventory-holdings-production-closure-20261211.md), H-A-797. | `inventory_runtime.py` and production constructors/readers are a common boundary requiring a scoped migration contract. Inventory Owner input is needed for command family, canonical FactType/scope, entity identity, quantity unit, initialization/bootstrap, old receipt mapping and atomic boundary with Pool quality. Adopted first slice is atomic with no cross-tick in-transit state; `in_transit=0`. |
| Process | **EventSchema factory and graph outbox paths worktree-verified; lifecycle scheduling remains open.** | Process/Production/EventSchema suite `178 passed, 2 warnings` under H-A-800; Process/Production/outbox/graph suite `111 passed, 6 warnings` under H-A-801. See [factory closure](a-m1-5-process-event-schema-factory-closure-20261212.md) and [graph projection](a-m1-5-process-graph-projection-20261212.md). | The launching domain Owner must provide scheduler/tick namespace, cadence and catch-up/backlog semantics, pause/handoff inputs, exit-condition version/revision and Pool settlement fields/units/receipt. Do not add a generic scheduler or infer settlement values. |
| Place | **Contract static-audited; movement/occupancy production closure not verified.** | Semantic commit points, CAS inputs and fail-closed passability behavior are documented in [Place contract proposal](a-place-occupancy-movement-contract-proposal-20261211.md). Existing passability readers preserve missing/conflicting input as unknown or reject. | Owner input is required for canonical Place FactType/scope and stream, occupancy identity/revision, movement commit tick, path revision producer and passability source FactType/revision/visibility. No current evidence justifies treating unknown as passable. |
| Bond | **Private production route, scoped graph projection and U3–U6 behavior are bounded worktree-verified; M1-1 remains incomplete.** | Bond reader/WebSocket route `5 passed, 6 warnings` in H-A-806 and `24 passed, 9 warnings` in H-A-793; P-3 graph event projection has its dedicated selection. The 17-file U3–U6 suite returned `408 passed, 2 warnings`, with Bond Owner/private-read/Ownership/shared-replay selections `2/5/24/990`, all zero problems. See [Bond consumer audit](m1-1-bond-u3-u6-consumer-audit-20261210.md), [private route evidence](m1-1-bond-private-route-owner-exclusive-20261211.md), H-A-793 and H-A-806. | No isolated verification of the R2 behavior-changing boundary, full U8 package invariant closure, archive/checkpoint population inventory, or M1-1 full U9–U11 gate. The detailed EventSchema meaning remains authoritative for transfer. No independent commit, clean checkout or integration verification is claimed. |

The latest docs profile passed after H-A-807 (`89152d7bb1d3451995433bbd1f8fb861`). It verifies documentation consistency only. The backend full suite remains failed at `11,519 passed, 1 failed, 2 skipped, 2 xfailed`, with the remaining calibration test unable to import the optional local `tokenizers` package; raw evidence remains under `F:/paralls-verification/thread-a/goal2-backend-post-combat-target-fix-20261212-01/`. Harness `all`, clean checkout, integration, deployment and M8 remain unverified. No code, commit, push, merge or ref update was made by this consolidated status update.
