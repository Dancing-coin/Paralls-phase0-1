# M3-3 A-owned Credential/LandRight replay audit

日期：2026-12-02  
分支：`thread-a/ownership-bond-followup-20261121`  
审计基线：`30454b1799da77c393e49c680565dbd0c42a6f97`

## 已验证

- 环境：Python 3.12.2，SQLite 3.43.1，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。
- 命令：`F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q backend/tests/test_credential_replay_integrity.py backend/tests/test_credential_reference_v2_retry.py backend/tests/test_adventure_basic_scenario4.py backend/tests/test_adventure_basic_closure_evidence.py`
- 原始输出：`F:\paralls-verification\thread-a\m3-3-a-credential-landright-replay-20261202-30454b17\focused.log`
- 结果：`42 passed, 2 warnings, exit 0`。
- Credential 覆盖 issue、revoke、supersede 的正常重试、缺失事件、事务/回执字段损坏、事件顺序、事件计数、sequence 和 resulting stream revisions。所有损坏回放均在追加前拒绝，快照保持不变。
- LandRight 覆盖正常重复 transfer、revision 变更拒绝、缺失 receipt、stale commit，以及 Adventure closure 的完整重放和 checkpoint + tail facade 一致性。

## 静态检查

- `credential_runtime.py:347,416,453` 的三个命令入口均先调用 `_duplicate`，并在 `credential_runtime.py:602` 进入共享 `replay_duplicate`。v2 principal 的旧 v1 event-type fallback 位于 `credential_runtime.py:590-600`。
- `land_right_runtime.py:114` 的 transfer 入口调用 `_duplicate`，`land_right_runtime.py:282` 进入共享 `replay_duplicate`。
- `adventure_basic_reference.py`、`adventure_basic_closure.py` 只消费上述提交结果或投影事件，没有独立的持久写入重放实现。
- 本轮没有修改生产代码，原因是现有 A-owned 路径已接入共享完整回执校验。

## 未覆盖与边界

- 这不是完整 M3-3，也不证明 B-owned、共同边界、未归属 runtime、生产 Gate、全量 backend、Harness all、部署、实时 Unreal transport 或完整 siege。
- 未执行冻结选择集比较，本轮是 A-owned 定向审计。
- `integration`、`main` 未修改。工作区已有未跟踪 `Godot/` 与 `backend/0`，未触碰、未暂存。

## 结论等级

- Credential replay audit：已验证（定向测试 + 静态调用链）。
- LandRight/Adventure replay audit：已验证（定向测试 + 静态调用链）。
- M3-3 整体：进行中。
