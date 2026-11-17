# 表达闭环 v1 — 查明结果与阶段记录

规格：`docs/superpowers/specs/2026-11-15-character-agent-expression-loop-spec.md`。分支 `character-line/expression-loop`，起点 `6643792e`。
标记：**[证实]** 读过代码或原始证据；**[未核实]** 未验证。

## P1 对规格 §七 的回答

| # | 结论 |
|---|---|
| Q1 | **[证实]** `opportunity_level` **没有唯一生产点**，至少四类：①真实 L2 模型输出经 `l2_reasoner.map_reasoning_output`（`l2_reasoner.py:130`）；②离线桩 `model_provider.py:566-568`；③连续性兜底固定 `low`（`runtime_loop.py:5054`，真实 Laya 路径下 L2 抛 `ValueError` 就走这里，见 P1.6 证据 `reasoning_trace_summary=continuity_floor:agent_full_auto:ValueError`）；④`l4_adapter.py:670` 与 `writeback_policy.py:109` 写死 `low`（与交流候选无关）。用户决定（E4 选 A）：**不动任何生产点**，改在 `_generate_candidates` 加单一受众条件。 |
| Q2 | **[证实]** 说话类 `content` 直接取 `interpretation.interpreted_summary`（`l4_executor.py:909/918/927/936`），`speech_channel.utterance_request` 同源（`:454`、`:530`），`expected_observation["summary"]` 也是它（`:307-308`）。连续性兜底时这个值是 `"model cognition unavailable; continuity floor active"`——**会被当台词**。P2 必须替换，不是补。另：无目标 `speak_public` 在 L4 不产生请求动作；探针输出 `requested_actions=[]`，证据见 `A-p2-speak-public-precheck.log`。 |
| Q3 | **[证实]** `CharacterExecutionContract.admission`（`models/character_execution.py:201`）与 `l4_adapter.admit_execution_contract`（`:136-137`）对 `owner_route` **只检查非空，没有取值白名单**。`runtime_trace_export.py:121` 只在导出器内专门比较 `esm.interaction`，不影响。`character_expression_dispatch` 可直接放行。**[证实]** `main.py` 的四种交流请求分派读取 `request_type` 并构造 dialogue request；没有按 `owner_route` 分支。证据见核验日志 `A9-q3-main-dispatch.log`。 |
| Q4 | **[证实]** 静态路径为 `l1_perception._refresh_target_catalog` 深拷贝 descriptor 后只改 `target_provenance`，候选构造按需读取字段。补充运行测试在 descriptor 注入未知 `future_extension`，实际执行 L1 刷新与 `prepare_intent_plan`，字段保留且无异常。证据见 `A9-q4-unknown-field.log`。P1 交流目录仍未新增字段，`information_eligibility` 留给 P3。 |
| Q5 | **[证实]** `char_a/char_b/char_c.yaml` 的 `max_candidate_intents` 均为 `3`。 |

## P1 实现

- `execution/character_target_admission.py`：从社交目录抽出的共用准入函数 `admit_visible_character_targets`。社交目录改用它；抽取前后社交/私有目录/owner 投影三个测试文件 40 个既有测试全过，既有测试未改。
- `execution/communication_target_catalog.py`：只声明 `speak_private`/`share_info`/`withhold`，`owner_route="character_expression_dispatch"`，不新建 Owner，不做世界事实结算。经 `CharacterObjectExecution(communication_targets=...)` 与 `main.py` 接入。
- `l3_planner.py`：`_generate_candidates` 增加受众条件（目录里有任一 `character_expression_dispatch` 条目即放行 `speak_public`）；`CandidateCompiler.compile` 增加 `communication_reservation`。
- `config.py`：`character_communication_candidate_reservation`（环境变量 `CHARACTER_COMMUNICATION_CANDIDATE_RESERVATION`，默认 1，范围 0–2）。

### 与规格的偏差（需要用户知晓）

1. **保留位只对“交流目录产生的候选”生效**（按 `owner_route` 过滤），不是整个 communication 动作族。原因：对整个族生效时，机会为 medium 的无目标 `speak_public` 会占走名额，挤掉 `use_object`，既有测试 `test_action_specific_target_projection_keeps_worktable_state_digest_on_choice` 失败。后果：无目标的 `speak_public` 不享有保留位；它能否进 presented 仍取决于普通排序与上限。
2. 保留位的副作用（预期内）：有交流候选时，会挤掉一个原本在 presented 里的低优先级候选（见下表 char_a/char_c 的 `break_contact`）。

## P1 证据（`D:\cl-laya-evidence\expression-loop-20261115\`，固定 UUID）

三个角色各一次真实 runtime 回合（`probe_turn.py`，沿用 P1.6 探针的夹具，**未接 Laya 服务**，只到候选编译），改前（`6643792e` 的独立 worktree）/改后各跑两次，**同版本两次逐项一致**：

| 角色 | 改前 presented | 改后 presented | `opportunity_level` |
|---|---|---|---|
| char_a | observe, approach:char_b, break_contact:char_b | observe, approach:char_b, **share_info:char_b** | low → low |
| char_b | observe, self_protect, approach:char_a | observe, self_protect, **share_info:char_a** | low → low |
| char_c | observe, approach:char_b, break_contact:char_b | observe, approach:char_b, **share_info:char_b** | low → low |

- 改后 universe 里新增 `share_info/speak_private/withhold:*` 与 `speak_public`；`speak_public` 在 `opportunity_level=low` 下也进入 universe（受众条件生效），但被普通上限截掉，没有保留位。
- `opportunity_level` 分布**没有变化**（三个回合都是连续性兜底的 `low`），这正是 E4 选 A 的原因：门槛不再依赖该值。

### I2 哨兵（无交流候选时逐字节不变）

`probe_sentinel.py` 在 `6643792e` worktree 与改后工作树各跑 4 个场景（opportunity low/medium × attention_target 有/无，仅社交目录），固定 UUID：**改前、改后 JSON 的 SHA256 相同**（`25e8bac4…dd61a`），同版本两次也相同。**注意：不固定 UUID 时 `candidate_digest` 每次都变**（与线 1 既有噪声结论一致），所以哨兵必须固定 UUID，普通摘要相等断言不可靠。套件内另有 `test_no_communication_catalog_leaves_presented_set_unchanged`：无交流目录时摘要与保留位取值无关。

## 2026-11-16 P1 核验补充

- **[证实]** `test_no_communication_esm_catalog_leaves_digest_and_presentation_unchanged` 在固定 UUID、真实 ESM `obj_plaque` 目录、低机会且无交流候选的场景分别运行于 `6643792e` 与 `7901619c`。两个输出逐字节相同：digest `sha256:e74b836fb6331ebf58fec0921201e115c40188088205ac8e676eb8b562956b49`，呈现集合 `observe, self_protect, inspect_object:obj_plaque, ask_probe, defer, pause`。原始输出：`D:\cl-laya-evidence\expression-loop-20261115\A3-esm-baseline.log`、`A3-esm-current.log`。
- **[证实]** 保留位边界测试发现 E3 违反：`max_candidate_intents=3`、保留数 `5`、候选为 `observe`、`self_protect` 和两个交流候选时，实际呈现 `observe` 与两个交流候选，`self_protect` 未呈现。新增测试 `test_reservation_above_remaining_cap_preserves_observation_floors` 按 E3 断言失败；原始输出 `D:\cl-laya-evidence\expression-loop-20261115\A6-final-boundaries.log`。生产代码未修改。
- **[证实]** 当前实现没有改动 `opportunity_level` 生产点；这是 2026-11-16 用户选择 E4-A 后的合同要求。`_generate_candidates` 仍只在有合格受众时放行无目标 `speak_public`。
- **[证实]** 无目标 `speak_public` 被选中时，L4 探针返回 `requested_actions=[]`；现有 `_build_requested_actions` 仅在 `target_ref` 以 `char_` 开头时生成该意图的请求。原始输出 `D:\cl-laya-evidence\expression-loop-20261115\A-p2-speak-public-precheck.log`。这会阻断默认无目标 `speak_public` 的 P2 台词路径；保留位范围未改。
- **[证实]** 全量当前运行新增 15 个 P1 测试节点，无移除、无状态变化、无新增失败；六个失败节点与基线相同。原始文件 `D:\cl-laya-evidence\expression-loop-20261115\A5-full-current.xml` 和 `A5-full-current.log`。

## 2026-11-16 R0 与 P2 收口

- **[证实] R0** `CandidateCompiler.compile` 先钉住未被 affordance 阻断的 `observe`/`self_protect`，再从剩余容量分配交流保留位；边界测试覆盖上限 0/1/2/3、保留数 0/1/2/5、仅 observe、affordance 阻断和多个交流候选。提交 `c284251a565b36348fd68526a6255dd800b548ef`。RED/GREEN：`D:\cl-laya-evidence\expression-loop-20261116\R0-red-expanded.log`、`R0-green-focused-final.log`。无交流哨兵前后 JSON 逐字节相同：`R0-no-comm-sentinel.log`、`sentinel-before.json`、`sentinel-after.json`。
- **[证实] R0 全量对比** `R0-full-current.xml` 有 10166 个用例节点；基线 `speech-io-20261114\full-complete.xml` 有 10137 个。基线节点 0 个缺失、0 个状态变化，新增 29 个节点全部通过；原有 6 个失败保持同名、同状态。原始输出 `R0-full-current.log`。
- **[证实] D3** `CharacterExecutionContract` 可直接表示空 `target_refs`；`build_execution_contract` 未要求 `speak_public` 有目标。修正仅在 L4 speech action 生成：无目标 `speak_public` 产出 `target_actor_id=""`，不把 L2 attention target 当作单一接收者。新测试同时断言合同仍为空目标集。RED：`P2-D3-attention-red.log`；GREEN：`P2-focused-green-final.log`。
- **[证实] E5/E6** 新增确定性 composer 和 8 条 `status: example` 的中性中文模板。composer 可接受显式感知事实；但 `snapshot.recent_world_changes` 混有结构化引用和运行时标记，不能直接当可朗读事实，所以 L4 当前传空事实并使用同意图泛模板。缺目标/泛模板不可用/出口检查命中则不生成 action，并在 `speech_channel.rejection_reason_code` 留原因码。TTS 前再次执行同一出口检查，拒绝时记录原因码并阻止合成。最终禁止串与四意图合同出口接线测试在 `P2-final-focused.log`（190 passed）。
- **[证实] 台账** 在 7901619c worktree 用 P1 诊断中的真实 `interpreted_summary`（`model cognition unavailable; continuity floor active`）执行旧路径；三类旧 action 都输出该摘要。相同输入通过新 composer 后输出不同模板台词。日志：`P2-before-7901619c.log`、`P2-after-composer.log`。输入是固定回放值，不是 Laya 实时输出。
- **[证实] 早期全量未通过与后续授权** `P2-full-current.log` 为 10163 passed、15 failed、2 skipped、2 xfailed。`P2-node-compare.log` 记录 10137 个旧节点无缺失、6 个历史失败保持失败、另有 9 个既有节点回归；45 个新增节点均通过。回归来自旧断言要求摘要台词/attention 公开发言目标，或夹具缺少冻结交流目标；与 E5/D3 冲突，故先暂停。用户随后明确回复“允许”，现已更新相关 5 个测试文件的 9 节点，并同步更新 `test_character_execution_contract.py` 中同类摘要兜底夹具，保留原合同 pins 断言并新增实际台词断言。该早期运行不作为最终验收证据。
- **[证实] 独立审查修正** 补齐整句内部意图禁止集合；移除规范合同投影的 summary 台词兜底；composer 拒绝时 adapter 不再重建 speak，合同出口不再重建 dialogue request，执行回执保留原原因码。快照内部事件/引用不再填入事实模板。三项独立审查发现均有 RED/GREEN，复查无新增阻断项。原始索引：`P2-independent-review.md`、`P2-fact-lineage-red.log`、`P2-refusal-intents-red.log`。
- **[证实] P2 最终全量门槛通过** `P2-final-full.log/.xml`：10205 passed、6 failed、2 skipped、2 xfailed（pytest 退出 1，非全绿）。`P2-final-node-compare.log`：原基线 10137 节点均存在、状态变化 0，新增 78 节点全过；`P2-vs-R0-node-compare.log`：相对 R0 新增 49 个 P2 节点，全过。六个既有失败、两个 skip 和两个 xfail 保持同名同状态。完整自证清单、RED/GREEN 片段、台词台账和 P3 前置决定见 [收口记录](expression-loop-p2-closeout-20261116.md)。P2 结束停止，未实施 P3。
- **[未核实] 角色个性化表达风格** composer 接受 `expression_style` 并测试了 formal/neutral 选择；当前 L4 调用尚无 profile 风格字段，生产路径传 `neutral`。本阶段没有新增档案风格接线或修改角色档案。
- **[未核实] 真实事实文本接线** composer 事实模板已用显式测试数据验证；生产 L4 尚无可信的可朗读事实投影，使用泛模板，不把原始事件名或引用当事实朗读。
- **[未核实] 真实 Laya/TTS 提供方** 未发真实 Laya 请求，也未调用外部 TTS 提供方；P2 验证使用可替换的本地 TTS stub。P1 内存记录为 `FreePhysicalMemoryGB=3.03`，低于真实 Laya 调用前置门槛 8 GB。

### 没有被真实验证的部分

- Laya 服务未启动，**没有真实 Laya 调用**；交流候选进入 wire 后 Laya 是否选中、概率如何、`usage.truncated` 是否为真，均未验证（A2 属后续阶段）。wire 因候选更多变长，需在真实调用时读 `usage.truncated`。
- 三个角色用的是社交测试夹具里的 char_a↔char_b 对（沿用 P1.6 做法），不是真实游戏场景。
- 真实 L2（非兜底）下的 `opportunity_level` 分布未测。

## 2026-11-16 出口保护收口：D-A 合同差异与消费者

**[证实] 用户在 exit-guard-closeout 交接 D-A 接受以下五处差异。** 对既有非说话候选 `approach:char_b`，相对 `6643792e`：

| `allowed_realization_hints` 内的路径 | 改前 → 改后 |
|---|---|
| `expression_plan.speech_channel.utterance_request` | `"ctx"` → `""` |
| `expression_plan.speech_channel.utterance_template_id` | 缺失 → `""` |
| `expression_plan.speech_channel.rejection_reason_code` | 缺失 → `""` |
| `presentation.speech_state.utterance_request` | `"ctx"` → `""` |
| `presentation.speech_state.utterance_template_id` | 缺失 → `""` |

这使 E5 的“内部摘要不能作为台词”也覆盖非说话意图。`speech_channel` 有三个显式键，`speech_state` 只投影两个台词键；没有在后者新增拒绝键，避免引入第六处未批准差异。`expected_observation.summary` 仍属内部诊断，不改成台词。

**[证实] 消费者已穷尽检索并按源码逐条审计。** 全清单、精确行号、原始 `rg` 结果和源码片段在 `D:\cl-laya-evidence\expression-exit-guard-20261116-final\G3-consumer-audit.md`、`G3-source-excerpts.txt`、`G3-*-rg.txt`。包含产品后端、Godot 脚本、验证/trace 工具与仓库外探针，未只看测试。关键行为如下：

| 消费者 | 空值、缺失与新增键的行为 |
|---|---|
| `execution/l4_executor.py` 的 plan、contract、requested_actions 投影 | 非说话三字段为空；只有四种说话意图调用 composer。合同保留显式键；空台词不产说话 action，无摘要兜底。 |
| `execution/l4_adapter.py` 的 legacy translator、command builder | 保留提示；非空拒绝码不产命令。仅 speak 且 action 无正文时读 speech_state；空值保持无正文，不恢复摘要。 |
| `main.py` 的 `_semantic_action_from_execution_contract`、执行入口与对话请求投影 | 缺失或空正文读作 `""`；拒绝码非空走拒绝 ack，不产对白；非说话类型不进入对白分支。空的异常说话请求仍会被 TTS 前检查拒绝。 |
| `runtime/runtime_loop.py` 的 realization metadata 更新 | 仅替换 skill，保留 speech 子映射与空字符串。 |
| `models/character_execution.py` 的校验、冻结与序列化 | 顶层严格；嵌套 hints 为 JSON 映射，允许这些键和空值，往返保留，不注入历史摘要。 |
| Godot `CharacterRuntimeState.gd`、`CharacterPresentationInput.gd`、`KnightRoleSkin.gd` | 提示复制/规范化保留子映射；行为读取 `active_command_type`，不朗读 utterance/template。现有 presentation 默认空字典的分支行为保持不变；没有为本任务修其他路由。 |
| `CharacterAgentExecutionProbe.gd`、`backend/app/verification_audit.py` | 检查映射类型与序列化键存在，空字符串和新增子键不影响这些检查。 |
| `scripts/verification/runtime_trace.py`、外部台账/自然泄漏探针 | trace 记录存在性与原文；探针对显式键读取或输出，不把空串补为摘要。原始 JSON 变化如实保留。 |

**[证实] 存在整合同相等比较和摘要消费者，D-A 不是整合同字节透明变更：**

- `l4_adapter._execution_digest` 包含完整合同；同一幂等 key 的 payload 改写会得到 `payload_mismatch`。legacy translation 同样散列完整 payload，改写同一 turn 会冲突。
- `runtime_loop.verify_recorded_execution_contract` 精确比较已保存与收到的完整合同；同一旧 key 的提示被重写会得到 `execution_source_mismatch`。
- `storage/session_store.py` 的阶段指纹、receipt/event 精确比较涵盖完整执行计划；新计划的指纹因此变化，历史计划必须原样重放。
- `evaluation/runtime_trace_export.py` 的 execution/record/artifact/source 摘要会随原文变化；把同一 turn 的历史/新提示混合可能被判 `execution_ambiguous`。不得通过丢字段或放宽校验来隐藏差异。
- `planning/l3_planner.py` 的 `candidate_digest` 仍只含 `universe/presented/pruned/diagnostics`，不含 L4 表达提示。descriptor 五元组与摘要口径均未改；实际跨版本相等性由最终 G2 产物验证。

**[证实] 静态审计未发现上述空值带来额外 schema/消费者不兼容。** 没有针对 speech 子映射的严格键集或密码学签名；上述整合同 hash/精确比较仍必须保留。历史合同、回执和 trace 不迁移、不重写。跨版本原始合同只允许上表五叶差异，不能把原始不相等报告成相等。

**[证实] 新增锁定测试** `backend/tests/test_expression_loop_contract_speech.py` 覆盖 20 个非说话意图与 4 个说话意图：非说话三键显式为空；说话正文与 template_id 来自 composer 且正文不等于 `interpreted_summary`；同时检查 plan 与真实合同中的投影。历史 `6643792e` 的非说话测试 RED 为 `20 failed`；当前与出口/原有表达测试合跑 `309 passed`。仅新增测试，未修改既有测试。原始输出 `G3-RED.log`、`G0-G3-GREEN.log`。

**[证实] 出口保护代码提交 `2e7db7e1`：** main.py 必须接线，因为它直接拥有玩家 direct TTS 和同步错误回执；services/ 必须接线，因为 CharacterService 和 continuation worker 各自有独立 synthesize 调用，不能靠 main 的检查覆盖。拒绝静默且保留原因，复用 ack/stream_end；未引入公开消息、动作合同或依赖。

**P3 交接边界：** 依据本次 D-B，动作底座恢复单独立项，不在本任务或 P3 接默认动作。真实 Laya 仅在启动前可用物理内存大于 8 GiB 时验证；真实 TTS/音频、个性化风格和事实文本接线不得用本地 spy 结果冒充完成。本次完整全量、最终独立 worktree 字节对照、增强自然泄漏探针与台账的最终结论统一见 `D:\cl-laya-evidence\expression-exit-guard-20261116-final\final-report.md`。本阶段不启动 P3。

## 2026-11-16 P3：资格、出声与接收方证据

本节承接上节的历史停点；用户随后授权P3及其更新交接。证据目录为`D:\cl-laya-evidence\expression-p3-20261116\`，完整全量、最终提交与原始输出以该目录的最终报告为准，不用本节替代最终验收。

**[证实] 资格是一份纯函数、两处调用。** `expression/information_eligibility.py`只接收身份、场景实例/修订、存活、可见/在场与关系数值/来源事实，不接感知正文，不读时钟，不写状态。目录逐意图过滤和音频完成后的接收方解析均调用它。两处都复用既有`admit_visible_character_targets`读取中立Presence/Life与新鲜空间证据；社交目录的默认可见准入保持原路。出声后的接收解析可用当前在场证据，不能把只有scope配置、过期样本或已撤销控制绑定当作在场。

**[证实] 关系判据按用户修订D2b执行。** 仅`speak_private`比较说话者→听者、带`source_event_id`或`source_event_refs`的`CharacterSocialMemoryRecord.trust_baseline`与说话者档案既有`conversation_personality_layer.trust_threshold_for_private_talk`。真实值低于阈值拒绝，原因`relation_threshold_unmet`；等于阈值通过。关系记录缺失/无来源，或没有可用阈值时，返回`relation_tier="unknown"`、`relation_unknown`，只对关系条件无限制。整体`affect_state.trust`、角色默认0和认知默认0.5均不作为双方关系证据。场景、存活或在场证据缺失仍拒绝，不能被关系unknown覆盖。

**[证实] `share_info`不套用私聊阈值，生产继续泛模板。** 私聊意愿与具体信息披露资格不是同一规则：公开消息/警告可面向陌生人，高信任也不自动允许披露秘密。当前L4的composer调用仍传`perceived_facts={}`，不接事实正文。后续披露条件必须跟随具体信息，并在TTS前检查，覆盖public/share/private等表达方式；不能仅通过不生成percept阻止已经出声的信息，也不能靠更换意图绕过。该内容级规则本轮未实现，不能宣称敏感信息保护完成。

**[证实] 无目标`speak_public`逐个解析合格接收方。** 使用同场景实例与修订、双方alive及当前可见/在场来源；排除自身，按`target_ref`排序后取`character_speech_receiver_limit`个，默认4、范围1–8。超出逐项记录`receiver_limit_exceeded`。配置落在用户D3b明确批准的`backend/app/config.py`，仅新增该Field和`CHARACTER_SPEECH_RECEIVER_LIMIT`装配。此为P1后的第二次配置接线，单列说明；没有新配置体系。

**[证实] 出口检查、音频和percept使用同一正文。** main既有说话action路径先做最接近`synthesize`的template出口检查，再取得`DialogueAudio`，记录说话者响应，随后交给`CharacterExpressionDelivery`重读接收资格。该服务为每个合格听者生成auditory `CharacterPerceivedEvent`：source是说话者、target是该听者，正文`'{说话者}对你说："{台词}"'`，lineage首项为说话动作引用。复用`CharacterPerceivedInputService`和runtime既有无递归认知的percept记录通路；不生成新的公开WS消息，不启动听者模型连锁调用。重放用的`expression_delivery_plan`只保存在内部对话事件中，既有公开`dialogue_writeback`调试投影会剔除此字段，避免广播接收名单与资格依据。重复动作引用保持接收方percept幂等，冲突正文明确拒绝，不覆盖历史。

**G4推荐：withhold产生percept。** 当前台词明确说出了“这件事我暂时不能告诉你。”，听者应获得“听到拒绝”这一证据；不声称获知被隐瞒事实。该行为按交接G4授权采用，属于可在后续设计中调整的产品决定。生产仍用泛拒绝模板，不把秘密主题作为旁路披露。

**[证实] 所有权边界保持。** main必须修改，因为它实际拥有交流action的TTS出口与响应；services新增接收记录服务，是为复用已存在的私有percept输入/记录通路，不是新Owner。资格纯函数和新服务均不结算世界事实，`fact_claim`为空。没有把“听到某人说X”提升成“X已为世界真相”。descriptor五元组、候选digest口径、CharacterExecutionContract字段、公开消息、角色档案、依赖及既有测试不变。

### 当前模块边界与后续B方案

```mermaid
flowchart LR
    Sources[既有Presence/Life与空间来源] --> Admission[共用角色准入]
    Memory[说话者social memory与既有档案] --> Eligibility[纯资格函数]
    Admission --> Catalog[交流目录逐意图投影]
    Catalog --> Eligibility
    Eligibility --> L3[L3冻结候选与选择]
    L3 --> L4[L4 composer]
    L4 --> Main[main出口检查与TTS]
    Main --> Delivery[角色侧接收记录服务]
    Admission --> Delivery
    Delivery --> Eligibility
    Delivery --> Private[既有听者私有percept记录]
    B[后续B 信息传播Owner 尚未实现] -. 独立评审的后续接缝 .-> Private
```

```mermaid
sequenceDiagram
    participant C as 交流目录
    participant E as 纯资格函数
    participant L as L3/L4
    participant M as main/TTS
    participant D as 接收记录服务
    participant R as 既有听者percept输入与记录
    C->>E: 当前来源事实+意图+关系证据
    E-->>C: eligible/reason/refs
    C->>L: 合格descriptor，既有冻结合同
    L->>M: 已组合的唯一台词
    M->>M: 出口检查并获得DialogueAudio
    M->>D: 原正文/音频/动作引用
    D->>E: 重读当前资格事实
    E-->>D: 逐接收方结果
    D->>D: public排序与上限
    D->>R: 合格者auditory percept，不递归认知
    Note over D,R: 当前不做信息传播或世界事实结算
```

```mermaid
flowchart TD
    Facts[仅资格事实与source refs] --> Eligible[确定性资格结果]
    Text[模板正文 不含内部摘要] --> Guard[出口检查]
    Guard --> Audio[DialogueAudio stub已验证]
    Audio --> Pair[原正文与说话动作引用]
    Eligible --> Pair
    Pair --> Percept[听者私有证据：对方说了这句话]
    Percept -. 不自动推出 .-> Truth[世界事实真值]
    Policy[后续具体信息披露条件] -. 必须在出声前，尚未接线 .-> Guard
```

**B方案仅为后续规格接缝，不是本轮实现：** 角色表达层声明“尝试向哪些接收方表达哪一条可披露的信息”，不是声明信息已传播成功。后续信息传播Owner消费显式提案，输入包含信息引用、原声明者与转述者、目标接收者、作用域、资格结果及其source refs/修订、动作引用和幂等键；Owner应在自身结算边界重验来源与披露授权，记录每个接收者的信息传播结果与回执。资格结果是带来源的输入证据，不是不可撤销的授权凭证。秘密披露策略须在产生音频前检查，Owner不能事后靠抹掉percept补救已经说出的内容。

口头信息的结算只证明“某人在某条件下表达/接收了某项声称”，不自动认证声称为真。原命题的世界真值仍归原事实Owner；听者是否相信归角色认知与记忆通路。既有`social_spatial_owner`只处理靠近、跟随、退离等空间社交结算，可为资格提供当前空间来源与修订；它不拥有口头信息传播，也不因一次说话生成空间世界变更。B接缝需另行设计与验收，本轮没有创建Owner、公开协议或代码占位。

**[未核实]** 真实Laya选择/概率、真实TTS与音频、角色个性化风格、真实事实文本、动作底座恢复动作及交互式引擎表现。三角色同意图仍采用既有中性模板；stub与私有percept证据不能代替这些真实验收。A2真实Laya选择要求须保留，不能被本轮固定L3选择的离线链路冒充。
