# M1-3 Pool 读取方与 checkpoint 消费核对

## 基线与范围

代码提交 `e9525266518b0512df08a5984980c3ec769c7f7a`，分支 `thread-a/ownership-bond-followup-20261121`。本单元更新当前读取方证据。

Python `3.12.2`，解释器 `F:/codex-temp/thread-a-python312/Scripts/python.exe`，SQLite `3.43.1`。`PYTHONPATH` 指向 A worktree 的 `backend`，`app.__file__` 为 `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`。TEMP、TMP、TMPDIR 指向本轮 F 盘输出目录的 `temp`。

原始证据位于 `F:/paralls-verification/thread-a/m13-pool-reader-current-20261208-01/`。`state-readers-rg.txt`、`all-pool-rg.txt` 和 `projector-ast.json` 保留当前行号与调用表达式。此前读取清单见 [2026-11-29 清单](m1-3-pool-reader-inventory-20261129.md)，实现设计与执行记录见 [checkpoint 计划](m1-3-pool-checkpoint-plan-a-20261207.md)。

## 仅静态的调用清单

| 读取方 | 位置 | 当前用途与 checkpoint 路径 |
|---|---|---|
| PoolAuthorityService | `backend/app/gameplay/pool_runtime.py` 第 689 行 | 写前及当前状态读取调用 `rebuild_from_store` |
| MoraleRefoldAuthority | `backend/app/gameplay/morale_refold_runtime.py` 第 202、286 行 | 当前 projection 和历史 eligible 事件读取均调用 `rebuild_from_store`，casualty refold 复用 projection |
| GameplayReadAs | `backend/app/gameplay/read_as.py` 第 129–139、170–187 行 | 校验 Morale 的 Owner、Pool schema、faction visibility 与事件映射，通过 `qualification_at` 后调用 Morale `projection_at`，间接进入 checkpoint 路径 |
| FacilityIntegrityAuthority | `backend/app/gameplay/facility_integrity_runtime.py` 第 147 行 | integrity 状态读取调用 `rebuild_from_store` |
| FacilityGateLayeredAuthority | `backend/app/gameplay/facility_gate_layered_runtime.py` 第 121、186 行 | 初始化及各层 impact 状态读取调用 `rebuild_from_store` |
| impact obligation 重建 | `backend/app/gameplay/impact_gate_obligation.py` 第 40、57、58、88 行 | 根据 adjustment 与 threshold 事件重建恢复义务，仍需要原始来源事件 |
| PlacePassabilityAuthority | `backend/app/gameplay/place_passability_runtime.py` 第 407、409 行 | 校验指定 breach 事件的来源依据 |
| SiegePhysicalInputAuthority | `backend/app/gameplay/siege_physical_input_runtime.py` 第 407 行 | 校验签名输入所引用的 threshold 事件 |
| L5 Reaction | `packs/county_siege_morale_presence/reactions/reactions.yaml` 第 12 行 | 订阅 threshold 事件并派发 Presence 输出 |
| 版本化 L5 Reaction | 同包 `_1_0_1`、`_1_0_2`、`_1_0_3` 的 `reactions/reactions.yaml` 第 12 行 | 同样声明 threshold 事件触发；`_1_0_2`、`_1_0_3` 声明 Morale Pool FactType |
| schema 与图投影 | `backend/app/gameplay/pool_event_schema.py` 第 6–12、25 行 | 登记七类事件，供通用事件发现、FactType 与图订阅使用 |
| rule pack validator | `backend/app/gameplay/rule_pack_validator.py` 第 29、100、103 行 | 解析 PoolDefinition 与 PoolThreshold 声明 |

`M6_5SiegeRuntime` 通过各 authority 及 obligation 重建组合这些调用，并声明默认 Morale Pool。版本化 Facility 包声明三个 Gate Pool。schema factory 的注册和 schema-ref 解析见 `event_schema_registry.py` 第 293–307、515 行，图订阅接线见 `models/fact_type.py` 第 76–78、99–101 行及 `main.py` 第 2384 行。

AST 范围为 `backend/app/**/*.py`，定位导入 `PoolProjector` 的模块及原语自身的 `rebuild`、`rebuild_from_store` 调用。rg 另覆盖 `backend/app`、`scripts` 与 `packs` 的 Pool 名称、事件族与 schema 引用。动态调用、外部客户端及未检出的间接别名调用仍未核实。

`rebuild_from_store` 第 191–206 行选择来源 revision 和 global sequence 均满足读取上界的 checkpoint。`rebuild` 继续重建并核对 canonical prefix，再恢复 snapshot 和折叠 tail。当前仍读取完整来源流，prefix 校验成本保留。吞吐、内存与 D6 预算未由本轮测量。

事件依据校验、恢复义务重建、Reaction 及通用图投影继续消费其各自需要的来源事件。四个状态读取模块的 checkpoint 接线与这些事件消费者分别按实际调用记录。

## 已验证

定向命令在 worktree 根运行，命令前核验 Python 版本和 `app.__file__`。

```powershell
$env:PYTHONPATH = "$PWD\backend"
$run = 'F:\paralls-verification\thread-a\m13-pool-reader-current-20261208-01'
$env:TEMP = "$run\temp"
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp "$run\pytest-temp" backend/tests/test_pool_runtime.py backend/tests/test_pool_checkpoint.py backend/tests/test_morale_refold_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_l5_dispatch_runtime.py backend/tests/test_l5_reaction.py backend/tests/test_authority_graph_projection.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_rule_pack_validator.py
```

原始结果 `411 passed, 6 warnings in 18.06s`，退出码 0，保存在 `pytest.log`。警告涉及现有 Starlette/httpx、AnyIO 与 FastAPI 生命周期弃用提示。

补跑间接读取入口，在相同环境执行 `python -B -m pytest -q -p no:cacheprovider --basetemp <run>/pytest-morale backend/tests/test_morale_read_as.py`，原始结果为 `14 passed, 2 warnings in 1.12s`，退出码 0，见 `pytest-morale.log`。两次执行的结果分别记录。

选集逐份串行运行 `compare_selection.py --repo <A-worktree> --selection <manifest> --output <不存在的子目录>`，每次启动前核验当前 worktree import。汇总原文保存在各选集同名 `.log`，逐批结果位于同名子目录。

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| m1-3-pool | 51 | 0 | 0 |
| m1-3-pool-checkpoint | 18 | 0 | 0 |
| m1-3-pool-domain-owner | 1 | 0 | 0 |
| 冻结 ownership | 24 | 0 | 0 |
| 冻结 modifier | 12 | 0 | 0 |
| 冻结 equipment | 87 | 0 | 0 |
| 冻结 inventory | 56 | 0 | 0 |
| 冻结 shared-replay | 990 | 0 | 0 |

八次比较退出码均为 0。G5 要求的全部已登记选集本轮未重跑，完整 G5 仍未核实。

## U1–U11 与剩余工作

| 项 | 等级 | 本轮覆盖 |
|---|---|---|
| U1、U2 | 仅静态 | 当前 Owner/读取职责及事实来源清单 |
| U3 | 已验证，有界 | 当前持久重开、checkpoint 与既有兼容测试 |
| U4、U5 | 已验证，有界 | 原语、revision、幂等及拒绝路径定向回归 |
| U6 | 部分已验证 | A 仓库清单及对应消费者测试，外部/动态读取未核实 |
| U7 | 部分已验证 | Morale 历史资格与本地读取测试，完整生产绑定验收仍开放 |
| U8 | 未做 | 本轮没有跨域迁移或替换原语实验 |
| U9 | 未运行 | 本轮全量 backend、Harness all 与生产环境验收 |
| U10 | 未运行 | 本轮实际 revert 与 integration 移植 |
| U11 | 已验证，有界 | 本轮登记的三个 Pool 选集 |

M1-3 自动调度、world-window 结算规则和非零速率生产内容仍待确定，沿用 [调度边界审计](m1-3-pool-scheduler-boundary-audit-20261201.md)。需要平台/领域调度归属与内容合同输入。B 的 Morale reader 交付还需最终生产 session/actor、principal 与 checkpoint 组合证据。该清单同时保留 M2-2/U7、U9、部署、实时 Unreal 和完整 siege 的未覆盖状态。

## B 发布状态对账

本轮 `git ls-remote origin refs/heads/thread-b/morale-read-as-20261203 refs/heads/thread-a/ownership-bond-followup-20261121` 仅返回 A 的 `e9525266`。H-A-616 的历史 clean-checkout 结果继续绑定 B SHA `8600f7f30b5cdaed94707ca2a6362a489633b5f0`，该远端 ref 当前可达性未获本轮确认。B 需提供当前可获取的发布 ref。A 已有 Organization 输入与 Pool checkpoint 机制可供后续组合验证。
