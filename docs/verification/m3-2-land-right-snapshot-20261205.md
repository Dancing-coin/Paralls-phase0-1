# M3-2 LandRight 单前缀读取与验证

## 设计与执行依据

基线 `30733c9fdec5697c79f728f229a579b1d4c63561`。按正式迁移计划 M3-2 逐域推广 head-keyed StoreReadSnapshot。持续授权允许 A 自主选择本域实现。本单元选择 LandRight transfer 一次捕获事件元组，Ownership revision、Ownership/Credential/Inventory 投影及 presentation 均由该元组计算。提交继续校验该前缀的 revision 向量。

沿用 `CredentialPresentationValidator.verify_right_holder_presentation`，它捕获 snapshot 后委托新增的 `verify_right_holder_presentation_from_events`。LandRight 调用后者复用自己的事件前缀。该入口服务可信内部 Owner 调用，借用事件模型须保持只读。StoreReadSnapshot 的私有 Store 锁/group 状态依赖见首个采用证据。Owner 归属和持久事件字段沿用现有合同。

### 架构图

```mermaid
flowchart LR
  Store[当前 EventStore] --> Snapshot[当前 StoreReadSnapshot]
  Snapshot --> Transfer[本轮 LandRight transfer]
  Transfer --> Projectors[本轮 同前缀领域投影]
  Transfer --> Presentation[本轮 from_events presentation]
  Transfer --> CAS[当前 revision CAS 提交]
  Future[待实施 其他 writer 采用]
```

### 时序图

```mermaid
sequenceDiagram
  participant T as LandRight
  participant S as StoreReadSnapshot
  participant P as Projectors 与 presentation
  participant E as EventStore
  T->>S: 本轮捕获事件前缀
  S-->>T: 单一 tuple
  T->>P: 复用 tuple 检查权利与凭证
  P-->>T: 判定与来源 revision
  T->>E: 当前 CAS append
  E-->>T: 提交或 revision_conflict
```

### 数据流图

```mermaid
flowchart TD
  History[当前持久历史] --> Cut[本轮有界事件元组]
  Cut --> Revision[本轮 Ownership 与读取向量]
  Cut --> Decisions[本轮权利 凭证 持有位置判断]
  Decisions --> Batch[当前 transfer batch]
  Revision --> Batch
  Batch --> Store[当前 Store 原子校验与提交]
```

## 单任务实施计划

使用 executing-plans 与 test-driven-development。本任务同时消费既有 snapshot 和 presentation 机制，无跨任务新接口。文件范围为 credential_runtime.py、land_right_runtime.py、g3_credential_fixture.py、本域新增测试、本证据、选择集与协调文档。

- [x] 新增 `test_land_right_read_snapshot.py`，以真实内存/持久 Store 验证一次事件读取、所有投影输入元组身份一致、捕获后凭证撤销导致 CAS 拒绝、重复命令不再读取，以及重开后可转移并可全量重建。
- [x] 运行新增测试，记录旧实现的失败。原始目录使用全新 F 盘路径，所有 temp 变量核验在 F 盘。
- [x] 在 Credential validator 增加可信 from_events 入口；LandRight 采用一次 snapshot 并从该前缀计算 Ownership head。保持现有错误码、batch payload、幂等摘要和旧事件兼容合同。
- [x] 定向运行本单元、Credential、LandRight revision vector、declared replay 与 closure 测试。精确 v1 batch 字节合同继续由已有测试验证。
- [x] 登记新增选择集，执行五组冻结选集与全部单元选集、backend 全量及 harness all。如有失败，保留原始结果并与父基线对照。
- [x] 独立 review、G6、准确路径暂存并核对，提交推送 A 分支，登记 SHA 与未做项。

Review 重点为撤销发生在 cut 之后的拒绝零写入、相同服务对象跨 head 刷新、重复命令先于 snapshot、durable 重开无进程缓存依赖，以及旧 v1/v2/v3 的读向量兼容。全量/门禁结果和 U1–U11 状态在执行后追加。

## 环境与定向证据

已验证，Python `3.12.2`，SQLite `3.43.1`，解释器 `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`。每次 pytest 前设置当前 worktree 的 `PYTHONPATH` 并核验 `app.__file__=F:/codex-temp/a-pool-foundation-20261204/backend/app/__init__.py`。TMPDIR/TEMP/TMP 同时设置为短 F 盘目录，Python 实际 tempfile 根已核验。原始输出位于 `F:/paralls-verification/thread-a/m3-2-land-right-20261205-01/`，复跑脚本 `verify.py`。

新增回归测试先运行旧实现。初次测试误用 AppendBatchResult 属性名，修正为既有 `idempotency_status` 后，RED 为 `8 failed, 3 passed, 2 warnings in 0.58s`，退出 1。八项失败分别覆盖两个 Store 的重复读取、捕获后撤销、缓存刷新和缺失的 from_events 入口。三项既有行为通过，保留为重复派发和持久重开的回归保护。原文 `red.txt` 与 `red-corrected.txt` 分别保留。

实现后运行以下命令，`56 passed, 2 warnings in 2.09s`，退出 0，原文 `focused.txt`。警告来自既有 Starlette/httpx 与 AnyIO 弃用提示。

```powershell
python -m pytest backend/tests/test_land_right_read_snapshot.py backend/tests/test_credential_runtime.py backend/tests/test_credential_v2_land_right_revision_vector.py backend/tests/test_credential_declared_replay_consumers.py backend/tests/test_credential_reference_chain.py backend/tests/test_credential_reference_rebuild.py backend/tests/test_adventure_basic_closure_evidence.py backend/tests/test_store_read_snapshot.py -q
```

已验证，内存和 Durable 两种 Store 正常转移时仅一次事件读取，六个真实 projector 接收同一元组。捕获之后经真实 Credential writer 撤销，LandRight 的前置判断使用捕获的前缀，append 返回 `revision_conflict`，撤销记录保留且转移零写入。相同服务缓存随 head 更新，重复命令先行返回；持久重开后转移和重复请求正常，Ownership 全历史重建指向新持有者。现有 v1 batch 字节对照和 v1/v2 混合 revision 向量测试已复跑。完整 checkpoint + tail 组合本单元未新增验证。

## 调用边界与兼容性

仅静态，`readers-rg.txt` 保存对 `backend/app`、`backend/tests` 与 `scripts` 的符号及事件名称匹配。匹配范围包含测试和验证消费者，动态调用与别名未穷尽。

| 路径与位置 | 当前调用与影响 |
|---|---|
| `backend/app/gameplay/credential_runtime.py` 170、177 | 旧 presentation 方法捕获一次 snapshot 后委托 from_events；新入口只接受可信内部传入的只读前缀 |
| `backend/app/gameplay/land_right_runtime.py` 99、120、199 | transfer 捕获前缀、委托 presentation、使用前缀 revision CAS；事件及幂等摘要沿用既有构造 |
| `backend/app/gameplay/adventure_basic_reference.py` | 既有 LandRight 创建与 transfer 消费入口，未增加主体读取权限 |
| `backend/tests/test_credential_v2_land_right_revision_vector.py` | v1 batch 字节、fenced v1 读取及 v2 混合向量回归保护 |
| `backend/tests/test_credential_declared_replay_consumers.py` | seal/deed 消费区分与 closure 重放回归保护 |

事件类型、版本、payload、digest 与 result_digest 无迁移。新入口不自行读取 Store，调用方负责可信来源和只读借用。源模型仍可变，其他不受信任调用方接入未做。StoreReadSnapshot 首个采用所述 `_lock`/`_group_connection` 私有依赖继续存在。向量在 append 时校验，捕获后相关写入按既有 CAS 拒绝，调用方仍可使用原来的重复命令合同。

独立审查已完成，只读 reviewer 检查 StoreReadSnapshot、memory/durable 读取和 CAS、v1/v2/v3 revision 向量及新增测试，未发现有证据的新增正确性或安全问题。审查没有运行测试。

## U1–U11

| 项 | 状态 |
|---|---|
| U1 | 仅静态，沿用现有 Owner；完整声明迁移未做 |
| U2 | 仅静态，沿用现有 FactType；无新增事实 |
| U3 | 无新增事件/schema，P-3 图运行断言本单元未新增 |
| U4 | 已验证，LandRight 正常入口采用 snapshot，并与 presentation 共享单一前缀；digest、pinned_revisions、幂等前缀沿用 |
| U5 | 已验证持久重开和源事件重建；完整 R1/R2/R3 及 checkpoint + tail 组合本单元未做 |
| U6 | rg 名称枚举仅静态；跨域前缀、撤销/CAS、旧 v1 batch 和混合 revision 专项已验证 |
| U7 | 内部 Owner 写入前置读取；面向主体的 read_as/visibility 迁移本单元未做 |
| U8 | 新规则包或 Resolver 迁移本单元未做；既有 reference chain 测试已运行 |
| U9 | 已验证定向 56 项、十四组选集零差异；组合全量退出 1、24 个既有失败签名；harness 环境阻塞，详见下文 |
| U10 | 本证据列出代码/数据文件与证据等级，剩余范围显式记录 |
| U11 | 新选择集 `selection/land-right-read-snapshot.json`，17 节点含正常、拒绝、并发变更、幂等和重开 |

代码文件为 `backend/app/gameplay/credential_runtime.py`、`backend/app/gameplay/land_right_runtime.py`、`backend/tests/g3_credential_fixture.py` 和新增 `backend/tests/test_land_right_read_snapshot.py`。数据文件为上述选择集。文档文件为本证据、board、handoff 和 daily。其他 writer 的 snapshot 采用、性能基准、跨版本存档、外部在线进程和可见场景本单元未做。

## 选择集与组合全量

已验证，`verify.py` 按冻结五组及全部已登记单元选择集串行执行 `compare_selection.py --repo <本 worktree> --selection <选择集> --output <独立目录>`。命令、导入路径和原始数字分别在各组 `*-summary.txt`，汇总 `selection-results.json`。十四组共 1,332 选择项，组间存在重叠。

| 选择集 | selected | problems | improvements |
|---|---|---|---|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |
| holdings | 11 | 0 | 0 |
| land-right-read-snapshot | 17 | 0 | 0 |
| life_state | 12 | 0 | 0 |
| m2-2-organization-qualification | 33 | 0 | 0 |
| m2-2-read-as-inputs | 19 | 0 | 0 |
| m2-2-read-as-session | 21 | 0 | 0 |
| ownership-incremental | 14 | 0 | 0 |
| pool | 25 | 0 | 0 |
| store-read-snapshot | 11 | 0 | 0 |

未提交工作区组合全量运行 `run_baseline.py --repo <本 worktree> --output <原始目录>/backend-full --freeze`，原文 `backend-full-console.txt`。实际收集 10,609 节点，`24 failed, 10581 passed, 2 skipped, 2 xfailed, 239 warnings in 1315.56s`，退出 1。runner JSON 将 skipped/xfail 合为四项，pytest 原始摘要保留两种状态。`environment.json` 的 `source_unchanged=true`，collection errors 为零。该结果对应本单元未提交组合状态。

`analyze.py` 以节点、阶段和异常类型比较失败签名，原始 `failure-comparison.json`。相较上一 M3-2 全量，added=0、removed=8。移除项为七个 nested evidence 的 FileNotFoundError 和一个 hard-kill 的 PermissionError。相较 M2-4 全量，added=0、removed=0。此前七项长临时路径问题本次使用短 F 路径后通过；单项权限问题根因仍未核实。24 个既有失败继续保留，完整 backend 回归状态为未通过。

## Harness 与门禁

已验证，backend 全量结束后串行执行 `harness.py --profile all --python-exe <上述 Python> --export-evidence <原始目录>/harness-all`，原文 `harness-console.txt`、`harness-exit.json`。五个 profile 通过，character-agent-execution 缺少 Godot executable，状态 blocked/environment，后续 74 个 profile 未执行，退出 1。`cleanup_status=passed`，其运行临时根已回收。真实引擎、外部部署及场景效果未覆盖。

G1 仅涉及 A 自有 Credential/LandRight、对应 fixture/测试、选择集和协调证据。G2 沿用既有断言和错误码，基线节点合同无本单元修改。G3 无新增或修改的持久事件，图运行断言本单元未新增。G4/U11 状态见上表。G5 选择集无新增失败，组合全量保留 24 项既有失败，harness 仍有环境阻塞。G6 和提交后复验随后登记。integration 独立依赖闭包及 revert 演练未核实。

G6 已验证，P-1 四类规则扫描本单元九个文件，零命中；原始 secret-scan.json 含“是否已公开”列。git diff --check 与 .harness 状态在提交前再次核验。

清理失败单列。自动工具策略拒绝递归删除本轮拥有的 F:/ptlr1、F:/ptlr2、F:/ptlr3、F:/ptlrh1，理由 blocked by policy。目录保留，harness 自有运行根已经由 harness 回收并报告 cleanup_status=passed，导出证据保留在 F 盘。

实现与证据提交 `d3bdf1c1d4cddb4b73b34cc52fd9bfb5e806e892`。提交后新选择集复跑 `selected=17 problems=0 improvements=0`，退出 0，原始 `F:/paralls-verification/thread-a/m3-2-land-right-20261205-01/committed-console.txt`。全量仍按前述未提交组合证据记录，该提交全量未单独重跑。可整体 `git revert d3bdf1c1d4cddb4b73b34cc52fd9bfb5e806e892`，回退演练未运行。提交前文档 harness 退出 0、cleanup_status=passed，原始 docs-precommit-console.txt；.harness 无改动，实际目录未见本轮产物。分支交付包含既有 snapshot 前置，脱离 A 历史的 integration 最小闭包本单元未核实。
