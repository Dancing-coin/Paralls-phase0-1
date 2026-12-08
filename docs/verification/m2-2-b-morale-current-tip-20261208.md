# B Morale reader current-tip revalidation

- 日期为 2026-12-08，Asia/Shanghai。
- 已测试 B HEAD 为 `8600f7f30b5cdaed94707ca2a6362a489633b5f0`，分支为 `thread-b/morale-read-as-20261203`。
- 工作目录为 `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127`。
- 原始证据为 `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/`。
- 本轮仅更新验证记录和账本。实现沿用 `5d5f25660303ea785dae9bed4e3d20786180b07e`，依赖为 `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`。

## 兼容提交接入核对

`git fetch origin` 后，B 本地与远端 reader 分支均为上述 HEAD。A 的 `origin/thread-a/morale-b-direct-child-20261206` 为 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`。

A 指定提交的兼容改动已在 B 的 `89e9e5f7` 接入。逐文件执行 `git diff a94f98bb HEAD -- <path>`，Pool runtime、Pool tests、Organization qualification runtime 和域 schema 均无差异，Organization tests 仅有一行空行差异。共享 registry 的 Organization 注册仍在，另有 B 基线已有的 Production Process 注册差异。命令原始输出保存在 `compatibility-diff.log`。

本轮曾重复发起 `git merge --no-ff --no-commit origin/thread-a/morale-b-direct-child-20261206`，产生旧文档和后续实现冲突。已执行 `git merge --abort`，恢复合并前干净工作区，保留现有 cherry-pick 关系。A 原 SHA 因此仍非 B 祖先。撤回后 `git diff --exit-code HEAD -- backend packs` 返回 0，并重新运行九文件聚焦测试。

## 已验证

显式解释器为 `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`，版本 `3.12.2`，SQLite `3.43.1`。每次 pytest 前设置 `PYTHONPATH=<本 worktree>/backend`、`PYTHONDONTWRITEBYTECODE=1` 及 F 盘的 `TEMP`、`TMP`。`app.__file__` 输出为本 worktree 的 `backend/app/__init__.py`。环境原始输出见 `environment.log` 和 `environment-post-abort.log`。

聚焦命令如下，`$raw` 指向本页原始证据目录，`$py` 为上述解释器。

```powershell
& $py -m pytest -q -p no:cacheprovider --basetemp "$raw/pytest-post-abort" `
 backend/tests/test_morale_read_as.py `
 backend/tests/test_morale_refold_runtime.py `
 backend/tests/test_pool_runtime.py `
 backend/tests/test_organization_qualification_runtime.py `
 backend/tests/test_gameplay_event_store_persistence.py `
 backend/tests/test_siege_information_runtime.py `
 backend/tests/test_information_replay_checkpoint.py `
 backend/tests/test_m6_5_siege_runtime.py `
 backend/tests/test_websocket_connection_context.py
```

首次结果为 `176 passed, 6 warnings in 8.36s`，退出码 0。撤回重复合并后的结果为 `176 passed, 6 warnings in 7.07s`，退出码 0。原始输出分别为 `focused.log` 与 `focused-post-abort.log`。

每个选择集使用现有比较器执行如下命令，输出目录逐组独立。

```powershell
& $py docs/verification/absorb-main-3bf3418e/compare_selection.py `
 --repo $repo --selection $selection --output $newOutput
```

| 选择集文件 | 原始汇总输出 | 退出码 | 原始日志 |
|---|---|---|---|
| `docs/verification/selection/m2-2-b-morale-read-as-first-slice.json` | `selected=9 problems=0 improvements=0` | 0 | `selection-morale-reader.log` |
| `docs/verification/absorb-main-3bf3418e/ownership.json` | `selected=24 problems=0 improvements=0` | 0 | `selection-ownership.log` |
| `docs/verification/absorb-main-3bf3418e/modifier.json` | `selected=12 problems=0 improvements=0` | 0 | `selection-modifier.log` |
| `docs/verification/absorb-main-3bf3418e/equipment.json` | `selected=87 problems=0 improvements=0` | 0 | `selection-equipment.log` |
| `docs/verification/absorb-main-3bf3418e/inventory.json` | `selected=56 problems=0 improvements=0` | 0 | `selection-inventory.log` |
| `docs/verification/absorb-main-3bf3418e/shared-replay.json` | `selected=990 problems=0 improvements=0` | 0 | `selection-shared-replay.log` |

各批次的 `results.json` 均记录同一精确 HEAD、退出码 0 和实际收集节点数。独立核对汇总及源码 SHA-256 清单见 `verification-audit.json`。冻结基线使用 absorb-main-3bf3418e 的 24/12/87/56/990 口径。

行为证据覆盖以下范围。

- `backend/tests/test_morale_read_as.py:210` 验证有效资格读取 Morale 100，调整后读取 75，保留历史 tick、revision 及零写入。
- `backend/tests/test_morale_read_as.py:238` 验证跨角色及跨阵营资格隔离。
- `backend/tests/test_morale_read_as.py:337` 验证历史资格起效、到期及撤销。
- `backend/tests/test_morale_read_as.py:276` 验证 SQLite reopen，通用 checkpoint + tail 与 full replay 的 state、source revision vector 和 event IDs 相等，并通过重开的 reader 读取历史值及撤销后的空结果。
- `backend/tests/test_morale_read_as.py:177`、`:194`、`:377` 分别覆盖缺资格、越过服务器权威 tick 和缺 Pool event_time 的边界。

## 当前状态与后续边界

R-B-002 和 R-B-003 对本次 Morale reader 的接口阻塞已解除。M2-2/U7 继续保留未完成项。

- `backend/app/gameplay/morale_refold_runtime.py:215` 的历史投影从完整 EventStore 流重建。通用 checkpoint + tail 测试与 reopen 后读取已验证，checkpoint-backed Pool projection 仍待实现和验证。
- `backend/app/main.py` 的 Information read 入口已存在。Morale WebSocket 消息、session/actor binding 和生产 Organization 认证命令装配仍待接线与验证。
- Presence 来源状态更正为 A 已交付。远端 `origin/thread-a/presence-history-inputs-20261204` 的 `ad4cc2cd47451d188c687a9090468c01a5540cc8` 提供 Facility/Place 历史来源、时间和 source revision 合同。核对依据为 `git show --stat ad4cc2cd`。B Presence 正向 reader 留待独立接入及验证。2026-12-06 记录中的缺来源表述已过时。
- 负责人已批准并版本化 production Gate 参数。本轮覆盖范围仍不含 integration 激活与部署。
- 本轮未运行 U9 probe、全量 backend、所有单元登记选集、Harness all、生产 transport、部署、live Unreal 或完整守城流程。

## 交给 A 与合并执行者

消费分支为 `origin/thread-b/morale-read-as-20261203`。功能提交为 `89e9e5f7` 和 `5d5f2566`，本轮新增提交只补验证与状态记录。已包含 A 兼容改动，应核对现有依赖及 schema 注册后纳入。精确最终交付 SHA 由本轮提交后的 daily 交付条目和远端核对提供。

下一项共享接线涉及 `main.py`，应先登记路径通知并明确认证会话与服务器时钟来源。现有 Morale reader 验证无需额外 Pool 或 Organization 数据结构输入。B 后续还需推进 Presence reader、checkpoint-backed projection 及其余 U7 项。

## 提交前检查

- P-1 对本轮四份暂存文档运行五类凭证模式扫描，原始输出为 `files_scanned=4 patterns_scanned=5 credential_pattern_hits=0`，见 `p1-staged-docs.log`。输出表头包含匹配摘要及公开状态列。
- 仓库现有 `scripts/verification/check_tracked_model_secrets.py` 输出 `tracked_model_secret_offender_count=0`，见 `tracked-secret-scan.log`。
- `git diff --cached --check` 返回 0，原始输出见 `diff-check-final.log`。`.harness` 状态检查无本轮改动。
- 清理本轮 `pytest-tmp` 与 `pytest-post-abort` 临时树的命令被自动审批拒绝，返回 `blocked by policy`，未给出更具体原因。这两份临时树和原始证据继续保留在 F 盘证据目录。
