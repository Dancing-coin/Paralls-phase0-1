# M1-1 Bond 在 A 主工作区的组合复验

- 本地 HEAD 为 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。远端 A 经 `git ls-remote` 核对为 `8db04b050e647b19bd8dba01fd75ff3398ec6a21`。
- 使用 `git diff --binary HEAD 8db04b05 -- backend packs` 生成补丁，通过 `git apply --check` 后应用到 A 主工作区。原始补丁为本轮证据目录中的 `upstream-code.patch`。已有 Machine、Contract R2 和文档改动保留。分支 HEAD 和索引未移动。
- Python 3.12.2、SQLite 3.43.1，`app.__file__` 为 `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`。原始环境见 `environment.log`。
- 组合使用 `python -m pytest -q -p no:cacheprovider --basetemp <F 盘证据目录>/p` 执行 16 个测试文件，覆盖 Bond scoped stream、私有读取、生命周期和 checkpoint、Owner 声明、规则包、Machine、Credential 和 Contract R2。结果 `397 passed, 2 warnings`，退出 0。原始输出为 `focused.log`，退出码见 `focused-exit.txt`。
- 原始证据目录为 `F:/paralls-verification/thread-a/a-bond-upstream-composition-20261210-01`。以下结果均属于 A 混合未提交工作区。

| 验收点 | 证据等级与范围 |
|---|---|
| U1 / U2 | 已验证 Ownership stewarded 声明、Bond 包与写集校验、scoped FactType/stream 以及旧 Bond 流读取。 |
| U3–U6 | 定向复验涵盖 schema registry、生命周期、checkpoint 及部分 Credential 消费者。真实图投影交付、完整消费者清单及全部旧存档路径待验。 |
| U7 | 服务层历史读取与 SQLite 重开已验证。生产 WebSocket/session route 后续由 H-A-672 实际复验，当前范围和结果以文末补充为准。 |
| U8 | 已验证 Bond 包加载、schema 引用和 Owner 写集约束。完整包迁移及领域不变量覆盖待验。 |
| U9–U11 | 定向结果见上。完整门禁、全量 backend、Harness all、组合回退及 integration 复验待执行。 |

正式 transfer 摘要和详细 EventSchema 已对齐，沿用现有持久事件含义。

## 补充验证

- 下游定向覆盖 M6-5 package archive 与部署清单装配、Bond 到期消费者、Adventure closure、Credential checkpoint/reference rebuild、LandRight revision vector。六文件结果 `100 passed, 6 warnings`，原始输出为 `consumers.log`。
- 使用冻结基线的 `compare_selection.py` 串行运行 Bond Owner 声明、Bond 到期、Ownership、shared-replay，分别选择 2、12、24、990 项，四组退出码均为 0，均为 `problems=0 improvements=0`。Owner 声明清单从远端提交读取，原始结果见 `summary.log`。
- 两次定向均在 A 根目录执行 `python -m pytest -q -p no:cacheprovider --basetemp <run>/<目录>`，`PYTHONPATH` 指向本地 backend。以下文件均位于 `backend/tests/`。

| 临时目录 | 测试文件 |
|---|---|
| p | `test_ownership_bond_fact_type_stream.py`、`test_ownership_bond_read_as.py`、`test_ownership_bond_lifecycle.py`、`test_ownership_checkpoint.py`、`test_owner_declaration_registry.py`、`test_machine_runtime.py`、`test_gameplay_event_schema_registry.py`、`test_rule_pack_validator.py`、`test_credential_fact_type_registry.py`、`test_credential_runtime.py`、`test_credential_reference_chain.py`、`test_contract_runtime.py`、`test_inf2ae_facility_commissioning_review_contract.py`、`test_inf2ag_public_workshop_service_contract.py`、`test_inf3s_government_drought_assessment_contract.py`、`test_inf3t_municipal_drought_assessment_fulfillment.py` |
| p-consumers | `test_m6_5_siege_runtime.py`、`test_ownership_bond_temporal_consumer.py`、`test_adventure_basic_closure_evidence.py`、`test_credential_checkpoint.py`、`test_credential_reference_rebuild.py`、`test_credential_v2_land_right_revision_vector.py` |

此轮结果绑定本地 A 混合工作区。完整 backend、Harness all、integration、真实 Unreal 与端到端 siege 待验。

## U7 生产入口方案记录（后续已授权并接入）

静态核对：`backend/app/gameplay/m6_5_siege_runtime.py:593` 加载 Ownership Bond 包，第 641 行 构造包含该包 FactType 的 GameplayReadAs。 `backend/app/main.py:5586、5634、5689、5741` 的四个生产调用分别读 Information report、knowledge、Morale、Presence。Bond 当事方 selector 已在服务层验证。

当时建议授权 A 在共同边界 `backend/app/main.py` 增加专用 Bond 读取入口，沿用现有 session binding、租约检查和权威时钟。负责人后来已授权，当前 route 使用 actor、FactType、as_of_tick，由既有 GameplayReadAs 判断 Bond 当事方。真实 production WebSocket 测试已通过，完整结果见文末 H-A-672 补充。此前的“待裁定”表述为授权前历史记录。

## 当前组合 Bond read_as 复验

- Python 3.12.2，SQLite 3.43.1，A worktree 的 app.__file__ 已核实。定向覆盖 Bond read_as、FactType/stream、lifecycle、checkpoint 与 M6-5 package assembly，结果 119 passed, 6 warnings，退出 0。日志 F:/paralls-verification/thread-a/bond-read-as-current-20261210-01/focused.log。
- 当前组合选择集：bond expiry 12 节点、Ownership 24 节点、shared-replay 990 节点，全部 problems=0 improvements=0，退出 0。原始逐组日志与批次位于同一 F 盘目录。
- 该节原有服务层证明和 route 设计是接入前状态。当前 `main.py` 已有专用 `ownership_bond_read` route，实际 `/ws` 验证和 scope 见文末 H-A-672。本节的建议入参描述不是当前生产协议定义。
- 历史代码和接入证据仍绑定 A 未提交组合。没有新增 SHA、提交或 integration 结果。

## 2026-12-10 U7 Bond 生产 WebSocket route 复验（H-A-672）

- `backend/app/main.py` 的 `ownership_bond_read` 已在负责人授权后接入，复用 session binding/lease、actor allow-list 与 authoritative tick，再调用既有 `GameplayReadAs`。
- `backend/tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical` 连接 `main.app` 的 `/ws`，验证未绑定拒绝、HTTP trusted-local enrollment、subject/target 正向、outsider 拒绝、撤销后的当前点拒绝、future tick 拒绝及 durable reopen 后事件集不变。结果 `1 passed, 6 warnings in 4.22s`，退出码 `0`。
- Python `3.12.2`、SQLite `3.43.1`、`PYTHONPATH` 与 `app.__file__` 指向 A worktree。原始输出位于 `F:/paralls-verification/thread-a/a-bond-live-ws-route-20261210-01/`。九文件组合中也执行该测试，结果 `119 passed, 10 warnings in 50.10s`。
- 此证据关闭的是 U7 production WebSocket route 的有界向量，不代表 M1-1 全部完成。U3–U6 完整消费者和旧存档路径、U8 完整包迁移不变量、U9–U11 整体门禁、全量 backend、Harness all、干净检出与 integration 仍未关闭。结果绑定 A 混合未提交工作区。
