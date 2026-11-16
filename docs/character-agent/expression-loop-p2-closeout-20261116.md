# 表达闭环 R0 / P2 收口证据（2026-11-16）

**[证实] R0 与 P2 的本阶段门槛通过。** 最终后端全量为 `10205 passed, 6 failed, 2 skipped, 2 xfailed`，六个失败均为原有失败；原基线节点无缺失、无状态变化。此处不声明全套测试全绿或完整表达闭环（P3）完成。

合同来源：Paralls-docs 中 `2026-11-15-character-agent-expression-loop-spec.md` 与 `2026-11-16-expression-loop-p1-closeout-and-p2-handoff.md`。本记录是执行证据，不修改规格。工作树 `D:\cl-laya`，分支 `character-line/expression-loop`；P2 结束停止，P3 未开工。

## 提交与 bundle

| 内容 | 提交 | bundle |
|---|---|---|
| 先保留 P1 核验边界测试 | `c70715f8fa65dcfb32316185fd8ed9b32e75d7ba` | `D:\cl-laya-evidence\bundles\c70715f8.bundle` |
| R0 安全地板修复 | `c284251a565b36348fd68526a6255dd800b548ef` | `D:\cl-laya-evidence\bundles\c284251.bundle` |
| P2 台词、出口检查及授权测试更新 | 见本文件所在提交；最终回传列出完整哈希 | `D:\cl-laya-evidence\bundles\expression-loop-p2.bundle` |

未推送、未改写受保护分支；没有新增依赖或改角色档案。每个提交独立导出 bundle。

## R0 自证清单

以下相对路径的证据根均为 `D:\cl-laya-evidence\expression-loop-20261116\`。

| 核验项 | 结果与原始证据 |
|---|---|
| 旧实现暴露缺陷 | **[证实]** `R0-red-existing-floor.log` 与 `R0-red-expanded.log`；扩展 RED 尾部 `5 failed, 4 passed, 20 deselected`。 |
| 上限 3 × 保留数 5/2/1/0；上限 1/2；仅 observe；被阻断 self_protect；多交流候选 | **[证实]** `R0-green-focused-final.log`：`29 passed`；测试文件 `test_expression_loop_candidates.py`。 |
| 修改范围 | **[证实]** R0 生产变更仅在 `CandidateCompiler.compile` 中先保留可用安全地板、再将交流保留数钳制至剩余容量；不修改全局排序。 |
| 无交流哨兵 | **[证实]** `R0-no-comm-sentinel.log`：`IDENTICAL`；固定 UUID 的 `sentinel-before.json` / `sentinel-after.json` SHA256 均为 `25e8bac4c1ef07e34e1c8dec3e0001e91f664cf5dd706a5a77905bcc42cdd61a`。 |
| 全量回归与逐节点对比 | **[证实]** `R0-full-current.log`：`6 failed, 10156 passed, 2 skipped, 2 xfailed`；`R0-final-node-compare.log`：`baseline=10137 current=10166 new=29 missing=0 changed=0`，新增全过，`NODE_COMPARISON=PASS`。 |

## P2 自证清单

| 核验项 | 结果与原始证据 |
|---|---|
| 四意图产出台词 | **[证实]** `P2-final-composer-samples.json/.log` 保存四意图实际输出和模板 ID；`test_execution_actions_use_composed_utterance_for_each_communication_intent` / `test_contract_egress_delivers_composer_text_to_tts` 覆盖 L4 计划和规范合同出口。 |
| 精确 → 泛模板 → 拒绝 | **[证实]** 显式事实可用时 composer 使用事实模板；事实缺失用同意图泛模板；只有事实模板且缺事实时拒绝，原因 `required_facts_unavailable`；缺目标时 `target_unavailable`；安全检查命中时直接拒绝。 |
| 禁止串与正常台词 | **[证实]** 测试逐个注入常量表中的 13 个禁止串，验证拒绝；额外覆盖 `intent:target` 和实际规划器的整句意图名，验证正常中文台词被放行。 |
| 不朗读摘要 | **[证实]** 四处 action content 与两处 speech 文本改由 composer 提供；`expected_observation.summary` 仍保留诊断用途，main 合同投影已删除其台词回退。测试以连续性兜底摘要及普通摘要验证。 |
| 目标为空的公开发言 | **[证实]** action 的 `target_actor_id=""`，合同 `target_refs=()` / `target_ref=None`，adapter 的目标为 `None`；不再拿 L2 attention 当唯一接收者。descriptor 五元组、digest 四键口径和合同 schema 均未改。 |
| 拒绝不重建说话动作 | **[证实]** 四意图拒绝后 `requested_actions=[]`、adapter 不生成命令、合同出口不生成 dialogue request；若直接执行已记录的拒绝合同，仅返回 `accepted=False` 回执并保留原原因码，无 TTS 调用。 |
| 混合快照数据不当事实 | **[证实]** L1 会将 structured fact refs 放入 `recent_world_changes`，runtime 也会追加事件名/`dialogue_response:`；因此该字段不能直接填模板。L4 当前传空事实，走泛模板；测试覆盖三种真实内部标记来源 × 两意图。 |
| 接线到 TTS 前入口 | **[证实]** 四意图由选中决策 → composer → 执行合同 → `main._handle_envelope` → `_handle_character_agent_speech_action` → 本地 patched synthesize；断言实际 content 与模板相同且无摘要。替身返回 `None`，没有声称音频已合成。 |
| 定向回归 | **[证实]** `P2-final-focused.log`：`190 passed, 6 warnings in 7.79s`。 |
| 全量回归 | **[证实]** `P2-final-full.log/.xml`：`6 failed, 10205 passed, 2 skipped, 2 xfailed, 236 warnings in 1274.86s (0:21:14)`。pytest 退出码为 1，见 `P2-final-full.exit.txt`，原因是六个既有失败；不是宣称 pytest 退出 0。 |
| 与原基线逐节点比较 | **[证实]** `P2-final-node-compare.log`：`baseline=10137 current=10215 new=78 missing=0 changed=0`，`new_states={'passed': 78}`，`NODE_COMPARISON=PASS`。 |
| 与 R0 逐节点比较 | **[证实]** `P2-vs-R0-node-compare.log`：`baseline=10166 current=10215 new=49 missing=0 changed=0`，49 个 P2 新节点全过；两个 skipped 与两个 xfail 状态同样保持。 |

最终全量与基线保持一致的六个失败节点：

```text
tests.test_calibration_preclosure::test_offline_wire_preserves_unknowns_targets_and_source_memory
tests.test_calibration_repair_contracts::test_all_22_repaired_budgets_equal_fixed_official_usage
tests.test_character_task45_behavior::test_task45_headless_probe_observes_shared_path_and_contact_contract
tests.test_mind_frame_turn_boundary::test_legacy_diagnostic_frame_still_prepares_without_canonical_turn
tests.test_role_presentation_adapter_contract::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration
tests.test_ws_protocol::test_websocket_character_agent_execution_emits_scheduling_round_trace
```

全量执行环境与命令：从 `D:\cl-laya` 根运行，`PYTHONUTF8=1`、`PYTHONPATH=D:\cl-laya\backend;D:\cl-laya`；长任务前 D 盘约 39.5 GB 可用。没有增加依赖或执行安装命令，PyYAML 已在 `backend/pyproject.toml` 声明。

```powershell
& 'D:\cl-laya-env\Scripts\python.exe' -m pytest -c backend/pyproject.toml --rootdir=backend backend/tests -q --junitxml='D:\cl-laya-evidence\expression-loop-20261116\P2-final-full.xml'
```

比较脚本为证据目录中的 `compare_nodes.py`，按 `classname::name` 建立节点映射，遇到重复键即拒绝；分别保留 pass/failure/error/skip/xfail 状态，检测旧节点缺失、旧状态变化和新增非通过节点。

### RED / GREEN 原始输出索引

最终 GREEN 统一见 `P2-final-focused.log`，并由最终全量运行复验；早期 GREEN `P2-focused-green-final.log` 是当时的 80 项定向测试，不替代最终全量。

| 行为 | RED 日志及尾部片段 |
|---|---|
| 目标为空的公开发言 | `P2-D3-red.log` / `P2-D3-attention-red.log`：后者 `1 failed`。 |
| composer、降级、拒绝、禁止串与 TTS 接线 | `P2-composer-red.log`：`9 failed, 1 passed`；初始原因包括 expression 模块尚未实现时的 `ModuleNotFoundError`，不是既有实现的行为断言。 |
| 冻结目标与四意图产出 | `P2-target-frozen-red.log`：`3 failed, 1 passed`。 |
| 合同出口禁止恢复摘要 | `P2-contract-exit-red.log`：`2 failed, 17 deselected`。 |
| 模板只准直接具名事实占位，不准属性、索引、转换、嵌套格式 | `P2-template-boundary-red.log`：`4 failed, 5 passed`。 |
| 快照内部事件和引用不朗读 | `P2-fact-lineage-red.log`：`8 failed, 26 passed`。 |
| 四意图拒绝传递与补齐整句意图禁止集合 | `P2-refusal-intents-red.log`：`15 failed, 34 passed`。 |

### 授权更新既有测试

**[证实]** 早期 `P2-full-current.log/.xml` 为 `10163 passed, 15 failed, 2 skipped, 2 xfailed`；`P2-node-compare.log` 记录原本通过的 9 节点回归。原因是旧测试要求把摘要当台词、用 attention 当公开发言目标，或未提供冻结交流目标。该次运行未通过验收；暂停后用户明确回复“允许”，授权调整测试契约。

本次只调整相关的台词/目标夹具与断言，保留技能影子、执行通道、合同 pins 等原保证。文件为：

- `backend/tests/test_character_agent_action_request_routing.py`
- `backend/tests/test_character_agent_execution_channels.py`
- `backend/tests/test_character_agent_l4_execution.py`
- `backend/tests/test_character_agent_l4_skill_shadow.py`
- `backend/tests/test_character_skill_runtime_shadow.py`
- `backend/tests/test_character_execution_contract.py`：同类摘要兜底夹具同步改为显式 composer 台词，并新增实际 response.content 断言。

## 台账与实际样例

**[证实]** 改前在 `7901619c` 独立短路径 worktree 实跑，不是推测；已正常移除该临时 worktree。日志 `P2-before-7901619c.log` / `P2-after-composer.log`。固定输入是 P1 已记录的兜底摘要回放，**不是本次真实 Laya 输出**。

| 意图 | 改前实际 content | 改后实际 content | template_id |
|---|---|---|---|
| speak_public | model cognition unavailable; continuity floor active | 各位，请听我说。 | speak_public_neutral |
| speak_private | model cognition unavailable; continuity floor active | 我有件事想单独和你谈谈。 | speak_private_neutral |
| share_info | model cognition unavailable; continuity floor active | 我有一件事需要告诉你。 | share_info_generic |

第四意图的生产泛模板例：`withhold` → `这件事我暂时不能告诉你。`（`withhold_generic`）。显式测试事实例：`share_info` + `fact=信使已经抵达` → `我刚注意到信使已经抵达。`（`share_info_fact`）；`withhold` + `topic=粮秣调度` → `关于粮秣调度，我暂时不能透露。`（`withhold_topic`）。

模板共 8 条、全部 `status: example`；文字仍待用户审阅，不视为已批准的正式角色台词。

## 独立审查与修改边界

P2 修改文件：

- 新增 `backend/app/character_agent/expression/{__init__,utterance_composer,utterance_safety}.py`，提供确定性组合与共用出口检查。
- 新增 `assets/dialogue/utterance_templates.example.yaml` 与 `backend/tests/test_expression_loop_speech.py`。
- 修改 `backend/app/character_agent/execution/{l4_executor,l4_adapter}.py`、`backend/app/main.py`，替换台词源并贯通拒绝。
- 授权调整上列 6 个既有测试文件；更新 `docs/character-agent/expression-loop-findings.md` 与本收口记录。

**[证实]** 只读 reviewer 找出并复现混合事实来源、拒绝动作重建、意图禁止表遗漏三项缺陷；均补 RED/GREEN 后修正。复查未发现新的阻断项；原文与证据界限见 `P2-independent-review.md`。

`main.py` 的新增理由：它是实际 TTS 调用前最后统一入口，必须执行 E6 检查；同时规范合同路径原有 summary fallback 会复活已拒绝台词，必须移除并沿用原因码返回拒绝。`l4_adapter.py` 仅新增拒绝检查，避免空 action bundle 被旧 frame fallback 重建为 speak。未修改 config、扇出路由、角色档案或资格规则。

## 本轮没有被真实验证的部分

- **[未核实]** 真实 Laya 选中概率、`usage.truncated`、真实三角色游戏回合；本轮没有启动 Laya 或发模型请求。先前内存记录 3.03 GB 低于 8 GB 门槛；该历史值不当作当前内存测量。
- **[未核实]** 真实 TTS 提供方、实际音频和听感；本阶段只验证合成接口收到的文本，本地替身未产音频。P3 的音频摘要与接收方 percept 不在 P2 完成声明内。
- **[未核实]** 角色个性化表达风格接线：composer 接受风格并已测试 formal/neutral，L4 尚无 profile 风格输入，固定 neutral，没有修改角色档案。
- **[未核实]** 真实感知事实的自然语言投影：composer 的事实模板用显式测试数据验证，生产 L4 使用泛模板，避免朗读内部引用。尚未接入可验证的实际事实文本字段。
- **[未核实]** Godot/UE 可视、可听表现与真实接收者；未做编辑器操作，未运行全仓 runtime harness。本次门槛为任务指定的完整 backend/tests 与逐节点比较。

## P3 前置决定

**[证实]** D3 不要求改变冻结 seam，也不需要增加空目标合同特例；已授权的旧测试冲突已按 E5/D3 更新。P3 尚未实施。

进入 P3 前需另行授权；示例台词请用户审阅。若要求 P3 同时表达实际事实和角色个性，需先确定可朗读事实字段与既有 profile 风格字段的映射；当前泛模板能力不等同于这两项已经落地。
