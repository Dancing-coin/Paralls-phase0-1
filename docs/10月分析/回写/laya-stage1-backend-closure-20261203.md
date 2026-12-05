# Laya 阶段一后端闭环进展（2026-12-03）

基线分支为 `character-line/laya-completion`，HEAD 为 `4649cb3e1cf8ff3a6ad4c2b6d337c0b612b99859`。旧失败证据未覆盖，当前结果按基线、代码和 provider attempt 分开记录。

## 后端基线

`F:\LayaCompletionEvidence\baseline-4649cb3-20261203\` 保存完整 10,959 个 node-id、JUnit、全量日志、失败记录和逐项重跑。基线全量为 10,953 passed、2 failed、2 skipped、2 xfailed。失败项是 `test_cold_ready` 与 recovery owner probe，两项均在清除继承的 `GIT_CONFIG_*` 后逐项通过，归为 Windows/Harness 进程环境问题。`backend` 子目录 cwd 的无效收集尝试也保留在同目录。此基线的两个失败都不是 Task 5 代码失败；旧 Godot/live combat Harness profile 未纳入适用集合。

## S4 写回消费

- Character owner 提交的 `fear` 与 `stress_load` 已接入下一次 L3 risk scoring。`test_l3_planner_uses_committed_s4_affect_in_next_risk_evaluation` 比较提交前后的候选风险分数。
- 原 L2 score 写回测试验证校准后的 dynamic state、持久化及重开；L3 下一阶段测试验证后续请求携带 committed affect。对话上下文测试验证角色自身的 committed affect 会进入 `speaker_affect` 表达提示。
- 承诺中止判断仍未验收。当前 `abort_conditions` 是不透明字符串，没有已批准的表达式、状态来源或判定语义，不能从 S4 分数自行推导中止阈值。

## N1 后续消费

L2 owner commit 现在把 Noul typed proposal 作为现有 `knowledge_belief_event` 写入角色知识记忆。记录保存原始 `probability_true`、`polarity`、`source_refs` 和 `calibration_status=uncalibrated`，同时将 `confidence` 保持为 `None`、state 保持为 `suspected`。同一 owner event 进入 SQLite 持久事件流，记忆投影在后续 Laya context 中读取。回归验证精确 receipt 重放、冲突 zero-write、SQLite reopen，以及一次 source evidence 只生成一个 Noul estimate。

定向认知、L3、memory、dialogue 和恢复测试共 186 passed。此次 N1 变更使用现有 Character cognition owner 与 receipt，没有建立第二 writer。

## Task 5 DeepSeek owner probe

新样本位于 `F:\cl-laya-evidence\task5-current-head-4649cb3-20261203\`。原文件与失败 attempt 全部保留。

| Attempt | 结果 | 分类 |
| --- | --- | --- |
| `attempt-01` | Python 导入测试 fixture 失败，未发模型请求 | Harness 的 `PYTHONPATH` 未包含 backend |
| `attempt-02` | 缺少 `roster.json`，未发模型请求 | 探针运行夹具不完整 |
| `attempt-03` | terminal=`stale`，只运行 ordinary provider | `deep_commits_first` 并发路径的运行终态样本，SQLite reopen exact；保留为失败样本 |
| `attempt-04` | terminal=`completed`，ordinary + 2 次 DeepSeek v4 Pro，proposal、owner receipt 与 SQLite reopen exact 均存在 | 当前成功 owner 样本 |
| `attempt-05` | terminal=`completed`，同一路径再次成功，proposal、owner receipt 与 SQLite reopen exact 均存在 | 第二个当前成功 owner 样本 |

两个成功 attempt 均为 HTTP 200，均记录 `deepseek-flash` ordinary 与 `deepseek-v4-pro` 两次响应。response usage 中有 reasoning token 计数，但 provider 响应没有可独立核实的实际 reasoning-effort 设置。现有样本只证明这条 owner 路径可完成及其终态可恢复，不能替代计划中的质量与稳定性验收。正式质量、稳定性门槛及未批准阈值保持 `unknown`，Task 5 不标记正式验收。

## 本轮完整验证状态

- 基线全量与逐失败复跑已记录在 `F:\LayaCompletionEvidence\baseline-4649cb3-20261203\`。基线后全量日志、JUnit、完整 10,961 node-id 清单、计数和退出码保存在 `F:\LayaCompletionEvidence\postchanges-4649cb3-20261203\`。全量结果为 10,956 passed、3 skipped、2 xfailed、0 failed，pytest 退出码为 0。没有失败项，因此本轮无失败节点需要逐项复跑。旧基线失败样本与错误 cwd 尝试均保留。
- `backend-contract` Harness profile 已通过，证据保存在 `F:\LayaCompletionEvidence\backend-contract-4649cb3-20261203\`。完整 Harness manifest 标记 `overall_harness_passed=true`，backend contract 四项均为 `proved`。
- `D:\python\python.exe -m compileall -q backend\app backend\tests` 与 `git diff --check` 均以退出码 0 完成。
- `.harness` 中与旧 Godot 项目或 live combat 对应的 profile 不属于本轮 Laya 后端适用验证，不据此判定本项目失败或通过，也未运行 Godot runtime。
- S4/N1 定向集合：186 passed。
- S4 承诺中止判断、Task 5 质量与稳定性正式门槛仍未验收。计划未给出可执行的 abort condition 语义或获批阈值，Task 5 未批准阈值继续记为 `unknown`。

## c3d4b450 后续复核（2026-12-03）

本轮基线为产品提交 `c3d4b450ea1ca14dbf4bec8f668d6481404a6b06`。既有工作区改动 `backend/uv.lock`、资源 `.png.import` 和 `.gd.uid` 仍未归属、未修改。既有全量与 backend-contract 结果按原证据复核，未重跑或作为本轮新结果登记。`F:\LayaCompletionEvidence\task5-audit-c3d4b450-20261203\baseline-evidence-recheck.json` 保存旧全量 XML/node-id/log 与 Harness manifest 的只读核对摘要及 SHA-256。

### 承诺中止条件

现行快慢思考规格 §8、§9.5、§10.1 和 typed cognition 子计划 Task 1 只要求承诺 owner 读取已登记 `abort_conditions`、检查有效取消窗口，并提出 cancel/revise 提案。现有合同未规定条件语法、可读取状态来源、条件到动作的映射或取消窗口与终态回执的 owner 接口。生产代码目前没有相应 evaluator。因此没有新增测试或实现，保留为开放合同决策；不从 S4 分数推导阈值。

### Task 5 当前 HEAD 样本与回归

- 当前 HEAD 上按现行计划复跑 13 个 Deep/admission/coordinator/slow-goal/attention/budget/recovery 测试文件，结果为 `363 passed, 11 warnings`，pytest 退出码 0。363 个完整 node-id、JUnit 与成功日志位于 `F:\LayaCompletionEvidence\task5-audit-c3d4b450-20261203\`。两次早期尝试分别是测试文件名错误和 PowerShell 参数传递错误，均未进入产品测试。首次收集日志保留；第二次启动错误的原始日志被成功运行覆盖，依据当时可见终端输出重建的记录明确标为 `task5-invocation-error-reconstructed.log`。
- 对 `F:\cl-laya-evidence\task5-current-head-4649cb3-20261203\attempt-03` 至 `attempt-05` 做 SQLite 只读复核。attempt-03 的 stale terminal receipt 与 SQLite 行一致，没有 Deep proposal receipt 或新领域事件；attempt-04 和 attempt-05 的 completed terminal receipt、Deep proposal receipt、所记录事件行均与 SQLite 完全一致，原样本中的 SQLite reopen exact 断言也为真。详细字段与数据库/原始文件哈希见 `task5-receipt-sqlite-audit.json`。
- attempt-02 因缺少 `roster.json` 在 provider 调用前失败，属于探针夹具问题。此证据树没有 `attempt-01` 目录；旧报告中该尝试的导入错误分类本轮未能从原文件独立复核，没有覆盖或重跑任何旧样本。
- 本轮没有调用 provider。成功请求显示的 actual reasoning effort 仍未提供。隔离样本中的 TTL、attention capacity、token 上限是试验值，不是获批生产政策。独立/盲评质量、代表性多角色公平性、预算/TTL 稳定性和正式资源门槛继续为 `unknown`，Task 5 仍为 `in progress`。

计划记录见 Paralls-docs 中独立的 `docs/character-agent/plans/task5-and-s4-consumer-audit-20261203.md`。本轮未打开或修改 UE 项目，也未运行旧 Godot/live combat 检查。

## c5fcb6db 当前 HEAD 非 UE 复核（2026-12-05）

产品仓库当前 HEAD 为 `c5fcb6dbdfd1fac7d715514629046b340cfe5fe7`，分支仍为 `character-line/laya-completion`。相对 `c3d4b450` 的产品仓库提交只改动本报告，没有运行时代码变化。继承的 `backend/uv.lock`、`.png.import` 和 `.gd.uid` 未归属文件继续保留且未修改。文档仓库的继承计划差异与其他未归属文件同样保留，本轮只新增独立计划审计记录。

- 当前 HEAD 定向回归收集 458 个 node-id，结果 `458 passed, 11 warnings`，退出码 0。覆盖既有 Task 5/admission/coordinator/recovery 路径、S4 后续 L3 风险消费、N1 未校准 belief 写回与 SQLite 重开，以及 capability、feedback、observer 和 speech playback 共享 ingress。完整 node-id、JUnit 与日志保存在 `F:\LayaCompletionEvidence\c5fcb6db-20261205-non-ue-regression\`。
- 从 `backend` 子目录发起的一次收集因测试依赖 `scripts` 包而未收集成功。原始日志保留；从仓库根目录重新收集并完整运行通过。这是启动 cwd 问题，不是产品测试失败。
- `backend-contract` Harness profile 在当前 HEAD 新鲜运行通过，四项检查均为 `proved`，Harness 清理通过。报告与命令日志位于上述证据目录的 `harness/` 子目录。未运行完整 Harness、Godot 或 live-combat profile。
- Task 5 的 `attempt-03` stale 与 `attempt-04/05` completed 样本通过只读 SQLite 重核。终态 receipt、proposal receipt 和 owner event 行均与持久库一致，原始失败/stale 样本未覆盖。当前运行时代码与这些 attempt 的代码基线没有差异，因此本轮没有新发 provider 请求。
- `abort_conditions` 仍无获批的条件语法、可信状态源、条件到 cancel/revise 的映射及终态 owner receipt 接口。它继续作为开放合同决策，不实现推断规则。
- Task 5 正式模型质量、稳定性、公平性、生产资源预算、TTL 与 provider 实际 effort 均无批准阈值或充分证据，保持 `unknown`，任务状态仍为 `in progress`。

本轮没有改动运行时代码、没有创建第二 writer，也没有打开或修改 UE 工程。证据复核、计划记录和未决项见文档仓库新增的 `docs/character-agent/plans/laya-non-ue-followup-20261205.md`。

## 810774e2 当前 HEAD 后端全量与 Task 8 失败复核（2026-12-05）

当前 HEAD 为 `810774e2190978e21dfa199c8b755b0218bc9c8f`。该提交只新增本报告记录，没有运行时代码变化。全量执行前从仓库根目录保存 10,961 个完整 node-id；`F:\LayaCompletionEvidence\backend-full-810774e2-20261205\` 保存 node-id、收集日志、JUnit、完整全量日志、退出码、历史失败原始日志/XML、逐项复跑日志/XML 和 SHA-256 清单。

- 当前后端全量结果为 `10,956 passed, 3 skipped, 2 xfailed, 184 warnings`，pytest 退出码 0。JUnit 共 10,961 项，其中 `skipped=5` 包含 pytest 报告的 2 项 xfailed。
- 历史 Task 8 全量基线对应提交 `b9fc0cdbf782c7b65b91472d41d67e6a50795774`，当前对象库可读。三个旧失败都已按原 node-id 在当前 HEAD 分别复跑并通过，随后当前全量也全部通过。`test_cold_ready` 的底层 generation log 与 `test_recovery_owner_probe...` 的 traceback 都显示 Harness 注入的空 `GIT_CONFIG_VALUE_0` 使 `git rev-parse` 失败；前者因此生成不含 `resource_bounds` 的失败报告。两者清除 `GIT_CONFIG_*` 后当前复跑通过，归为 Windows/Harness 进程环境阻塞。
- TLS `missing` 参数的旧测试依赖真实 `httpx.create_ssl_context` 对缺失证书的具体行为，未能稳定触发预期异常。后续提交 `0a0e269268dd8a06662b5f9e00fd89916c5e40d7` 为测试加入确定性的 `FileNotFoundError` 注入。当前参数单项通过，TLS 整个 12 项模块在当前虚拟环境和 Anaconda 环境都通过，当前后端全量也通过。归为历史测试假设问题，当前未发现可复现的产品失败。
- 当前 HEAD 的 `backend-contract` Harness profile 通过，四项检查均为 `proved`，清理通过。未运行完整 Harness、Godot 或 live-combat profile。

本轮完整结果没有改变 Task 5 的验收结论。模型质量、稳定性、公平性、资源预算、TTL 和 provider 实际 effort 的批准门槛仍为 `unknown`；Task 5 保持 `in progress`。`abort_conditions` 判定合同仍未获批准。本轮未改运行时代码、未运行 Godot/live combat，也未打开 UE 项目。

### 线 2 schema/fixture 交接包

`F:\LayaCompletionEvidence\line2-interface-v1-handoff-20261205\manifest.json` 对冻结 contract、四份 v1 fixture 与 admission 测试记录了 SHA-256。manifest 的 SHA-256 为 `821E1D25F33761DD0AAAA0F7B97163C77CBC50A93FA0E57BCFE4396F3D939B30`，schema/fixture 来源提交为 `b5af62ae11e02c20a6ce18c1683ffc09f9bb7dd0`。本环境没有可用的 Codex 线程发送工具，交接包未外发，已将可转发提示词交给用户。UE 暂停期间不启动线上联调。

### Task 5 当前代码 owner probe（attempt-06）

S4/N1 落地后，c3d4b450 修改了 cognition coordinator 与知识记忆 owner。因此在产品 HEAD `9594c6aa391e20d199f4c48be7446ee8d01f01c3` 上另建独立 `attempt-06`，未改写 attempt-03 至 attempt-05。样本目录为 `F:\cl-laya-evidence\task5-current-head-9594c6aa-20261205\attempt-06\`。

- 当前 owner probe 终态为 `completed`，收到 `deepseek-flash` ordinary 一次和 `deepseek-v4-pro` deep 两次响应，三次 transport 均成功。deep 输出分别为 547 与 8,000 tokens，usage 中记录 reasoning tokens 330 与 6,629。
- 独立只读 SQLite 核验确认 terminal receipt、proposal receipt 和三条 owner event 均与数据库一致；probe 自身的 SQLite reopen exact 断言也为真。细项和 artifact SHA-256 保存在同目录父级的 `attempt-06-sqlite-audit.json`。
- 请求配置记录的 effort 为 ordinary `low`、deep `high`；响应证据没有可独立核实的 actual effort，保持 `unknown`。这一次 completed 样本只扩充 owner 路径当前代码与持久化证据，不代表质量、稳定性、公平性、TTL、预算或正式资源验收。Task 5 继续保持 `in progress`。

## 8528aab3 当前 HEAD 非 UE 续行复核（2026-12-05）

产品仓库当前 HEAD 为 `8528aab35ea3762169700c17a7516f7a1967191c`，分支为 `character-line/laya-completion`。从 Task 5 owner probe 代码基线 `9594c6aa` 到当前 HEAD 的唯一提交差异仍是本阶段报告文档，运行时代码没有变化。继承的 `backend/uv.lock`、资源 `.png.import` 和 `.gd.uid` 未归属文件均未修改。

- 现行 `docs/角色/11-跨玩法动作承诺协议设计.md`、规格 07 与计划 02 Task 5 的共同要求是消费已登记的 `abort_conditions`、检查原承诺有效窗口，并由原 owner 接受 cancel/revise 后才改变承诺。它们没有给出条件表达语法、可读取的受信状态和版本绑定、条件至动作映射或终态 owner receipt 接口。`CharacterExecutionContract` 也没有对应字段或 evaluator。该消费者保持开放合同决策，本轮不增加推断规则、阈值、测试或实现。
- Task 5 样本复核及新鲜定向回归证据位于 `F:\LayaCompletionEvidence\laya-non-ue-followup-8528aab3-20261205\`。attempt-03 的 stale terminal receipt 与 SQLite 一致，未产生 proposal receipt 或 owner event；attempt-04、attempt-05 的 completed terminal receipt、proposal receipt、owner event 与 SQLite 一致。attempt-03 至 attempt-05 运行于旧产品 HEAD `4649cb3e`，仅作为历史持久化样本。attempt-06 在 `9594c6aa` 运行，terminal/proposal receipt、三条 owner event、SQLite reopen exact 均再次只读核对一致，且其代码与当前运行时代码一致。attempt-02 在 provider 调用前因缺少 `roster.json` 失败；attempt-01 原始目录缺失，无法独立复核旧分类。所有原始样本未覆盖或重跑。
- 从当前 HEAD 复跑定向集合，先收集到与保存基线完全一致的 458 个 node-id，再运行 16 个测试文件，结果 `458 passed, 0 skipped, 11 warnings`，退出码 0。完整 node-id、collection、日志和 JUnit 均保存在上述证据目录。
- 既有后端全量证据 `F:\LayaCompletionEvidence\backend-full-810774e2-20261205\` 的完整 10,961 node-id、JUnit、报告计数及 SHA-256 清单只读核验匹配，原结果为 `10,956 passed, 3 skipped, 2 xfailed, 0 failed`。本轮未重新运行或登记为新全量结果。既有 `backend-contract` Harness 结果也沿用该目录内已记录结果，没有新跑 Harness。
- Task 5 正式模型质量、稳定性、公平性、资源预算、TTL 和 provider actual effort 仍为 `unknown`，无新增 provider 请求或正式验收声明。阶段一已有 S4/N1 后续消费成果按先前记录，不重复登记为本轮实现。

本轮没有生产代码变更，没有新增 writer，没有打开或修改 UE 工程，也没有运行 Godot/live-combat 检查。
