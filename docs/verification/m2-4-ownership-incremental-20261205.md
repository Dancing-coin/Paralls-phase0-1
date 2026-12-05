# M2-4 Ownership 增量投影

## 范围与设计决定

基线 `207ca6f095fa0b02a755c0cdb2aa087ba3a98d4a`。依据正式迁移计划 M2-4 与 Architecture v2《三本账与投影》第四节。本单元先接入 A 自有 Ownership 的正常命令路径，其他域接入尚未做。

采用现有 OwnershipProjector reducer。投影增加向后兼容的 `cursor_global_sequence=0`，摘要维持原有事实与 revision 内容。`advance(previous, events, cut=...)` 对全局 `(cursor, cut]` 排序并核验完整连续区间，包括其他域事件。拒绝倒退、缺失与重复序号。候选状态完整归约成功后才由 service 安装。service 用锁串行推进缓存，捕获 store cut，再有界读取 tail；提交仍走 EventStore revision CAS。

当前 GameplayEvent 无独立 resolution_order 字段，本片沿用已提交 global_sequence 顺序。跨域 resolution_order 元数据合同尚未实现，本片不引入新的持久字段。既有 rebuild 仍可用于历史过滤事件，增量入口的 previous 必须来自同一完整全局前缀。缓存是可丢弃推导物，每个 service 从空态重建。checkpoint_at 仍是现有内存前缀/尾部归约接口，持久投影 checkpoint 格式尚未做。

## 结构图

```mermaid
flowchart LR
  C[已实现 Ownership commands] --> S[已实现 service projection cache]
  S --> P[已实现 OwnershipProjector.advance]
  P --> R[已实现 Ownership reducer]
  S --> E[已实现 EventStore cut / tail read / CAS]
  E --> T[(权威持久事件)]
  D[后续 其他域采用] -.-> P
```

## 交互图

```mermaid
sequenceDiagram
  participant C as Ownership command
  participant S as service cache（已实现）
  participant E as EventStore（现有）
  participant P as projector（已实现）
  C->>S: projection()
  S->>E: capture cut, read (cursor,cut]
  S->>P: advance(previous, tail, cut)
  P-->>S: complete candidate or error
  S->>S: install only on success
  S-->>C: immutable projection
  C->>E: existing revision CAS append
```

## 数据流图

```mermaid
flowchart TD
  E[(权威 EventStore)] --> T[有界全局尾部]
  T --> V[已实现 连续区间校验]
  O[旧不可变投影] --> R[已实现 复用 reducer 构建候选]
  V --> R
  R -->|成功| N[新投影与 cursor]
  R -->|错误| K[保留旧投影]
  N --> C[现有 命令授权及 CAS]
  CP[后续 持久投影 checkpoint] -.-> O
```

## 执行计划

1. 新增增量合同测试并记录 RED，覆盖全量等价、跨域交错、空尾、缺口、重复、倒退、归约失败与正常命令尾读。
2. 实现 Ownership 投影游标、advance 和 service 原子安装，保持事件/schema/摘要及旧 rebuild 调用合同。
3. 定向验证持久重开、幂等、失败零写入、并发和显式重建。登记选择集，跑冻结五组、全部已登记组和 backend 全量；尝试 harness all 并记录环境与范围限制。
4. 更新本文件 U1–U11、daily/handoff/board，检查范围和密钥，仅提交推送 A 分支。

## 验证状态

Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` 3.12.2，SQLite 3.43.1。`app.__file__` 核验为本 worktree `backend/app/__init__.py`。原始证据根 `F:/paralls-verification/thread-a/m2-4-ownership-20261205-01/`。定向临时根显式放在 F 盘；harness 的 D 盘临时目录偏差及清理结果见下文。

已验证 TDD 首次 RED 为 12 项失败，缺失 advance/projection 接口；实施后初轮 21 项通过。追加并发冲突断言时先误用了 AppendBatchResult/GameplayFailure 的属性名，原始失败日志保留，已按现有模型修正为 `failure.error_code`。最终定向为 `23 passed, 2 warnings`，退出 0，包含 14 个新节点。相关日志 `red.txt`、`focused.txt`、`focused-final.txt`、`focused-verified.txt`、`focused-green.txt` 均保留。

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-pool-foundation-20261204\backend'
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -c "import app; print(app.__file__)"
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_ownership_incremental_projection.py backend/tests/test_ownership_runtime.py backend/tests/test_g1_ownership_replay.py -q --basetemp F:\ptoi5
```

## 生产者与读取方

rg 原文在 `ownership-readers.txt`，AST 调用清单在 `ownership-reader-ast.json`。名称匹配与 AST 识别仅属静态调用证据。以下行号对应本轮实现文件。

| 路径 | 接线与验证深度 |
|---|---|
| `ownership_runtime.py` 213 | service.projection 捕获 cut、有界 tail、串行安装；正常写入定向验证 |
| 同文件 235 / 251 / 292 / 348 | grant/transfer title/right 四条生产方法采用缓存；既有域测试覆盖 |
| 同文件 426 / 499 | municipal certificate、negotiated exchange 采用缓存；定向新增测试未覆盖这两条，冻结/全量结果另记 |
| `adventure_basic_reference.py` 148 / 682 / 934 | scenario 使用 OwnershipAuthorityService；构造关系静态 |
| `credential_runtime.py` 177 / 291 | 现有读取调用 rebuild；本单元未做增量采用 |
| `land_right_runtime.py` 103 | 现有读取调用 rebuild；本单元未做增量采用 |
| `credential_reference_chain.py` 103 | 现有 chain 读取 rebuild；本单元未做增量采用 |
| `adventure_basic_closure.py` 199 / 252 / 264 | facade 用 dataclass fields 序列化 OwnershipProjection，因而新增 cursor 元数据也会进入 facade；现有 full/checkpoint-tail 采用同一投影结构 |

## 兼容与恢复

未更改持久事件、receipt 或存储 schema，重试仍先查 EventStore 幂等记录，CAS 仍按既有 Ownership revision。旧事件没有 bond_type 时保留 ownership 默认。旧 rebuild 的过滤、排序和 checkpoint_at 用法继续支持，游标新增默认值允许原五参数构造。

父提交 reducer 与当前 reducer 对同一真实 Ownership/Pool 交错事件分别归约，`projection_revision` 相同，结果记录在 `parent-digest-compatibility.json`。该摘要继续仅覆盖原事实映射和 revision vector。完整 dataclass 序列化增加 cursor 字段，closure facade 的跨代码版本哈希因此可能改变，不能将它描述为历史 facade 哈希逐字节兼容。事件存档仍按正常路径重开，定向已验证同版本全量、分段及丢弃缓存重建的一致性。持久投影 checkpoint 新格式、其他域增量采用及跨域 resolution_order 合同尚未做。


## 选集、全量与 harness 原始结果

以下是基线 `207ca6f0` 加本单元未提交工作区的组合验证。源码未在全量期间变化，`environment.json` 中 `source_unchanged=true`，收集错误为零。提交后选择集结果另行登记。

| 选择集 | selected | problems | improvements |
|---|---|---|---|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |
| holdings | 11 | 0 | 0 |
| life_state | 12 | 0 | 0 |
| m2-2-organization-qualification | 33 | 0 | 0 |
| m2-2-read-as-inputs | 19 | 0 | 0 |
| m2-2-read-as-session | 21 | 0 | 0 |
| ownership-incremental | 14 | 0 | 0 |
| pool | 25 | 0 | 0 |

十二组共 1,304 选择项，组间存在重叠。逐份命令为 `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <worktree> --selection <上述文件> --output <原始证据根>/<组名>`，确切参数及日志在 `verify.py`、`selection-results.json` 和各组目录。

全量命令 `python docs/verification/g0-939c6746/run_baseline.py --repo <worktree> --output <原始证据根>/backend-full --freeze`。收集 10,587 项，`10559 passed, 24 failed, 2 skipped, 2 xfailed, 239 warnings`，1312.95 秒，退出 1。`results.json` 把两个 xfailed 计入 skipped，终端原文保留细分。与上一轮 `m2-2-session-20261205-01/full` 的 `(test_name, phase, error_type)` 比较，24 个失败签名相同，added=0、removed=0，新增 14 个节点通过。对照文件 `failure-comparison.json`。这是相邻工作区的失败签名对照，冻结选集对照见上表。

harness 命令 `python scripts/verification/harness.py --profile all --python-exe F:/codex-temp/paralls-g0-py312/Scripts/python.exe --export-evidence <原始证据根>/harness-all`。退出 1，overall_harness_passed=false。docs、boundaries、drift、backend-contract、godot-project 五项通过；character-agent-execution 因 Godot executable not found 标记 environment blocked，后续 74 项未执行。确切清单在 `harness-all/harness-run-report.json`。角色执行环境归其他工作线，本单元仅记录阻塞。

临时目录偏差已核实。虽然外部 runner 设置 TEMP/TMP 到 F 盘，harness 实际使用 `D:/codex-temp/user-temp/paralls-harness-2d32c6df9f0d4b6eb7b542e349a14a7a`。这违反本线程 F 盘放置约定。其 run_scope 报告 cleanup_status=passed，随后 Test-Path 返回 False，已确认该目录清理。根因已定位为继承 TMPDIR 优先于 TEMP/TMP，候选目录列表首项为 D:/codex-temp/user-temp；后续同时设置 TMPDIR 并核验子进程 tempfile.gettempdir()。原始导出证据保留在 F 盘。

## U1–U11 与门禁状态

| 项目 | 等级与范围 |
|---|---|
| U1 | 仅静态，沿用 Ownership 归属；完整 v2 Owner 声明审计本片未做 |
| U2 | 仅静态，沿用既有事实；新 FactType 设计未做 |
| U3 | 本片无事件改动；P-3 新图断言未做，既有图路径仅受回归覆盖 |
| U4 | 已验证，六个生产方法采用增量 projection，保留 OwnerCommitBuilder/CAS/幂等路径 |
| U5 | 已验证，同版本 full/增量/内存 checkpoint-tail/持久重开一致；新持久投影 checkpoint 未做，领域完整 R1/R2/R3 未完成 |
| U6 | 已验证，正常命令、失败零写入、并发、持久重开；rg/AST 调用清单仅静态；完整 facade 跨版本哈希未覆盖且存在新增字段偏差 |
| U7 | 面向主体 reader 与通用 visibility 本片未做，M2-2 继续单列 |
| U8 | 规则包和 Resolver 迁移本片未做，保留原有逻辑 |
| U9 | 已验证，23 项定向、十二组选集零差异；全量失败签名无新增，harness 环境阻塞 |
| U10 | 本证据列明改动文件与未做/未覆盖项 |
| U11 | 已验证，新增 ownership-incremental.json，14 项含缺口、拒绝、并发、恢复与正常路径 |

G1 仅 Ownership runtime、对应测试、选择集和本线程协作文档。G2 无既有失败节点合同或断言改动。G3 本片无事件变化，未新增图运行证据。G4 见上表。G5 选集零差异，backend 全量仍失败，harness 阻塞。G7 已登记。G6 扫描结果与提交身份另记。

## 文件与回退

代码为 `backend/app/gameplay/ownership_runtime.py` 和 `backend/tests/test_ownership_incremental_projection.py`。数据为 `docs/verification/selection/ownership-incremental.json`。证据及协调文件为本文件、`docs/v2-coordination/board.md`、`docs/v2-coordination/handoff.md`、`docs/v2-coordination/daily/2026-12-05.md`。

本片可在其父提交基础上单独 revert，恢复全量 rebuild 路径并移除新增选择集。尚未实跑 revert。直接应用到 integration 的依赖闭包未核实，合并执行者应审查父提交中的 Ownership 采用和其他 A 工作。M2-4 仅交付 Ownership 首个采用单元，其他域采用、持久投影 checkpoint、resolution_order 和性能基准均未做。未覆盖生产外部进程及可见场景。

G6 已验证，P-1 扫描覆盖本单元七个文件，private_key/github_token/api_key/secret_assignment 四类规则零命中。扫描结果含“是否已公开”列定义，原文 `secret-scan.json`。源码 SHA-256 与全量 environment.json 记录一致；git diff --check 退出 0。`.harness` 状态无改动，目录实际内容未发现本轮生成证据。

实现提交 `afad3f29`，提交后新选择集再次 `selected=14 problems=0 improvements=0`，退出 0，原始结果在 `committed-incremental/`。未单独重跑该提交全量。该提交可用 `git revert afad3f29` 回退，本轮未执行回退演练。
