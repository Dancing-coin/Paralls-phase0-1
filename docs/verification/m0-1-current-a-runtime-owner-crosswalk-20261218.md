# M0-1 当前 A runtime→Owner 证据交叉表

- 日期：2026-12-18（Asia/Shanghai）。A 分支 `thread-a/ownership-bond-followup-20261121`，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。扫描对象是当前 dirty worktree。
- 本表枚举 `backend/app/**/_runtime.py` 文件，用于把历史 M0-1 模块清单扩展到当前源码。发现 60 个 runtime 文件、59 个不同 basename。
- `Importers` 复用 M0-4 按 ImportFrom module suffix 对 basename 聚合的结果；同 basename 文件可能无法区分。`_PRINCIPAL` 只记录源码中可静态读取的字符串 literal，不是 canonical Owner binding。`append_batch` 是直接 AST 调用点数，不覆盖转发批次、其它提交 API 或动态调用。`gameplay literals` 是不同的 `gameplay.*` 字符串常量，其中混有 command、schema、event、读取器和前缀，不能当作 producer 事件数。
- 当前 `REGISTERED_OWNER_DECLARATIONS` 静态内置声明为 Ownership、Morale、LifeState、Information。Owner ID allowlist、内置 declarations、Pack declarations、runtime `_PRINCIPAL` 以及实际持久写流是不同证据层，不能相互替代。Pack 声明不在本表 AST extractor 的范围内。

| Runtime file | Importer files by basename | Literal `_PRINCIPAL` candidate(s) | Direct `append_batch` call sites | Distinct `gameplay.*` literals |
|---|---:|---|---:|---:|
| `backend/app/character_agent/models/goal_runtime.py` | 14 | — | 0 | 0 |
| `backend/app/gameplay/ability_runtime.py` | 5 | actor_gameplay.skill_domain | 1 | 5 |
| `backend/app/gameplay/action_consequence_runtime.py` | 1 | — | 0 | 1 |
| `backend/app/gameplay/action_window_runtime.py` | 3 | — | 0 | 0 |
| `backend/app/gameplay/adventure_basic_mirror_runtime.py` | 1 | — | 1 | 1 |
| `backend/app/gameplay/bakery_reference_runtime.py` | 2 | — | 0 | 0 |
| `backend/app/gameplay/civilization_capability_runtime.py` | 2 | authority:civilization_capability | 1 | 1 |
| `backend/app/gameplay/construction_production_runtime.py` | 7 | actor_gameplay.construction_production_domain | 28 | 52 |
| `backend/app/gameplay/contract_runtime.py` | 7 | actor_gameplay.contract_domain | 9 | 19 |
| `backend/app/gameplay/credential_runtime.py` | 4 | actor_gameplay.credential_domain | 2 | 9 |
| `backend/app/gameplay/daily_rhythm_runtime.py` | 2 | — | 1 | 0 |
| `backend/app/gameplay/debt_runtime.py` | 5 | actor_gameplay.debt_domain | 1 | 22 |
| `backend/app/gameplay/ecology_platform_runtime.py` | 1 | actor_gameplay.ecology_domain | 2 | 8 |
| `backend/app/gameplay/ecology_runtime.py` | 2 | authority:ecology | 17 | 28 |
| `backend/app/gameplay/econ1_economy_runtime.py` | 7 | actor_gameplay.econ1_economy_domain | 6 | 19 |
| `backend/app/gameplay/economy_platform_runtime.py` | 0 | actor_gameplay.economy_domain | 1 | 10 |
| `backend/app/gameplay/economy_runtime.py` | 15 | actor_gameplay.economy_domain | 15 | 70 |
| `backend/app/gameplay/equipment_runtime.py` | 7 | actor_gameplay.equipment_container_access; actor_gameplay.equipment_domain | 2 | 9 |
| `backend/app/gameplay/facility_gate_layered_runtime.py` | 1 | — | 1 | 3 |
| `backend/app/gameplay/facility_integrity_runtime.py` | 1 | — | 0 | 0 |
| `backend/app/gameplay/frost_farm_runtime.py` | 0 | — | 1 | 0 |
| `backend/app/gameplay/gift_runtime.py` | 1 | actor_gameplay.gift_domain | 1 | 4 |
| `backend/app/gameplay/government_treasury_runtime.py` | 1 | actor_gameplay.government_treasury_collector | 1 | 3 |
| `backend/app/gameplay/holdings_runtime.py` | 0 | owner:holdings | 1 | 10 |
| `backend/app/gameplay/information_resolver_runtime.py` | 3 | — | 0 | 0 |
| `backend/app/gameplay/information_runtime.py` | 3 | — | 2 | 5 |
| `backend/app/gameplay/inventory_platform_runtime.py` | 1 | actor_gameplay.inventory_domain | 2 | 15 |
| `backend/app/gameplay/inventory_runtime.py` | 21 | actor_gameplay.inventory_domain | 8 | 30 |
| `backend/app/gameplay/l5_dispatch_runtime.py` | 1 | — | 0 | 0 |
| `backend/app/gameplay/land_right_runtime.py` | 1 | actor_gameplay.land_right_transfer_domain | 2 | 3 |
| `backend/app/gameplay/life_state_runtime.py` | 7 | authority:character:life-state | 2 | 4 |
| `backend/app/gameplay/m6_5_siege_runtime.py` | 1 | — | 0 | 3 |
| `backend/app/gameplay/machine_runtime.py` | 2 | — | 1 | 5 |
| `backend/app/gameplay/modifier_runtime.py` | 5 | — | 0 | 2 |
| `backend/app/gameplay/morale_refold_runtime.py` | 2 | — | 0 | 3 |
| `backend/app/gameplay/organization_government_runtime.py` | 17 | actor_gameplay.government_domain; actor_gameplay.organization_domain | 37 | 81 |
| `backend/app/gameplay/organization_government_social_platform_runtime.py` | 7 | — | 0 | 13 |
| `backend/app/gameplay/organization_qualification_runtime.py` | 1 | — | 1 | 0 |
| `backend/app/gameplay/ownership_runtime.py` | 11 | actor_gameplay.ownership_domain | 2 | 10 |
| `backend/app/gameplay/p5/scripted_mystery_case_runtime.py` | 3 | authority:p5:scripted-mystery-case | 1 | 7 |
| `backend/app/gameplay/package_migration_runtime.py` | 2 | — | 1 | 0 |
| `backend/app/gameplay/patch_runtime.py` | 15 | — | 0 | 0 |
| `backend/app/gameplay/place_passability_runtime.py` | 2 | — | 3 | 4 |
| `backend/app/gameplay/pool_runtime.py` | 5 | owner:pool | 1 | 8 |
| `backend/app/gameplay/process_runtime.py` | 1 | — | 0 | 1 |
| `backend/app/gameplay/production_process_runtime.py` | 2 | — | 1 | 3 |
| `backend/app/gameplay/reference_data_runtime.py` | 3 | authority:reference_data | 1 | 1 |
| `backend/app/gameplay/resource_body_runtime.py` | 17 | resource_body_action_authority; resource_reservation_authority | 2 | 20 |
| `backend/app/gameplay/siege_physical_input_runtime.py` | 6 | — | 1 | 1 |
| `backend/app/gameplay/soul_effect_runtime.py` | 0 | soul.effect_authority | 2 | 0 |
| `backend/app/gameplay/soul_fact_runtime.py` | 1 | soul.fact_authority | 1 | 0 |
| `backend/app/gameplay/soul_runtime.py` | 2 | soul.anchor_authority | 1 | 0 |
| `backend/app/gameplay/survival_runtime.py` | 4 | actor_gameplay.survival_domain | 4 | 18 |
| `backend/app/models/character_agent_runtime.py` | 16 | — | 0 | 0 |
| `backend/app/population_continuity/presence_runtime.py` | 4 | population.presence_authority | 2 | 0 |
| `backend/app/services/character_agent_runtime.py` | 16 | — | 0 | 0 |
| `backend/app/services/session_runtime.py` | 0 | — | 0 | 0 |
| `backend/app/services/siming_runtime.py` | 6 | — | 0 | 0 |
| `backend/app/services/siming_story_graph_runtime.py` | 4 | — | 0 | 0 |
| `backend/app/services/siming_story_obligation_runtime.py` | 4 | — | 0 | 0 |

## Reading the crosswalk

- Direct `append_batch` calls exist in 41 of the 60 runtime files. This locates append candidates only. It does not establish that every call commits a specific event, which authority owns its stream, or whether the function has a production caller.
- The static principal strings mix legacy `actor_gameplay.*`, authority identifiers, runtime service names and Owner primitive identifiers. Canonical owner assignments require comparing event/stream declarations and active Pack Owner declarations, then tracing producer callsites. Do not convert a principal string to a canonical Owner without that contract evidence.
- Current code has more runtime files than the historical M0-1 table and several runtime layers have zero direct importer count while holding writer code. Importer fan-out alone cannot identify owners or select a migration order.

## Bounded current mappings and unresolved rows

- Combat writer placement and candidate event families have bounded evidence in H-A-798 plus the H7 Combat append trace. Formal Combat Owner/FactType/schema/graph classification remains open under S-1.
- Contract typed operation purpose/caller facts are documented in H-A-1304/H-A-871. S-8 fact-owner allocation is recorded, while shared `gameplay:contracts` stream cutover, revision compatibility and canonical FactType/identity remain incomplete.
- H7 Economy candidates remain split among contract-only and unmapped classifications with five authority inputs, two semantic rulings and C-A-003 open. Debt/Contract M0-5 external command revision ingress also remains open.
- Conclusion: this is a current source locator and candidate crosswalk, not a complete runtime→Owner map. M0-1 remains pending until each persisted write stream/event family, producer/reader, authority declaration and unresolved semantic decision is reconciled. No code or tests changed; no tests ran.
