# M5-5 H7 obligation lifecycle writer candidate trace

Date: 2026-12-13  
Scope: reconcile event names from `ObligationLifecycleContractRegistry.closed_registrations()` against owner fragment construction and persisted append paths.  
Classification: bounded source/call-chain and catalog audit with focused tests. No runtime, schema, Pack, Owner declaration, or common append boundary changed.

## Persisted writer candidates

All 18 lifecycle event names have an owner-side fragment or event-batch construction path to `GameplayEventStore.append_batch`. The 18 rows are now in the H7 owner-input CSV. Six catalog partitions give 16 `contract-only` rows and two `unmapped` rows. `gameplay.survival.obligation_opened` has five distinct contract refs. All other contract-covered candidates have one, except `gameplay.construction_production.run_started`, which has two. The rows have no exact Pack FactType mapping or Stormnight factory registration. Four Construction maintenance/start names have direct EventSchema declarations. Canonical Owner, FactType, primitive, stream, identity, scope, visibility, and producer-capability fields remain unset.

| Event | Source and append evidence | Contract refs |
| --- | --- | --- |
| `gameplay.construction_production.run_started` | `ConstructionProductionAuthority.settle_start_run` constructs and appends the started-run batch in `backend/app/gameplay/construction_production_runtime.py`. Package-selected recipe start reaches this owner method. | `inf:construction-recipe-production@1`, `inf:construction-recipe-production@2` |
| `gameplay.construction_production.obligation_settled` | `ConstructionDueCompletionPolicy.build_fragment` delegates to `build_due_finish_lifecycle_fragment`; `ObligationSettlementCoordinator.plan_settle` builds the batch and `ConstructionProductionAuthority.commit_obligation_batch` appends it. No caller of this lifecycle builder was found under `backend/app`. | None |
| `gameplay.construction_production.obligation_cancelled` | `ConstructionProductionAuthority.build_obligation_cancellation_fragment` creates the event; `ObligationSettlementCoordinator.plan_cancel` builds the batch and the Construction owner wrapper appends it. No caller of this lifecycle builder was found under `backend/app`. | None |
| `gameplay.construction_production.maintenance_state_expired` | `build_maintenance_state_expiry_fragment` creates the event. The maintenance lifecycle coordinator submits it through the Construction owner commit path. | `inf:construction-maintenance-state-expiry@1` |
| `gameplay.construction_production.maintenance_state_obligation_settled` | The same expiry fragment emits this terminal fact in the same batch. | `inf:construction-maintenance-state-expiry@1` |
| `gameplay.construction_production.maintenance_state_obligation_cancelled` | `build_maintenance_state_dispel_fragment` emits the event with the dispel fact. The owner path appends the batch. | `inf:construction-maintenance-state-expiry@1` |
| `gameplay.ecology.crop_state_obligation_opened` | Frost crop application emits the opening event in its persisted owner batch in `backend/app/gameplay/ecology_runtime.py`. | `inf:ecology-frost-state-expiry@1` |
| `gameplay.ecology.crop_state_expired` | `build_frost_crop_state_fragment` creates the expiry event. `EcologyTemporalConsumer` submits it through the Ecology lifecycle coordinator. | `inf:ecology-frost-state-expiry@1` |
| `gameplay.ecology.crop_state_obligation_settled` | The frost expiry fragment emits this terminal event atomically with expiry. | `inf:ecology-frost-state-expiry@1` |
| `gameplay.ecology.crop_state_obligation_cancelled` | The frost dispel path emits the cancellation event with `crop_state_dispelled` and appends the owner batch. | `inf:ecology-frost-state-expiry@1` |
| `gameplay.ecology.drought_state_obligation_opened` | Ecology drought-state transition emits the opening event in a persisted owner batch. | `inf:ecology-drought-state-expiry@1` |
| `gameplay.ecology.drought_state_expired` | `build_drought_state_fragment` creates the expiry event. `EcologyTemporalConsumer` submits it through the Ecology lifecycle coordinator. | `inf:ecology-drought-state-expiry@1` |
| `gameplay.ecology.drought_state_obligation_settled` | The drought expiry fragment emits this terminal event atomically with expiry. | `inf:ecology-drought-state-expiry@1` |
| `gameplay.survival.obligation_opened` | Survival owner batches and Population Continuity fragments create openings. Population lifecycle settlement commits through `SurvivalAuthority.commit_obligation_batch`. | `inf:survival-state-expiry@1`, `inf:weather-front-survival-cold@1`, `inf:weather-front-survival-dehydration@1`, `inf:weather-front-survival-heat@1`, `inf:weather-front-survival-hydration@1` |
| `gameplay.survival.obligation_settled` | Survival lifecycle settlement commits the owner batch through `SurvivalAuthority.commit_obligation_batch` and `GameplayEventStore.append_batch`. | `inf:survival-state-expiry@1` |
| `gameplay.survival.obligation_cancelled` | Survival lifecycle cancellation commits the owner batch through `SurvivalAuthority.commit_obligation_batch` and `GameplayEventStore.append_batch`. | `inf:survival-state-expiry@1` |
| `gameplay.survival.obligation_retry_scheduled` | Survival retry lifecycle commits the owner batch through `SurvivalAuthority.commit_obligation_batch` and `GameplayEventStore.append_batch`. | `inf:survival-state-expiry@1` |
| `gameplay.survival.obligation_compensated` | Survival compensation lifecycle commits the owner batch through `SurvivalAuthority.commit_obligation_batch` and `GameplayEventStore.append_batch`. | `inf:survival-state-expiry@1` |

## Candidate APIs without a production app caller

The two Construction due terminal events have no caller of their fragment builders under `backend/app`. The builders and owner commit route are callable runtime APIs, and `backend/tests/test_infra_obligation_lifecycle.py` constructs, plans, and persists each event through the Construction owner wrapper. They therefore remain writer candidates with `unmapped` evidence status and zero governed contracts. This corrects the initial H-A-1023 classification, which relied on exact event-literal matches and missed event names passed into lifecycle builders as parameters. H-A-1026 records the correction.

## Verification and limits

The CSV now has 159 unique rows and 26 columns, with 3 `canonical-evidence`, 98 `contract-only`, and 58 `unmapped`. Reconciliation against all six current governed-contract catalog partitions found no status or distinct-contract-count mismatches. The 18 lifecycle rows have no exact Pack FactType or Stormnight factory match. The four direct Construction EventSchema declarations are version 1 and retain their explicit source digests in the CSV.

Nine focused lifecycle modules returned `109 passed, 1 warning`. A seven-module wrapper/fragment-integrity selection returned `100 passed, 1 warning`, including persisted Construction due settlement and cancellation. Raw outputs are `F:/paralls-verification/thread-a/h7-obligation-lifecycle-trace-tests-20261213-01/pytest.log` and `F:/paralls-verification/thread-a/h7-obligation-forwarding-wrapper-tests-20261213-01/pytest.log`.

This closes only the bounded lifecycle-name slice. The 267-call writer-family inventory, all canonical mappings, shared EventStore capability enforcement, full backend, Harness `all`, integration, deployment, and M8 remain open.
