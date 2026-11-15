# 表达闭环 v1 — 查明结果与阶段记录

规格：`docs/superpowers/specs/2026-11-15-character-agent-expression-loop-spec.md`。分支 `character-line/expression-loop`，起点 `6643792e`。
标记：**[证实]** 读过代码或原始证据；**[未核实]** 未验证。

## P1 对规格 §七 的回答

| # | 结论 |
|---|---|
| Q1 | **[证实]** `opportunity_level` **没有唯一生产点**，至少四类：①真实 L2 模型输出经 `l2_reasoner.map_reasoning_output`（`l2_reasoner.py:130`）；②离线桩 `model_provider.py:566-568`；③连续性兜底固定 `low`（`runtime_loop.py:5054`，真实 Laya 路径下 L2 抛 `ValueError` 就走这里，见 P1.6 证据 `reasoning_trace_summary=continuity_floor:agent_full_auto:ValueError`）；④`l4_adapter.py:670` 与 `writeback_policy.py:109` 写死 `low`（与交流候选无关）。用户决定（E4 选 A）：**不动任何生产点**，改在 `_generate_candidates` 加单一受众条件。 |
| Q2 | **[证实]** 说话类 `content` 直接取 `interpretation.interpreted_summary`（`l4_executor.py:909/918/927/936`），`speech_channel.utterance_request` 同源（`:454`、`:530`），`expected_observation["summary"]` 也是它（`:307-308`）。连续性兜底时这个值是 `"model cognition unavailable; continuity floor active"`——**会被当台词**。P2 必须替换，不是补。另：`speak_public` 分支要求 `target_ref.startswith("char_")`（`:903`），而 `speak_public` 是无目标候选，**[未核实]** 它选中后是否生成说话动作，P2 开工先验证。 |
| Q3 | **[证实]** `CharacterExecutionContract.admission`（`models/character_execution.py:201`）与 `l4_adapter.admit_execution_contract`（`:136-137`）对 `owner_route` **只检查非空，没有取值白名单**。`runtime_trace_export.py:121` 只在导出器内专门比较 `esm.interaction`，不影响。`character_expression_dispatch` 可直接放行。**[未核实]**：`main.py` 里对 `request_type` 为 `share_info/speak_private/withhold/speak_public` 的分派是否按 `owner_route` 分支（P3 前要查）。 |
| Q4 | **[证实]** 没有代码遍历 descriptor 全部键：`l1_perception._refresh_target_catalog` 深拷贝后只改 `target_provenance`；`_candidate_records` 只按名取键。P1 的交流目录**没有新增字段**（`information_eligibility` 留给 P3），所以本阶段不涉及。 |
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

### 没有被真实验证的部分

- Laya 服务未启动，**没有真实 Laya 调用**；交流候选进入 wire 后 Laya 是否选中、概率如何、`usage.truncated` 是否为真，均未验证（A2 属后续阶段）。wire 因候选更多变长，需在真实调用时读 `usage.truncated`。
- 三个角色用的是社交测试夹具里的 char_a↔char_b 对（沿用 P1.6 做法），不是真实游戏场景。
- 真实 L2（非兜底）下的 `opportunity_level` 分布未测。
