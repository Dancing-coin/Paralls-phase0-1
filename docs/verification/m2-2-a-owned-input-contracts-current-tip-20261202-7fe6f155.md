# M2-2 A-owned authoritative input contracts current-tip verification

日期：2026-12-02  
A 分支：`thread-a/ownership-bond-followup-20261121`  
提交：`7fe6f15506ee1c0f6eeb7d5bd7b65536c5dcb903`  

## 已验证

- Python `3.12.2`：`F:\codex-temp\thread-a-python312\Scripts\python.exe`
- `app.__file__`：`F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite：`3.43.1`
- 定向命令：

  ```text
  $env:PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend
  python -m pytest -q --disable-warnings --basetemp=F:\paralls-verification\thread-a\m2-2-a-tip-7fe6-20261202\pytest-temp \
    backend/tests/test_organization_qualification_runtime.py \
    backend/tests/test_facility_integrity_runtime.py \
    backend/tests/test_facility_gate_layered_runtime.py \
    backend/tests/test_siege_physical_input_runtime.py \
    backend/tests/test_place_passability_runtime.py \
    backend/tests/test_m6_5_siege_runtime.py \
    backend/tests/test_world_replay_checkpoint_application.py
  ```

- 原始输出：`156 passed, 6 warnings in 34.74s`，退出码 0。
- 原始输出目录：`F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-20261202/`。

本次覆盖的 A-owned 输入合同如下。

| 输入 | 权威事实流 | 历史字段 | 失败行为 |
|---|---|---|---|
| Organization qualification | `gameplay:organization:{organization_ref}:qualification:{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}` | `recorded_at_tick`, 半开有效区间、`source_revision`, `event_time`, receipt | 缺失、损坏、超前 `as_of_tick` 和显式 `unknown` 返回 `unknown` |
| Facility/Production impact | Facility integrity/layer streams and signed physical input receipts | `event_time`, source event ids and revision vectors | 来源缺失、Owner/schema 不符或 revision 冲突时拒绝且零写入 |
| Presence assessment | `gameplay.presence.assessment_input_received@2` and Place passability stream | source event ids, source/read revision vectors, assessment event time | 缺评估、来源过期或 receipt 损坏时拒绝且零写入 |

Organization 的读取入口是 `qualification_at(..., as_of_tick, authoritative_tick)`。调用方必须绑定服务端 authoritative clock。主体 `GameplayReadAs` 不得使用请求方自报的 tick，也不得把当前 membership、`global_sequence` 或 roster 当作历史资格。

## 仅静态

`rg` 证据保存在 `F:/paralls-verification/thread-a/m2-2-a-tip-7fe6-rg.log`。当前生产树确认：

- `OrganizationQualificationAuthority.record` 和 `qualification_at` 位于 `backend/app/gameplay/organization_qualification_runtime.py`。
- `gameplay.organization.membership_qualification_recorded@1` 由 `organization_qualification_event_schema.py` 声明并由 EventSchema registry 注册。
- Facility、签名物理输入和 Presence 入口由 `m6_5_siege_runtime.py`、`siege_physical_input_runtime.py` 和 `place_passability_runtime.py` 接线。
- `GameplayReadAs` 目前只有 Information 生产读取接线和统一 `read_as_qualification_unavailable` 错误入口。未发现 Morale/Presence 主体正向 reader 调用 `qualification_at`。

## B 仍需交付

- Morale/Presence 的正向 `GameplayReadAs` reader、session binding 和 selector 判断。
- 跨角色、跨阵营、历史 `as_of_tick`、过期或撤销资格的主体读取测试。
- durable reopen 后的主体读取，以及 checkpoint + tail 的资格和来源 revision-vector 重建。
- reader 选择集和完整 U7 验证。

这些项目属于 B-owned reader 接线。A 不伪造调用方，也不补生产 Gate 参数。

## 未覆盖

本次未运行全量 backend、Harness all、冻结五组选集、生产 Gate、部署、实时 Unreal transport 或完整 siege。该证据只证明 A-owned 输入合同在当前 tip 可用，不代表 M2-2/U7、M3-3 或 Architecture v2 完成。

## 最小交付向量

1. Organization grant `[10,30)`，`as_of_tick` 为 10/29/30，结果分别 `allowed/allowed/denied`。
2. grant 后 revoke，历史 tick 仍可读，撤销 tick 起返回 `denied`。
3. 不同 subject、organization、role/faction selector 不能共享资格流。
4. `as_of_tick > authoritative_tick`、缺流、断 revision、损坏 receipt 返回 `unknown`。
5. Facility source revision 过期时 Presence 提交返回 source-stale 错误且所有 stream head 不变。
6. 没有独立 Presence assessment 时，Facility breach 不增长 Place passability stream。
7. durable close/reopen 和 checkpoint + tail 必须保留 source stream/revision vector 与 receipt 语义。
