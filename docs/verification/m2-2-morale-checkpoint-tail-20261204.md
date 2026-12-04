# M2-2 Morale 持久检查点与历史读取联测

## 版本与范围

| 项 | SHA |
|---|---|
| 本轮核验的远端 integration | `cd79102589670d64ac8d8b342dd91673c4d710e3` |
| A Morale reader 依赖闭包 tip | `5872b12b29d2c005e571fa4acaf9ccdf28c718f0` |
| B 本机 reader 源提交 | `e2e79a32b46fef5b5c1932be63a56ba4fec889c9` |
| A + B 隔离验证提交 | `844e72b13cc707d8d5462e12e812fa96921a1ca6` |

Organization 原资格 authority 与 EventSchema 已在共同基线。组织 ID 修复的独立交付为 `9761ce2f836c134dd838a60f94ba70a301b10d4b`，与依赖闭包中的 `6836bf64` 等价，择一取用。Pool 初始化时间底座可独立取 `9b7999289b4474f81d5802e134efd62f1803842a`。完整 Morale 依赖按 `git log --reverse cd791025..5872b12b` 核对。组织 ID、Pool 底座和完整依赖闭包都可脱离 A 工作分支的其他迁移提交。单独的 Pool 底座还需 Morale runtime、schema、包与共享 reader 基础才能执行本联测。

## 已验证

环境为 Python 3.12.2、SQLite 3.43.1，`PYTHONPATH=F:/codex-temp/a-morale-ct-20261204/backend`，`app.__file__=F:/codex-temp/a-morale-ct-20261204/backend/app/__init__.py`。从该隔离 worktree 根执行以下命令。TEMP、TMP、TMPDIR 和 basetemp 均在 F 盘。

```powershell
$python = 'D:/Temp/paralls-g0-py312/Scripts/python.exe'
$run = 'F:/pv/ta/morale-ct01'
& $python "$run/history-checkpoint-probe.py"
& $python -m pytest -q -p no:cacheprovider --basetemp "$run/pt" backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py "$run/test_morale_read_as.py"
```

- 定向结果 `72 passed, 2 warnings in 1.42s`，退出 0。包括 Pool 初始化时间的持久化和幂等匹配、非法时间拒绝、层级组织引用重开及格式错误拒绝。
- 探针退出 0，`prefix=11 tail=3 full=14`。检查点后真实写入死亡、Pool 调减和资格撤销。SQLite 重开加载检查点，状态、来源 revision vector、应用事件 ID、末序号和 hash 与全量回放相等，hash 为 `b49b4d0f1fc72e9e01e1fd2ab49448509dc2be7f3c3df8611c88327f9abba45b`。
- 重开历史读取在 tick 41 得到 100、来源 tick 5、revision 1；tick 42 与 49 得到 75、来源 tick 42、revision 2；授予前 tick 9、撤销生效的 tick 50 及对立阵营读均返回空。快照一致，`read_writes=0`。
- 原始输出、环境、退出码、夹具差异和复现脚本位于 `F:/pv/ta/morale-ct01/`。隔离夹具保留 B 的断言，将缺少的生产守城装配导入替换为真实 versioned pack 与等价 Resolver，差异见 `fixture.diff`。

## 仅静态与未覆盖

- B 的 `MoraleRefoldAuthority.projection_at` 经 `store.read_stream(fact_type)` 获取权威历史，`GameplayProjectionReplay` 独立验证持久缓存与尾放等价。本探针覆盖缓存重建和重开后的事件流读取。
- 生产 Gateway/session/authoritative clock、Presence 权威来源及时间合同、Harness all 与完整守城待验收。B 的 reader 交付与合并执行者的共同基线推进仍待完成。
- 组合提交本轮只跑定向。A 交付的冻结五组及两份登记选择集见 H-A-445/H-A-446；A 交付短路径全量是 3 failed、10532 passed、2 skipped、2 xfailed，退出 1，三项在精确 integration 基线复现，见 H-A-447。M2-2/U7 保持开放。
