# M2-2 Presence 历史输入独立交付

## 提交与合入顺序

| 使用场景 | SHA | 基线 |
|---|---|---|
| 只需要 Pool 与 Presence 输入 | `ad4cc2cd47451d188c687a9090468c01a5540cc8`，`thread-a/presence-history-inputs-20261204` | 先取 Pool `9b7999289b4474f81d5802e134efd62f1803842a`，其父为 `cd79102589670d64ac8d8b342dd91673c4d710e3`，标签 `integration-2026-12-03` |
| 已采用 Morale 依赖闭包 | `2647362ee1324fea7e484b92228a2a36c54049ea`，`thread-a/presence-morale-inputs-20261204` | 直接接在 Morale 交付 `5872b12b29d2c005e571fa4acaf9ccdf28c718f0` 上 |

两种 Presence 提交择一。两条路径均可脱离 A 工作分支其他迁移。独立版本在未采用 Morale 时也可供 B 使用，组织层级引用修复按 Morale 移交记录单独选择。组合时 Facility 和 Place schema 文件内容相同，Git 检查唯一冲突在 `event_schema_registry.py`。组合提交保留 Morale 原注册并追加物理事件注册。按 `git show --stat <sha>` 核对路径。实际共同基线由合并执行者推进。

## 已验证

两次从隔离 worktree 根执行，Python 3.12.2，SQLite 3.43.1，`PYTHONPATH` 与 `app.__file__` 均已核验指向该 worktree。临时目录在 F 盘。

| 精确代码 SHA | pytest | 登记选集 `selected/problems/improvements` | 原始日志 |
|---|---|---|---|
| `ad4cc2cd` | `37 passed, 2 warnings in 0.95s` | `15/0/0` | `F:/pv/ta/pres-source03/` |
| `2647362e` | `83 passed, 2 warnings in 1.56s` | `15/0/0` | `F:/pv/ta/pres-combo01/` |

```powershell
& D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/pres-source03/pt backend/tests/test_facility_integrity_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_presence_historical_source.py
& D:/Temp/paralls-g0-py312/Scripts/python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection docs/verification/selection/m2-2-presence-source-delivery.json --output F:/pv/ta/pres-source03/selection
```

组合定向另外加入 `test_organization_qualification_runtime.py` 和 `test_morale_refold_runtime.py`，basetemp 与 comparer 输出用 `pres-combo01`。探针实际使用严格 EventSchema、签名 impact、Facility、签名 assessment、Place writer 和 SQLite 持久重开。提交 tick 700 的破口与 tick 701 的评估，保留来源事件与 revision，验证通用检查点尾放等价、精确重试零写入，以及已提交事件的图 FactType/domain 注册。

初次提取在 Pool 旧共享 helper 的无上下文重试默认值下有两条收据校验失败（`F:/pv/ta/pres-source01/`）。交付在三个来源校验调用显式传入已解析事件的 transaction ID，走既有严格校验路径。保持共享 helper 的其他调用行为。

## B 的读取与待验证项

B 可用 `backend/tests/test_presence_historical_source.py` 作为输入夹具，配合 [来源与时间合同](m2-2-facility-presence-source-contract-20261201.md#9-已验证的分层破口时点与持久恢复) 的 tick 700/701 向量，再接 `qualification_at`、session principal 和权威 clock。交付只有领域输入与写入事实。主体 reader、生产路由、真实 Gate 参数及 Unreal 未覆盖。独立提交的冻结五组、两份交付的后端全量及 Harness all 待执行，合并门禁仍待执行。U3/U8 有注册、时点和重放证据，U7 仍开放，U9 局部验证，U10/U11 已登记，U1/U2/U4–U6 本轮未全面验收。

组合提交 2647362e 的后续 G5 复验已完成交付树内三份登记选集，LifeState/Organization qualification/Presence source 为 12/33/15，零差异。冻结 ownership/modifier/equipment/inventory 为 24/12/87/56，零差异。原始输出 F:/pv/ta/pres-combo-g5/。Process 全量退出后，组合检出执行 compare_selection.py 的 shared-replay 冻结选集，原始结果为 selected=990 problems=0 improvements=0，退出 0。Python 3.12.2、SQLite 3.43.1、app 从隔离检出导入。输出 F:/pv/ta/pres-combo-shared/，隔离检出已回收。
