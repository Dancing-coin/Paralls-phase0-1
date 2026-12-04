# M2-2 Facility/Production → Presence 历史来源合同

日期 2026-12-01。本文是线程 A 提供给线程 B 的可执行输入合同。它描述当前 A tip 已存在的权威生产输入和可验证边界，不把 Presence 的正向 `GameplayReadAs` 误记为已完成。

## 结论

当前可接入的正向输入链只有同一 `gate_ref` 的 Facility/Production 事实、经过认证的物理输入和 Presence 的独立评估。Facility 破口不会直接写 Place 通行性。Presence 必须提交独立评估，并把所有来源事件及其 stream revision 固定在 receipt 中。缺少必要来源或来源 revision 时，提交被拒绝且零写入。旧输入可缺少 `event_time`，相应的历史读取保持 `unknown`。

线程 B 可以据此实现 subject-facing `GameplayReadAs`。A 当前没有实现 B-owned reader，也没有声称 M2-2/U7 完成。

## 1. 支持与阻塞的 FactType

| 状态 | FactType / stream 模式 | Owner | scope | visibility | selector | 当前证据 |
|---|---|---|---|---|---|---|
| 支持输入 | `fact:facility:{gate_ref}:integrity` | `actor_gameplay.construction_production_domain` | 单一 gate 资产 | `authority_only` | `gate_ref` 资源键 | `facility_integrity_runtime.py:20-71`、`test_facility_integrity_runtime.py` |
| 支持输入 | `fact:facility:{gate_ref}:durability`、`latch-durability`、`integrity` | `actor_gameplay.construction_production_domain` | 单一 gate 资产，三层 revision vector | `authority_only` | `gate_ref` 与固定 layer | `facility_gate_layered_runtime.py:28-94, 193-221` |
| 支持输入 | `gameplay.facility.gate_impact_input_received`、`@2` | `authority:siege:physical-input` | 已签名 gate 物理输入 | `authority_only` | `gate_ref`、`target_incarnation_ref` | `siege_physical_input_runtime.py:25-32, 87-112, 176-314` |
| 支持输出 | `place:{gate_ref}:passability` | `population.presence_authority` | 单一 Place/gate | `project` 对状态改变，`authority_only` 对确认事件 | `gate_ref` | `place_passability_runtime.py:22-55, 166-193` |
| 支持输入 | `gameplay.presence.assessment_input_received`、`@2` | `authority:siege:physical-input` | 已签名 Presence 评估 | `authority_only` | `gate_ref`、来源事件 | `siege_physical_input_runtime.py:115-152, 202-314` |
| 阻塞 | 任意 Facility/Production 或 Presence stream 的主体 `read_as` | 待 B 接线 | 角色/阵营 subject 读取 | 由 B 的 `GameplayReadAs` 合同决定 | 需要 Organization qualification | 当前只有 `PlacePassabilityAuthority.state()` 当前态读取，见 `place_passability_runtime.py:362-377` |

Facility 层的 selector 是资源键，不是角色或阵营资格。若 B 的读取请求包含角色或阵营，资格必须来自已登记的 Organization 流 `gameplay.organization.membership_qualification_recorded@1`，通过 `qualification_at(..., as_of_tick=...)` 判定。A 已交付该输入合同，见 `m2-2-organization-qualification-20261201.md`。

## 2. 事件链与 schema

### 2.1 事件与字段

| 阶段 | event type | schema | 必须保留的字段 |
|---|---|---|---|
| 认证输入 | `gameplay.facility.gate_impact_input_received` | v1 | receipt 内 `authority_ref`、`receipt_id`、`gate_ref`、`physics_tick`、`impact_kind_ref`、`target_incarnation_ref`、`contact_source_digest`、`expected_integrity_revision` |
| 认证输入 | `gameplay.facility.gate_impact_input_received@2` | v1 schema registration，事件名含 `@2` | 上述输入加三项 `expected_layer_revisions`，必须精确覆盖 durability/latch-durability/integrity |
| Facility 事实 | `gameplay.pool.adjusted`、`gameplay.pool.threshold_crossed` | v1 | `fact_type`、previous/delta/next、reason 或 threshold/direction/value。`breach` 只表示进入阈值 |
| 分层状态 | `gameplay.machine.transitioned` | v1 | latch stream、from/to、`condition_ref`、`condition_revision` |
| Presence 输入 | `gameplay.presence.assessment_input_received` | v1 | `breach_event_id`、`assessment_ref`、`state`、`source_event_ids`、`source_stream_revisions` |
| Presence 输入 | `gameplay.presence.assessment_input_received@2` | v1 schema registration，事件名含 `@2` | `impact_event_id`、`target_incarnation_ref`、`assessment_ref`、`state`、`expected_layer_revisions`、`expected_place_revision` |
| Place 状态 | `gameplay.presence.place_passability_changed` | v1 | `place_ref`、`from_state`、`to_state`、`assessment_ref`、`source_event_ids`、`read_stream_revisions` |
| Place 确认 | `gameplay.presence.place_passability_confirmed` | v1 | 与 Place 状态相同的 source/read receipt，写入 `place:{gate_ref}:passability:assessments` |

Schema 注册和 digest 在 `siege_physical_input_event_schema.py:9-34`、`place_event_schema.py:10-23`。`gameplay_schema_event_types()` 与 `FACT_TYPE_REGISTRY` 的接线由 `event_schema_registry.py:480-500`、`models/fact_type.py:76-104` 提供。B 不得自行发明未登记的 event type。

### 2.2 时间与 revision 合同

`event_time` 是历史重建所需的世界 tick。Facility 派生事件复制已提交 impact 的 `event_time`，Presence 派生事件复制独立评估的 `event_time`。两项输入可在不同世界 tick 提交。旧输入可以没有 `event_time`，但这类记录只能支持当前态或不可判定结果，不能被解释为某个历史 tick 的事实。`physics_tick` 是来源 receipt 的物理 tick，不能替代 `event_time`，stream revision 或 global sequence 也不能替代它。

所有跨流读取必须同时保存 `source_event_ids`、`source_stream_revisions` 或 `read_stream_revisions`，并把它们作为 `pinned_revisions` 提交。任何 pinned revision 与当前 head 不同都返回 `place_assessment_source_stale` 或对应的 Facility revision conflict，不能部分写入。

## 3. `as_of_tick` 与资格重建

1. B 读取请求先绑定 session、authoritative clock 和 `as_of_tick`。
2. 对 role/faction selector，B 调用 Organization 的 `qualification_at`。它采用 `recorded_at_tick <= as_of_tick` 与半开区间 `[effective_from_tick, effective_to_tick)`，过期 grant 返回 `denied`，缺失、损坏或显式 unknown 返回 `unknown`。
3. 对 Facility/Presence 来源，只选择 `event_time <= as_of_tick` 的完整、已验证 receipt。来源事件缺 `event_time`、事件时间晚于 `as_of_tick`、receipt 不完整或 pinned revision 无法重建时，返回 `unknown`。
4. 当前 `PlacePassabilityAuthority.state()` 只按 stream 顺序重建当前状态，不接受 `as_of_tick`。B 必须新增历史读取入口并复用相同 receipt 校验，不能把当前状态回填到历史请求。

## 4. 结果、拒绝和零写入

| 条件 | 结果 | 错误码/读取结果 |
|---|---|---|
| 合法来源、合法资格、所有 revision 一致 | 允许读取或提交 | B 定义成功结果，A 的提交返回 `committed=True` |
| gate、profile、输入或来源事件不存在 | 拒绝 | `facility_impact_input_unknown`、`facility_impact_profile_unknown`、`place_breach_source_unknown`、`place_assessment_input_unknown` |
| 来源 Owner、event type、schema、stream 或 receipt 不匹配 | 拒绝 | `place_breach_source_invalid`、`place_assessment_evidence_invalid` |
| 资格缺失、显式 unknown、历史资格损坏 | 读取 unknown，写入拒绝 | B 统一映射 `read_as_qualification_unavailable`，不得降级为 denied 或 allowed |
| 来源 revision/head 不一致 | 拒绝且零写入 | `facility_impact_revision_conflict`、`place_assessment_source_stale` |
| 评估缺失或不含独立 Presence evidence | 拒绝且零写入 | `place_assessment_unknown` |
| 评估状态与 resolver/receipt 不一致 | 拒绝且零写入 | `place_assessment_resolver_output_invalid` |
| 同一命令精确重试且 durable receipt 完整 | 原提交回放 | `duplicate_replayed` |
| 同一幂等键对应不同命令或损坏 receipt | 拒绝且零写入 | `presence_replay_transaction_mismatch`、`presence_replay_event_count_mismatch` 或 `presence_replay_event_missing` |

`unknown`、拒绝和回放异常都不能创建新的 Facility、Presence 或 Place 事件。现有测试覆盖这些零写入断言，选择集见本文末尾。

## 5. 场景行为

- 跨角色和跨阵营读取必须先过 Organization qualification。selector、subject、organization 或 faction 不匹配时不能共享另一条资格 stream。
- 历史时点读取使用来源 `event_time` 与资格 `as_of_tick` 的交集。过期资格是 denied，缺来源时间是 unknown。
- 持久重开后先校验 transaction/idempotency receipt，再按 stream revision 重建。损坏 receipt 使结果 unknown 或拒绝，不重建出一个看似有效的状态。
- checkpoint + tail replay 必须保留每条来源 stream 的 revision vector。checkpoint 后新增的 Facility 或 Presence 事件只在其 event_time 不晚于查询 tick 且 receipt 可验证时纳入。
- Facility breach 只产生 Facility 事实和必要的 machine/layer 事件。没有独立 Presence assessment 时，Place stream 不增长。
- Presence 评估可以产生 `blocked` 或 `passable`。相同状态的 v2 评估写入 confirmation stream，不能重复改变 Place 状态。

## 6. 接线位置和调用证据

限定 `rg` 输出保存在 `F:/paralls-verification/thread-a/m2-2-facility-presence-source-contract-20261201-01/rg-evidence.log`，收集节点保存在同目录 `collect.log`。关键静态证据如下。

| 责任 | 生产者/读取者 | 位置 |
|---|---|---|
| Facility legacy writer | `FacilityIntegrityAuthority.initialize/apply_delta/apply_signed_impact` | `backend/app/gameplay/facility_integrity_runtime.py:28-161` |
| Facility layered writer | `FacilityGateLayeredAuthority.initialize/apply_signed_impact` | `backend/app/gameplay/facility_gate_layered_runtime.py:39-321` |
| Signed input writer/replay | `SiegePhysicalInputAuthority.record_gate_impact`, `record_gate_impact_v2`, `record_presence_assessment` | `backend/app/gameplay/siege_physical_input_runtime.py:155-314` |
| Presence writer | `PlacePassabilityAuthority.commit_assessment`, `commit_signed_assessment` | `backend/app/gameplay/place_passability_runtime.py:39-360` |
| Current Place reader | `PlacePassabilityAuthority.state` | `backend/app/gameplay/place_passability_runtime.py:362-377` |
| Durable obligation replay | `M6-5SiegeRuntime.recover_physical_input_obligations` and world replay tests | `backend/app/gameplay/m6_5_siege_runtime.py`、`backend/tests/test_world_replay_checkpoint_application.py` |
| EventSchema factory | physical input and Place schema registration | `backend/app/gameplay/siege_physical_input_event_schema.py:14-41`, `place_event_schema.py:12-31`, `event_schema_registry.py:293-303,480-500` |
| FactType registry | event type discovery and domain mapping | `backend/app/models/fact_type.py:76-104` |
| Gateway/L5 | M6-5 orchestration dispatches signed input, Facility and Presence owners | `backend/app/gameplay/m6_5_siege_runtime.py:250-360, 400-490` |
| Session/clock | no subject-facing Facility/Presence `GameplayReadAs` found in current A tip | `rg` evidence, status remains B-owned |

## 7. B 可直接使用的最小向量

1. `gate-03`，integrity 100 → damage -61，产生 `breach`，无 Presence assessment。预期 Place state `unknown`，Place stream revision 不变。
2. 同一 gate，可信 Presence evidence `source_event_ids=(breach, evidence)`，source revisions 与 heads 相等，state `passable`。预期提交一条 `place_passability_changed`，visibility `project`。
3. 在提交前推进 integrity revision。使用旧 source vector。预期 `place_assessment_source_stale`，所有 stream head 不变。
4. 使用未由 Facility principal 提交的 breach。预期 `place_breach_source_invalid`，零写入。
5. 认证 impact 带 `event_time=700`，独立评估带 `event_time=701`，重复命令在更晚 tick 重试。预期 impact 与 Facility 派生事件保持 700，评估与 Presence 派生事件保持 701。
6. 认证 input 缺 `event_time`，请求 `as_of_tick=700`。预期历史 reader 返回 unknown，不使用当前 Place state 替代。
7. Organization qualification 在 tick 10 grant、tick 30 到期。`as_of_tick=29` 允许，`as_of_tick=30` denied。缺资格或损坏 receipt 统一 `read_as_qualification_unavailable`。
8. durable close/reopen 后运行 checkpoint + tail。预期 source revision vector、幂等 receipt 和 Place 状态与连续 replay 相同，损坏 receipt 零写入。

## 8. 验证分级

### 已验证

- Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 为 A worktree 的 `backend/app/__init__.py`。
- 定向测试命令覆盖 Facility integrity、分层 Facility、signed physical input、Place passability、M6-5 siege 和 EventSchema registry，共 `112 passed, 6 warnings`。原始输出见 `F:/paralls-verification/thread-a/m2-2-facility-presence-source-contract-20261201-01/focused.log`。
- 选择文件 `docs/verification/selection/m2-2-facility-presence-source-contract.json` 固定上述 112 个 pytest 节点。
- 现有代码已验证签名、Owner、schema、source revision、幂等回放、durable reopen 和拒绝零写入边界。

### 仅静态

- Owner/scope/visibility/selector、事件字段、EventSchema factory、FactType registry、Gateway/L5 和调用者枚举来自代码与 `rg`/AST 范围证据。
- `as_of_tick` 与角色/阵营资格合同依赖已交付的 Organization `qualification_at`，Facility/Presence 的主体 reader 尚未存在。

### 未覆盖或仍阻塞

- B-owned 正向 `GameplayReadAs`、跨角色/跨阵营隔离的运行测试。
- Facility/Presence 的主体 `as_of_tick` reader、checkpoint + tail 联合读取测试。
- 生产 Gate 数值、实时 Unreal transport、完整 siege、冻结五组选集、全量 backend 和 Harness all。
- 未发现可据以声明 M2-2/U7 完成的证据。

## 架构图

```mermaid
flowchart LR
  UE[签名物理输入] --> SI[SiegePhysicalInputAuthority]
  SI --> FI[Facility/Production Owner]
  FI --> F[Facility Pool facts]
  F --> PR[Presence assessment]
  PR --> P[Place passability stream]
  O[Organization qualification] --> RA[B GameplayReadAs]
  F --> RA
  P --> RA
  RA --> R[可信读取结果]
```

## 顺序图

```mermaid
sequenceDiagram
  participant UE as 物理输入
  participant SI as Input authority
  participant F as Facility owner
  participant P as Presence owner
  participant B as GameplayReadAs
  UE->>SI: signed impact + event_time
  SI->>F: immutable input event
  F->>F: pin layer/source revisions
  F->>P: breach/impact evidence
  P->>P: require independent assessment
  P->>B: Place source stream + receipt
  B->>B: qualification_at(as_of_tick)
  B-->>B: allowed / denied / unknown
```

## 数据流图

```mermaid
flowchart TD
  I[authority_ref, receipt, physics_tick, event_time] --> V[签名与 schema 校验]
  V --> S[source event + source revision]
  S --> L[Facility layer projection]
  L --> A[Presence assessment]
  A --> T[event_time <= as_of_tick]
  Q[Organization qualification history] --> T
  T -->|全部可验证| Y[read_as result]
  T -->|缺时间/资格/revision| U[unknown + zero write]
```

## 9. 已验证的分层破口、时点与持久恢复

本轮新增证据位于测试提交 `386bdd8700b06d73598c441285848b43718a17e2`，沿用已登记节点 `backend/tests/test_facility_gate_layered_runtime.py::test_impact_presence_recovery_settles_durable_assessment_without_double_damage`。测试通过 `build_m6_5_siege_runtime` 和严格 Stormnight EventSchema，使用测试 Gate 数值和签名输入。

| 世界 tick | 事件与读取预期 |
|---|---|
| 700 | 签名 impact 与 Facility integrity breach 登记为 700。此时独立 Presence 评估尚未提交，Place 仍为 `unknown`。保存持久检查点。 |
| 701 | 独立签名 Presence assessment 登记为 701，随后模拟进程关闭。 |
| 900 | SQLite 重开后，恢复入口使用原评估 tick 701 提交 Place，得到 `passable`。保留 impact 与评估的事件 ID，事务读取向量等于事件中的 `read_stream_revisions`，其中 integrity 项指向已提交 breach 的 revision。 |

检查点后的两条事件是已签名的 assessment 与恢复写出的 Place 状态。完整回放与检查点加尾部回放在状态、来源 revision、应用事件 ID 和投影哈希上一致。再次恢复为 `duplicate_replayed`，SQLite 快照无变化。B 可直接复用此节点的已持久化输入验证 `as_of_tick=700` 与 `701` 两侧的结果，再加入 Organization role/faction 资格、隔离和过期向量。当前态 `state(GATE)` 的断言与通用回放等价均已验证，B 的主体历史 reader 和生产 session/clock 接线待验收。

定向命令在 A 根目录运行，`PYTHONPATH` 指向 A 的 backend。Python 3.12.2、SQLite 3.43.1，`app.__file__` 已核验。TEMP、TMP、TMPDIR 和 pytest basetemp 位于 F 盘。

```powershell
& D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp F:/paralls-verification/thread-a/presence-recovery-checkpoint-20261204-02/pt backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_siege_physical_input_runtime.py
```

结果 `92 passed, 6 warnings in 3.86s`，退出 0。两份登记选择集由 `compare_selection.py` 对比，Facility/Presence source contract 为 `selected=112 problems=0 improvements=0`，layered execution 为 `selected=29 problems=0 improvements=0`。原始日志目录为 `F:/paralls-verification/thread-a/presence-recovery-checkpoint-20261204-02/`。

冻结 shared-replay 为 selected=990 problems=0 improvements=0。全量 backend 与 Harness all 本轮未运行。
