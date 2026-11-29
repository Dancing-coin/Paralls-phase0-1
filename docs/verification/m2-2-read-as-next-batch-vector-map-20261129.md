# M2-2 `read_as` 下一批向量映射证据（2026-11-29）

## 基线与命令

- Worktree：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch：`thread-a/ownership-bond-followup-20261121`
- HEAD：`ce26e049a63bc398e3d0876b775703e0a6c108ee`
- Python：`D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe`，3.12.2
- SQLite：3.43.1
- `app.__file__`：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- 原始输出：`F:\\paralls-verification\\thread-a\\m2-2-read-as-next-batch-contract-map-20261129-01\\`

执行命令：

```text
$env:PYTHONPATH='F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend'
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q backend/tests/test_morale_refold_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_siege_information_runtime.py backend/tests/test_websocket_connection_context.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py
```

原始结果：`100 passed, 6 warnings`，退出码 `0`。该结果验证底层 Morale/Pool、Information 和 Facility/Presence 输入测试，不能替代 Morale/Presence 的主体 `GameplayReadAs` 验证。

## 合同向量映射

| 向量 | 当前实际节点 | 证据等级 | 结论 |
|---|---|---|---|
| M2-2-M1 | `test_morale_refold_runtime.py::test_first_valid_casualty_initializes_and_refolds_morale_from_the_configured_baseline`；`test_morale_refold_runtime.py::test_morale_refold_uses_historical_roster_and_life_states_at_death` | 仅底层机制 | 证明 Pool Morale 生产输入与 100 基线，不证明 `read_as` 或主体资格 |
| M2-2-M2 | `test_morale_refold_runtime.py::test_morale_refold_uses_historical_roster_and_life_states_at_death` | 仅底层机制 | 证明 death event 的 refold 输入和 event-time 传播，不证明 `as_of_tick` reader |
| M2-2-M3 | 无实际节点 | 未覆盖 | 缺 Organization temporal qualification，不能实现或验证 |
| M2-2-M4 | 无实际节点 | 未覆盖 | 缺 `effective_from_tick` 资格事件 |
| M2-2-M5 | 无实际节点 | 未覆盖 | 缺 `effective_to_tick`/revoked 资格事件 |
| M2-2-M6 | `test_morale_refold_runtime.py::test_morale_pool_rebuild_digest_matches_after_durable_reopen_without_checkpoint` | 仅底层机制 | 证明 Morale Pool durable reopen digest，未证明 `read_as` checkpoint + tail |
| M2-2-M7 | 无实际节点 | 未覆盖 | 没有跨 faction 主体 reader |
| M2-2-M8 | `test_morale_refold_runtime.py::test_morale_duplicate_rejects_incomplete_committed_event_receipt`；`test_pool_runtime.py::test_pool_duplicate_rejects_unresolvable_committed_event_id_without_writes` | 仅底层机制 | 证明写入 receipt 拒绝和零写入，不证明主体读取 replay mismatch |
| M2-2-P1 | 无实际节点 | 阻塞 | Presence FactType 没有已登记的权威 breach reader，不能伪造测试输入 |
| M2-2-I1 | `test_siege_information_runtime.py::test_gameplay_read_as_projects_registered_information_fact_types`；`test_siege_information_runtime.py::test_information_report_read_is_recipient_private_and_respects_delivery_window`；`test_websocket_connection_context.py::test_information_report_read_uses_bound_actor_scope_and_authoritative_world_clock` | 已验证 | Information recipient-private `GameplayReadAs`、session binding 和 authoritative clock 已覆盖 |
| M2-2-I2 | `test_siege_information_runtime.py::test_information_knowledge_read_requires_committed_private_chain_and_as_of_time`；`test_siege_information_runtime.py::test_information_knowledge_read_rejects_delivery_transaction_event_mismatch` | 已验证 | Information knowledge durable chain 和 `as_of_tick` 已覆盖 |

## 选择集建议

现有选择集仍保持原状：`m2-2-morale-event-time.json` 2 节点、`m2-2-facility-presence-event-time.json` 2 节点、`m2-2-information-read-as.json` 3 节点。它们分别证明底层 event-time、输入 receipt 和 Information reader。当前不新增虚构的 `m2-2-read-as-next-batch.json`，因为 M2-2-M3 至 M2-2-M8、M2-2-P1 没有可运行的主体 reader 节点。

B 可在 Organization temporal qualification 交付后，将 M2-2-M3 至 M2-2-M8 逐一实现为独立测试，并登记新选择集。Presence 需要先完成 Facility/Production breach 来源、source revision、effective tick 和 Owner 合同，再登记 P1。

## 静态读取方与缺口

- `backend/app/gameplay/read_as.py:17,46,53`：当前 `_INFORMATION_READS` 只有两个 Information FactType，未接入 Morale/Presence。
- `backend/app/gameplay/morale_refold_runtime.py:94,131`：Morale casualty refold 只消费 death event、global-sequence roster 和 LifeState。
- `backend/app/gameplay/organization_government_social_platform_runtime.py:115,157`：现有 delegation stream 只支持 global-sequence roster，缺少 `event_time`/`effective_from_tick`。
- `backend/app/gameplay/m6_5_siege_runtime.py:583`：runtime assembly 只注入 Information authority。
- `backend/app/main.py:358,5550-5637`：session binding、authoritative clock 和两个 Information transport 读取入口已接线。
- `backend/app/gameplay/place_event_schema.py:10-31` 与 Facility/Presence 测试：存在 Place schema 与输入 receipt，但没有可作为生产 `read_as` 来源的 breach qualification stream。

## 需要的输入

1. Organization 域提供 `membership_qualification_recorded@1` 或等价权威事件，含 `effective_from_tick`、`effective_to_tick`、qualification state、source revision、连续 stream revision 和 durable receipt。
2. Facility/Production 域提供已登记的 breach/impact FactType、Owner、source stream、source revision、effective tick 和生产 Gate 合同。
3. B 在输入到位后实现 Morale reader dispatch、资格判定、M3-M8 测试与选择集。A 当前不新增 runtime，避免把 global-sequence roster 或测试事件升级为历史资格/生产来源。

## 未声明

本证据不声明 M2-2、U7、Architecture v2 或全量回归完成，也不声明生产 Gate 已配置。`integration`、`main`、B 分支、外部文档仓库和用户已有 `Godot/` 未修改。
