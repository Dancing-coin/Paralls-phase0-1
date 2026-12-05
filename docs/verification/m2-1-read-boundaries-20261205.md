# M2-1 读取边界清单首批

## 基线与证据等级

源码基线 `0a398abdff220dfcef366eb430aa5aa7e7243d4f`。本单元为静态审计，覆盖 Ownership、Credential、Information 及直接消费者。结论范围为表列路径。全仓库读取边界盘点仍未做。

原始证据位于 `F:/paralls-verification/thread-a/m2-1-read-boundaries-20261205-01/`。执行 `F:/codex-temp/paralls-g0-py312/Scripts/python.exe F:/paralls-verification/thread-a/m2-1-read-boundaries-20261205-01/audit.py`，输出 `files 13 calls 97 rg_exit 0`。`calls.json` 保留调用所在函数、行号和 AST 表达式，`readers-rg.txt` 保留 backend/app 与 scripts/verification 的符号匹配。脚本按八个调用名称匹配，动态派发、别名和未列模块未覆盖。97 条匹配包含投影内部调用，不能当作 97 个独立生产读取入口。

## 当前边界

下表全部为仅静态。行号对应上述源码基线。

| 文件与位置 | 调用关系与用途 | 主体可见性边界 | 剩余工作 |
|---|---|---|---|
| `backend/app/main.py` 2084、5363、5376 | 装配 session service，接收 gameplay_read_as_request，输出 gameplay_read_as_projection | 实际生产 transport 路由进入 session adapter | 外部客户端与在线时钟本单元未覆盖 |
| `backend/app/services/gameplay_read_as_session_service.py` 30–49 | 校验呈示/当前 binding、principal、epoch、租约、actor grants、权威时钟，再调用 read_as | 主体来自 backend-issued actor grant，请求禁传 principal 与 authoritative_tick | Morale dispatch 待 B reader 交付后装配 |
| `backend/app/gameplay/read_as.py` 53–120 | registry 校验后调用 recipient report/knowledge reader | 仅两个 Information FactType，private、recipient_of(subject)，精确 scope；缺 reader 返回 read_as_fact_type_reader_unavailable | 一般角色/阵营读取未做 |
| `backend/app/gameplay/information_runtime.py` 317、406、422 | report recipient 历史读取；knowledge 复用 report 资格判断 | 已提交 delivery 链约束收件人和时间窗 | knowledge known_time 冲突依 H-A-015 等 B 修正 |
| `backend/app/gameplay/organization_qualification_runtime.py` 111–139 | qualification_at 从权威历史流计算资格 | 供 selector 决策使用的输入；注册主体读取接线尚未做 | 保留 granted/revoked/unknown 事实语义，结果映射 allowed/denied/unknown；本单元未实现 Morale reader |
| `backend/app/gameplay/ownership_runtime.py` 213–220、409 | projection 有界增量推进；命令内部读取权利/合同前置条件 | 返回完整 Owner 投影，调用点用于内部权威判断 | 对外发布须经有资格合同的 reader |
| `backend/app/gameplay/credential_runtime.py` 170–178 | presentation validator 共享一次 snapshot，重建 Credential/Inventory/Ownership | LandRight 命令持有者校验 | 全部 land-right 跨域单 cut 未做 |
| 同文件 284–294、338–339、375–380 | issue/revoke/supersede 前置投影 | 内部写入授权与一致性判断 | issue/supersede 仍有多次 Store 读取，snapshot writer 采用未做 |
| `backend/app/gameplay/credential_reference_chain.py` 86–109 | freeze_inputs 一次读取后供三个 projector 与 EvaluationFrame | 规则输入冻结 | 没有主体 visibility selector，面向主体读取接线未做 |
| `backend/app/gameplay/land_right_runtime.py` 102–124 | transfer 读取 Ownership/Credential/Inventory，再调用 presentation | 内部权威写入前置检查 | transfer 自己的 cut 与 validator cut 分开 |
| `backend/app/gameplay/adventure_basic_closure.py` 82–87、191–266 | 在线捕获、重建领域 facade 与闭环证据 | 全状态回放/验证消费 | 对外 facade 发布资格本单元未核实 |
| `backend/app/gameplay/adventure_basic_reference.py` 821、1102 | Scenario4/5 使用 Ownership 投影 | 场景 facade 消费 | 实际外部 transport 暴露与隐私过滤未核实 |
| `backend/app/gameplay/ownership_contract_debt_sample.py` 79、103、114 | 结算样例读取 Economy/Ownership | 样例内部结算/证明 | 其他入口未覆盖 |
| `backend/app/gameplay/fixed_offer_purchase.py` 137、172–173、241–272 | offer 发布与购买读取完整领域投影 | 内部权威前置条件 | 只读盘点；发布路径多 cut，独立任务处理 |
| `backend/app/gameplay/gift_runtime.py` 121–131 | gift_asset 同一 events 重建 Ownership 与双方 Inventory | 内部权威前置条件 | 只读盘点，B 域后续迁移 |

资格历史同时要求 `recorded_at_tick <= as_of_tick` 与 `effective_from_tick <= as_of_tick`，有效区间为半开区间。缺失、畸形历史及未来查询保持 unknown。`source_revision` 取所选事件 stream_revision，`validated_stream_revision` 记录验证过的完整历史长度。上述均从函数体静态核对，本单元运行验证未做。

## 架构图

```mermaid
flowchart LR
  Client[当前 客户端请求] --> Session[当前 session 与 clock 边界]
  Session --> Reader[当前 GameplayReadAs]
  Registry[当前 FactType registry] --> Reader
  Reader --> Info[当前 Information recipient readers]
  Store[当前 EventStore] --> Info
  Store --> Internal[当前 Owner 内部投影与命令判断]
  Store --> Replay[当前 closure 与重放 facade]
  Org[当前 Organization 资格输入] -.-> Morale[待实施 Morale reader 接线]
  Morale -.-> Reader
```

## 时序图

```mermaid
sequenceDiagram
  participant C as 当前客户端
  participant S as 当前 session adapter
  participant R as 当前 GameplayReadAs
  participant I as 当前 Information
  C->>S: actor grant 与历史 scope
  S->>S: binding 与权威时钟检查
  S->>R: 已授权 actor 与 as_of_tick
  R->>R: registry 与 reader 合同检查
  R->>I: recipient 历史读取
  I-->>R: scoped view 或无可见事实
  R-->>C: 经 session transport 输出
  Note over R,I: Morale shared dispatch 待实施
```

## 数据流图

```mermaid
flowchart TD
  Events[当前 持久事件与 revision] --> Full[当前 内部全状态投影]
  Events --> History[当前 delivery 历史资格]
  Binding[当前 backend binding 与时钟] --> Scope[当前 actor scope 与查询时点]
  History --> Filter[当前 recipient reader]
  Scope --> Filter
  Filter --> Output[当前 ScopedProjection]
  Full --> Commands[当前 Owner 命令与 replay 验证]
  Full -.-> Future[待实施 其他 FactType 合同与主体过滤]
```

## 单元状态与后续

| 项 | 状态 |
|---|---|
| U1 Owner、U2 FactType | 仅静态，盘点已有声明与读取边界 |
| U3 原语、U4 命令、U5 EventSchema、U6 规则包 | 本单元无实现工作，未做新迁移 |
| U7 主体读取 | 仅静态，Information 路由已定位，一般 U7 未完成 |
| U8 重放 | 仅静态，消费者已列，运行验证未做 |
| U9 幂等与拒绝、U10 探针 | 本单元运行验证未做 |
| U11 选择集 | 文档审计，沿用既有选集，无新增 runtime 节点 |

pytest 定向、冻结选集与全量本单元未运行。M3-2 的全量与选集结果仍归其独立证据文件。已验证文档 harness 退出 0、overall_docs_passed=True、cleanup_status=passed，原文 docs-console.txt，导出 `F:/paralls-verification/thread-a/m2-1-read-boundaries-20261205-docs-01/`。环境为 Python 3.12.2、SQLite 3.43.1，app.__file__ 落在当前 worktree/backend/app，tempfile 根在本轮 F 盘证据目录。回退采用本单元文档提交的 git revert，演练未做。

B 所需的 Morale 资格输入合同沿用 H-A-005、H-A-012。待 B 交付域 reader 及组合 replay 后，A 处理共享 dispatch。Presence 权威时间合同另列。本单元无新增负责人裁定请求。全仓库调用图、场景 facade 外部暴露审计以及动态导入调用仍未做。
