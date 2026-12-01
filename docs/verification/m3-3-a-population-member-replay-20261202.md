# M3-3 A-owned Population member-ledger replay validation

日期：2026-12-02
验证代码基线：A branch `2e05d906f9e039f8356b41f003ac565af980fada`，包含本证据对应的未提交工作区改动。
环境：Python 3.12.2，SQLite 3.43.1，`app.__file__` 指向 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。

## 已验证

- 修正 `WorldContinuityRuntime._prior_member_operation` 的重复命令发现顺序。存在持久 idempotency record 时，调用共享 `replay_duplicate` 校验 receipt；receipt 缺失或事件向量损坏均拒绝重试。
- 新增两种 receipt 损坏回归。两者分别返回 `member_idempotency_receipt_missing` 与 `member_idempotency_receipt_invalid`，并断言拒绝操作没有增加 global sequence。
- 定向命令：

  ```text
  F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q backend/tests/test_population_member_ledger.py backend/tests/test_population_member_ledger_replay.py
  ```

- 定向结果：`43 passed, 2 warnings, exit 0`。原始输出：`F:\paralls-verification\thread-a\m3-3-population-member-replay-20261202-2e05d906-final\focused.log`。
- 环境核验原始输出：`F:\paralls-verification\thread-a\m3-3-population-member-replay-20261202-2e05d906-final\environment.log`。
- 冻结 `shared-replay` 选择集：`selected=990 problems=0 improvements=0`，exit 0。原始输出与分批日志：`F:\paralls-verification\thread-a\m3-3-population-member-replay-20261202-2e05d906-final\shared-replay\`；控制台汇总：`shared-replay-console.log`。

- P-1 final staged-additions scan: `patterns-scanned=5 credential-pattern-hits=0` across 103 added lines. The scan covered the staged code, tests, and evidence before the commit; the later documentation-only correction was rescanned with `patterns-scanned=5 credential-pattern-hits=0` across 5 added lines, raw output `p1-scan-followup.log`. Raw output: `F:/paralls-verification/thread-a/m3-3-population-member-replay-20261202-2e05d906-final/p1-scan.log`.

## 静态证据

- `_prior_member_operation` 是该成员账本 runtime 的重复命令校验入口，被 `register_member_ledger`、`register_member_reentry`、`confirm_member_result`、`consume_member_result` 和 `prepare_member_handoff` 调用。
- 相关读取/提交事实由 `GameplayEventStore.get_idempotency_record`、`get_by_idempotency` 与共享 `replay_duplicate` 提供。本次没有改动存储核心、事件 schema 或 Owner 分类。
- 先查询 idempotency record 可在 receipt 索引损坏/缺失时触发共享完整性拒绝。若没有 record 但仍找到索引 receipt，保留后续成员账本 cohort/world scope 检查路径。

## 未覆盖

- 本文件没有宣称 M3-3 或 Architecture v2 完成。
- 未运行全量 backend、Harness all、生产 Gate 数值、部署、实时 Unreal transport 或完整 siege。
- 冻结比较器证明此工作区的 990 节点 shared-replay 结果与冻结基线没有差异。新增的两条回归不属于冻结基线选择集，因此由上述定向测试覆盖。
- 未运行 ownership、modifier、equipment、inventory 其余四组选集；未运行全量 backend、Harness all、生产 Gate 数值、部署、实时 Unreal transport 或完整 siege。
