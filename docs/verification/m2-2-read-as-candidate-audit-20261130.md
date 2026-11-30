# M2-2 `read_as` 候选筛选与验证证据（2026-11-30）

## 决定与范围

本轮可交给 B 验证的正向 FactType 批次为当前已接入生产 `GameplayReadAs` 的 Information recipient-private report 链：

- `fact:information:siege:report`，Owner `Information`，scope `{report_ref}`，visibility `private` / `channel=report` / `permanent`，selector `recipient_of(subject)`，schema `gameplay.information.siege_report_published@1`。
- `fact:information:siege:report_knowledge`，Owner `Information`，scope `{report_event_id}`，visibility `private` / `channel=report` / `permanent`，selector `recipient_of(subject)`，schema `gameplay.information.knowledge_updated@1`。

两者是一个可执行的现有 reader 批次，不是新增 reader。当前没有第二个可开放的 faction/role selector FactType，因为尚无满足 `as_of_tick` 的主体资格来源。Morale 是下一个优先候选，它有权威 Pool 写入、casualty refold 和 `gameplay.pool@1`，但没有 Organization-owned 历史资格流。Presence 已有 breach/impact 到 passability 的部分生产链，但来源事件时间可缺失，主体资格流与 `GameplayReadAs` reader 也未提供。候选逐项合同和边界见 `m2-2-read-as-next-batch-contract-20261130.md`。本审计没有推断新 Owner、资格流、EventSchema 或生产 Gate 参数。

## 候选筛选

| FactType | 已确认权威生产来源 | selector / 历史资格 | 决定 |
|---|---|---|---|
| `fact:information:siege:report` | Information 发布事件和 recipient reader | 通过可信 session actor 绑定收件人；无 faction/role selector | 当前正向支持 |
| `fact:information:siege:report_knowledge` | Information delivery 后 knowledge 更新事件和 recipient reader | 同上 | 当前正向支持，作为 report 因果 companion |
| `fact:unit:garrison-east:morale` | Morale Pool commit 与 casualty refold | 缺 Organization-owned faction/role 历史资格；现有 delegation/roster 仅按 `global_sequence` 重建 | 正向 selector 阻塞，只验证 unavailable 边界 |
| `fact:place:gate-03:passability` | Presence changed/confirmed；Facility breach/impact 输入链 | 来源时间可缺失，缺主体历史资格与 reader | 阻塞，只验证 unavailable 边界 |
| `fact:facility:gate-03:integrity`、`durability`、`latch-durability`、`latch` | 规则包登记，schema 引用 Pool v1 或 machine transition v1 | 缺主体历史资格与 subject-facing reader | 暂不支持 |
| `fact:credential:*:link` | 仅查到 credential legacy 包声明 | `role:credential_authority` 历史资格流及 reader 未发现 | 不纳入本批；legacy 包声明不证明当前生产流 |

## 资格和结果合同

Information 请求的主体来自已验证 session binding，时间取服务端 authoritative clock。WebSocket transport 不接受客户端自报 actor 或未来 tick。当前 Information 不依赖角色或阵营资格流，主体不匹配时返回空 projection。

未来 Morale/Presence faction 或 role reader 必须从相应权威 stream 按请求 `as_of_tick` 重建唯一资格状态。资格缺失、无法确定、确认不具资格、区间已到期/撤销、revision/receipt/checkpoint-tail 不匹配均 fail closed，零写入。合同统一使用 `read_as_qualification_unavailable`，不向调用方区分事实存在性与具体资格状态。该统一结果是未来 reader 的合同，当前代码中的同名错误码只覆盖未支持的 selector/visibility declaration，不代表资格重建已经实现。

Organization 当前 `membership_delegation_recorded@1` 仅提供 `global_sequence` delegation/roster 历史。事件没有有效 world tick，也没有直接表达 faction qualification。它与 `organization_garrison_roster_at` 不能充当 `as_of_tick` 资格事实源。Facility/Presence 若来源事件缺少有效时间，历史 passability 保持 unknown，不允许以当前状态回填。

## 读取方、生产者、回放和未覆盖方

以下是限定源码扫描的静态结果，行号以本轮代码为准。完整匹配在原始 `rg`/AST 日志中。

| 类别 | 证据 | 结论 |
|---|---|---|
| Information 生产者 | `backend/app/gameplay/information_runtime.py:149,317,406,510,540`；调用见 `m6_5_siege_runtime.py:261,559` 和 `main.py:3090` | report 发布、recipient report 读取、knowledge 读取及 delivery/knowledge 更新 |
| 正向 `GameplayReadAs` reader | `backend/app/gameplay/read_as.py:17,53,81-121`；调用见 `information_runtime.py` 的两个 recipient reader | reader map 只登记 Information report 与 report_knowledge。Morale/Presence 未登记，当前返回 reader-unavailable |
| 主体与时钟接线 | `backend/app/main.py:358,5576,5624,5582,5630` | 两个 Information WebSocket 入口使用 session actor binding、lease 和服务端 world tick。没有通用 Morale selector transport |
| Morale 生产与 roster 消费 | `backend/app/gameplay/morale_refold_runtime.py:94,131`；`organization_government_runtime.py:7496-7538`；`organization_government_social_platform_runtime.py:115-170` | casualty refold 读取死亡位置上的守军 roster 并提交 Pool；delegation roster 按 global sequence 折叠 |
| Presence/Facility 生产和 schema | `backend/app/gameplay/place_passability_runtime.py:24`；`place_event_schema.py:10-31`；Facility 与 M6-5 位置见原始扫描 | breach/impact 到 passability 生产链存在，但不等于历史主体 reader |
| checkpoint + tail 验证参与者 | `backend/tests/test_information_replay_checkpoint.py::test_information_checkpoint_tail_replay_matches_durable_full_replay`；选择集中的同名节点 | 对 Information durable checkpoint + tail 与 full replay 有定向回归 |
| 当前未覆盖调用方 | `main.py` 仅找到上述两个 Information `read_as` 生产调用；M6-5 assembly 于 `m6_5_siege_runtime.py:575-587` 注入 Information authority | Morale/Presence 没有正向 `read_as` caller。外部文档仓库、运行时动态装配、Unreal 客户端及端到端 siege 不在本次 `backend/app`、`backend/tests` 静态扫描范围 |

测试代码及选择集节点名见 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 与 `docs/verification/selection/m2-2-read-as-next-batch.json`。静态 AST 扫描在既有结果中完成。A 当前 HEAD 与 AST 扫描 HEAD `53e25d53` 间 `backend/`、`packs/` 无差异；本轮没有把旧扫描描述成新的运行时验证。

## B 可直接运行的向量与选择集

正向批次使用 Information 七节点选择集，覆盖两个 FactType、同一事实的 recipient 隔离、历史 delivery/knowledge tick、撤销、session binding、服务端 authoritative clock 和 durable checkpoint + tail replay。Morale/Presence 五节点边界集覆盖池/refold 注册、reader-unavailable、零写入边界、Information replay 保持。

本轮 A-tip 命令由仓库根目录执行，输出分别写入唯一目录。解释器路径符合线程 A 3.12.2 基线，`PYTHONPATH` 指向 A worktree 的 `backend`，`TEMP`/`TMP` 位于 F 盘：

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP = 'F:\paralls-verification\thread-a\m2-2-read-as-candidate-audit-20261130-02'
$env:TMP = $env:TEMP
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 `
  --selection docs/verification/selection/m2-2-information-recipient-read-contract.json `
  --output F:\paralls-verification\thread-a\m2-2-read-as-candidate-audit-20261130-02\information-selection
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 `
  --selection docs/verification/selection/m2-2-read-as-next-batch.json `
  --output F:\paralls-verification\thread-a\m2-2-read-as-candidate-audit-20261130-02\boundary-selection
```

## 本轮验证结果

| 验证 | 结果 | 等级 |
|---|---|---|
| Python / SQLite / import | Python `3.12.2`；SQLite `3.43.1`；`app.__file__` 指向 A worktree `backend/app/__init__.py` | 已验证 |
| 推送前密钥检查 | `scripts/verification/check_tracked_model_secrets.py` 输出 `tracked_model_secret_offender_count=0`，但 `CHARACTER_MODEL_API_KEY`、`SIMING_LLM_API_KEY`、`SIMING_LLM_ROUTES_JSON` 均未配置，故其精确值扫描没有环境密钥可匹配。本轮暂存新增行的格式扫描输出 `staged_addition_pattern_hit_count=0`，规则与原始输出见 `F:/paralls-verification/thread-a/m2-2-read-as-candidate-audit-20261130-03/prepush_pattern_scan.py` 和 `prepush-pattern-scan.log` | 已验证，限于暂存新增行的已列格式规则 |
| Information 选择集 | `selected=7 problems=0 improvements=0`；`7 passed, 6 warnings, exit 0` | 已验证 |
| Morale/Presence 边界选择集 | `selected=5 problems=0 improvements=0`；`5 passed, 6 warnings, exit 0` | 已验证 |
| 候选 Owner/FactType/schema、读写与回放调用映射 | `rg`/AST 行号扫描；未执行新 reader | 仅静态 |
| Morale historical faction/role qualification | Organization 没有已确认的 `as_of_tick` 资格流 | 待 Organization Owner 输入 |
| Presence historical breach/impact 与主体资格 | 来源有效时点合同和资格 reader 未齐 | 待 Facility/Production 与 Presence Owner 输入 |
| 冻结五组选集、全量 backend、Harness all、生产 Gate、部署、Unreal、完整 siege | 本轮未运行 | 未验证 |

本轮 A-tip 复核原始输出：`F:/paralls-verification/thread-a/m2-2-read-as-candidate-audit-20261130-03/`，包含环境、密钥检查、两个比较器结果和运行前后工作区状态；两组选集各自的 `batch-0000` 目录包含 pytest 原始结果。密钥检查未扫描所有未知密钥来源，也不构成全仓库凭证审计。此前同一候选审计输出仍保留于 `...-02/`。静态调用匹配：`F:/paralls-verification/thread-a/m2-2-read-as-contract-final-20261130-01/source-scan.log`；AST 定义/调用：`F:/paralls-verification/thread-a/m2-2-read-as-contract-20261130-04/ast-scan.log`。

## B 开工输入与未覆盖项

- B 可立即按上述 Information 选择集复验 recipient-private 主体读取及 replay 合同。
- Morale 正向读取前，Organization Owner 需登记历史 qualification 的 Owner、FactType/selector、EventSchema、有效 tick 区间与端点语义、active/suspended/revoked 状态、source stream/revision、连续 revision、可验证 receipt 和 checkpoint + tail 恢复合同。精确事件名称和 stream 语法由该 Owner 登记，本审计不代为命名。
- Presence 正向读取前，Facility/Production Owner 需提供已提交 breach/impact 的 FactType、EventSchema、payload、source stream/revision 和有效时点；Presence Owner 需确认同一 `as_of_tick` 下 passability 输入与资格映射。
- M2-2/U7 继续未完成。未验证跨角色/跨阵营正向 selector reader、历史资格过期/撤销和资格 checkpoint + tail reader；未运行全量 backend、生产 Gate 参数、实时 Unreal transport 或完整 siege。
