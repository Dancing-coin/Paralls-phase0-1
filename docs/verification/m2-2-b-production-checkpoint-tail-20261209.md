# B 生产 Morale read-as checkpoint + tail 复验

日期 `2026-12-09`。被测代码组合为 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2`，其父级 `2d22f87c10d2436d6649389232f4d93c18983d3b` 基于 A 代码 tip `8db04b050e647b19bd8dba01fd75ff3398ec6a21`。B 只在 `backend/tests/test_morale_production_websocket.py` 增加生产 WebSocket 集成断言，实现代码来自 A。

测试通过的链路在单个 production loopback TCP 测试里覆盖生产 ASGI/WebSocket、授权 enrollment 与 session 绑定、actor principal 读取、角色隔离、Morale 收件人报告送达时间、Pool checkpoint 后追加的调整事件、SQLite 持久化 reopen，以及重新启动 production 子进程后的读取。tick `44` 读到已送达的 Pool revision 1，tick `49` 才读到 revision 2。revision 2 使用 checkpoint + tail 重建，并保留被 pin 的 life stream revision。测试执行两轮 production 子进程，均成功关闭。

此项是 B 分支上对 A 当前实现的独立验证，不等同于 A 独立验收，也不等同于 integration 验收。实时远端核验时 `origin/integration` 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`。全量 backend、Harness all、部署、实时 Unreal 和完整 siege 本轮未执行。

## 环境与 TDD 记录

- Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`，版本 `3.12.2`。
- SQLite `3.43.1`。
- `PYTHONPATH` 为当前 B worktree 的 `backend`，`app.__file__` 为 `F:/codex-temp/thread-b-read-as-a-current-20261209/backend/app/__init__.py`。
- `TEMP`、`TMP`、pytest 临时树和 `PYTHONPYCACHEPREFIX` 均位于 F 盘。
- RED 首跑在新增 revision 1/2 断言处失败，因为生产 fixture 尚无后续送达的 revision 2。原始输出 `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-01/red.log`，退出码 `1`。
- 首次补入 fixture 后，`-02/focused.log` 暴露测试预期遗漏了 adjustment 的输入 revision pin。按持久 transaction 的实际输出修正预期向量，没有改运行时代码。
- GREEN 单节点生产链路测试 `1 passed, 10 warnings`，退出码 `0`。原始日志 `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-03/focused.log`。
- 在被测组合 `78e1b5a1` 上以 `python -m pytest -v backend/tests/test_morale_production_websocket.py backend/tests/test_morale_read_as.py backend/tests/test_pool_checkpoint.py --basetemp <F盘目录>` 运行三个完整测试模块，共 `32 passed, 10 warnings`，退出码 `0`。最终提交后的精确 SHA 复跑日志 `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-08/focused.log`；提交前同样结果在 `...-04/focused.log`。

## 选择集比较

执行器为 `docs/verification/absorb-main-3bf3418e/compare_selection.py`，选择文件来自该冻结基线。每一组的原始摘要、执行参数、节点清单和逐项结果均保存在列出的 F 盘目录中。

| 选择集 | 结果 | 原始结果 |
|---|---:|---|
| M2-2 Morale read-as next batch | `selected=34 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-05/m2-2-read-as-next-batch.log` |
| M2-2 Presence read-as | `selected=29 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-05/m2-2-presence-read-as.log` |
| Frozen Ownership | `selected=24 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-06/ownership.log` |
| Frozen Modifier | `selected=12 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-06/modifier.log` |
| Frozen Equipment | `selected=87 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-06/equipment.log` |
| Frozen Inventory | `selected=56 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-06/inventory.log` |
| Frozen shared replay | `selected=990 problems=0 improvements=0` | `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-06/shared-replay.log` |

这些比较对应 B 分支组合和当前 A 代码基线。它们不形成 integration 复验或整项 U7 验收。

## 状态

- **分支已验证**：是，测试源码组合 `78e1b5a17ca9deb02c0966fb7259bf5127e452d2`，该组合位于 `origin/thread-b/read-as-a-current-20261209`。
- **已进入 integration 并复验**：未验证。本轮远端核验的 integration 为 `cd79102589670d64ac8d8b342dd91673c4d710e3`，不含本交付提交。
- **A 已基于该基线验收**：未核实。代码基线来自 A tip，但本轮运行者为 B。

下一步如需 A 侧确认，可在 clean checkout `78e1b5a17ca9deb02c0966fb7259bf5127e452d2` 复跑证据中三个模块。integration 状态只由合并执行者合入并在合并后的准确 SHA 上复验后更新。

推送前 P-1 扫描的原始输出记录在 `F:/paralls-verification/thread-b/read-as-production-checkpoint-tail-20261209-09/p1-scan.log`。
