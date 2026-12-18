# M4-1 LifeState 在统一 A 工作区的基线差异

## 提交链和核查范围

- B 代码 `8eeaa881ddb135566f7232a730802339118bf378`，父 `94d4aa20c3093904bb5ac1daa2af4f93c6981677`。B 远端 `thread-b/life-state-20261122` 位于证据提交 `ff22da52cfd7c70afbaba33f01229cb2cd94e2e4`，其父是该代码提交。
- integration 合并 `94c979998803bf52d24d8a8a8288caebdf1f4db4`，双亲为 `94d4aa20c3093904bb5ac1daa2af4f93c6981677` 与 `ff22da52cfd7c70afbaba33f01229cb2cd94e2e4`。Git 祖先检查确认该交付可从当前 integration `cd79102589670d64ac8d8b342dd91673c4d710e3` 到达。A 本地 `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 和远端 `8db04b050e647b19bd8dba01fd75ff3398ec6a21` 均缺 B 代码祖先，且 A 主工作区缺该 LifeState 包。远端三枚 tip 用 `git ls-remote` 重核。
- A 的 `677a30ac`、`9d48ab68` 和 `6f1834f3` 已扩展 LifeState source 和 case-death receipt 校验。现有 LifeState writer、replay 和 Morale 的死亡事实消费均在 A；它们与 B 包和图投递的迁移证据分别计算。

## 可独立推进与待裁定

| 交付增量 | 本轮静态检查 | 接续验收 |
|---|---|---|
| LifeState 专用 Machine 包及模型向量 | 四个包文件与 `test_life_state_rule_pack.py` 的 `git apply --check` 退出 0。测试还依赖 B runtime 中的 `life_state_transition@1` evaluator；整组才能导入。 | 在 A 现有 runtime 增量移植该 evaluator，保持为领域包加载与声明验收。验证合法转移、终态拒绝与 FactType 声明。该包的私有声明保留原有偏离说明。 |
| LifeState 图投递 | B 在 alive/death 的原子批次中分别追加一个 outbox entry。原 runtime 与 case-death 测试补丁在 A 的 dry-run 上失败，Population 测试 hunk 通过结构检查。 | 将原子附加和实际 durable dispatch/projector 测试接到当前 writer，保留 A 的来源、收据和旧 schema 重放校验。验证两个 writer 的图路由、重复命令只产生一次投递和拒绝零写入，并复验 Morale 死亡输入。若图投递需要授权语义变化，先报负责人。 |
| 生产私有读取与 Resolver | B 包把 FactType 标作 private，现有持久事件的 visibility_policy 是 project。A 的 combat durable adapter 显式读取 project 的 LifeState v1/v2。包测试只验证离线模型求值。 | 生产 U7 需要正式给出 LifeState 主体 selector、可信读取层、历史可见性及现有 project 消费者的迁移合同。建议维持现有持久事件属性，先在明确的读取边界实现私有准入；若要求更改投递或增加新私有 FactType，单独登记并先获裁定。生产 Resolver 接线仍待实现及验证。 |

本轮选择性接入目标是 M4-1 专用 LifeState 交付，与 M1-6 通用 Machine 的持久 writer、条件重评和 checkpoint 仍分别验收。A 正运行组合全量回归，本轮只完成静态对账和补丁预检，接入应在该次运行结束后执行以保持被测源码稳定。

## 验证归属

| 基线 | 已核实结果与原始路径 | 当前状态 |
|---|---|---|
| B LifeState 分支交付 | `64 passed, 1 xfailed, 6 warnings`，12 节点选集 `12/0/0`。核对 `F:/paralls-verification/thread-b/life-state-final-20261122/pytest.log` 和 `selection.log`。 | 分支已验证。当前 A 组合尚未包含该增量。 |
| integration 合并 `94c97999` | `results.json` 核实 source HEAD、10439 收集、10411 passed、24 failed、退出 1。JUnit/合并记录拆分其余 4 项为 2 skipped、2 xfailed。原始目录 `F:/paralls-verification/merge-b-life-state-20261123-run01-full/`。历史合并记录记载定向 64 项通过、六组 `24/12/87/56/990/12` 零问题及两项基线归因。 | 已进入 integration 并有历史组合复验，历史全量有失败；当前 integration tip 未重新验收。 |
| A 主工作区 | `git merge-base --is-ancestor`、路径与 reader `rg`、`git apply --check`。 | 仅静态。当前增量没有 A 定向、选集、全量或 Harness 结果；对方基于 A 组合验收未核实。 |

供接入参考的原始 SHA 为 `8eeaa881`，供复核历史门禁的 SHA 为 `94c97999`（记录提交 `810a46c1`）。通过 A 局部接入和验证后，才能提供 A 的交付基线。
## 2026-12-10 current LifeState Owner/EventSchema contract recheck

A mixed-worktree source review found a formal category conflict. The formal Owner definition classifies LifeState as stewarded with machine-managed facts and no Owner runtime. A current working-tree CanonicalLifeStateAuthority retains source receipt validation, confirmation-to-death authorization, durable idempotency and event writes; the current M1-6 generic Machine path does not yet provide a durable writer.

The untracked A pack is life_state 1.0.0. Its FactType declares owner LifeState, primitive machine, identity entity_ref, private/permanent visibility and machine_def/life_state@1, but no event_schema_ref. The transition model handler is registered in life_state_runtime.py as life_state_transition@1. The event registry factory dynamically registers gameplay.character.life_state_changed v1 and v2. A read-only Python 3.12.2 probe using the A worktree returned event_schema_unregistered for resolve_event_schema_ref("gameplay.character.life_state_changed@2"). Raw output is F:/paralls-verification/thread-a/a-lifestate-schema-registration-probe-20261210-01/probe-python312.log; interpreter setup output is in the same directory.

Existing consumers include Population activation, Morale refold, Combat durable adapter, Equipment command admission, Soul source validation, GameplayReadAs inputs and replay/checkpoint participants. Several consume project-visible persisted life_state_changed events. The current FactType private visibility plus its known deviation that private audience selectors are unsupported therefore does not prove production private-read enforcement. Do not change historical event visibility or payload while those readers remain unmigrated.

Recommended transition: retain the existing writer as a compatibility adapter while generic Machine durable write/replay is completed; preserve v1/v2 event meanings and current project readers until their authorization contracts are explicitly mapped. Then move the write contract toward the formally stewarded LifeState FactType using an additive pack version and platform pack.migrated lifecycle event. Keeping LifeState as native instead would require changing the formal Owner classification and documenting the unique Resolver boundary. The Owner category decision is pending project-owner input.

This is a bounded static plus read-only registry probe. No pytest, durable write, event mutation or runtime edit was performed in this recheck.

## 2026-12-10 schema alias follow-up

The project owner selected the formally documented stewarded classification. The staged migration keeps the existing compatibility writer and preserves persisted LifeState v1/v2 event meanings and project-visible readers until the Machine durable writer, source/revision contract and reader authorization migration are ready.

`packs/life_state/fact_types/life_state.yaml` now references `life_state@v1`. `resolve_event_schema_ref` maps that alias to both `gameplay.character.life_state_changed@1` and `@2`, and the central schema factory already registers both versions. The tests verify FactType indexing for both keys and `require_event_schema_ref` against the factory.

RED command used Python 3.12.2 with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, then `python -B -m pytest -q backend/tests/test_life_state_rule_pack.py`; result was `1 failed, 1 warning` because the FactType had no `event_schema_ref`. The first invocation used malformed PowerShell `--basetemp` syntax and exited 4 before collection. The corrected RED run failed at the expected assertion.

GREEN command: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-lifestate-event-schema-contract-20261210-01\pytest-temp-green backend/tests/test_life_state_rule_pack.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_rule_pack_validator.py`. Result: `177 passed, 2 warnings in 4.46s`, exit 0. LifeState selection used `compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/life_state.json --output F:\paralls-verification\thread-a\a-lifestate-event-schema-contract-20261210-01\life-state-selection`; result `selected=12 problems=0 improvements=0`, exit 0.

Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. Raw logs are under `F:/paralls-verification/thread-a/a-lifestate-event-schema-contract-20261210-01/`. The evidence is for the mixed, uncommitted A worktree only. No full backend, Harness, five frozen groups, clean-checkout, or integration verification was run. LifeState remains incomplete for stewarded writing, private read authorization, generic Machine durability/replay, source revision inputs and domain caller migration.

## 2026-12-10 post-change full backend

After the LifeState schema alias change, A mixed-worktree full backend returned `3 failed, 11470 passed, 2 skipped, 2 xfailed, 245 warnings in 1305.73s`, exit 1. The failures were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_cold_ready`, and `test_recovery_owner_probe_measures_original_startup_before_full_oracle`. Raw output shows the calibration path cannot import `tokenizers`, the cold-ready report lacks `resource_bounds`, and the recovery child process inherits empty `GIT_CONFIG_VALUE_0`, causing Git config parsing to fail. These match H-A-689's prior failure names and failure classes. The LifeState focused suite and selection remained green.

The full command, environment snapshot, complete raw pytest log, exit code and temp artifacts are at `F:/paralls-verification/thread-a/a-unified-post-lifestate-schema-full-20261210-01/`. This was a mixed uncommitted A worktree run. It does not establish a successful full baseline, Harness all, clean-checkout or integration result.
