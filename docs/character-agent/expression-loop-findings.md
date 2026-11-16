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
