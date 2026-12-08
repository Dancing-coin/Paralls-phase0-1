# M1-3 Pool integrate 输入 revision 接线

日期：2026-12-08`n分支：`thread-a/ownership-bond-followup-20261121``n范围：让已有 `PoolAuthorityService.integrate` 复用 `adjust` 的外部输入 revision 向量与读集提交合同。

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

## 状态边界

- 已验证：接口透传、来源 revision 与读集持久提交、既有 Pool 回归、登记选择集和冻结五组选集。
- 仅静态：该接口没有生产 dispatcher，当前仍没有选定的非零生产 Pool rate、Owner、world-window cadence 或自动调度调用方。
- 未做：全量 backend、Harness all、U7/U9、部署、实时 Unreal 和完整 siege。
- 未改变：`integration`、`main`、B 分支、共同存储核心。

## 文件

- `backend/app/gameplay/pool_runtime.py`
- `backend/tests/test_pool_runtime.py`
- `docs/verification/selection/m1-3-pool.json`

本单元不解除 M1-3 的生产调度缺口。B 无需为此补充 Organization 输入。B 若继续 Morale 组合验收，需要提供可获取的最终 reader 组合 SHA，以及 session/actor binding、delivery-aware principal、Pool 全事件流与 checkpoint+tail 等价的生产证据。
