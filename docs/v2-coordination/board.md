# 迁移任务账本

- 版本 1（2026-11-22）。配套：[AUTONOMY.md](AUTONOMY.md)（自主推进规则与门禁）、[PROTOCOL.md](PROTOCOL.md)、[BOUNDARIES.md](BOUNDARIES.md)。
- 上位文档（文档仓库）：`docs/superpowers/specs/2026-11-22-architecture-v2-migration-spec.md`（成功标准 1–11、单元 DoD U1–U10）、`docs/superpowers/plans/2026-11-22-architecture-v2-migration.md`（里程碑 M0–M8）。
- **本文件是"现在在做什么"的唯一权威。** 状态只在这里更新；线程每完成一个单元或换任务，改本文件对应行，不要只在对话里说。
- 状态取值：`待开工` / `进行中` / `待门禁` / `已合并` / `阻塞`。
- "标准"列指本任务服务的成功标准编号（规格第三节）。

## 一、当前里程碑

M0 盘点 + M1-1 分片提交。两者都是准备性质：**尚未迁移任何域**，对成功标准 1–11 的直接贡献为零。

## 二、任务表

| 任务 | 归属 | 状态 | 产出 | 阻塞 / 放行条件 | 标准 |
|---|---|---|---|---|---|
| M0-1 runtime→Owner 映射（含 Combat 落点、Contract 事实清单） | B | 待门禁 | `docs/verification/m0-inventory-20261122/m0-1-runtime-owner-map.md` | 提交 `a7a66301`；只读，未跑测试 | 1、2 |
| M0-2 共享机制采用表 | B | 待门禁 | 同目录 `m0-2-mechanism-adoption.md` | 提交 `a7a66301` | 3 |
| M0-3 第二真相复核 | B | 待门禁 | 同目录 `m0-3-second-truth.md` | 提交 `a7a66301` | 11 |
| M0-4 读取方静态图 | B | 待门禁 | 同目录 `m0-4-readers.md` | 提交 `a7a66301`；993 调用 / 115 文件 | 4 |
| M0-5 Command 信封抽查 | B | 待门禁 | 同目录 `m0-5-command-envelope.md` | 提交 `a7a66301` | 1 |
| M0-6 波次表 | B | 待门禁 | 同目录 `m0-6-waves.md` | 提交 `a7a66301`、`c4a53e75`；静态输入，未验证 | 全部 |
| **M0.5 Owner 登记名单扩展** | A | 已合并 | 规范短名名单 + validator 测试 + `docs/verification/m0.5-owner-registry-20261122.md` | 合入 SHA：`9e0ff06c`；标签：`integration-2026-11-22-8`；允许名单不表示 Owner 已实现 v2 声明 | 1、2 |
| M1-1 Bond 分片提交 | A | 待门禁 | 三个本地提交 + `docs/verification/m1-1-bond-slices-20261122.md` | 按 AUTONOMY §二、§三 自判；不推送 | 3 |
| M1-2 Holdings 原语 | A | 待门禁 | 通用数量/预留/转移原语 + 固定向量；`docs/verification/m1-2-holdings-20261205.md`、`selection/holdings.json` | 提交 `30f6731e`；本地定向/选集完成，全量存在 24 项已复现失败；本单元不构成 Inventory 等领域 Owner 的 v2 迁移 | 3 |
| M1-3 Pool 原语 | A | 待门禁 | PoolAuthorityService 与可选初始化 event_time；`docs/verification/m1-3-pool-20261205.md` | `9b799928` 独立 25 项通过；A 分支十组选集零差异；全量退出 1，24 个既有失败签名及 14 个短临时路径复测通过项 | 3 |
| M1-4 Place 原语 | A | 待开工 | 同上 | 第 3 波后 | 3 |
| M1-5 Process 归并 | A | 待开工 | 同上 | S-5 已定：排在域迁移之后 | 3 |
| M2-1 读取边界清单更新 | A | 待门禁 | 首批 `docs/verification/m2-1-read-boundaries-20261205.md` | 13 文件 / 97 条 AST 名称匹配，仅静态；Information session 生产路由已定位；全仓库边界与动态调用未做，文档 harness 退出 0 | 4 |
| M2-2 `read_as` | A | 进行中 | Information session/clock `6da75d8f`; Morale integration `7aab1005`; trusted clock forwarding `3b09c019`; content binding `d650f363`; replay test `fe58984d`; production assembly `8daa4104`; `docs/verification/m2-2-morale-production-read-as-20261205.md` | Production reader now assembles Information + pinned Morale registry and Morale authority. Focused 25 passed. This does not complete Morale U7, live qualified route, production Gateway/L5, Presence, or production Gate | 4 |
| M2-3 known_time 推广 | A | 阻塞 | Information 时间合同审计与可执行探针；`docs/verification/m2-3-information-time-contract-20261205.md` | 真实链复现 knowledge event_time=16 / known_time=15，违反正式时间顺序；现有三项合同测试通过但保留该冲突。H-A-015 请求 B 修正域 view 合同；其他域推广未做 | 4 |
| M2-4 投影增量推进 | A | 待门禁 | Ownership 首个生产采用，cursor + 区间校验；`docs/verification/m2-4-ownership-incremental-20261205.md` | 本单元定向 23 项通过，十二组选集 1304 选择项零差异；全量 10559 passed / 24 failed，签名无新增；harness 缺 Godot 阻塞。其他域采用、持久投影 checkpoint 尚未做；实现 `afad3f29`，提交后新增选集 14/0/0 | 7 |
| M2-5 B4 前置设计 | A | 阻塞 | 当前 Store 栅栏与在线交接设计；`docs/verification/m2-5-epoch-handoff-design-20261205.md` | 设计待审阅，H-A-017 请求 Store journal/冻结/激活/审计核心授权；现有栅栏 28 项通过，在线交接未做 | 4 |
| M2-6 首条生产流受 epoch 保护 | A | 待开工 | 实现 + 证据 | 依赖 M2-5 核心授权与在线装配确认；旧设计已有 cadence 首流记录，见 H-A-017 | 4 |
| M3-1 `OwnerCommitBuilder` | A | 待门禁 | `3a064f4f9ba0fc719602548f0695291b9ec5277c`；Ownership/Credential 接入 + 采用测试；`docs/verification/m3-1-owner-commit-builder-20261205.md` | 七组选集零差异；backend 全量 10,532 passed、5 个父提交同样失败、2 skipped、2 xfailed，故全量不记通过；证据提交 SHA 见 `daily/2026-12-05.md` | 3 |
| M3-2 `StoreReadSnapshot` 推广 | A | 待门禁 | LandRight transfer 单前缀采用；`docs/verification/m3-2-land-right-snapshot-20261205.md` | 首个采用 `d624dc9a`；本轮定向 56 项通过，十四组选集 1332 选择项零差异，组合全量 10581 passed / 24 failed，签名与 M2-4 一致；harness 缺 Godot 阻塞。实现 `d3bdf1c1`，提交后新选集 17/0/0；其他域采用未做 | 3 |
| M3-3 R2 推广 | A/B | 待门禁 | A LandRight 重复回执校验已完成，待本单元提交 SHA；`docs/verification/m3-3-land-right-r2-20261205.md` | 定向 80 passed；单元选择集 27、ownership 24、shared-replay 990，均 problems=0 improvements=0；backend 全量结果待进程完成；其他域未做 | 7 |
| M3-4 `pinned_revisions` 校验 | A | 阻塞 | — | S-4 未决 | 3 |
| M4 第 1 波其余域 | 未定 | 待开工 | 每域一份设计与证据 | 待 M0-6 | 1–11 |
| M4-1 LifeState | B | 已合并 | `docs/verification/life-state-20261122/`；`docs/verification/selection/life_state.json` | 合入 SHA：`94c979998803bf52d24d8a8a8288caebdf1f4db4`；U1/U7/U8 偏离见证据，未作 v2 完成声明 | 1–11 |
| M4 第 2 波 | 未定 | 待开工 | 同上 | 待 M0-6 | 1–11 |
| M4 第 3 波（含 debt） | 未定 | 待开工 | 同上 | debt 归属 Economy/Market，枢纽 | 1–11 |
| M4 第 4 波（枢纽） | 未定 | 待开工 | 同上 | 前序波次回归证据 | 1–11 |
| M5 规则包完整化 | A | 待开工 | 加载器 + 校验规则 | — | 5 |
| M6 L5 引擎 | A | 待开工 | reaction/pipeline/workflow/play_pattern | 须在对应探针前落地 | 6 |
| M6-5 Gate breach → Presence 最小集 | A | 阻塞 | Gate v1 pool values and production impact input | Gate leaf/integrity ranges and hysteresis values exist in the A pack; `-20` needs an authoritative impact source. S-1 Combat classification remains unresolved; see H-A-006 | 6 |
| M7 第二真相收口 | A/B | 阻塞 | — | S-2、S-3 未决 | 11 |
| M8 综合验收 | 负责人 | 待开工 | 逐条对照 | 全部里程碑完成 | 1–11 |

## 三、待决（负责人需表态）

| 编号 | 事项 | 影响 | 状态 |
|---|---|---|---|
| S-2 | B0 六字段的 Owner 归属 | M7；涉及 B0 的域迁移 | 未决，等 M0-3 事实 |
| S-3 | 司命 Heavenly Graph 保留或砍 | M7 | 未决，等 M0-3 事实 |
| S-4 | `pinned_revisions` 补校验是否算行为改变 | M3-4 | 未决 |
| S-1 | Combat 分类 | M4 波次、M0-1 | 未决，等 M0-1 |
| S-7 | 11-09 的逐域探针并入成功标准 8 | 验收口径 | 未决 |
| — | 谁做 M4 各波（A 或 B 或轮换） | 全部域迁移 | 未决，等 M0-6 |
| — | M2-6 首流在线保护装配 | L0 强制 | 旧设计记录 cadence 首流/离线决定，在线实施待确认，H-A-017 |

## 四、更新规则

- 线程开工某任务：状态改 `进行中`，填单元名。
- 单元完成且自测通过：改 `待门禁`，填提交 SHA。
- 合并后：改 `已合并`，填合并 SHA 与标签。
- 遇到 AUTONOMY §二"必须停"的项：状态改 `阻塞`，并在对应行写清卡在哪，同时在 `handoff.md` 记一条。
- 本文件由两个线程共同追加/修改；同一行同一时间只有一个线程在改。
- M3-3 R2 行为提交 `90593814`。待门禁；提交后选择集 `selected=27 problems=0 improvements=0`。全量 `10602 passed, 24 failed, 4 skipped`，退出 1，失败为既有基线/环境签名，未宣称通过。
