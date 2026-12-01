# M3-3 A-owned replay current-tip audit

日期：2026-12-02  
提交前工作区基线：`688ded9024f055ac2dcc6738a88524c5239dbe48`  
范围：仅审计线程 A 归属文件，不修改 `integration`、`main`、共同边界或未归属文件。

## 已验证

环境检查使用：

```text
F:\codex-temp\thread-a-python312\Scripts\python.exe -c "import sys,sqlite3,app; print(sys.version); print(sqlite3.sqlite_version); print(app.__file__)"
```

原始环境输出：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261202-688ded90/environment.log`。

```text
3.12.2
3.43.1
F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py
```

定向命令：

```text
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m3-3-a-owned-replay-current-20261202-688ded90\pytest-temp backend/tests/test_owner_runtime_base.py backend/tests/test_ownership_runtime.py backend/tests/test_inf4u_municipal_drought_assessment_certificate.py backend/tests/test_credential_runtime.py backend/tests/test_credential_reference_chain.py backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py
```

原始输出：`F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261202-688ded90/focused.log`。

```text
64 passed, 2 warnings in 1.56s
exit_code=0
```

覆盖了共享 `replay_duplicate`、OwnerCommitBuilder 依赖的回执校验、Ownership/Bond 生命周期、政府证书专用 Ownership 分支、Credential、引用链、Pool/Morale 重复命令，以及损坏回执的零写入拒绝。政府证书分支已有完整事件向量损坏测试，损坏 `committed_event_ids` 返回 `ownership_replay_event_count_mismatch`，不会追加交易或事件。

## 静态候选归属

候选扫描原始输出：`F:/paralls-verification/thread-a/m3-3-candidate-scan-20261202.log`。

| 候选路径 | 归属判断 | 处理 |
|---|---|---|
| `backend/app/gameplay/owner_runtime_base.py` | A 独占 | 已由定向测试覆盖共享回放校验，未发现生产绕过 |
| `backend/app/gameplay/ownership_runtime.py` | A 独占 | `get_idempotency_record` 仅作发现，随后重建批次并调用 `replay_duplicate` |
| `backend/app/gameplay/credential_runtime.py`、`credential_reference_chain.py`、`land_right_runtime.py`、Adventure 链路 | A 独占或 A 暂视跨域 | 已有独立 Credential/LandRight 审计，本轮用定向测试复验 |
| `backend/app/gameplay/pool_runtime.py`、`morale_refold_runtime.py` | A 现有迁移路径 | 重试与损坏回执测试通过，M1-5 scheduler 合同仍阻塞 |
| `backend/app/world_runtime/obligations.py`、`batch_settlement.py`、`temporal_migration.py` | 未在 BOUNDARIES 声明为 A 独占 | 仅发现候选，未修改。需要归属和合同后再审计或实现 |
| `backend/app/gameplay/ability_runtime.py`、`construction_production_runtime.py` | 未在 BOUNDARIES 声明为 A 独占或属于其他域 | 未修改，避免越界 |
| `event_store.py`、`models.py`、`economy_runtime.py`、`inventory_runtime.py` | 共同禁区 | 未修改 |

`rg` 结果中直接出现 `get_by_idempotency` 的 A-owned 调用均是回放发现或共享 helper 内部调用。未发现新的直接信任持久回执并继续写入的 A-owned 路径。

## 未覆盖与阻塞

- 本轮没有修改生产代码，因此没有新增事件、Owner 或持久字段。
- M3-3 整体仍进行中。B-owned、共同边界和未归属 runtime 未纳入本单元结论。
- M2-2/U7 仍等待 B 的正向 Morale/Presence `GameplayReadAs`、selector、session binding、authoritative clock 和 checkpoint + tail reader。
- M1-5 Process、tick namespace、scheduler ownership、durable process instance/replay 和 Pool settlement 合同仍未提供。
- 未运行冻结 comparator、全量 backend、Harness all、生产 Gate 数值、部署、实时 Unreal transport 或完整 siege。

## 结论等级

- A-owned replay current-tip 定向复核：**已验证**。
- A-owned 候选归属过滤：**仅静态**，依赖 BOUNDARIES 文字归属。
- 未归属 world-runtime 候选：**需要负责人决定**，本轮不自行实现。
- M3-3 与 Architecture v2：**未完成**。
