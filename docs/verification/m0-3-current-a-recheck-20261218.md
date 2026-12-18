# M0-3 当前 A worktree 第二真相复核

- 日期：2026-12-18（Asia/Shanghai）。A 分支 `thread-a/ownership-bond-followup-20261121`，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。复核包含当前未提交源。
- 范围沿用历史 M0-3 的四组具名核对面。结论是当前静态事实盘点，不外推为完整重复状态扫描，也不提出所有权或架构修复裁定。

## B0 六字段与持久事实

`PopulationHotState` 仍定义并初始化 `last_update_tick`、`activity_phase`、`fatigue`、`need_pressure`、`next_due_tick`、`starvation_credit`。`continuous.py` 从 hot row 读取并计算字段，`population_continuity/world.py` 将部分结果回写 hot state，并在启用 `DailyRhythmRuntime` 时调用 `publish_state`。Daily Rhythm 为 fatigue、need_pressure、starvation_credit、activity_phase 注册四个 FactType 并 append initialized/state_updated 事件。`FactType` registry 将这四项映射到 `daily_rhythm` domain。

这证实同一连续状态存在 hot-state representation 与 event-backed Daily Rhythm representation。`last_update_tick` 和 `next_due_tick` 没有出现在该四项 FactType mapping 中。当前扫描未确定二者是缓存、派生值还是应由事件权威化，也未证明每个 hot-state mutation 都与持久 append 原子绑定。Owner declaration、恢复来源及一致性契约仍需权威证据。

## Siming 投影订阅和 revision reconciliation

`main.py` 以 `FACT_TYPE_REGISTRY.event_types()` 枚举已注册 gameplay event types，并为 `gameplay.` 前缀事件逐个订阅 authority graph projector；另外对若干 FactType 值逐项订阅。该路径不是 `subscribe("*")`，前缀过滤用于订阅已注册事件，不能视为 Owner 路由。当前没有找到 `DOMAIN_BY_EVENT_PREFIX` 或 `domain_by_event_prefix` 符号。

`authority_graph_projector.py` 将输入 `source_revision_vector` 写入图记录，但本轮未建立跨 Owner 的完整 revision reconciliation 或 OwnerFactQuery 路径。注释仍将该能力标为后续方向，不能把存储 revision metadata 当作已完成的权威对账。

## Siming 局部状态副本

- `InMemorySimingStateTree` 持有 `_latest_snapshot`，由观察事件构造并安装状态树 snapshot。
- `SimingGlobalSituationLayer` 持有 `snapshots` 字典和 `trace`，`assemble_snapshot` 聚合调用方提供的事实/事件并可安装结果。
- `SimingNarrativeCore` 持有每个 room 的 open-count 与 revision 字典，并支持通过 `install_room_state` 安装显式 after-state。

这些是当前存在的局部状态表示。静态核对没有证明它们与 Owner state 是三个权威真相，也没有证明其 durable recovery、source revision fencing 或完整 replay lifecycle。

## 前缀路由与私有跨 runtime 调用

- 未发现 `DOMAIN_BY_EVENT_PREFIX` 或 `domain_by_event_prefix`。其他代码仍有针对特定域的 `startswith` 选择器，例如 Population activation、Economy random、Inventory、Machine、Social Delivery，须按调用点理解，不能合并为统一 Owner router。
- `ecology_runtime.py` 从 `economy_runtime.py` 导入并调用两个私有 capability issuer：`_take_weather_quote_admission_issuer` 和 `_take_weather_quote_fanout_admission_issuer`。
- `construction_production_runtime.py` 和 `survival_runtime.py` 从 `patch_runtime.py` 导入私有 `_canonical_digest`。

跨 runtime 私有调用现状仍可见。它们是否违反现行机制边界、是否需公开 capability API，属于正式设计/Owner裁定，静态扫描不替代裁定。

## 结论

历史四组检查面均已对照当前 A 源复核，发现 B0 dual representation 与未闭合的 revision/Owner 关联仍需进一步梳理。M0-3 仍待门禁，因为本次只复核历史命名面，没有完成 repository-wide second-truth inventory、Owner adjudication 或恢复/写入一致性验证。没有源代码或测试变更；恢复相关测试和失败窗口探针的结果见后文。

## B0 恢复锚点与 Daily Rhythm 失败窗口复核

当前发布路径在 `RuntimeCadencePublisher._confirm()` 中先调用 `WorldContinuityRuntime.confirm_population_cadence()`，再写 `population-receipt:*` 和周期性的 `population-recovery:*` projection checkpoint。`confirm_population_cadence()` 先以 `PopulationHotState.commit_batch_atomic()` 安装六字段热行，然后逐 actor 调用 `DailyRhythmRuntime.publish_state()`。Daily Rhythm 自身通过 `daily-rhythm:{actor_id}` 流的独立 `append_batch` 持久化 `daily_rhythm.state_updated`，随后才返回到 Population 发布路径。

恢复解析要求 Population cadence 事件、stream revision、global sequence、对应 outbox 且 delivery state 为 `delivered`，并校验 receipt、record digest、kernel digest 和 recovery state。完整 checkpoint 与 receipt checkpoint 通过 `save_projection_checkpoints_atomic()` 一起保存，已有测试覆盖 checkpoint 写入失败时两者回滚，以及 delivered outbox 的重开恢复。

生产等价装配探针在 `WorldContinuityRuntime(event_bus=..., owner_store=...)` 上注入一次 `DailyRhythmRuntime.publish_state()` 失败。结果为 `RuntimeError:rhythm_append_failed`，Population cadence 事件已写入 1 条，Daily Rhythm 初始化事件已有 1 条，`latest_confirmation` 仍为空，`confirmed_tick` 仍为 0，但 hot row 已推进到 `last_update_tick=60`、`revision=1`。恢复同一 cadence 的第二次调用在恢复原 publish 方法后得到 `ValueError:hot_state_revision_conflict`，没有形成 receipt 或 recovery checkpoint。这证明 hot-state commit 与 Daily Rhythm append 目前不是同一原子提交边界，失败窗口会留下已推进但未确认的内存热状态；现有恢复锚点能拒绝不完整 durable 状态，但不能把该窗口自动变成成功确认。

本轮从三个恢复相关测试文件运行 53 个测试，结果为 `53 passed, 4 warnings`，用例覆盖 cadence 事件/outbox、receipt/full checkpoint 原子性、长会话恢复、真实 main assembly 重开及 process outbox 恢复。以上探针和测试只确认当前语义，不作 Owner 归属裁定。S-2 仍需由负责人选择以下正式处理之一：将六字段整体作为 Population 的可重建 hot state，并把 Daily Rhythm 作为独立派生/投影交付，或把 Daily Rhythm 写入纳入与 Population cadence 的共同 Owner 事务边界。当前代码只实现前者的部分恢复约束，未实现后者的跨流原子提交。
