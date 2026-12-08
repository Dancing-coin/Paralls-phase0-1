# M2-2 B Morale reader baseline reconciliation

- 日期：2026-12-08，Asia/Shanghai
- 结论等级：已验证（Git refs、父链、源码等价性和既有原始证据）；integration 合入状态未核实
- 工作目录：`F:/codex-temp/paralls-v2-thread-b-information-replay-20261127`
- B 分支：`thread-b/morale-read-as-20261203`
- 验证命令：`git fetch origin --tags`、`git status --short --branch`、`git rev-parse`、`git show`、`git merge-base --is-ancestor`、`git diff --exit-code 8600f7f3 15ff464b -- backend packs`、`git ls-tree -r --name-only origin/integration -- backend/app/gameplay/morale_refold_runtime.py backend/tests/test_morale_read_as.py`

## 1. 当前 refs 与工作区

| 项目 | 实测值 | 结论 |
|---|---|---|
| B HEAD | `15ff464bc2b44b15129d8b75d65f1d398347d7f3` | 当前 B 文档 tip |
| B upstream | `origin/thread-b/morale-read-as-20261203` | 本地与远端均为 `15ff464b` |
| 工作区（本次文档编辑前） | 本次开始核对时 `git status --short --branch` 仅输出 `## thread-b/morale-read-as-20261203...origin/thread-b/morale-read-as-20261203` | 开始时干净；本次编辑后仅新增/修改本记录、board、handoff |
| integration | `origin/integration` = `cd79102589670d64ac8d8b342dd91673c4d710e3` | 标签 `integration-2026-12-03` |
| B tip 与已测试提交的代码差异 | `git diff --exit-code 8600f7f3 15ff464b -- backend packs` 返回 `0` | `15ff464b` 只在文档层相对已测试代码 tip 前进 |
| Morale reader 在 integration 的文件 | `git ls-tree` 未列出 `backend/app/gameplay/morale_refold_runtime.py` 或 `backend/tests/test_morale_read_as.py` | integration 当前树没有该 reader 文件 |

`AUTONOMY.md` 不在本 B ref 的 `docs/v2-coordination/` 目录中。本记录按当前 B ref 可见的 `PROTOCOL.md`、`BOUNDARIES.md`、`board.md` 和 `handoff.md` 执行。

## 2. 交付提交、依赖和父链

### B 侧父链

```text
5252b2cf9f7ad17dc299fa82dc55d485fc07fab4
  -> 89e9e5f7185fffddfd08c61f1d33acd3b502cb6f
  -> 5d5f25660303ea785dae9bed4e3d20786180b07e
  -> 8600f7f30b5cdaed94707ca2a6362a489633b5f0
  -> 15ff464bc2b44b15129d8b75d65f1d398347d7f3
```

| 角色 | SHA | 分支/可达性 | 状态 |
|---|---|---|---|
| B 实现开始前的直接代码基线 | `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` | 当前 B HEAD 可达 | B 侧等价兼容实现 `89e9e5f7` 的父提交 |
| B 兼容依赖 | `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f` | `origin/thread-b/morale-read-as-20261203` 可达 | Morale reader 依赖 |
| B reader 实现 | `5d5f25660303ea785dae9bed4e3d20786180b07e` | `origin/thread-b/morale-read-as-20261203` 可达 | `build_m6_5_siege_runtime` 接入 Morale reader |
| B 精确测试代码 tip | `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | 当前 B HEAD 可达 | 原始 B 验证和 A H-A-616 的 exact-source checkout |
| 当前 B 文档 tip | `15ff464bc2b44b15129d8b75d65f1d398347d7f3` | 本地与 `origin/thread-b/morale-read-as-20261203` 均可达 | 相对 `8600f7f3` 的 `backend`、`packs` 差异为空 |

### A 输入与 B 等价接入

```text
8e83b7c63a135cf274e00d0220a9f05a802b39ed
  -> a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e
```

- A 依赖提交为 `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`，其父提交精确为 B reader 早期 tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`。
- `a94f98bb` 不是当前 B HEAD 的祖先。`git merge-base --is-ancestor a94f98bb HEAD` 返回 `1`。
- A 提交的代码改动在 B 中由 `89e9e5f7` 等价接入。B 证据中的逐文件 `git diff a94f98bb HEAD -- <path>` 记录 Pool runtime、Pool tests、Organization qualification runtime 和域 schema 无差异，Organization tests 只有一行空行差异，原始输出为 `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/compatibility-diff.log`。
- 因此，A SHA 的可达性和 B 代码等价接入是两个独立事实，不能把 `a94f98bb` 写成 B 父链成员。

## 3. 每项验证对应的代码状态

| 验证 | 代码状态 | checkout 类型 | 准确结果与原始日志 |
|---|---|---|---|
| B Morale focused suite | `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | B worktree exact tip，报告后文档前进至 `15ff464b` | `176 passed, 6 warnings`，退出码 `0`。B 原始日志 `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/focused-post-abort.log` |
| B Morale reader selection | `8600f7f3` | B worktree exact tip | `selected=9 problems=0 improvements=0`，退出码 `0`。`selection-morale-reader.log` |
| B 冻结五组选集 | `8600f7f3` | B worktree exact tip | Ownership/Modifier/Equipment/Inventory/shared-replay 为 `24/12/87/56/990`，均 `problems=0 improvements=0`，退出码 `0`。同一原始目录下的 `selection-*.log` |
| A H-A-616 精确复验 | `8600f7f3` | A detached clean checkout，未修改 B 工作区 | `176 passed, 5 warnings`，退出码 `0`，冻结五组 `24/12/87/56/990` 零差异。证据 `F:/codex-temp/paralls-v2-thread-a-bond-20261121/docs/verification/m2-2-b-morale-clean-checkout-20261208.md`，原始目录 `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/` |
| A H-A-628 当前 A-tip 组合 | `482969adb1dbd97e5ba209b49f0edbd5f1194201` | A worktree current-tip checkout，不含 B reader commit 祖先 | `75 passed, 10 warnings`，read-as `34/0/0`，冻结五组 `24/12/87/56/990` 零差异。证据 `F:/codex-temp/paralls-v2-thread-a-bond-20261121/docs/verification/m2-2-morale-current-a-tip-482969ad-20261208.md`。这不是 B exact-source 结果 |
| integration | `cd79102589670d64ac8d8b342dd91673c4d710e3` | 当前远端 integration | B reader、依赖和 `8600f7f3` 均不是 integration 祖先，三次 `git merge-base --is-ancestor` 检查均返回 `1`。未运行 integration 复验 |
| 全量 backend | 无 | 未运行 | 无原始日志，状态为未核实 |
| Harness all | 无 | 未运行 | 无原始日志，状态为未核实 |

## 4. 三个状态标签

| 状态标签 | 当前结论 | 证据边界 |
|---|---|---|
| 分支已验证 | **已验证**，精确测试提交为 `8600f7f3`，当前 B `15ff464b` 的 `backend`、`packs` 与其一致 | 当前 tip 未重新跑 pytest，但文档提交不改变已验证代码树 |
| 已进入 integration 并复验 | **未核实** | 当前 `origin/integration=cd791025` 没有 B reader 文件，且 B 提交均非其祖先。不得写成已合入或已复验 |
| A 已基于该基线验收 | **已验证为 A 侧记录** | H-A-616 在 `8600f7f3` detached checkout 得到 `176 passed, 5 warnings`。H-A-628 是 A-tip 组合结果，单独保留，不替代 H-A-616 |

## 5. A 侧记录的冲突与可重放证据

| 记录 | 观察内容 | 与当前 B 核对结果 |
|---|---|---|
| H-A-616 | 当时记录远端 B ref 为 `8600f7f3`，A detached exact checkout 为 `176 passed, 5 warnings` | 与 exact-source 结果一致。当前 B ref 已前进到 `15ff464b`，属于不同观察时点 |
| H-A-628 | A 当前 tip `482969ad` 为 `75 passed, 10 warnings`，并把 B 九节点 manifest 在 A 当前测试定义上重放为 `9/0/0` | 这是 A 当前代码树证据，不是 B reader exact-source 证据。B reader `5d5f2566` 不在 A 历史，不能据此宣布 B 已进入 A 或 integration |
| H-A-618/H-A-621 | 记录某次实时远端查询未发现 `thread-b/morale-read-as-20261203` 或 `8600f7f3` | 与本次 `git fetch origin --tags` 后 B ref 可达的当前观察不同。保留为历史时点，不覆盖 A 文档 |

可重放事实如下。

1. 在 B worktree，`git rev-parse HEAD` 与 upstream 均为 `15ff464b`，`git diff --exit-code 8600f7f3 15ff464b -- backend packs` 返回 `0`。
2. 在当前 B worktree，`git merge-base --is-ancestor 5d5f2566 HEAD`、`git merge-base --is-ancestor 89e9e5f7 HEAD` 和 `git merge-base --is-ancestor 8600f7f3 HEAD` 均返回 `0`。
3. 在当前 B worktree，以上三个提交对 `origin/integration` 的祖先检查均返回 `1`，并且 `git ls-tree` 未发现 Morale reader 文件。
4. A exact-source 复验的原始目录和 A-tip 组合复验的原始目录均已列在第 3 节，warning 数差异保留为各自 checkout 的事实。

## 6. 当前交付边界与后续动作

- 本记录只对账 B 的 refs、验证证据和协调文档，没有修改 A worktree、代码、integration 或 main。
- B reader 已覆盖正向值、跨角色/跨阵营隔离、历史资格起效/到期/撤销、SQLite reopen 和 generic checkpoint + tail/full replay 等价。B 自身证据明确指出 Morale production WebSocket session/actor binding、delivery-aware principal propagation、checkpoint-backed Pool projection、Presence 正向 reader、U9、全量 backend、Harness all、部署和完整 siege 仍未完成或未验证。
- 合并执行者仍需在临时合并分支核对 B 申报 SHA、范围、claims、密钥扫描和选集门禁，完成后才可判断是否进入 integration。B 侧记录不替合并执行者宣布 integration 验收。
- A 若需要把 B exact implementation 纳入共同基线，应在包含当前 A 父链的 clean checkout 重新组合并提供 composition SHA。A 当前 H-A-628 已明确这项边界，本记录不自行移植 B reader。
