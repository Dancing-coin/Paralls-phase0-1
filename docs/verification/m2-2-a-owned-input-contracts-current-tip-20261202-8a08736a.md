# M2-2 A-owned input contracts current-tip recheck

日期：2026-12-02  
A 分支：`thread-a/ownership-bond-followup-20261121`  
提交：`8a08736aa2193f33d35e3a4ca00ef83426e7a7db`

## 已验证

- Python `3.12.2`：`F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`
- SQLite `3.43.1`
- `app.__file__`：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- 定向测试覆盖 Organization qualification、Facility integrity/layered state、signed physical input、Place passability、M6-5 assembly 和 checkpoint replay。
- 原始输出：`156 passed, 6 warnings in 31.53s`，退出码 0。
- 原始输出目录：`F:/paralls-verification/thread-a/m2-2-a-tip-8a08736a-20261202/`。

本次复验确认 A 已交付的 Organization 历史资格流和 Facility/Production → Presence 来源合同在当前 tip 仍可消费。`qualification_at` 要求服务端 `authoritative_tick`，缺失、损坏、超前或不确定的历史资格保持 `unknown`。Presence 输入保留来源事件、event time 和 source/read revision vector，缺来源或过期来源拒绝且零写入。

## B 仍需交付

当前 `origin/thread-b/m2-2-morale-read-20261129` 为 `8e83b7c63a135cf274e00d0220a9f05a802b39ed`。该 tip 只修改协调文档，`git show ... -- backend/app backend/tests` 无运行时代码差异。B 仍需实现和验证：

- Morale/Presence 正向 `GameplayReadAs` reader、session binding、selector 和服务端 authoritative clock 接线；
- 跨角色、跨阵营、历史 `as_of_tick`、撤销/过期/unknown 资格的 fail-closed 结果；
- durable reopen 与 checkpoint + tail 的资格和来源 revision-vector 重建；
- U7 reader 选择集及其冻结回归。

## 仅静态

限定 `rg` 输出在 `F:/paralls-verification/thread-a/m2-2-a-tip-8a08736a-20261202/rg.log`。当前生产树只有 `m6_5_siege_runtime.py:583` 以 Information authority 构造 `GameplayReadAs`，`read_as.py:17` 的 reader map 仍只登记 Information，`organization_qualification_runtime.py:111` 的 `qualification_at` 没有生产主体 reader 调用方。A 未猜测生产 Gate 参数，也未伪造 B-owned reader。

`F:/paralls-verification/thread-a/m2-2-a-tip-8a08736a-20261202/code-diff-since-7fe6.log` 记录了从上次 A-owned 输入复验 tip 到当前 tip 的 `backend/` 与 `packs/` 差异为空，故本轮是当前 tip 复验，不是切片新增行为。

## 未覆盖

未运行全量 backend、Harness all、冻结五组选集、生产 Gate、部署、实时 Unreal transport 或完整 siege。本证据只确认 A-owned 输入合同，不表示 Morale/Presence、M2-2/U7 或 Architecture v2 完成。
