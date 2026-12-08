# M1-3 Pool integrate 输入 revision 接线

日期为 2026-12-08。

分支为 `thread-a/ownership-bond-followup-20261121`。

范围为让已有 `PoolAuthorityService.integrate` 复用 `adjust` 的外部输入 revision 向量与读集提交合同。

## 变更

`integrate` 新增向后兼容的可选参数 `model_ref`、`input_revision_vector` 和 `read_stream_revisions`，并原样交给既有 `adjust` 与 `OwnerCommitBuilder`。未新增持久事件类型、未改变 `gameplay.pool.adjusted` 语义，也未引入 scheduler、Owner、cadence 或生产 rate。

## TDD 证据

- RED：新增测试在旧签名上失败，`TypeError: PoolAuthorityService.integrate() got an unexpected keyword argument 'input_revision_vector'`。
- GREEN：修复后 `tests/test_pool_runtime.py` 为 `24 passed, 2 warnings`。
- 环境：Python `3.12.2`，SQLite `3.43.1`，`app.__file__` 为本 A worktree 的 `backend/app/__init__.py`。

## 验证

| 检查 | 结果 |
|---|---|
| 定向 Pool | `24 passed, 2 warnings` |
| M1-3 登记选择集 | `selected=52 problems=0 improvements=0` |
| ownership | `24/0/0` |
| modifier | `12/0/0` |
| equipment | `87/0/0` |
| inventory | `56/0/0` |
| shared-replay | `990/0/0` |

原始输出目录：`F:/paralls-verification/thread-a/m13-pool-input-revisions-20261208-01/` 与 `F:/paralls-verification/thread-a/m13-pool-input-revisions-frozen-20261208-01/`。

## 读取与提交合同

输入 revision 通过 `OwnerCommitBuilder` 的 `read_stream_revisions` 写入事务读集，通过 `input:<stream>` 写入 pinned revisions。Pool 自身 stream 仍由 `expected_revision` 保护。旧调用方省略新增参数时路径与此前一致。

本单元依据正式六原语规格的 Pool 输入 revision 切窗与 `model_ref` / `input_revision_vector` 合同，复用现有 `adjust` API。`model_ref` 仅绑定调用方提供的模型标识，实际积分速率继续取已配置的 `PoolDefinition.rate_per_tick`。调用方仍须先完成模型求值、权威输入确认与窗口切分。

### 已实现的模块边界

```mermaid
flowchart LR
    Caller[显式 integrate 调用方] --> Pool[PoolAuthorityService integrate / adjust]
    Pool --> Builder[OwnerCommitBuilder]
    Builder --> Store[既有 GameplayEventStore]
    Store --> Projector[PoolProjector]
    Planned[待定的生产调度与速率内容] -.-> Caller
```

### 已实现的调用顺序

```mermaid
sequenceDiagram
    participant Caller as 调用方
    participant Pool as Pool Authority
    participant Store as EventStore
    Caller->>Pool: integrate ticks / window / input pins / read heads
    Pool->>Pool: adjust 验证与幂等恢复
    Pool->>Store: Owner fragment + CAS read set
    Store-->>Pool: 提交 receipt 或 revision_conflict
    Pool-->>Caller: receipt 或 PoolError
```

### 已实现的数据流

```mermaid
flowchart LR
    Inputs[历史输入 revision 与当前读集] --> Digest[既有幂等摘要]
    Inputs --> Pins[Owner fragment / 事务 pins]
    Definition[PoolDefinition rate 与 ticks] --> Delta[Decimal delta]
    Delta --> Adjust[adjust 与阈值判断]
    Digest --> Commit[既有原子提交边界]
    Pins --> Commit
    Adjust --> Commit
    Commit --> Event[pool.adjusted 与现有 threshold 事件]
    Event --> Replay[持久重开与重放]
```

## 加强验证与剩余门禁

首次实现提交为 `8e69e0ee43900c9d711c78841bb6ff8ba029be83`。后续测试补充了 SQLite 重开、过时来源读集的 `revision_conflict` 零写入、历史输入/读集/模型标识变化的 `idempotency_key_reused` 零写入与精确重试。最初测试遗漏来源流 fixture 导致的 revision 冲突已修正。最初文档换行被写成字面转义字符，已修正。

加强后的工作区定向 Pool 为 `24 passed, 2 warnings`，Pool/checkpoint/Morale 组合为 `43 passed, 2 warnings`。加强后的 Pool 选择集再次返回 `52/0/0`。完整本轮日志与命令记录于 `F:/paralls-verification/thread-a/m13-input-pins-gates-20261208-01/`，入口为外部 `run.py`。本次运行使用已提交实现与未提交的加强测试，不能归为首次实现提交的独立验收。

| DoD | 当前范围 |
|---|---|
| U1 | 既有 Owner 身份沿用，仅静态核对 |
| U2 | 既有 FactType 沿用，仅静态核对 |
| U3 | 既有 schema 沿用，冻结选择集覆盖相关已登记事件 |
| U4 | integrate → adjust → OwnerCommitBuilder 有界已验证 |
| U5 | 精确重试、变更输入拒绝、SQLite 重开有界已验证 |
| U6 | 本域调用方与读向量仅静态枚举，实际测试路径已执行 |
| U7 | 主体读取与生产 session 装配本单元未做 |
| U8 | 新生产速率内容与调度本单元未做 |
| U9 | 定向、148 份登记选择集、冻结五组选集已验证。合并状态全量已执行但有失败，Harness all 已执行但有 embodied-task 失败 |
| U10 | 原始日志留存，实际 revert / 独立 transplant 未做 |
| U11 | Pool 选择集已登记 52 节点并执行 |

## 状态边界

- 已验证：接口透传、来源 revision 与读集持久提交、既有 Pool 回归、登记选择集和冻结五组选集。
- 仅静态：该接口没有生产 dispatcher，当前仍没有选定的非零生产 Pool rate、Owner、world-window cadence 或自动调度调用方。
- 未做：U7 生产主体读取与 session 装配、生产调度、部署、实时 Unreal 和完整 siege。
- 未改变：`integration`、`main`、B 分支、共同存储核心。

## 文件

- `backend/app/gameplay/pool_runtime.py`
- `backend/tests/test_pool_runtime.py`
- `docs/verification/selection/m1-3-pool.json`

本单元不解除 M1-3 的生产调度缺口。B 无需为此补充 Organization 输入。B 若继续 Morale 组合验收，需要提供可获取的最终 reader 组合 SHA，以及 session/actor binding、delivery-aware principal、Pool 全事件流与 checkpoint+tail 等价的生产证据。

## 最终门禁记录

运行目录为 `F:/paralls-verification/thread-a/m13-input-pins-gates-20261208-01/`。环境核验为 Python `3.12.2`、SQLite `3.43.1`，`app.__file__` 为当前 A worktree 的 `backend/app/__init__.py`。工作区包含本单元加强测试与证据修改，以及既有未跟踪产物。

- 定向 Pool/checkpoint/Morale：`43 passed, 2 warnings`，退出码 `0`。
- 全部 148 份登记选择集：`selected=1093, problems=0, improvements=0`。
- 冻结五组选集：ownership `24/0/0`、modifier `12/0/0`、equipment `87/0/0`、inventory `56/0/0`、shared-replay `990/0/0`。
- 合并状态全量 backend：`11402 passed, 3 failed, 2 skipped, 2 xfailed, 245 warnings`，退出码 `1`。失败为 `tokenizers` 缺失、Population `resource_bounds` 缺失和嵌套 Git `GIT_CONFIG_VALUE_0` 配置错误，见 `full.log` 的失败节点。
- Harness all：除 `harness-embodied-task` 外的已执行 profile 通过，`harness-embodied-task` 以 assertion 失败，清理通过，整体退出码 `1`。原始日志为 `harness.log`，导出目录为 `harness-export`。
- P-1 扫描：5 类规则无命中，结果见 `p1-scan-final.json`。未发现需升级的密钥命中。
- 测试证据提交 `13a192388bf067d5a6c0c1d00ae7a02dc25601d4` 完成后复跑同一组合：`43 passed, 2 warnings`，退出码 `0`。原始输出记于同一运行目录下的 `post-commit-focused.log`。

全量和 Harness 结果证明的是本次合并状态工作区的结果，不能归入单独实现提交的验证。失败项均位于本单元之外的既有环境或角色/Population路径，本单元没有修复或重分类它们。
