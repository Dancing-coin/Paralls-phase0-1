# M3-3 A-owned replay candidate audit at current tip

日期：2026-12-02  
提交：`7fe6f15506ee1c0f6eeb7d5bd7b65536c5dcb903`

## 审计范围

按 `rg` 搜索 A-owned 的 Organization、Ownership/Bond、Credential/LandRight、Facility/Presence 和 signed physical input 路径中的 `get_by_idempotency`、`get_idempotency_record` 与 `qualification_at`。原始候选输出保存在 `F:/paralls-verification/thread-a/m3-3-a-direct-replay-candidates-20261202.log`。

## 结论

本 tip 未发现新的 A-owned 直接重复读取绕过 `replay_duplicate` 的生产缺陷。

| 候选 | 结论 |
|---|---|
| `ownership_runtime.py:1115` | 先作幂等键冲突发现，随后对存在的记录构造批次并调用 `replay_duplicate`，不直接信任结果 |
| `place_passability_runtime.py:82,249` | 先发现记录，随后校验事件类型、stream、causation、payload 和 receipt，损坏时拒绝且零写入 |
| `siege_physical_input_runtime.py:224,231,238` | 仅通过 `_receipt_event` 从已验证结果中取事件，写入重试由 `_record` 调用 `replay_duplicate` |
| `siege_physical_input_runtime.py:268,369` | Facility 与 impact 来源均调用 `replay_duplicate` 校验事务、事件向量、command 和 revision |
| `credential_reference_chain.py:149` | 仅检查历史 Owner principal 的 receipt 是否存在，实际 Owner 重放由 `credential_runtime` 的共享 helper 完成 |
| `organization_qualification_runtime.py` | 历史读取调用 `_history`，逐事件验证 schema、stream revision、source revision、前驱、事务和 receipt |

共同边界 `event_store.py`、`models.py`、`economy_runtime.py`、`inventory_runtime.py` 未修改。`civilization_capability_runtime.py`、`economy_random_command_service.py` 等非 A-owned 候选未越界处理。

## 验证

与本 tip 输入合同复验共用的定向运行覆盖了 Organization qualification、Facility/Presence、signed physical input、Place、M6-5 和 checkpoint replay，结果为 `156 passed, 6 warnings`。原始输出为 `F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-20261202/`。

## 未覆盖

本审计不表示 M3-3 完成。全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport、完整 siege，以及 B-owned、共同边界和未分配路径仍未验证。
