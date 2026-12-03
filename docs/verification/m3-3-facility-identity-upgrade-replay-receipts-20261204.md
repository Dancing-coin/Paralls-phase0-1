# M3-3 facility identity upgrade replay receipt validation

日期：2026-12-04
代码提交：`18296cdcd5632d088e5d8abcfd50efb7ce05e2bc`

## 缺陷与修复

`ConstructionProductionAuthority.settle_facility_identity_upgrade` 原来只从重复提交结果中查找一个事件并验证部分 payload、causation 和 correlation，未验证持久事务和完整回执向量。TDD RED 在持久结果中伪造 `resulting_stream_revisions` 后，原实现仍返回 `committed=True`。修复通过共享 `replay_duplicate` 核对幂等记录、事务、事件向量和回执，再执行既有事件内容检查。损坏回执使用原有 `idempotency_key_reused` 错误，正常提交、持久事件结构和正常重复提交语义保持不变。

RED 原始结果：`F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-red-20261204-02/red.log`。此前首次测试因错误地读取 intent 上不存在的 `idempotency_key` 而未复现，该次输出保留于 `.../m3-3-facility-identity-upgrade-red-20261204-01/red.log`，不作为 RED 证据。

## 精确提交验证

环境输出 `F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-20261204-02/environment.log`：Python `3.12.2`，SQLite `3.43.1`，`app.__file__` 为 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`。`PYTHONPATH` 指向 A 工作树的 `backend`。

定向命令：

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_facility_identity_upgrade_family.py
```

原始结果：`9 passed, 2 warnings in 0.28s`，退出码 0。日志：`F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-20261204-02/focused.log`。

比较器 `docs/verification/absorb-main-3bf3418e/compare_selection.py` 在提交 `18296cdcd5632d088e5d8abcfd50efb7ce05e2bc` 上依次返回：

| 选择集 | selected | problems | improvements |
|---|---:|---:|---:|
| `m3-3-facility-identity-upgrade-replay.json` | 3 | 0 | 0 |
| `ownership.json` | 24 | 0 | 0 |
| `modifier.json` | 12 | 0 | 0 |
| `equipment.json` | 87 | 0 | 0 |
| `inventory.json` | 56 | 0 | 0 |
| `shared-replay.json` | 990 | 0 | 0 |

所有比较原始输出在 `F:/paralls-verification/thread-a/m3-3-facility-identity-upgrade-20261204-02/`。

## 回退与未覆盖

代码和回归测试可用 `git revert 18296cdcd5632d088e5d8abcfd50efb7ce05e2bc` 独立回退。该提交未改事件类型、payload、存储核心或共同禁区。

本单元未运行全量 backend、所有登记选择集、Harness all、其它损坏回执字段或 durable reopen。最新已记录全量 backend 在较早代码 tip 失败，见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。该修复只关闭一个 M3-3 重试分支，M3-3 整体仍进行中。

## 2026-12-04 persisted event payload follow-up

Code/test commit `1786e7b90bf96b61732b2e95d37eb71b4a0aaa71` extends duplicate validation to compare the full persisted `facility_transformed` payload against the admitted package binding, source acquisition, requested revisions, and target transition. It also checks the event stream, revision, and project visibility. The persisted event schema and normal commit behavior are unchanged.

TDD RED changed `active_patch_set_revision` consistently in the stored event and transaction while leaving the idempotency receipt intact. The previous implementation returned `duplicate_replayed`; the repaired path returns `idempotency_key_reused` and leaves the store snapshot unchanged. The regression is registered in `selection/m3-3-facility-identity-upgrade-replay.json`.

Exact-commit detached verification used `F:/codex-temp/a-identity-upgrade-payload-verify-1786e7b9` with Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under that worktree. Four focused files returned `52 passed, 2 warnings`. The dedicated selection returned `4/0/0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements. Raw output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-payload-exact-1786e7b9-20261204-01/`.

P-1 scanned five credential-pattern families across the code and test additions and found zero hits. Raw output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-payload-p1-code-20261204-01/p1-scan.log`.
P-1 separately scanned five credential-pattern families across staged evidence, selection, and coordination additions and found zero hits. Raw output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-payload-p1-docs-20261204-01/p1-scan.log`.

The exact-code follow-up did not run durable reopen, all registered selections, full backend, or Harness all. This closes only the identity-upgrade persisted payload replay branch; M3-3 and Architecture v2 remain incomplete. `integration` and `main` were not modified. Revert this follow-up with `git revert 1786e7b90bf96b61732b2e95d37eb71b4a0aaa71`.
