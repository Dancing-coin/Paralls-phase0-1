# B 独立复验 A 当前 read-as 源码

日期 2026-12-09。测试源码基线 `8db04b050e647b19bd8dba01fd75ff3398ec6a21`，父提交 `7811c49f3790aab2e4a3ff944cac6c5dc043ea71`，检出分支 `thread-b/read-as-a-current-20261209`。执行时该提交也是 `origin/thread-a/ownership-bond-followup-20261121` 的本地远端跟踪引用。B 从该提交新建独立 worktree，测试期间工作区干净。

`git merge-base --is-ancestor 5d5f2566 HEAD` 返回 1。B 原 reader `5d5f25660303ea785dae9bed4e3d20786180b07e` 不在本测试源码的父链中。本次是对 A 源码的独立复验。B 原分支远端为 `thread-b/morale-read-as-20261203`，实时 `git ls-remote` 返回 `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`。原 reader 及其依赖、历史验证和 A 复验详见 B 原分支 `docs/verification/m2-2-b-baseline-reconciliation-20261208.md` 和本基线 `docs/v2-coordination/handoff.md` 的 H-A-636。

同次 `git ls-remote origin refs/heads/integration` 返回 `cd79102589670d64ac8d8b342dd91673c4d710e3`。此处未在 integration checkout 复验。A 是否接受本轮结果待其记录确认。

## 环境与命令

Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`，版本 3.12.2，SQLite 3.43.1。`PYTHONPATH` 为本 worktree 的 `backend`，`app.__file__` 为 `F:\codex-temp\thread-b-read-as-a-current-20261209\backend\app\__init__.py`。环境输出见 `F:/paralls-verification/thread-b/read-as-a-8db04b05-20261209-02/environment.log`。TEMP、TMP、pytest 临时目录及 Python 缓存设在 F 盘。

运行 `python -m pytest -q`，目标为以下七个文件，退出码 0，`151 passed, 10 warnings in 45.45s`。

```text
backend/tests/test_morale_read_as.py
backend/tests/test_morale_production_websocket.py
backend/tests/test_place_passability_runtime.py
backend/tests/test_pool_checkpoint.py
backend/tests/test_organization_qualification_runtime.py
backend/tests/test_m6_5_siege_runtime.py
backend/tests/test_websocket_connection_context.py
```

原始输出 `F:/paralls-verification/thread-b/read-as-a-8db04b05-20261209-02/focused.log`，退出码文件 `exit-code.txt`。

对 `docs/verification/selection/m2-2-read-as-next-batch.json` 和 `m2-2-presence-read-as.json` 分别使用 `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <worktree> --selection <选择集> --output <新目录>`。前者输出 `selected=34 problems=0 improvements=0`，后者输出 `selected=29 problems=0 improvements=0`。两组 `batch-0000/results.json` 均记录测试进程退出码 0，收集并通过节点分别为 34 和 29。原始摘要及节点、调用参数、逐项结果位于同一证据目录下对应名称的 `.log` 和子目录。比较脚本自身退出码未单独保存。

首次尝试指定旧路径 `D:/Temp/paralls-g0-py312/Scripts/python.exe` 时文件不存在，Python 与 pytest 均未启动。`F:/paralls-verification/thread-b/read-as-a-8db04b05-20261209-01/` 中脚本误报的 `pytest_exit=0` 不代表测试结果。正式结果来自上述 `-02` 目录。

## 范围与待核实项

选集含生产 loopback TCP、角色/阵营隔离、历史资格及 Presence 持久重开等节点，节点原始清单见各 `batch-0000/invocation.json`。定向文件另包含 Morale checkpoint 消费和资格历史重建（`backend/tests/test_morale_read_as.py:570`、`:679`），Presence 非空 checkpoint + tail 重建（`backend/tests/test_place_passability_runtime.py:218`）。这些结果分别证明对应测试断言；本次未证明生产 WebSocket、delivery-aware principal 与 Pool checkpoint + tail 在同一端到端链路内联合成立。

冻结五组选集、全量 backend 和 Harness all 在本次未运行。M2-2/U7、U9、integration 组合、部署、实时 Unreal 和完整 siege 仍待各自证据。结果不构成 B 原 reader 源码或 integration 的验收。

2026-12-09 后续提交 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` 增加了此处未覆盖的生产 WebSocket + delivery-aware + checkpoint-tail 联合测试。其定向验证和全部七组相关/冻结选择集见 `docs/verification/m2-2-b-production-checkpoint-tail-20261209.md`。该后续记录界定了更新后的 B 分支覆盖和验收状态。
