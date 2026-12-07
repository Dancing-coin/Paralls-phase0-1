# M5-5 规则包诊断 current-tip 复验

## 基线与环境

- 分支：`thread-a/ownership-bond-followup-20261121`
- source HEAD：`4072a3d5a6cdc8942bbc67c023fa24ce659ef57c`
- worktree：`F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Python：`D:/python/python.exe`，版本 `3.12.2`
- SQLite：`3.43.1`
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`

## 定向验证

执行命令：

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
D:\python\python.exe -m pytest -q `
  backend/tests/test_rule_pack_independent_diagnostics.py `
  backend/tests/test_rule_pack_diagnostic_dedup.py `
  backend/tests/test_rule_pack_diagnostic_folding.py `
  backend/tests/test_rule_pack_diagnostic_order.py `
  backend/tests/test_rule_pack_structured_report.py
```

原始输出：`F:/paralls-verification/thread-a/m55-current-tip-rerun-20261208-02/pytest.log`

结果：`21 passed, 1 warning in 1.47s`，退出码 `0`。

## 结论等级

- **已验证**：当前 A tip 的规则包独立诊断、诊断去重、依赖折叠、阶段排序和结构化报告定向测试。
- **仅静态或由其他证据覆盖**：M5-5 H7 的直接 EventStore principal 强制仍受共同存储核心边界限制。已登记的 M5-5 注册选择集和冻结五组选集见 `m5-5-current-tip-selections-20261208.md`，不在本次定向套件中重复计数。
- **未核实**：M5-5 全部合同、U7、U9、全量 backend、Harness all、integration 移植、部署、实时 Unreal 和完整 siege。

本记录只证明上述定向链路在当前 A tip 可运行，不宣称 M5-5、Architecture v2 或全量回归完成。
