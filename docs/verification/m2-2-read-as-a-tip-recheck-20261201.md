# M2-2 read_as A 分支复验

日期 2026-12-01。被测 A 提交 `6f1c084b1dae53de240fa3e0c5e727cda5620ce5`。

## 运行证据

Python 3.12.2，SQLite 3.43.1。解释器为 `D:\Temp\paralls-g0-py312\Scripts\python.exe`。设置 `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，导入的 `app.__file__` 位于该目录的 `app\__init__.py`。临时文件与日志位于 `F:/paralls-verification/thread-b/a-tip-read-as-recheck-20261201-01/`。

| 检查 | 结果 | 原始输出 |
| --- | --- | --- |
| Information recipient-private | `selected=7 problems=0 improvements=0`，退出 0 | `information.log` |
| Morale/Presence reader unavailable 与 Information 回归 | `selected=5 problems=0 improvements=0`，退出 0 | `unavailable.log` |
| M6-5、Information runtime、Information checkpoint-tail replay 三文件定向 | `64 passed, 6 warnings in 2.59s`，退出 0 | `pytest.log` |

两组选集使用 A checkout 的 `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A checkout> --selection <manifest> --output <F drive output>`，清单分别为 `m2-2-information-recipient-read-contract.json` 和 `m2-2-read-as-next-batch.json`。批次目录的 `environment.json` 记录被测 SHA，`invocation.json` 和 `results.json` 保留调用及节点结果。

直接定向测试从 B worktree 根目录调用同一 Python，使用 `-B -m pytest -q -p no:cacheprovider --basetemp <F drive output>/pytest-temp`，传入 A checkout 中以下三个文件的绝对路径：

- `backend/tests/test_m6_5_siege_runtime.py`
- `backend/tests/test_siege_information_runtime.py`
- `backend/tests/test_information_replay_checkpoint.py`

## 覆盖范围

本轮复验覆盖 Information 两种 recipient-private FactType 的现有读取及持久回放，和 Morale/Presence reader unavailable 时的零写入边界。

- Morale 正向读取等待 R-B-001 的 Organization 权威历史 faction/role 资格流。按 `as_of_tick` 重建需要有效区间、资格状态、连续 revision、来源引用和可验证的持久 receipt。
- Presence 已有 Facility breach 到 passability 的生产路径。正向历史读取仍需要 Facility/Production 对 breach/impact 的有效时间、source revision 和 passability 输入作出约定，以及 Presence Owner 的主体资格合同。

M2-2/U7 保持阻塞。本轮验证未覆盖正向 Morale/Presence、资格 checkpoint + tail、冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 或完整 siege。
