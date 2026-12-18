# M5-5 H7 Economy residual literal and writer reconciliation

Date: 2026-12-13  
Scope: continue the four-source Economy literal audit from the 92-name scan and join its non-batch literal remainder against actual append paths.  
Classification: source/call-chain and catalog evidence with focused current-worktree tests. No Economy runtime, schema, Pack, Owner declaration, or common append boundary changed.

## Literal and append candidate reconciliation

The source inventory contains 268 occurrences of 92 distinct `gameplay.economy.*` strings across `economy_runtime.py`, `econ1_economy_runtime.py`, `phase4_commerce.py`, and `event_schema_registry.py`. The previous AST batch scan covered 62 batch-construction rows and 38 distinct event names. It already included `gameplay.economy.budget_reserved`.

Function-level source review identified ten additional distinct persisted event types outside those 38 candidates:

| Event | Append path | Call/replay distinction | Contract refs | CSV status |
| --- | --- | --- | ---: | --- |
| `gameplay.economy.dynamic_order_submitted` | `EconomyAuthorityService.submit_dynamic_order` → `_append` → `GameplayEventStore.append_batch` | Called by the Phase 4 commerce demo. Economy rebuild reads it. | 0 | `unmapped` |
| `gameplay.economy.random_entropy_anchor_created@1` | `EconomyAuthorityService.settle_random_business` builds a separate anchor batch | Reached through `PopulationEconomyRandomCaller`. Economy reads and replay metadata are consumers. | 0 | `unmapped` |
| `gameplay.economy.random_result_committed@1` | `EconomyAuthorityService.settle_random_business` builds the result batch | Reached through `PopulationEconomyRandomCaller`. Projection and replay metadata are consumers. | 0 | `unmapped` |
| `gameplay.economy.public_project_budget_commitment_recorded` | `_record_budget_commitment` → `_append_budget_event` → `SettlementPlan` → append | Public writer API. No non-definition caller was found under `backend/app`. | 2 | `contract-only` |
| `gameplay.economy.public_project_budget_consumed` | `consume_public_project_budget` → `_append_budget_event` → `SettlementPlan` → append | Public writer API. No non-definition caller was found under `backend/app`. | 2 | `contract-only` |
| `gameplay.economy.public_project_budget_closed` | `close_public_project_budget` → `_append_budget_event` → `SettlementPlan` → append | Public writer API. No non-definition caller was found under `backend/app`. | 2 | `contract-only` |
| `gameplay.economy.grain_intake_accepted@1` | `record_grain_intake_acceptance` → `_append_budget_event` → `SettlementPlan` → append | Writer API found with tests. No caller was found under `backend/app`. Its v1 schema helper is not registered by the Stormnight factory. | 1 | `contract-only` |
| `gameplay.economy.tax_obligation_opened` | `open_tax_obligation` → `OwnerAuthorizedFragment`/`SettlementPlan` → append | `EconomyDueCalendar` calls the owner. Temporal, population, and obligation lifecycle paths read it. | 1 | `contract-only` |
| `gameplay.economy.tax_obligation_payer_bound` | Conditional sibling event in the `open_tax_obligation` batch | Emitted only when the unique payer-account binding is established. It is not a separate writer API. | 1 | `contract-only` |
| `gameplay.economy.wage_obligation_opened` | `Econ1EconomyAuthority.open_wage_obligation` → `SettlementPlan` → append | Semantic Authority and world batch settlement call the writer. Obligation settlement and replay consume the opening. | 1 | `contract-only` |

Exact catalog joins found seven `contract-only` rows and three `unmapped` rows among these additions. No exact Stormnight registration or Pack FactType mapping was found for any of the ten. Their canonical mapping fields remain blank. Implementation principals, catalog owner fields, replay participant registration, lifecycle declarations, and projector references do not independently establish canonical Owner or producer authority.

The other 44 strings outside the 38-plus-10 writer candidates resolve at the observed source occurrence as 23 `command_type` labels, 19 event names declared only in the scanned schema helper, and two dynamic strings/prefixes (`settle_` and `wage_`). These are not promoted to writer candidates by name alone. In particular, command identifiers describe an ingress, schema declarations are not append calls, and the two dynamic strings do not name one fixed event. Read/replay occurrences for the 48 writer candidates remain consumer evidence and are not counted as additional producers.

The H7 owner-input CSV now contains 141 unique rows and 26 columns. Its status distribution is 3 `canonical-evidence`, 82 `contract-only`, and 56 `unmapped`. It contains 48 distinct Economy writer candidates, including the prior 38-event batch set and the ten additional event types above.

## Verification and limits

Focused random, dynamic commerce, public project budget, grain intake, tax obligation, due-calendar, and wage obligation suites returned `107 passed, 5 warnings`. Raw output: `F:/paralls-verification/thread-a/h7-economy-literal-residual-trace-tests-20261213-01/pytest.log`.

The scan classifies source paths and exercised app-tree callers. It does not establish production deployment use for APIs without app callers, canonical v2 mappings, the full 267-call append inventory, common EventStore capability enforcement, integration, deployment, full backend, Harness `all`, or M8.
