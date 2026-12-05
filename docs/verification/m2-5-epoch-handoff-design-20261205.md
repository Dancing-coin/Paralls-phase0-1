# M2-5 在线 authority epoch 交接设计

- 日期 2026-12-05。状态为 awaiting-user-review。实现须按 AUTONOMY §二取得存储核心授权。
- 代码基线 `39cd563c68b3c0657b6337ad3bf0cb07a5eb799a`，A 分支 `thread-a/morale-read-dependencies-20261204`。
- 上位依据为文档仓库迁移计划 M2-5/M2-6、`docs/architecture-v2/01-内核/03-权威栅栏与提交.md` 的交接顺序和 K2/K8。外部文档只读。
- 本文补充 `g2-visibility-budget/epoch-design.md`。该旧文记录首流 `population-cadence:<world_ref>` 与离线独占升级决定，但其“Store 尚无 epoch”代码描述已过时。历史首流选择沿用为本设计建议，在线实施授权仍待决定。

## 1. 目标与方案选择

目标是在同一数据库上的旧、新可信 backend writer 之间交接一条已登记物理流，冻结期间保持提交结果可核对，崩溃恢复后从已确认边界继续，并对双 writer 成功证据告警和对账。

A 建议在现有 EventStore 内扩展持久交接状态，和 authority tuple 在同一事务内转换。这样冻结与 append 能共享线性化点。已存在的离线独占升级适用于部署停机，在线交接仍需新增状态合同。单独在 publisher 内放冻结标记容易被另一个 Store 实例绕过，因此方案选择 Store 统一检查。此选择是 A 的设计建议。

首单元限制为同库、单物理流单 scope。跨数据库迁移、远程能力签发、UE 权威和角色智能体部署后续另行设计。数据库任意 SQL 写权限由可信部署边界管理。玩法 Owner 登记沿用现状，交接归 L4 平台控制面。

## 2. 已有代码与证据

| 能力 | 状态和证据 |
|---|---|
| tuple 登记/查询/原子升代 | 已实现。`backend/app/gameplay/event_store.py` 内存入口 191–215，durable 1106–1132，append 1332 附近。tuple 含 stream_id/scope_ref/epoch/writer_ref |
| Store 提交栅栏 | 已实现。`_prepare_append` 275 起。所有实际受保护写流必须有恰好匹配的旁置 authority context，普通 append 也检查 |
| 精确重试 | 已实现。同键同 digest 返回原 receipt，位于 authority 检查前。同键异 digest 返回 `idempotency_key_reused` |
| 拒绝码 | 已实现为 `authority_context_invalid`。正式文档写 `stale_epoch`，差异待单独登记合同，当前测试断言沿用 |
| durable/snapshot | 已实现 authority_streams、schema v4/snapshot v3。事务使用 BEGIN IMMEDIATE，旧快照与回退已有测试 |
| 生产 publisher | 仅静态。`runtime_publication.py` 137 定义 cadence 流，673 附近构造 admitted 事件，690 append 未传 authority_contexts；main.py 792 装配 |
| 恢复 | 仅静态。publisher `_restore` 285 起、`_confirm` 392 起、checkpoint 保存 429 起，`_hydrate` 526 起；已有 confirmed cadence/receipt/outbox 关系 |
| 在线交接 | 未做。尚无持久冻结、pending/reconcile/activate、交接 manifest、可信外部 control head 和成功提交的 authority 审计历史 |

已验证现有 Store 合同的命令如下。运行目录为当前 A worktree，运行前设置 PYTHONPATH、TMPDIR、TEMP、TMP 到对应 F 盘路径并核验 import/tempfile。

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-pool-foundation-20261204\backend'
& 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe' -m pytest backend/tests/test_authority_epoch_fence.py backend/tests/test_authority_epoch_snapshot.py --basetemp F:\ptaepoch1 -q
```

原始结果 `28 passed, 2 warnings in 0.94s`，退出 0。Python 3.12.2、SQLite 3.43.1。输出在 `F:/paralls-verification/thread-a/m2-4-ownership-20261205-01/epoch-existing-contracts.txt`。静态命令与行号输出在同目录 `m2-5-static-inputs.txt`。这些测试只覆盖现有栅栏。

## 3. 架构边界

图中“现有”和“拟新增”分别标注实现状态，“后续”标注延期范围。

```mermaid
flowchart LR
  O[现有 cadence publisher] --> S[现有 EventStore append 和 epoch tuple]
  N[拟新增新 writer 恢复入口] --> S
  C[拟新增可信 L4 handoff 管理器] --> J[拟新增 Store 交接 journal 与冻结检查]
  J --> S
  S --> DB[(现有 SQLite 事件 receipt outbox checkpoint)]
  J --> DB
  D[拟接入部署可信 control head] --> C
  X[后续跨库迁移和远程授权] -.后续.-> C
```

```mermaid
sequenceDiagram
  participant O as 旧 publisher
  participant C as 拟新增 L4 管理器
  participant S as Store
  participant N as 新 publisher
  C->>S: preparing，持久受理冻结意图和 operation
  C->>O: 冻结新受理并排空已受理窗口
  O-->>C: receipt 与待处理输入清单
  C->>S: pending，CAS 冻结并捕获最终 cut
  S-->>C: 持久冻结和边界
  C->>S: reconcile，核对未知 receipt 和恢复证据
  S-->>N: 已提交前缀及 tail 和待处理清单
  N-->>C: 恢复确认及证据摘要
  C->>S: activate，原子升代和记录新 writer
  S-->>N: 激活 receipt
  N->>S: 新 tuple 提交
  O->>S: 旧 tuple 迟到提交
  S-->>O: authority_context_invalid
```

```mermaid
flowchart TD
  I[可信已受理命令及世界窗口输入] --> M[拟新增恢复 manifest]
  E[现有 committed 事件 receipt outbox] --> M
  P[现有 checkpoint 与完整 tail] --> R[拟新增恢复核对]
  M --> R
  H[部署可信 control head] --> R
  R --> A[拟新增 Store 原子激活]
  A --> T[新 epoch tuple]
  T --> W[恢复后的 publisher 写入]
  U[缺失证据或结果未知] --> B[保持冻结等待对账]
```

## 4. 持久状态和事务合同（拟新增）

复用 authority_streams 为当前写权的唯一依据。拟新增 Store 内控制面 journal 记录 operation_id、stream/scope、旧 tuple、新 writer、目标 epoch、phase、phase_revision、cut、manifest digest、恢复确认 digest 和激活结果。journal 记录交接过程，当前写权从 authority_streams 读取。

拟新增 `pending`、`reconcile`、`activate` 三个管理入口，可信装配持有调用权。具体 Python 类型名与迁移 SQL 留给获批后的实施计划确定。

1. 管理器先持久登记 preparing 状态，再要求旧 publisher 停止新受理，排空已接受窗口。preparing 表示受理冻结、尚可排空提交，pending 表示 Store 新写冻结。可信启动和受理入口必须检查 preparing，重启保持受理冻结，禁止自动恢复 intake。排空到调用方确认的 integration window 边界，记录待处理输入与 obligation。排空失败保持受理冻结并报告未知。
2. pending 在一个 Store 写事务内 CAS 原 tuple 和 operation 身份、冻结受保护流，并捕获最终 stream revision/global cut。排空与冻结之间出现的已提交写入纳入最终 cut。所有 Store 实例的新写必须读持久 phase。精确重试仍返回原 receipt。
3. reconcile 在冻结状态核对最终 cut、manifest、receipt、checkpoint+tail、未投递 outbox 和可信 control head。未提交输入只按可信持久来源恢复。仅同一 operation、同一阶段摘要允许幂等继续，摘要冲突明确拒绝。
4. 新 writer 在冻结状态恢复到最终确认边界并产生恢复确认。activate 同一事务 CAS phase/revision 与旧 tuple，记录目标 epoch/writer、激活结果及审计记录。epoch 严格增加。新 writer 获得激活结果后开始受理。
5. activate 崩溃重试返回原激活结果。冻结后的失败保持当前 phase，管理者重试/对账。不得自动解冻旧 writer 或回退 epoch。

append 的新增 phase 检查放在既有 receipt 精确重试之后、事件与 outbox 写入之前。拟新增冻结拒绝码 `authority_handoff_pending` 仅用于新写。旧 tuple 激活后继续使用现有 `authority_context_invalid`。所有拒绝必须零事件、零 head、零 receipt、零 outbox 写入。

多流批次只要一条写流冻结就整体拒绝。只读 revision 依赖沿用原 CAS 合同。保护 tuple 同当前 principal 权限一起检查，writer_ref 字符串由可信进程装配，网络 payload 不能签发。

### 4.1 既有管理入口与导入导出

同一物理流同时只允许一个活动 operation。preparing/pending/reconcile 期间，既有 register/update 管理入口必须在同一事务检查 journal，拒绝绕过交接直接修改 tuple。相同 operation 和相同请求摘要返回原结果，第二个 operation 或同身份异摘要明确冲突。激活由指定管理入口执行。现有离线升代 API 在无活动 operation 时保留合同。

manifest 的完整规范化内容存于同一 Store 的不可变控制面记录，journal 保存其身份和 digest。输入可引用已存在的事件/receipt，但引用目标必须持久存在且摘要可验证。仅缓存、外部临时路径或孤立 digest 无法支持恢复。

snapshot/export/import 必须同时包含 journal、完整 manifest、提交审计和关联 tuple/receipt。内存及 durable 重开保持 phase，冻结状态不得因导入消失。旧快照缺这些新增字段且没有活动交接时按明确版本迁移读取。无法证明恢复的 control head 新鲜度或关联完整性时保持冻结并拒绝激活。跨版本降级打开新增 schema 的行为必须显式拒绝。新格式迁移与读取方枚举列入核心实施范围。

## 5. 恢复证据与尚缺输入

manifest 至少锚定最终 stream revision/global cut、已提交 transaction/receipt、已接受而未终结命令、开放 obligation、outbox cursor、checkpoint 身份/摘要与 tail 范围、版本化输入引用和新 writer 恢复确认。receipt 存在则按已提交处理，明确未提交的输入才可重做，读取错误或未知结果保持冻结。

`RuntimeCadencePublisher` 当前 `_records` 有界缓存、`_prepared_event` 和 prepared frame 属进程状态。已提交 admitted record、receipt/outbox 与恢复 checkpoint 可重建的部分已有代码。崩溃前仅在内存受理的 cadence/个人输入是否有持久上游来源，本轮未核实。实施前必须枚举 scheduler→publisher 的受理边界。缺持久来源时，新增持久受理记录属于后续获批范围，不能以空清单声称没有待处理输入。

部署方须提供可信、单调的 control-head 接口及身份绑定，能识别恢复了陈旧整库备份的情况。同一数据库里的 tuple/checkpoint 随备份一起回退，无法单独证明新鲜度。A 可定义接口与 fail-closed 缺失测试，真实来源和部署保管由项目负责人/部署方指定。缺该来源时允许验证同库在线 handoff 子集，备份恢复激活保持阻塞。

双 writer 同 epoch 的历史核对需要已成功 batch 与当时 authority tuple 的持久关联。现有事件/receipt 没有该旁置上下文。建议追加 Store 内提交审计元数据并在 append 事务内保存，旧 batch 保持未核实。检测相同 stream/scope/epoch 的不同 writer 成功记录后告警、冻结、进入 reconcile，已有 committed 事件留待领域补偿裁定。

## 6. 首流装配合同（拟新增）

采用旧设计记录的 `population-cadence:<world_ref>` 作为建议首流，一流一 scope。scope 的具体序列化格式、初始 epoch、可信 writer_ref 及 control-head 装配须在实施计划中锁定。main.py 创建 publisher 时注入 typed authority context/provider，publisher 的真实 admitted batch append 携带上下文。注册和激活由可信管理入口执行。

`revoke_cadence` 写 `population-cadence-revocation:<world_ref>`，属于另一物理流，需要单独决定保护范围。本文首流仅覆盖 admitted 流及同 batch outbox。域 dispatcher 的独立流继续遵循各自权限。世界确认推进、checkpoint 保存与 outbox 投递必须位于 committed receipt 之后，失败时通过既有记录恢复。

## 7. 实施后必须验证的矩阵

| 场景 | 预期 |
|---|---|
| 同库两个 Store 并发 append/pending | pending 前已提交写纳入 cut，pending 后新写明确拒绝 |
| 已受理窗口排空与未知结果 | receipt 核对，缺来源或结果未知保持冻结 |
| 每次 phase 提交前后 crash/reopen | 同 operation 重入，摘要冲突拒绝，epoch 不回退 |
| 冻结/升代后的精确幂等重试 | 返回原 receipt，事件/outbox 数量不增 |
| 激活前新 writer、激活后旧 writer | 拒绝且零写入 |
| checkpoint+tail 与未投递 outbox | 恢复相同确认 revision，投递沿用既有去重合同 |
| 陈旧备份/缺 control head | 阻止恢复激活，显式报告缺证据 |
| 双 writer 同 epoch 审计 | 告警并冻结，历史不足标 unknown |
| 多流批次任一流冻结 | 整批零写入 |
| 旧未保护流和旧存档 | 旧内容可读，默认合同兼容，保护规则由可信登记启用 |

以上矩阵尚未实现或运行。后续拆成 Store 状态/原子性、cadence 装配、可信恢复/双 writer 核对三个小单元，每单元独立证据。冻结五组选集加全部登记选集、共享机制全量及 P-1/P-3 按各单元实际变更执行。

## 8. DoD、授权与交付状态

| 项 | 结论等级与状态 |
|---|---|
| U1 | 仅静态，沿用 L4 控制面归属，未新增玩法 Owner |
| U2/U3 | 未做新 FactType/EventSchema，后续控制面数据模型待批准 |
| U4 | 仅静态，publisher/main/Store 入口已定位 |
| U5 | 现有 epoch snapshot 测试已验证，在线恢复未做 |
| U6 | 仅静态，rg 入口清单已保存 |
| U7 | 未做，本设计不扩展角色读取资格 |
| U8 | 未做规则包迁移 |
| U9 | 已验证现有栅栏 28 项，在线矩阵未做 |
| U10 | 设计/阻塞写入 board、handoff、daily |
| U11 | 未做新增单元选择集，待实施产生可执行节点 |

需要负责人决定的明确范围为 `event_store.py` 的控制面 journal、冻结检查、原子激活和提交审计元数据及其 durable schema 迁移。models.py 若需要新持久模型须在实施计划列出后授权。可信外部 control head 的部署来源仍需部署方输入。原事件、receipt 和 digest 的兼容性必须在实施前枚举读取方。

M2-5 设计提交后等待审阅，相关实现保持阻塞。M2-6 依赖此授权与首流在线装配确认。全文新增能力均为拟议，现有 28 项测试未证明在线交接完成。本文文档提交可独立回退，运行行为无本单元改动。全量与冻结选集本设计单元未运行，文档检查结果另记 daily。


只读 builder check 已完成，指出持久冻结前崩溃、旧管理 API 绕过和快照完整性三项缺口。本版新增 preparing 持久意图、管理入口互斥和完整 manifest/snapshot 合同。上述为 A 的设计选择，等待核心实施授权。
