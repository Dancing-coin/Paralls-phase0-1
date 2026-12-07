# M5-5 规则包诊断按 `(code, target)` 去重

## 结论

本单元只实现规则包加载器现有拒绝收集器的 `(code, target)` 去重。相同键保留现有排序中的第一条来源诊断，其他 code 或 target 仍保留。该行为符合只读 Architecture v2 规则包校验规范 `05-规则包/03-校验器规则.md` §4.2。它不完成 M5-5 的阶段排序、依赖折叠、结构化报告或 200 条上限。

## 基线与变更

- 基线：`cb47f33dfe573b327137e2da6de9470f5f4269bc`
- 源提交：`14e8321be9818c179709204bc5a7627491f25775`
- 代码：`backend/app/gameplay/rule_pack_validator.py`
- 回归测试：`backend/tests/test_rule_pack_diagnostic_dedup.py`
- 计划与选择集：`docs/verification/m5-5-diagnostic-dedup-plan-a-20261207.md`、`docs/verification/selection/m5-5-diagnostic-dedup.json`
- 环境：Python 3.12.2，SQLite 3.43.1，`app.__file__` 指向当前 A worktree，pytest 临时目录和验证产物均在 F 盘。

## TDD 与定向验证

- RED：5 failed，2 warnings。失败均来自新增重复诊断断言。
- GREEN：192 passed，2 warnings。
- 提交后 focused suite：`192 passed, 2 warnings`。
- 登记选择集：148 个 manifest，1,091 个 selected-node executions。
- 冻结五组选集：ownership 24、inventory 12、modifier 87、equipment 56、shared-replay 990。总计 153 comparisons，全部 `problems=0 improvements=0`。
- 原始目录：`F:/paralls-verification/thread-a/m55-diagnostic-dedup-committed-14e8321b-20261207-01/`
- 精确 runner：同目录 `run.py`。

## 全量与 Harness

- 全量 backend：`3 failed, 11388 passed, 2 skipped, 2 xfailed, 257 warnings`，退出码 1。原始日志：`full-backend.log`。
- 三个失败节点均在父提交复现。缺失 `tokenizers` 属 Character-agent 环境，`resource_bounds` 属 Population/Harness，空 `GIT_CONFIG_VALUE_0` 属 Population/Harness 环境。它们不是本单元改动导致的失败。
- Harness all：退出码 1，13 个 profile 通过，`harness-embodied-task` 失败，66 个 profile 未执行，internal cleanup 通过。失败属于既有 embodied/Godot/Harness 证据缺口。
- Harness 原始导出位于本轮目录的 `harness-export` 和 `parent-harness-export`。

## 父提交归因与回退

- 父提交 `cb47f33dfe573b327137e2da6de9470f5f4269bc` 的三个全量失败节点均复现。父提交 Harness 也复现相同失败模式。
- 在隔离 clone 中执行真实 source revert，临时回退提交为 `19886255209f6417730d8ddd5698d0843c9eaa4a`，五个旧文件验证通过 `179 passed, 2 warnings`。
- revert-of-revert 后树恢复为源提交内容，临时重应用头为 `2117c635df85e5cff628a1697f98a07cbf0fcf0b`。临时提交不属于 A 分支历史。
- `tree_restored=true`。完整 parent full suite 未重复运行，环境差异已记录在 `parent-attribution-summary.json`。

## 分层状态

- 已验证：规范 §4.2 的键去重、不同 code/target 保留、父包覆盖来源稳定性、提交后 focused、148 manifest 选择集、冻结五组选集、父提交失败归因、隔离回退与重应用。
- 仅静态：调用方全量枚举、与外部动态加载器及别名入口的完整覆盖、阶段排序/依赖折叠/结构化报告/200 条上限设计。
- 失败或阻塞：全量 backend 与 Harness all 仍失败，失败归属外部环境或其他域维护方。
- 未做：integration transplant、部署、实时 Unreal、完整 siege、全量 M5-5 诊断报告功能。
- 未覆盖：M5-5 其余独立能力，以及 Architecture v2 的整体完成度。

## U1–U11

U1、U2、U3、U4、U5、U6、U10、U11 对本单元按上述范围已验证或由既有合同覆盖。U7、U8 未由本单元完成。U9 的 focused/选择集已验证，但 full backend 和 Harness all 失败，不能标为通过。

## 保护引用与边界

验证前后 protected refs 未变。`integration`、`main`、`origin/integration` 和 `origin/main` 均未修改。本单元未触碰 `economy_runtime.py`、`inventory_runtime.py`、`event_store.py`、`models.py`，也未使用工作区无关未跟踪文件。
