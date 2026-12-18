# M5-5 H7 Economy application entry-point reachability

Date: 2026-12-18  
Scope: classify current application-boundary entry points for the H7 Economy writer methods already mapped in H-A-1680.  
Classification: static AST and bounded in-repository caller evidence. No runtime, schema, Pack, Owner, EventStore, or test source changed.

## Source identity

| Source | SHA-256 |
| --- | --- |
| `backend/app/gameplay/economy_runtime.py` | `b3b5f7166296d65febe715921f9be64092a0fb5a80889fd337cddfd86a5d1a18` |
| `backend/app/gameplay/econ1_economy_runtime.py` | `4e913b2c978ddc805493df6ddb359fe0a56a1650b7e6b5325f03f9f063c7a315` |
| `backend/app/gameplay/phase4_commerce.py` | `13f24903a953b7dc25921a738b587f65f01aeb47c3f7dce38114f135668fd961` |
| `backend/app/main.py` | `e9ea86ff2920b44cd7bd6151196647931f27349f277e8fa855a21c0823549059` |

## Application boundary result

- The only direct Economy application dispatch found in `backend/app/main.py` is the WebSocket envelope branch `economy_random_command` at line 4970. It validates `EconomyRandomCommand`, routes through `EconomyRandomCommandService`, and returns an `economy_random_command_result` envelope.
- No HTTP route or WebSocket message branch directly dispatches the H7 Economy writer methods in the bounded set below. The explicit random-command route is a separate service path.
- The current H7 writers are therefore activated by in-process services and scenario/orchestration code where listed. Repository caller evidence does not establish deployment activation or external caller reachability.

## Bounded caller map

| Method | Current non-test application evidence | Reachability classification |
| --- | --- | --- |
| `submit_dynamic_order` | `backend/app/gameplay/phase4_commerce.py:1026`, `:1027`, `:1054` | Phase 4 in-process commerce orchestration |
| `record_tax_due` | `backend/app/gameplay/phase4_commerce.py:721` | Phase 4 in-process tax path |
| `publish_dynamic_quote` | `backend/app/gameplay/phase4_commerce.py:1025`, `:1053`; weather-source self-call at `backend/app/gameplay/economy_runtime.py:4729` | In-process quote publication |
| `commit_candidate` | `backend/app/gameplay/phase4_commerce.py:1040`, `:1056`, `:1083` | Phase 4 in-process clearing |
| `accept_commitment` | `backend/app/gameplay/phase4_commerce.py:1068` | Phase 4 in-process commitment |
| `record_delivery` | `backend/app/gameplay/phase4_commerce.py:1073` | Phase 4 in-process delivery |
| `settle_random_business` | `backend/app/population_continuity/economy_random_caller.py:160` | Population continuity in-process caller |
| `open_tax_obligation` | `backend/app/gameplay/economy_due_calendar.py:168` | Economy due-calendar in-process caller |
| `open_wage_obligation` | `backend/app/world_runtime/batch_settlement.py:331`; semantic authority adapter at `backend/app/gameplay/semantic_authority.py:542` | Batch/semantic in-process caller |
| `settle_production_evidence_wage_accrual` | `backend/app/population_continuity/batch.py:1651`, `:1804` | Population continuity in-process caller |
| `pay_wage` | `backend/app/gameplay/bakery_reference_runtime.py:352` | Reference scenario in-process caller |
| `commit_obligation_batch` | Economy temporal settlement reaches the owner commit through `backend/app/gameplay/economy_temporal_consumer.py:124` | In-process temporal caller, with batch commit delegated through the plan |
| `record_production_output_market_eligibility` | No non-test application caller found in the bounded scan | No current application caller established |
| `settle_package_declared_negotiated_exchange` | No non-test application caller found in the bounded scan | No current application caller established |
| `settle_scheduled_procurement` | No non-test application caller found in the bounded scan | No current application caller established |
| `settle_weather_front_quote_fanout` | No non-test application caller found in the bounded scan | No current application caller established |

## Limits

- The caller map is intentionally limited to receiver-resolved Economy, Econ1, and Phase 4 contexts. Generic method-name matches in other domains were excluded.
- This is source evidence over the current dirty A worktree. It cannot establish deployment wrappers, configured package activation, external clients, or canonical Owner/FactType decisions.
- H7 authority inputs, semantic rulings, C-A-003 shared append-boundary policy, and Architecture v2 acceptance remain open.
