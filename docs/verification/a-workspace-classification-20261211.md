# A and documentation repository workspace classification

Date: 2026-12-11

## Snapshot

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`; branch `thread-a/ownership-bond-followup-20261121`; HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; upstream `8db04b050e647b19bd8dba01fd75ff3398ec6a21`; upstream is 8 commits ahead of A. `origin/integration` is `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- A status snapshot before this report: 263 expanded paths, all unstaged or untracked, with zero staged paths. This report itself is excluded from that count.
- Formal docs repository: `D:\Users\User\Documents\Unreal Projects\Paralls-docs`; branch `main`; HEAD `527c0dfb770aa9a6ecf73567eac1af688aa277b2`; `origin/main` `c6ecb0943641f08417e7fa5169fe3e10632dd23d`; local branch is 20 commits ahead. Snapshot contains 21 expanded paths.
- No refs were changed. No file was moved, deleted, reset, staged, committed, pushed, or merged.

## Classification rules

- **Complete candidate** means its recorded verification is a candidate for a separately reviewable unit. This inventory does not stage or assert an approved commit boundary.
- **Incomplete unit** means implementation or contract is still mixed with other work and must be preserved for continuation.
- **Identifiable verification artifact** means a report, selection, or log whose purpose is apparent from its path and contents/metadata. It remains evidence, not production code.
- **Historical test output** means pytest-generated database/recovery data named for an earlier run. It was not generated in this turn. It is retained pending activity and ownership review.
- **Unverified origin/use** is preserved untouched until its owner and purpose are established.

## A worktree paths

| Status | Path | Classification | Basis and handling |
|---|---|---|---|
| ` M` | `backend/app/gameplay/contract_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/credential_reference_chain.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/credential_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/event_schema_registry.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/event_store.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/facility_gate_event_schema.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/facility_gate_layered_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/fact_type_registry.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/information_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/land_right_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/life_state_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/m6_5_siege_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/organization_qualification_event_schema.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/organization_qualification_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/ownership_bond_temporal_consumer.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/ownership_event_schema.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/ownership_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/package_migration_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/read_as.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/reference_data_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/gameplay/rule_pack_validator.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/app/main.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| ` M` | `backend/tests/test_adventure_basic_closure_evidence.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_authority_graph_projection.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_checkpoint.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_fact_type_registry.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_reference_chain.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_reference_rebuild.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_credential_v2_land_right_revision_vector.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_facility_gate_layered_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_gameplay_event_schema_registry.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_holdings_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_inf2ae_facility_commissioning_review_contract.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_inf2ag_public_workshop_service_contract.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_inf2al_public_milling_session.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_inf3s_government_drought_assessment_contract.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_inf3t_municipal_drought_assessment_fulfillment.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_infra_reference_data_license_admission.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_life_state_case_death_caller.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_m6_5_siege_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_morale_production_websocket.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_morale_read_as.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_morale_websocket_read.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_organization_qualification_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_owner_declaration_registry.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_ownership_bond_lifecycle.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_ownership_checkpoint.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_place_passability_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_population_activation_presence_service.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_presence_production_websocket.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_rule_pack_validator.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `backend/tests/test_websocket_connection_context.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| ` M` | `docs/v2-coordination/PROTOCOL.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| ` M` | `docs/v2-coordination/board.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| ` M` | `docs/v2-coordination/daily/2026-12-08-thread-a.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| ` M` | `docs/v2-coordination/handoff.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| ` M` | `docs/verification/m3-2-store-read-snapshot-20261122.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| ` M` | `docs/verification/m5-3-current-tip-20261129.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| ` M` | `docs/verification/selection/m1-2-holdings.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| ` M` | `docs/verification/selection/m2-2-organization-qualification.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| ` M` | `scripts/verification/check_docs.py` | 文档验证工具候选 | docs checker 及其测试。可能形成独立工具修正单元，仍需核对完整 diff 和当前 docs profile。保留。 |
| ` M` | `scripts/verification/tests/test_docs_checks.py` | 文档验证工具候选 | docs checker 及其测试。可能形成独立工具修正单元，仍需核对完整 diff 和当前 docs profile。保留。 |
| `??` | `"Godot/app_userdata/Paralls phase0 demo/logs/godot.log"` | 来源或用途未核实 | 保留原样，待确认归属。 |
| `??` | `backend/0` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `backend/app/gameplay/information_resolver_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| `??` | `backend/app/gameplay/machine_event_schema.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| `??` | `backend/app/gameplay/machine_runtime.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| `??` | `backend/app/gameplay/reference_data_event_schema.py` | 未完成或未拆分的实现单元 | A 的 runtime、registry、schema、Gateway/reader 等源文件；跨域变化仍处于混合未提交工作区，须结合对应测试和依赖继续核对。保留。 |
| `??` | `backend/paralls-verificationthread-am1-5-process-core-final-20261202-73fd8c2apytest-temp/test_ecology_temporal_particip0/ecology-temporal.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-am1-5-process-core-final-20261202-73fd8c2apytest-temp/test_ecology_temporal_participcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-am1-5-process-core-final-20261202-73fd8c2apytest-temp/test_time_migration_receipt_su0/status-migration.sqlite` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-am1-5-process-core-final-20261202-73fd8c2apytest-temp/test_time_migration_receipt_sucurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_production_spawn0/graph.sqlite3` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_production_spawn0/graph.sqlite3.gameplay.json` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_production_spawn0/graph.sqlite3.runtime.lock` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_production_spawncurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_read_as_reopens_0/presence.sqlite` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/paralls-verificationthread-apresence-production-committed-4fe19acb-20261207-01pytest-m2-2-presence-read-as/test_presence_read_as_reopens_current` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `backend/tests/test_holdings_durable_reopen.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `backend/tests/test_life_state_rule_pack.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `backend/tests/test_machine_runtime.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `backend/tests/test_ownership_bond_fact_type_stream.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `backend/tests/test_ownership_bond_read_as.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `backend/tests/test_reference_data_pack.py` | 实现单元的回归测试 | 路径为 A backend 测试。与当前 runtime/Pack 变更关联，单文件不能据此认定为独立交付。保留并按单元验证。 |
| `??` | `docs/superpowers/plans/2026-12-08-ownership-native-subdomain.md` | 设计/计划单元 | Ownership native subdomain 的提案与设计文件。保留，审批/实施状态以文档本身为准。 |
| `??` | `docs/superpowers/specs/2026-12-08-ownership-native-subdomain-design.md` | 设计/计划单元 | Ownership native subdomain 的提案与设计文件。保留，审批/实施状态以文档本身为准。 |
| `??` | `docs/v2-coordination/daily/2026-12-09-thread-a.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| `??` | `docs/v2-coordination/daily/2026-12-10-thread-a.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| `??` | `docs/v2-coordination/daily/2026-12-11-thread-a.md` | 活动治理与账本文档 | A 主线程治理协议、唯一活动账本、handoff 或 daily。用户已明确要求保留治理改动。仅追加更新，不回退。 |
| `??` | `docs/verification/a-b-baseline-acceptance-reconciliation-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-b-baseline-acceptance-reconciliation-20261209.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-current-full-backend-temp-path-attribution-20261209.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-generic-machine-durable-writer-contract-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-goal2-full-current-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-holdings-inventory-first-slice-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-information-owner-closure-audit-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-information-owner-composed-pack-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-information-resolver-invariant-contract-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-lifestate-stewarded-machine-worktree-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-machine-durable-writer-current-a-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-machine-first-domain-candidate-audit-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-machine-replay-full-backend-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-additive-registry-cutover-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-canonical-cutover-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-checkpoint-contract-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-cutover-contract-followup-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-facttype-closure-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-organization-qualification-outbox-full-backend-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-owner-declaration-pack-coverage-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-owner-event-literal-scan-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-place-occupancy-movement-contract-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-process-scheduler-settlement-contract-proposal-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-production-native-subdomain-worktree-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-production-owner-event-schema-closure-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-production-presence-invariant-contract-gap-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-production-presence-owner-closure-audit-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-selection-refresh-current-a-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-survival-owner-facttype-closure-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-target2-full-backend-current-a-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-unified-b-delivery-intake-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-unified-current-full-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-unified-full-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-unified-post-m4-frozen-five-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/a-unified-post-m4-full-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/architecture-v2-goal2-gap-matrix-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/architecture-v2-target2-decision-matrix-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/life-state-transition-resolver-v1-retired-20261211.yaml` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-formal-contract-audit-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-owner-declaration-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-private-route-current-a-worktree-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-scoped-facttype-read-as-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-u3-u6-consumer-audit-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-bond-unified-a-composition-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-ownership-declaration-gap-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-1-ownership-event-schema-factory-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-2-holdings-unified-a-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m1-2-inventory-holdings-production-closure-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m3-1-owner-commit-builder-current-a-tip-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m3-3-contract-r2-selective-a-intake-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m4-1-lifestate-baseline-gap-a-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/m6-5-versioned-gate-content-current-a-794a83a0-20261211.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/ownership-native-subdomain-a-20261208.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `docs/verification/selection/information-owner-closure.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/life_state.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m1-1-bond-owner-declaration.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m1-1-bond-p3-graph-projection.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m1-1-bond-private-read-route.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m1-6-machine.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m3-3-contract-public-milling-fulfillment-replay.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/m3-3-contract-r2-a-working-tree-20261210.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/selection/reference_data.json` | 验证选择集 | 可识别的 Architecture v2 选择集/新增节点清单。保留，测试结果按其证据文件和对应版本解释。 |
| `??` | `docs/verification/six-primitives-current-a-20261210.md` | 验证或差距文档 | 文件名标明 Architecture v2 验证、差距、提案或证据。保留；是否对应可独立提交单元须按文内原始输出和依赖审查。 |
| `??` | `packs/county_siege_information_2_0_0/command_catalog/commands.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/fact_types/report.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/fact_types/report_knowledge.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/machine_defs/report.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/machine_defs/report_knowledge.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/models/information_resolvers.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/pack.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/county_siege_information_2_0_0/reactions/reactions.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/life_state/fact_types/life_state.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/life_state/machine_defs/life_state.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/life_state/pack.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/ownership_bonds/fact_types/bonds.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/ownership_bonds/pack.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/reference_data/fact_types/dataset_status.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/reference_data/machine_defs/dataset_status.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `packs/reference_data/pack.yaml` | 未完成或未拆分的规则包单元 | FactType、Machine、Owner 或 Pack 声明与当前实现对应。保留，独立闭包和部署选择仍需验收。 |
| `??` | `paralls-verificationthread-acadence-revoke-tdd-20261202-01pytest-temp/test_world_admin_revocation_re0/revoke-corrupt-receipt.json` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-acadence-revoke-tdd-20261202-01pytest-temp/test_world_admin_revocation_recurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_checkpoint_survives_durab0/process-checkpoint.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_checkpoint_survives_durabcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_durable_production_proces0/production-process.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_durable_production_proces1/production-process.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_durable_production_procescurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_pool_tick_receipt_recover0/process-pool-recovery.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-am1-5-process-current-head-de976c75-20261206-01pytest-temp/test_pool_tick_receipt_recovercurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-aproduction-reopen-a-head-8986d88-20261206-02pytest-temp/test_run_exact_retry_survives_0/runs.sqlite` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-aproduction-reopen-a-head-8986d88-20261206-02pytest-temp/test_run_exact_retry_survives_current` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_durable_reopen_replays_gr0/qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_durable_reopen_replays_grcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_garrison_organization_qua0/garrison-qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_garrison_organization_quacurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_morale_read_as_reopens_an0/morale-read-as.sqlite` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_morale_read_as_reopens_ancurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_bounds_reservation_a0/pool-rebuild.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_bounds_reservation_acurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_initialize_event_tim0/pool-initialize-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_initialize_event_timcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_rate_integration_per0/pool-integration-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_pool_rate_integration_percurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_qualification_checkpoint_0/qualification-checkpoint-tail.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_qualification_checkpoint_current` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_reopened_durable_reader_r0/corrupt.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-4408f33a-20261205-01pytest-temp/test_reopened_durable_reader_rcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_durable_reopen_replays_gr0/qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_durable_reopen_replays_grcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_garrison_organization_qua0/garrison-qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_garrison_organization_quacurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_morale_pool_rebuild_diges0/morale-pool-rebuild.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_morale_pool_rebuild_digescurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_morale_read_as_reopens_an0/morale-read-as.sqlite` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_morale_read_as_reopens_ancurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_bounds_reservation_a0/pool-rebuild.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_bounds_reservation_acurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_initialize_event_tim0/pool-initialize-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_initialize_event_timcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_rate_integration_per0/pool-integration-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_pool_rate_integration_percurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_qualification_checkpoint_0/qualification-checkpoint-tail.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_qualification_checkpoint_current` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_reopened_durable_reader_r0/corrupt.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-a-head-063c6f85-20261206-01pytest-temp/test_reopened_durable_reader_rcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_durable_reopen_replays_gr0/qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_durable_reopen_replays_grcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_garrison_organization_qua0/garrison-qualification.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_garrison_organization_quacurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_bounds_reservation_a0/pool-rebuild.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_bounds_reservation_acurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_initialize_event_tim0/pool-initialize-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_initialize_event_timcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_rate_integration_per0/pool-integration-event-time.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_pool_rate_integration_percurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_qualification_checkpoint_0/qualification-checkpoint-tail.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_qualification_checkpoint_current` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_reopened_durable_reader_r0/corrupt.db` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `paralls-verificationthread-arb002-rb003-current-dd2067b5-20261206-01pytest-temp/test_reopened_durable_reader_rcurrent` | 历史测试临时产物 | 目录名、测试用例名和数据库文件表明是历史 pytest 运行输出；时间戳为 2026-12-02 至 2026-12-07，不是本轮产生。保留，不删除。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/authority.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/character.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/client.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/collector-qos.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/final-state.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/manifest.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/owner-drained.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/owner-observed.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/owner-qos.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/owner-ready.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/parent-observed.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/parent-qos.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/parent.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/process.log` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/responses.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/roster.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/run.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/server-requests.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/server.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/server.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/siming.jsonl` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/start` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.harness-capabilities.sqlite3` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.harness-task-ledger.sqlite3` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3-shm` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3-wal` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.character-agent/character_sessions.migrated` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.gameplay.json` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.gameplay.json-shm` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.gameplay.json-wal` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.runtime.lock` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/state/graph.sqlite3.siming-audit.sqlite3` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_li0/capture/stop` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |
| `??` | `ta-ioa1207current/test_actual_capture_offline_licurrent` | 来源或用途未核实 | 保留原样。该路径不属于本轮已核实的 Architecture v2 实施/证据清单。 |

## Formal documentation repository paths

| Status | Path | Classification | Basis and handling |
|---|---|---|---|
| ` M` | `docs/architecture-v2/02-原语/02-六原语规格.md` | 未归属的正式规格改动 | 不在本轮指定四份 spec/plan 中。保留，来源/批准范围需核对。 |
| ` M` | `docs/character-agent/plans/fast-thinking-chain-implementation.md` | 与当前 Architecture v2 无关或来源未核实 | 角色智能体计划，按用户范围保留，不修改。 |
| ` M` | `docs/superpowers/plans/2026-11-09-architecture-v2-execution.md` | 用户指定的治理文档改动 | 四份目标/阶段治理 spec 与 plan，diff 已读取。保留，不能与其他未提交内容混合或回退。 |
| ` M` | `docs/superpowers/plans/2026-11-22-architecture-v2-migration.md` | 用户指定的治理文档改动 | 四份目标/阶段治理 spec 与 plan，diff 已读取。保留，不能与其他未提交内容混合或回退。 |
| ` M` | `docs/superpowers/specs/2026-11-09-architecture-v2-execution-spec.md` | 用户指定的治理文档改动 | 四份目标/阶段治理 spec 与 plan，diff 已读取。保留，不能与其他未提交内容混合或回退。 |
| ` M` | `docs/superpowers/specs/2026-11-22-architecture-v2-migration-spec.md` | 用户指定的治理文档改动 | 四份目标/阶段治理 spec 与 plan，diff 已读取。保留，不能与其他未提交内容混合或回退。 |
| `??` | `DTempv2-memory-snapshot/MEMORY.md` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `DTempv2-memory-snapshot/README.md` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `DTempv2-memory-snapshot/SHA256SUMS.txt` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `DTempv2-memory-snapshot/feedback_discuss_by_topic.md` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `DTempv2-memory-snapshot/project_architecture_v2_execution_status.md` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `DTempv2-memory-snapshot/project_line_split_convention.md` | 来源或用途未核实 | 疑似临时 memory snapshot，未读取内容；保留原样。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7.log` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/collected-nodeids.json` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/environment.json` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/failures.jsonl` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/invocation.json` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/junit.xml` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/results.json` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/architecture-v2/09-验收/G0-20261109-5321266d/python312-a10f75a7/test-files.json` | 历史验证产物 | 路径显示旧 G0 运行日志/输出；保留，未判定可清理。 |
| `??` | `docs/superpowers/plans/research/bonetreemetahuamn.md` | 来源或用途未核实 | 逐项保留，需确认归属后再整理。 |

## Decision

- No item is classified as safe to delete in this pass. No individual source file is marked commit-ready solely from status metadata.
- The intended four formal-doc changes and A governance changes are separated from all other paths. Unrelated and unresolved paths remain untouched.
- Historical pytest directories and the A `Godot` log, `backend/0`, and `ta-ioa1207current` capture are retained. The latter three remain explicitly unverified in ownership/use.

## Incremental update after H-A-782/H-A-783 — 2026-12-11

- Current A refs remain HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, upstream `8db04b050e647b19bd8bba01fd75ff3398ec6a21` with A 8 commits behind, and `origin/integration` `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- Expanded A worktree status is now 265 paths with zero staged paths. Relative to the earlier 264-path snapshot, the one added path is `docs/verification/a-machine-checkpoint-tail-current-a-20261211.md`, an identifiable current Machine verification record created in this continuation. The proposal/matrix/board/handoff/daily changes are edits to paths already listed in the earlier inventory.
- Machine source/test files were already present as untracked paths before this continuation and remain classified as an incomplete unit, not as a newly created standalone candidate. All existing unrelated changes remain untouched.
- No files were removed or moved, and no refs changed. This is a count and delta refresh, not a second full-path reclassification.

## Incremental update after H-A-784 — 2026-12-11

- A worktree expanded status is now 266 paths with zero staged paths, up from 265. The new path is `docs/verification/a-organization-qualification-checkpoint-reader-20261211.md`, the current checkpoint-reader evidence. Code, tests, selection, and coordination/matrix edits use paths already present in the prior inventory. All user and unrelated paths remain preserved.
- A HEAD remains `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; `origin/integration` remains `cd79102589670d64ac8d8b342dd91673c4d710e3`. No refs changed. This is a count/delta refresh only.
