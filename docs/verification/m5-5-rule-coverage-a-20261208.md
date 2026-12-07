# M5-5 H1–H12 覆盖审计

## 基线与环境

- A 分支基线与本轮审计提交：`c743a5ac30044894d4c828a2de3451698192e38c`
- worktree：`F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Python：`D:/python/python.exe`，版本 `3.12.2`
- SQLite：`3.43.1`
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`：`F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- 原任务指定的 `D:/Temp/paralls-g0-py312/Scripts/python.exe` 在本机不存在，本轮使用可用的同版本解释器。
- 原始输出：`F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-02/; prior static inventory retained at F:/paralls-verification/thread-a/m55-rule-coverage-a-20261208-01/`

## 本轮定向验证

命令使用规则包校验器、结构化报告、独立诊断、诊断排序、诊断折叠和诊断去重测试。

```text
D:/python/python.exe -m pytest -q \
  backend/tests/test_rule_pack_validator.py \
  backend/tests/test_rule_pack_structured_report.py \
  backend/tests/test_rule_pack_independent_diagnostics.py \
  backend/tests/test_rule_pack_diagnostic_order.py \
  backend/tests/test_rule_pack_diagnostic_folding.py \
  backend/tests/test_rule_pack_diagnostic_dedup.py
```

结果为 `165 passed, 1 warning`，退出码 `0`。完整原始输出见 `pytest.log`。

## H1–H12 覆盖矩阵

| 约束 | 代码入口 | 测试或证据 | 结论 | 范围限制 |
|---|---|---|---|---|
| H1 原语封顶六个 | `backend/app/gameplay/rule_pack_validator.py` 的注册校验 | `test_rule_pack_validator.py` | 已验证 | 仅校验器路径 |
| H2 FactType 指名原语 | `rule_pack_validator.py` 的 FactType/primitive 检查 | `test_rule_pack_validator.py` | 已验证 | 未替代完整注册启动检查 |
| H3 FactType 必须有 visibility | `rule_pack_validator.py` 的 schema 校验 | `test_rule_pack_validator.py`、`rg-evidence.log` | 已验证 | 仅规则包输入 |
| H4 FactType 必须有 resolution_order | `rule_pack_validator.py` 的解析顺序收集 | `test_rule_pack_validator.py`、`rg-evidence.log` | 已验证 | 仅规则包输入 |
| H5 Resolver 声明 writes_fact_types | `rule_pack_validator.py` 的 resolver 模型检查 | `test_rule_pack_validator.py`、`test_rule_pack_diagnostic_folding.py` | 已验证 | 未覆盖所有外部加载入口 |
| H6 writes_fact_types 的 Owner 一致 | `rule_pack_validator.py:209` | `test_rule_pack_validator.py` | 已验证 | 仅静态调用库存外的动态调用未核实 |
| H7 只有 L3 principal 可提交事实事件 | EventSchema、principal 和提交路径 | 本轮规则包测试未覆盖该合同 | 仅静态 | 需要事件 schema 与实际提交路径的独立证据 |
| H8 Workflow/play_pattern 无 writes 字段 | `rule_pack_validator.py` 的 `pattern_declares_writes` | `test_rule_pack_validator.py` | 已验证 | 规则包层面 |
| H9 规则包不含可执行逻辑 | `rule_pack_validator.py` 的 `pack_contains_logic` | `test_rule_pack_validator.py`、`test_rule_pack_diagnostic_dedup.py` | 已验证 | 未证明运行时所有包来源 |
| H10 Pipeline layer 共享 input_revision_vector | `rule_pack_validator.py` 的 `pipeline_revision_vector_mismatch` | `test_rule_pack_validator.py` | 已验证 | 注册期校验范围 |
| H11 回放使用事件携带版本 | `backend/app/gameplay/replay.py:88-311` 的 `supported_event_versions`、upcaster 和未知版本拒绝 | replay 相关测试与既有回放证据 | 仅静态 | 不是由本轮 validator 测试单独证明，完整回放选集不在本轮 |
| H12 补偿追加事件、禁止删除 | `backend/app/gameplay/event_store.py:215,1332` 的 `append_batch` 与读取接口 | EventStore 静态检查 | 仅静态 | 本轮未执行完整补偿生产路径，未以 validator 单独证明 |

## 诊断能力覆盖

- 结构化报告保留 `violations` 兼容字段，提供分阶段诊断、抑制项、计数和 200 条可见上限。
- 依赖折叠、`(code, target)` 去重、阶段顺序、`pattern_declares_writes`、`pack_contains_logic` 和 `pipeline_revision_vector_mismatch` 均有本轮定向测试。
- `rg-evidence.log` 记录本轮静态命中及测试文件位置。名称匹配只能证明已找到的生产入口和测试，不证明动态、别名、外部部署调用完整。

## 已验证、仅静态、未覆盖

- **已验证**：规则包校验器本轮六组测试共 165 项通过，结构化诊断、折叠、排序、去重和 200 条上限覆盖正常。
- **仅静态**：H7、H11、H12 的跨模块约束，EventSchema/principal 提交、版本化回放和补偿追加路径。本轮分别确认了相关入口，但没有把 validator 结果扩大解释为这些机制的完整验收。
- **未覆盖**：全量 backend、Harness all、U7/U9、integration 移植、实时 Unreal、部署和完整 siege。A-tip 既有全量失败仍记录在协调文档中。

## B 交付状态

B 报告的 Morale reader 组合为兼容输入 `a94f98bb`、reader `5d5f2566`、文档证据 `8600f7f3`，报告结果为 `176 passed, 6 warnings` 和冻结 `24/12/87/56/990` 零问题。A 尚未在共享基线上独立复验该组合，且 B 报告仍列出生产 session/actor binding、delivery-aware principal、Pool 完整事件流与 checkpoint 消费、U7/U9 等缺口。因此本文件不把 B 报告计入 H11/H12 或 M5-5 完成证明。

## 结论等级

本文件记录的是 M5-5 H1–H12 覆盖审计和定向证据，不宣称 M5-5、U7、U9、Architecture v2 或全迁移完成。H7、H11、H12 仍需各自机制的独立生产与回放证据。
