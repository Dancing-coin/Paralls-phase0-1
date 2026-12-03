# M3-3 A-owned replay receipt current-tip recheck

日期：2026-12-04  
工作树 HEAD：`69a6f4f49e381f3a3428e4dc7d7f5fdceca8e468`  
本轮代码基线：`6a18f5ef982a92299cbdab52966d766c48611df5`（HEAD 之后仅文档提交）

## 已验证

使用 Python `3.12.2`、SQLite `3.43.1`。测试前 `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`，`app.__file__` 为 `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`。

定向命令：

```text
python -m pytest -q backend/tests/test_owner_runtime_base.py backend/tests/test_owner_commit_builder.py backend/tests/test_ownership_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_g1_ownership_replay.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_package_migration_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_inf4u_municipal_drought_assessment_certificate.py
```

原始结果：`144 passed, 2 warnings in 2.84s`，退出码 0。完整环境与日志在 `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261204-69a6f4f4-02/`。

AST 清点以下 A-owned runtime 的 `get_idempotency_record` / `get_by_idempotency` 调用：Credential、Ownership、LandRight、Holdings、Pool、package migration、Organization qualification、Morale refold。仅发现两个直接 lookup 函数，`OwnershipAuthorityService.grant_municipal_drought_assessment_certificate` 和 `MoraleRefoldAuthority.refold_after_casualty`；两者都在 duplicate 返回路径调用共享 `replay_duplicate`。AST 原始清单为上述目录的 `ast-inventory.txt`。其它 Owner 封装在自己的 `_duplicate` helper 内，该 helper 使用 `replay_duplicate`，由本次定向测试覆盖。

## 仅静态

本次 AST 扫描证明的是列出模块中调用点与共享 helper 的结构关系，不涵盖未列出的 runtime，也不单独证明所有输入组合。对两个 lookup 调用的上下文检查显示它们分别在 `ownership_runtime.py:1115` 与 `morale_refold_runtime.py:107` 读取；其返回分支经 `replay_duplicate` 完整校验。

## 未覆盖与状态

- 本次没有修改生产代码，也没有运行冻结比较器或全部登记选择集。
- 全量 backend 最近结果仍是 `5 failed, 11096 passed, 2 skipped, 2 xfailed, 227 warnings`，退出码 1，详见 `a-full-backend-current-tip-20261204-6a18f5ef.md`。
- Harness all、部署、生产 Gate 数值、实时 Unreal transport、完整 siege 未运行。
- M3-3 整体仍进行中。未归属及共同边界 runtime、跨域读取路径仍需各自合同与验证。
- 一次错误的初始命令引用了不存在的 `test_ownership_municipal_drought_assessment.py`，pytest 在收集前退出，未执行测试。修正为实际证书测试路径后的结果如上。原始失败命令输出保留在 `F:/paralls-verification/thread-a/m3-3-a-owned-replay-current-20261204-69a6f4f4-01/`。
