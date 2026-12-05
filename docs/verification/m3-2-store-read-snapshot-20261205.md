# M3-2 StoreReadSnapshot 首个采用与实施计划

> 执行采用 superpowers:executing-plans，按下列复选步骤推进，结束进行独立审查。

## 目标与依据

正式迁移计划 `D:/Users/User/Documents/Unreal Projects/Paralls-docs/docs/superpowers/plans/2026-11-22-architecture-v2-migration.md` M3-2 要求以 head 为键复用事件元组、逐域先测再改。本单元在 `owner_runtime_base.py` 提供 `StoreReadSnapshot.read_events()`，首个采用为 CredentialPresentationValidator 的三个投影器。基线 `c930ae1b65463f54650ed03723ae31470dc6b388`。

## 合同与边界

捕获 Store 当前 global head，通过 `read_events(limit=head)` 取得完整前缀。并发追加发生于捕获之后时，本次读取仍使用旧前缀，下次读取刷新。缓存绑定 Store 实例，锁内安装成功读取的元组，读取异常继续向上传递。Store 的有序连续序号与 append-only 合同由原有存储实现负责。持久 Store 恢复已有历史时必须与原历史一致，重开使用新实例和新缓存。

Ruling — `group_commit` 内的读取沿用现有 read-your-writes，可含未提交事件，必须跳过缓存读写。回滚后相同 head 可能对应其他事件，首次实现已由回归测试复现缓存污染。共享 Store `_lock` 作为唯一锁以避免与 group_commit 的锁序反转，使用 Durable Store `_group_connection` 判断事务读取。该选择增加与两个私有成员的耦合，后续 Store API 改动需同步审查。存储核心实施文件本单元无改动。生产 group_commit 当前只有 population cadence 路径，与 Credential presentation 无交集，结论来自 rg/AST 静态证据。

元组借给可信内部投影器只读使用，元素及 payload 仍是可变模型。调用方不得修改这些借用对象。首个采用的三个投影器通过行为测试核对其读取过程保留原数据。事件、receipt、存档格式及命令摘要沿用现有合同。缓存只由 EventStore 重建。

技术栈为 Python 3.12.2、现有 EventStore/Pydantic 与 Store RLock。每次 pytest 前设置当前 worktree PYTHONPATH 并核验 app 路径，TMPDIR/TEMP/TMP 全部设置在 F 盘。外部文档只读。

## 架构图

```mermaid
flowchart LR
  E[当前 EventStore 权威事件] --> S[本单元 StoreReadSnapshot]
  S --> V[本单元 CredentialPresentationValidator]
  V --> C[当前 CredentialProjector]
  V --> I[当前 InventoryProjector]
  V --> O[当前 OwnershipProjector]
  D[后续其他域采用] -.-> S
```

## 时序图

```mermaid
sequenceDiagram
  participant V as Credential presentation
  participant S as StoreReadSnapshot
  participant E as EventStore
  V->>S: read_events()
  S->>E: get_last_global_sequence()
  alt head 发生变化
    S->>E: read_events(limit=head)
    E-->>S: 捕获 cut 的完整前缀
  end
  S-->>V: 共享事件元组
  V->>V: 三个投影器归约同一前缀
  V-->>V: presentation decision
```

## 数据流图

```mermaid
flowchart TD
  A[权威提交事件与 global head] --> B[捕获 cut]
  B --> C[有界前缀读取与缓存]
  C --> D[凭证状态]
  C --> E[物品持有位置]
  C --> F[权利持有人]
  D --> G[只读授权判断]
  E --> G
  F --> G
  G --> H[presentation decision]
  J[后续命令读取与其他域推广] -.-> C
```

## 审查重点

空 Store、head 不变、跨域提交失效、cut 后并发追加、读取异常、同一持久库第二 writer、持久重开、并发 reader，以及投影器修改借用对象的风险均需定向验证。持久缓存 checkpoint 和完整通用 read_as 属后续工作。

## 执行步骤

- [x] 新增失败测试，记录缺失接口与现有 presentation 三次历史读取的 RED。
- [x] 实现锁内 head 缓存，presentation 一次捕获并共享三个投影器的事件元组。
- [x] 定向验证上述边界，登记 StoreReadSnapshot 选择集。
- [x] 串行执行冻结五组选集、全部登记选集及 backend 全量，尝试 harness all，记录真实失败与未执行项。
- [x] 独立审查、更新 U1–U11 和 board/handoff/daily，检查暂存路径并提交；推送状态由远端核对记录。

## 验证状态

代码基线加本单元未提交改动进行组合验证。Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` 3.12.2，SQLite 3.43.1；app 路径为本 worktree 的 backend/app/__init__.py。TMPDIR/TEMP/TMP 三项均置于 F，首轮 runner 实测 tempfile 为证据目录下 tmp，后续缩短为 F:/ptsnap8。原始证据 `F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/`。

TDD RED 首次收集因缺少 StoreReadSnapshot 导入失败，单独跑现有 presentation 新回归得到 2 failed，分别复现三次读取和混合 cut。首次实现 21 passed。扩展验证误引不存在的 test_land_right_runtime.py，得到收集错误，随后按实际测试清单修正为 35 passed。新增 group rollback 测试复现 1 failed，修正后最终定向 36 passed、2 warnings、退出 0，详见 red.txt、red-presentation.txt、green.txt、focused.txt、focused-final.txt、red-group-rollback.txt、focused-group-final.txt。

最终定向命令如下，执行前均设置当前 worktree PYTHONPATH 并输出 app.__file__，临时目录使用本轮独占路径。

```powershell
python -m pytest backend/tests/test_store_read_snapshot.py backend/tests/test_credential_runtime.py backend/tests/test_credential_declared_presentation.py backend/tests/test_credential_v2_land_right_revision_vector.py backend/tests/test_credential_reference_chain.py backend/tests/test_credential_reference_rebuild.py -q --basetemp F:\ptsnapshot7
```

独立审查首次漏过 group 边界，补查复现后识别缓存污染与锁序反转，两项均已修正。最终独立审查无剩余可行动发现，审查为仅静态，测试由 A 执行。

## 生产与读取路径

rg 原文 snapshot-readers-rg.txt，AST 提取 snapshot-readers-ast.json，43 条匹配调用。名称/AST 清单为仅静态，行号对应本轮代码。

| 路径与行号 | 合同与验证深度 |
|---|---|
| owner_runtime_base.py 18–28 | snapshot 捕获 head、group 跳过缓存、按 head 复用；定向验证并发 reader、追加、异常、重开与回滚 |
| credential_runtime.py 165、171–178 | validator 创建 snapshot，三个投影器共享同一 events；定向验证对象复用、无输入修改、无写入及三个事实域刷新 |
| land_right_runtime.py 48、115 | 生产实例化及 transfer 调用 presentation；land-right revision vector、reference chain/rebuild 定向覆盖，完整 transfer 跨域单 cut 尚未做 |
| credential_runtime.py 284、338、375 | Credential 三个 writer 仍使用既有全历史读取；本单元 writer 采用未做 |
| event_store.py 456、508、1145、1204、1442、1472 | 内存/持久有序读取、head、恢复限制及 group 生命周期；私有锁和 group 状态的依赖需随存储改动复核 |
| population_driver.py 237 | group_commit 的当前生产使用，调用 population cadence；与 Credential presentation 无交集的判断为静态 |

三个 projectors 的现有 rebuild 均从输入归约新映射。定向用真实三投影器验证 snapshot 元素与 payload 保留原值；这项验证覆盖本次路径，未证明所有投影器均满足借用只读合同。

## U1–U11 与待验范围

| 项 | 状态 |
|---|---|
| U1 | 仅静态，沿用 Credential/Ownership/Inventory 既有归属；完整 Owner 声明迁移未做 |
| U2 | 仅静态，使用既有 FactType，无新事实定义 |
| U3 | 本单元事件/schema 迁移未做，P-3 无新增事件 |
| U4 | 已验证，presentation 正常入口采用共享 snapshot；writer 路径采用未做 |
| U5 | 已验证，同版本持久重开与新缓存重建；持久投影 checkpoint 新格式未做 |
| U6 | 已验证，cut 一致性、无源事件改动、并发与回滚；rg/AST 枚举仅静态 |
| U7 | 完整 GameplayReadAs/visibility 本单元未做，继续归 M2-2 |
| U8 | 规则包/Resolver 迁移本单元未做 |
| U9 | 定向 36 项通过；组合全量 10562 passed / 32 failed，新增八个失败短路径复测通过；harness 缺 Godot 阻塞；最终选集另表登记 |
| U10 | 已记录文件、私有 Store 耦合、借用模型可变性及未做/未覆盖项 |
| U11 | 新选择集 store-read-snapshot.json，11 个节点覆盖正向、异常、并发、回滚和重开 |

性能基准、其他域采用、持久投影 checkpoint、完整 land-right 跨域读取单 cut、外部生产进程和可见场景均未做。旧事件、存档、幂等摘要与 CAS 无字段改动，恢复后缓存由源事件重建。回退可整体 revert 本单元恢复原 presentation 读取路径，回退演练及 integration 最小依赖闭包尚未核实。

## 组合全量与环境诊断

已验证，本单元未提交工作区组合全量收集 10,598 项，原始 pytest 摘要为 `32 failed, 10562 passed, 2 skipped, 2 xfailed, 239 warnings in 1294.16s`，退出 1。collection errors=0，source_unchanged=true。命令为 `python docs/verification/g0-939c6746/run_baseline.py --repo F:/codex-temp/a-pool-foundation-20261204 --output F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/backend-full --freeze`。全量发生于最终 group 修正之后。该结果属于组合工作区，提交单独全量尚未运行。

相较 M2-4 全量的节点/阶段/错误类型签名 added=8、removed=0，原始比较为 failure-comparison.json。七项 test_population_harness_evidence 的 embodied-interaction-foundation-all 向嵌套报告路径写入时 FileNotFoundError，路径长度超过 Windows 常见限制；另一项 population_process_cognition_recovery 的 siming hard-kill 恢复测试读 stable.json 时 PermissionError。保持代码不变、将三个 temp 变量改为 F:/ptsnap8 并以 F:/ptsnap9 为 basetemp，八项复测 `8 passed, 2 warnings in 13.07s`，退出 0。七项为短路径对照验证，单项权限错误未再复现、根因未核实。复测只覆盖这八项，全量原始失败计数保留。命令与原文在 `F:/paralls-verification/thread-a/m3-2-snapshot-20261205-final-selections/verify.py` 和 full-added-short-temp.txt。

已验证，`python scripts/verification/harness.py --profile all --python-exe F:/codex-temp/paralls-g0-py312/Scripts/python.exe --export-evidence F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/harness-all` 退出 1。docs、boundaries、drift、backend-contract、godot-project 五项 passed，character-agent-execution 因 Godot executable not found 为 environment blocked，后续 74 项未执行，cleanup_status=passed。本单元新增架构文档含三张图，docs profile 已检查。

首轮十三组选集在修正 group 缓存前已经开始，后段才使用最终代码。原文保留为诊断，不将整轮归为最终代码验证。最终代码的十三组选集以独立输出目录重跑，已验证结果如下。命令为 `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <当前 worktree> --selection <下列 JSON> --output <独立目录>`，完整参数与原始输出在 `F:/paralls-verification/thread-a/m3-2-snapshot-20261205-final-selections/`，runner 为该目录 verify.py。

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
| store-read-snapshot | 11 | 0 | 0 |

合计 1,315 个选择项，组间有重叠。十三条比较命令均退出 0。后续提交上的 11 项新选集另行登记。

## 门禁与交付范围

G1 涉及 A 的 owner_runtime_base、Credential runtime/测试、新 snapshot 测试、选择集与证据/协调文件。G2 无基线失败节点合同/断言变化。G3 无新增事件及 schema 变化，未新增图运行断言。G4 见 U1–U11。G5 最终代码十三组选集零差异，全量保留 32 项失败和八项定向复测证据，harness 环境阻塞；完整回归门禁状态待合并执行者核对。G7 新增 11 项选择集，含失败恢复、回滚、并发与持久重开。G6 结果及准确提交身份随后登记。

代码文件为 `backend/app/gameplay/owner_runtime_base.py`、`backend/app/gameplay/credential_runtime.py`、`backend/tests/test_store_read_snapshot.py` 和 `backend/tests/test_credential_runtime.py`。其余为本文件、选择集及 board/handoff/daily。独立应用到 integration 的依赖闭包未核实。


G6 已验证，P-1 四类扫描覆盖本单元九个文件，零命中；原始 secret-scan.json 含“是否已公开”列。git diff --check 退出 0；.harness 无改动，实际目录未见本轮运行产物。

清理失败单列。自动工具策略拒绝本轮临时目录的递归删除，原因为 `blocked by policy`。仍存在 F:/ptsnapshot3、F:/ptsnapshot5、F:/ptsnapshot6、F:/ptsnapshot7、F:/ptsnap8、F:/ptsnap9，以及 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-01/tmp。目录保留。harness 自有 run 临时目录已由 harness 清理并报告 passed，导出证据保留在 F 盘。


M3-2 实现提交 `d624dc9a322e555b66487b8f4dff7694f2d9fa79`。提交后新选集 `selected=11 problems=0 improvements=0`、退出 0，原始证据 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-committed/，命令输出 committed-console.txt。该提交全量未单独重跑，组合全量结果仍按上文保留。可整体 `git revert d624dc9a322e555b66487b8f4dff7694f2d9fa79`，回退演练未运行。最终文档 harness 退出 0、cleanup_status=passed，导出 F:/paralls-verification/thread-a/m3-2-snapshot-20261205-docs-final/。
