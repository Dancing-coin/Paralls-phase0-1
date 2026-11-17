# 表达闭环 P3 收口证据（2026-11-17）

**[证实] P3 实现与离线验收完成。** 资格、TTS 后接收方 percept、固定 UUID 稳定性和公开投影边界均已实现并验证；完整 P1–P3 产品闭环仍不能宣布全部收口，真实 Laya、真实音频和个性化表达等项目尚未核实。

合同来源：`2026-11-15-character-agent-expression-loop-spec.md`（E7、A4、A5、A6、I4）及 `2026-11-16-expression-loop-p3-handoff.md`。没有修改规格、受保护分支或既有测试；新增测试留在 P3 专用文件。

## G1–G6

证据根目录：`D:\cl-laya-evidence\expression-p3-20261116\`。

| 项 | 结果 | 原始证据 |
|---|---|---|
| G1 资格纯函数 | **[证实]** 单一确定性函数只读取身份、场景修订、存活、可见/在场和有来源的关系事实；关系未知显式标记 `unknown`，仅对关系条件按 E7 放行。 | `G1-RED.log`、`G1-GREEN.log`、`test_expression_loop_p3_eligibility.py` |
| G2 目录接入 | **[证实]** 同一资格函数过滤交流目录；合格场景固定 UUID 候选字节与 P2 相同。 | `G2-p3-sentinel-comparison.json`：原始候选、目录、digest、presented 均相等 |
| G3 出声与接收 | **[证实]** 出口检查通过并取得 stub `DialogueAudio` 后，逐接收方记录 auditory percept；台词与送入 TTS 的正文相同，不递归启动听者认知。目标为空的 `speak_public` 排序后应用 1–8 接收上限，默认 4。 | `G3-RED.log`、`G3-GREEN-attempt.log`、`G3-cap-RED.log`、`P3-focused-final.log` |
| G4 `withhold` | **[已决定]** 产生仅表达拒绝的 percept：听者应能感知到拒绝；该结果不会揭示被拒绝分享的事实。模板仍是泛拒绝。 | `expression-loop-findings.md` 中 P3/G4 记录；`test_expression_loop_p3_delivery.py` |
| G5 B 方案接缝 | **[证实]** findings 记录了未来信息传播 Owner 的提案、资格证据、结算和 `social_spatial_owner` 边界；未新增 Owner、代码 TODO 或协议。 | `expression-loop-findings.md` 的“B方案”段落 |
| G6 稳定证据 | **[证实]** 三个角色各自固定 UUID 双跑 hash 相同，并与早前基准 run1 相同。 | `G6-final-comparison.json`、`G6-run5.log`、`G6-run6.log` |

### RED / GREEN 原始片段索引

| 行为 | RED 原始片段 | GREEN 原始片段 |
|---|---|---|
| G1 资格判定 | `G1-RED.log`: `19 failed` | `G1-GREEN.log`: `19 passed` |
| G2 目录筛选与现有目标目录兼容 | `G2-RED.log`: `5 failed` | `G2-GREEN.log`: `81 passed` |
| G3 音频后接收 percept | `G3-RED.log`: `12 failed` | `G3-GREEN-attempt.log`: `12 passed` |
| G3 接收方上限 | `G3-cap-RED.log`: `2 failed` | `P3-focused-final.log`: `52 passed`，含上限断言 |
| 重放冻结受众 | `replay-audience-RED.log`: `2 failed`；`replay-frozen-plan-RED.log` | `replay-audience-GREEN.log`: `4 passed, 13 deselected`；最终聚焦 `52 passed` |
| 已持久化 percept 修复输入投影 | `replay-projection-RED.md`: `1 failed` | `replay-projection-GREEN.log`: `1 passed` |
| 公开投影不泄漏接收计划 | `public-projection-RED.log`: `1 failed`，断言观察到接收计划泄漏 | `P3-focused-final.log`: `52 passed`，包括新增过滤断言 |

固定 UUID 双跑片段：`G6-final-comparison.json` 中三个角色均为 `"repeat_equal": true`、`"matches_prior": true`；G2 候选字节哨兵中 `complete_probe_raw_equal` 和 digest 比较均为 `true`。

接收计划需随响应持久化，以便动作重放复用最初受众；重放不重新解析当前受众，避免把历史发言投递给新获得资格的角色。部分投递可恢复；若 percept 已持久化但输入投影中断，精确重放会修复投影，且不会覆盖更晚的接收方输入。对应 RED/GREEN 为 `replay-audience-RED.log` / `replay-audience-GREEN.log`、`replay-frozen-plan-RED.log`、`replay-projection-RED.md` / `replay-projection-GREEN.log`。

最终复核发现该内部接收计划会从既有 `dialogue_writeback.detail` 泄漏到公开调试与派生 script-beat 投影。已在公开投影处剔除 `expression_delivery_plan`，保留 spoken content 与其余字段。新测试先 RED 后 GREEN，未修改任何既有测试：`public-projection-RED.log`、`P3-focused-final.log`。

## 回归比较

干净基线 `025cd6fe44a684891fb9ab492d53b90a90506aca`：`10436 passed, 6 failed, 2 skipped, 2 xfailed`。修复后的全量结果：`10488 passed, 6 failed, 2 skipped, 2 xfailed, 236 warnings`，耗时 `1435.16s`；pytest exit code 为 1，因为保留了基线失败。

**[证实]** 结构化 XML 比较：基线 10,446 个节点全部存在且状态不变；新增 52 个节点全部通过；没有新失败。完整数据：`P3-base-full.xml`、`P3-post-projection-full.xml`、`P3-node-comparison.json`、`P3-post-projection-full.log`、`P3-post-projection-full.exit`。

六个保持失败的基线用例：

```text
tests.test_calibration_preclosure::test_offline_wire_preserves_unknowns_targets_and_source_memory
tests.test_calibration_repair_contracts::test_all_22_repaired_budgets_equal_fixed_official_usage
tests.test_character_task45_behavior::test_task45_headless_probe_observes_shared_path_and_contact_contract
tests.test_mind_frame_turn_boundary::test_legacy_diagnostic_frame_still_prepares_without_canonical_turn
tests.test_role_presentation_adapter_contract::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration
tests.test_ws_protocol::test_websocket_character_agent_execution_emits_scheduling_round_trace
```

P3 四个聚焦文件最终 `52 passed`，见 `P3-focused-final.log`。固定 UUID/G2 哨兵及逐节点比较均是离线证据，不代表引擎或模型接入已通过。

## 关系与所有权决定

- 只有 `speak_private` 使用说话者对听者、有来源的 social-memory trust 与角色档案既有 `trust_threshold_for_private_talk` 比较。没有关系记录时，结果为 `relation_unknown`；其他资格仍需满足。
- `share_info` 保持泛模板，不套用私聊阈值，不接入具体事实正文。未来事实的披露权限必须在生成台词和调用 TTS 之前检查；本阶段不构成敏感信息保护完成的证明。
- `withhold` 产生拒绝 percept。本阶段仅记录听到的拒绝，不推断被隐瞒事实。
- `config.py` 只增加用户批准的接收上限字段和 `CHARACTER_SPEECH_RECEIVER_LIMIT` 环境变量。`main.py` 修改用于接通现有 TTS/percept 路径和过滤内部调试数据；接收记录服务复用既有私有 percept 通路，不是新 Owner。

独立只读代码审查结论：无 Critical、Important 或 Minor 项；审查覆盖资格、接收时重验、重放、部分投递与公开投影。审查期间全量测试仍在运行，验收以本报告记录的最终全量和逐节点比较为准。

## 未核实与结论

- **[未核实]** 真实 Laya 选择与概率、真实 TTS 提供方、真实音频和听感；本次只使用 stub。
- **[未核实]** 个性化角色风格接线；当前生产仍使用中性泛模板。
- **[未核实]** 真实事实文本投影与披露条件；当前 `share_info` 不朗读事实正文。
- **[未核实]** 动作底座恢复动作与交互式引擎表现；未启动 Laya/Godot 做可视或可听验收。

**结论：P3 代码与离线验收完成，按 handoff 停在 P3；表达闭环 P1–P3 不能声明为完整产品收口，除非后续补齐并验收以上真实引擎、音频、风格、事实披露与恢复动作边界。未进入 S1/N1，未处理音色管理。**
