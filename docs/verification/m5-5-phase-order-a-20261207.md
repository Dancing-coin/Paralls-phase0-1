# M5-5 规则包诊断阶段排序（线程 A）

## 基线与环境

- 基线：`c9003924c1bffe1658875f70463116960b171632`
- Python：`D:\python\python.exe`，3.12.2
- SQLite：3.43.1
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`：`F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- 验证输出根目录：`F:\paralls-verification\thread-a\m5-5-phase-order-20261207-01\`

## 变更

本单元在 `rule_pack_validator.py` 的既有拒绝路径中增加诊断阶段排序。重复 `(code, target)` 先按原始来源位置保留最早诊断，再按 `parse → schema → reference → semantic → suggestion` 排序。未修改持久事件、Owner、FactType registry、存储核心或共同边界。

文件：

- `backend/app/gameplay/rule_pack_validator.py`
- `backend/tests/test_rule_pack_diagnostic_order.py`

## 已验证

定向测试命令：

```text
D:\python\python.exe -m pytest -q backend/tests/test_rule_pack_diagnostic_order.py backend/tests/test_rule_pack_diagnostic_dedup.py backend/tests/test_rule_pack_independent_diagnostics.py
15 passed, 1 warning
D:\python\python.exe -m pytest -q backend/tests/test_rule_pack_validator.py
144 passed, 1 warning
```

冻结选择集命令使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py`，五组原始结果如下：

```text
ownership selected=24 problems=0 improvements=0
modifier selected=12 problems=0 improvements=0
equipment selected=87 problems=0 improvements=0
inventory selected=56 problems=0 improvements=0
shared-replay selected=990 problems=0 improvements=0
```

上述五组选集均以当前工作区的本单元代码运行，输出目录为本文件所列 F 盘目录。

## 结论等级与覆盖范围

- 已验证：阶段排序、重复诊断保留最早来源、既有规则包校验测试、冻结五组选集。
- 仅静态：阶段代码分类覆盖范围和调用方边界审查。完整动态/别名/外部调用方审计未重复执行。
- 未覆盖：M5-5 的依赖折叠、structured report、200 条截断与 counts。它们属于后续独立单元。
- U1/U2：静态保持。U3：本单元无 schema 变更，选择集已覆盖。U4/U5：定向与选择集已验证。U6：沿用既有拒绝路径，未做完整调用方审计。U7/U8：未执行。U9：本单元未重跑全量/Harness，既有全量与 Harness 失败仍有效。U10：本单元未做独立回退/移植。U11：本单元新增 2 个测试节点并由定向测试执行。
- 全量 10,392 节点未在本单元运行。不得据此宣称全量通过或 M5-5 完成。
