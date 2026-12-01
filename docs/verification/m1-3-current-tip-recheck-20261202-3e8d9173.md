# M1-3 Pool/Morale current-tip recheck

## 基线与环境

- A 分支：`thread-a/ownership-bond-followup-20261121`
- HEAD：`3e8d9173`
- Python：`3.12.2`，解释器 `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite：`3.43.1`
- `app.__file__`：`F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- 原始输出：`F:\paralls-verification\thread-a\m1-3-current-tip-20261202-20261202-062525\`

## 已验证

定向命令为：

```powershell
python -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_owner_declaration_registry.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_m6_5_siege_runtime.py
```

结果：`98 passed, 6 warnings`，退出码 0。

当前 tip 直接运行登记的 M1-3 Pool 选择集（50 个节点）结果：`50 passed, 6 warnings`，退出码 0。原始输出见 `m1-3-pool-current-direct.txt`。

冻结基线比较器结果如下。比较器使用 `F:\codex-temp\paralls-merge-baseline-20261119-m`，输出目录下每组均保留批次日志和结果。

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

## 选择集兼容性说明

将当前登记的 `docs/verification/selection/m1-3-pool.json` 交给旧冻结基线比较器会得到 `selected=50 problems=52 improvements=0`，原因是该基线没有后来新增的 Owner/Pool/Morale 测试节点，节点被报告为 `missing`。这不是当前代码测试失败。当前 tip 已用同一 50 个节点直接运行并通过，故该比较结果仅记录为基线选择集不包含新节点，不能写成冻结基线零差异。

## 未覆盖与状态

- M1-3 的生产调度仍依赖未完成的 M1-5 Process 合同、tick namespace、scheduler dispatch、非零 rate-bearing Pool 内容和 settlement consumer。
- subject-facing Pool/Morale `GameplayReadAs`、完整外部 reader 清单、冻结迁移探针、生产 Gate 数值、部署、实时 Unreal transport、完整 siege 和全量 backend 未在本轮运行。
- 本证据只证明当前 A tip 的 M1-3 定向行为和五组选集冻结回归，不宣称 M1-3、M2-2/U7 或 Architecture v2 完成。

## 结论等级

- 定向 Pool/Morale/Owner/schema/siege 行为：**已验证**。
- 五组冻结选集回归：**已验证**。
- 登记 M1-3 Pool 50 节点当前 tip：**已验证**，但其与旧冻结基线的跨版本比较为**仅静态/基线缺节点**。
- 生产调度、外部读者、生产 Gate、部署和完整 siege：**未核实**。
