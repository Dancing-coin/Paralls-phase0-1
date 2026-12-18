# M0-6 当前 A worktree 候选波次与依赖复核

- 日期：2026-12-18（Asia/Shanghai）。A 分支 `thread-a/ownership-bond-followup-20261121`，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。本复核把历史候选波次、当前 board 与当前 M0-4 importer scan 并列，不将候选顺序视为批准的迁移计划。
- 当前 M0-4 scan 覆盖 `backend/app` 下 60 个 `*_runtime.py` 文件，59 个不同 runtime module basename；report 为 dirty-tree AST evidence，使用 `ImportFrom` suffix 命中统计。下表只呈现历史 wave domain 名称的当前 importer-file counts。不同 runtime 间 importer 重叠，合计不表示独立调用方总数。

## 历史候选组的当前 importer-file 计数

| Historical candidate group | Current distinct importer-file counts by runtime | Sum of per-runtime counts |
|---|---|---:|
| 1 | `frost_farm` 0; `economy_platform` 0; `soul_effect` 0; `reference_data` 3; `government_treasury` 1; `gift` 1; `land_right` 1; `life_state` 7; `action_consequence` 1; `ecology_platform` 1; `inventory_platform` 1; `civilization_capability` 2; `bakery_reference` 2; `ecology` 2; `soul_fact` 1; `daily_rhythm` 2; `soul` 2; `action_window` 3 | 30 |
| 2 | `survival` 4; `ability` 5; `modifier` 5; `organization_government_social_platform` 7 | 21 |
| 3 | `debt` 5; `construction_production` 7; `econ1_economy` 7; `ownership` 11 | 30 |
| 4 | `patch` 15; `resource_body` 17; `organization_government` 17; `economy` 15; `inventory` 21 | 85 |
| contract | `contract` 7 | 7 |

- Historical candidate domains cover 32 unique runtime names in this crosswalk. 27 current runtime module names are outside those named groups: `adventure_basic_mirror` (1), `character_agent` (16), `credential` (4), `equipment` (7), `facility_gate_layered` (1), `facility_integrity` (1), `goal` (14), `holdings` (0), `information` (3), `information_resolver` (3), `l5_dispatch` (1), `m6_5_siege` (1), `machine` (2), `morale_refold` (2), `organization_qualification` (1), `package_migration` (2), `place_passability` (2), `pool` (5), `presence` (4), `process` (1), `production_process` (2), `scripted_mystery_case` (3), `session` (0), `siege_physical_input` (6), `siming` (6), `siming_story_graph` (4), `siming_story_obligation` (4). Some are orchestration, platform, reader, or integration runtimes, so importer count alone cannot decide whether they are M4 migration domains.
- Counts differ from historical wave bands. Historical Wave 1 ranged 0–3, Wave 2 4–5, Wave 3 5–9 and Wave 4 15–21 importers. Current aggregate per-runtime totals are 30, 21, 30 and 85 respectively. The ranges overlap, and no new ordering can be derived from counts because several importer files call multiple runtimes and the M0-1 map is incomplete. `life_state` now has 7 importer files in this scan, while the old handoff cited 1 at its earlier baseline.

## Current sequencing constraints

- **Executor is A.** `PROTOCOL.md` §9 makes A the sole Architecture v2 mainline and transfers all unfinished migration work previously assigned to B to A. The board’s unresolved row “A or B or rotation” is stale and can be resolved from this directive.
- **Hubs remain last.** The formal S-6 decision in `handoff.md` names Inventory, Economy, Organization/Government, Resource Body and Patch as hubs. They enter the final wave only after prior-wave regression evidence. The historical Wave 4 set matches these five names.
- **Debt stays in candidate Wave 3 pending re-evaluation.** H-A-002 moved Debt out of Wave 1 because its formal Owner is Economy/Market and Economy is a hub. The current candidate list preserves that placement, while its dependency on Economy remains explicit.
- **Contract is not a standalone Owner wave.** S-8 assigns typed facts to Government, Production/Facility and Economy/Production and leaves Contract as cross-domain orchestration/declaration. Current shared-stream cutover and identity/revision mapping remain open, so route-level migration requires the M0-1/M0-5 boundary evidence.
- **Ownership appears twice in the historical M0-6 source.** It is listed in Wave 3 and again under unassigned. Current A has active M1-1 Bond work in Ownership. The duplicate classification must be removed from the candidate plan, with Bond mechanism progress tracked separately from any broader Ownership migration.
- **Process follows domain migration.** The S-5 decision places Process after domain migration. Current M1-5 evidence still lacks authoritative scheduler/tick, pause/handoff, durable temporal instance, package migration and Pool settlement inputs. Its partial implementation does not authorize pulling general Process migration into an earlier domain wave.
- **Semantic gates stay explicit.** S-1 Combat Owner classification and M0-1 source attribution precede Combat scheduling. M0-3 feeds S-2/S-3; S-4 blocks M3-4 revision behavior. M0-5 Gateway/Owner revision and shared-contract ownership inputs remain relevant to Debt/Contract external paths.

## Result

- The historical wave order remains a candidate only. The current crosswalk invalidates its importer-count bands as a present-day ordering rule and exposes 27 current runtime module names outside the historical domain groups. The board does not yet contain the full current source/Owner map, accepted migration-wave domain lists, or regression surface per domain.
- Keep M4 wave scope and ordering pending project-lead review after the current runtime map and per-domain dependencies are reconciled. Resolve only the executor row now, because Protocol §9 already makes it A. No test-node counts were collected, no tests ran, and no runtime/test source changed.
