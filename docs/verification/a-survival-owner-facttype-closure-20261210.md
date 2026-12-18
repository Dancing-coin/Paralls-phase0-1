# Survival Owner → FactType → EventSchema 闭包核对

日期：2026-12-10  
核对范围：A 当前混合工作区，源码基准 HEAD 794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5。  
结论等级：仅静态核对。没有运行测试，没有修改 runtime、schema、registry 或 Pack。

## 已核实的事实流

SurvivalAuthority principal 为 actor_gameplay.survival_domain（survival_runtime.py:259-260）。普通 need/state 写入流形如 gameplay:survival:{actor_ref}；owner-bound environment consumer descriptor 使用 gameplay:survival:{profile_ref}（closed_generic_gameplay_families.py:505）。Expiry、dispell、transform、compensation 与 ecology consumer fragments 均由 Survival principal 提交，状态生命周期 fragments 明确声明 project 可见性。weather/ecology target 生命周期合同也将 projection scope 设为 project。

静态核到的当前持久事件族：

| 事件族 | 写入入口/调用侧 | 投影或生命周期参与者 |
|---|---|---|
| gameplay.survival.need_tick | SurvivalAuthority.settle_tick、build_due_tick_fragment；fixture 调用位于 bakery_reference_runtime.py:461-464 | SurvivalProjector.rebuild；只读镜像 bakery_mirror_source.py:42 |
| gameplay.survival.consumption_accepted | SurvivalAuthority.settle_consumption | SurvivalProjector.rebuild 当前记录 stream revision；不从该事件单独重建 need 数量 |
| state_applied、obligation_opened | apply_effect_state、四个 weather-front adapter、owner-bound environment consumer | SurvivalProjector；EcologyTemporalConsumer；Semantic Authority；activation/obligation lifecycle |
| state_expired、obligation_settled | build_state_expiry_fragment，由 Population Continuity/semantic/environment obligation coordinator 交给 Survival commit | SurvivalProjector；ObligationLifecycleProjection；world_runtime/obligations.py；population_continuity/batch.py |
| state_dispelled、state_transformed、obligation_cancelled | build_state_dispel_fragment、build_state_transform_fragment，由 SemanticAuthority 调度 | SurvivalProjector；semantic action replay |
| obligation_retry_scheduled | build_state_retry_fragment，由共享 obligation settlement | ObligationLifecycleProjection |
| state_compensated、obligation_compensated | build_state_compensation_fragment | SurvivalProjector；ObligationLifecycleProjection |

SurvivalProjector 负责 need 与 state projection，并可从 checkpoint_at 指定位置读取（survival_runtime.py:311-337）。共享 obligation replay 另行识别 retry 生命周期。SurvivalProjector 的事件白名单没有 obligation_retry_scheduled，此事件不会改变它所维护的 need/state projection。模型层 backend/app/models/fact_type.py:50-51 仅保留 obligation_settled 与旧 body_changed 的 survival_body 分类映射。该旧映射不是当前 runtime 事件的完整 EventSchema 或 FactType 声明。

## Owner、FactType 与 EventSchema 登记状态

- fact_type_registry.py:12-33 将短名 Survival 列入 Owner 名称允许名单，但 REGISTERED_OWNER_DECLARATIONS 中没有 Survival 声明。名称准入不代表其已完成 L3 声明。
- packs 当前没有 Survival Owner 的 FactType YAML。扫描仅命中其它域 Pack 和 Owner 名称登记。
- event_schema_registry.py 没有 Survival 事件 schema 常量或 Survival bundle 注册入口。central factory 无 Survival schema 组合调用。
- gameplay_schema_event_types() 驱动的旧 FactTypeRegistry 只能看到显式 schema 声明；旧 survival_body 映射目前仅覆盖两种事件名，不能自动覆盖现行 need、consumer 与生命周期事件。

这意味着现有写入、projection 和 governed lifecycle 有多个局部合同，但尚未闭合到目标二要求的完整 Owner declaration、FactType identity/scope/visibility 与 EventSchema registry。不能依据 event prefix 直接生成宽泛 FactType。

## 实际消费者与边界

- EcologyTemporalConsumer 根据已提交的 Ecology source 及 revision 计划 Survival owner fragment；消费者合同位于 ecology_consumer_platform.py:126-145，descriptor 位于 closed_generic_gameplay_families.py:505。
- SemanticAuthority 读取 SurvivalAuthority.projector() 并按 Survival fragment 执行 expiry、dispel、transform。
- Population Continuity 通过 Survival owner fragment 结算 expiry；共享 ObligationLifecycleProjection 读取 Survival lifecycle 事件。
- Bakery reference/mirror 路径使用 need tick 作为演示来源或只读计数，不能等同于正式生产 need scheduler。
- main.py 当前设置 survival_mode=narrative 是场景装配配置，未找到它调用 settle_tick 的证据。
- 专项测试覆盖 runtime、tick/consumption、cross-domain settlement、state obligation、semantic state action、weather-front consumer 和 replay participant。现有测试未证明完整 Survival FactType/Owner declaration、schema enforcement、包迁移或 production cadence。

## 仍缺的权威输入

1. Survival Owner 需给出首批 FactType 边界及每项 identity/scope/visibility/selector，明确 need metric、状态效果、obligation 是否一项或多项事实。
2. Survival Owner/规则负责人需提供 need 定义、单位、rate 和版本来源，以及 last_tick、authoritative tick 与规则 revision 的关系。代码中 decay_per_tick 是输入参数，不能据此推定正式 rate。
3. Ecology/Population 事实源负责人需确认输入事件及 revision vector 的正式稳定合同，并界定哪些来源可授权 Survival 状态变化。
4. 生产调度负责人需给出 need initialization、周期执行、catch-up、pause/handoff 和消费履约的提交合同。Inventory/Ownership reservation 是跨 Owner 输入，不能由 Survival 代写。
5. 旧 survival_body 映射及 body_changed 的历史写入与存档范围需单独盘点，确定兼容策略后再登记 schema。

## 原始静态输出

窄范围 rg 结果保存于 F:/paralls-verification/thread-a/a-survival-owner-event-closure-20261210-01/：

- survival-runtime-symbols.txt
- survival-callers-and-schema.txt
- survival-facttype-search.txt
- survival-tests.txt

本记录不代表提交、干净检出、分支组合或 integration 验证。后续实现需先闭合权威合同，再新增可独立验证的 Owner/FactType/EventSchema 单元。
