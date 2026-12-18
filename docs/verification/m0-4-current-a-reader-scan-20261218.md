# M0-4 当前 A worktree reader/importer 静态扫描

- 日期：2026-12-18（Asia/Shanghai）
- A 分支：`thread-a/ownership-bond-followup-20261121`；HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。扫描对象是完整当前工作目录，包括未提交的 Python 修改，不是 HEAD-only 快照。
- 范围：`backend/app/**/*.py`，不含 tests、scripts、probes、动态加载目标和外部消费者。ImportFrom 只按模块名后缀与发现的 `*_runtime.py` 文件名匹配；read 调用只识别 AST 中 terminal name 为 `get_event`、`read_stream`、`read_events` 的直接调用。
- 解析：624 个 Python 文件；发现 60 个 `*_runtime.py` 文件；AST parse errors：0。
- Read call sites：`get_event` 470、`read_stream` 283、`read_events` 295，合计 1048。
- Importer：128 个 distinct importer 文件；runtime 文件内包含上述读取调用的有 40 个，合计 577 个调用。
- 历史 M0-4 报告记录 993 calls / 115 files，按方法为 410 / 261 / 322，基线代码扫描 SHA `0e67fe812280e7e518c84c27653153f5a69f2330`。当前统计增长不能直接归因于实现变化，因为扫描包含当前未提交树且 runtime 命名空间从历史报告表内的旧清单变化。历史报告概述写 531 runtime-local calls，表中行合计 528，当前结果不消解该差异。
- 这些计数表达源码形状。ImportFrom 不证明调用关系，局部读取不证明其读取本 runtime 自身的 Owner 数据，也不证明返回值到达主体、受授权控制或真实生产路径。别名/`getattr`、动态导入、非 `backend/app` 调用方、Store 实例归属和读取可见性均未解析。
- 结论：完成当前源码的粗粒度扫描基线；M0-4 仍待门禁。要关闭需将读调用点与实际 Store/Owner、消费者路径、权限/ReadAs 以及动态/代理路径归属对照，并确认权威读契约。

| Runtime module | Importer files | Local read calls |
|---|---:|---:|
| `ability_runtime` | 5 | 0 |
| `action_consequence_runtime` | 1 | 2 |
| `action_window_runtime` | 3 | 0 |
| `adventure_basic_mirror_runtime` | 1 | 0 |
| `bakery_reference_runtime` | 2 | 7 |
| `character_agent_runtime` | 16 | 0 |
| `civilization_capability_runtime` | 2 | 2 |
| `construction_production_runtime` | 7 | 76 |
| `contract_runtime` | 7 | 35 |
| `credential_runtime` | 4 | 4 |
| `daily_rhythm_runtime` | 2 | 1 |
| `debt_runtime` | 5 | 8 |
| `ecology_platform_runtime` | 1 | 1 |
| `ecology_runtime` | 2 | 50 |
| `econ1_economy_runtime` | 7 | 6 |
| `economy_platform_runtime` | 0 | 0 |
| `economy_runtime` | 15 | 117 |
| `equipment_runtime` | 7 | 4 |
| `facility_gate_layered_runtime` | 1 | 2 |
| `facility_integrity_runtime` | 1 | 0 |
| `frost_farm_runtime` | 0 | 0 |
| `gift_runtime` | 1 | 1 |
| `goal_runtime` | 14 | 0 |
| `government_treasury_runtime` | 1 | 3 |
| `holdings_runtime` | 0 | 1 |
| `information_resolver_runtime` | 3 | 0 |
| `information_runtime` | 3 | 6 |
| `inventory_platform_runtime` | 1 | 1 |
| `inventory_runtime` | 21 | 28 |
| `l5_dispatch_runtime` | 1 | 0 |
| `land_right_runtime` | 1 | 0 |
| `life_state_runtime` | 7 | 12 |
| `m6_5_siege_runtime` | 1 | 7 |
| `machine_runtime` | 2 | 0 |
| `modifier_runtime` | 5 | 0 |
| `morale_refold_runtime` | 2 | 5 |
| `organization_government_runtime` | 17 | 112 |
| `organization_government_social_platform_runtime` | 7 | 1 |
| `organization_qualification_runtime` | 1 | 7 |
| `ownership_runtime` | 11 | 4 |
| `package_migration_runtime` | 2 | 1 |
| `patch_runtime` | 15 | 0 |
| `place_passability_runtime` | 2 | 7 |
| `pool_runtime` | 5 | 1 |
| `presence_runtime` | 4 | 3 |
| `process_runtime` | 1 | 0 |
| `production_process_runtime` | 2 | 7 |
| `reference_data_runtime` | 3 | 2 |
| `resource_body_runtime` | 17 | 3 |
| `scripted_mystery_case_runtime` | 3 | 6 |
| `session_runtime` | 0 | 0 |
| `siege_physical_input_runtime` | 6 | 4 |
| `siming_runtime` | 6 | 0 |
| `siming_story_graph_runtime` | 4 | 0 |
| `siming_story_obligation_runtime` | 4 | 0 |
| `soul_effect_runtime` | 0 | 4 |
| `soul_fact_runtime` | 1 | 7 |
| `soul_runtime` | 2 | 7 |
| `survival_runtime` | 4 | 22 |
