# M5-5 H7 obligation append forwarding wrappers

Date: 2026-12-13  
Scope: classify `commit_obligation_batch(batch)` direct append rows from the current H7 direct-syntax inventory by wrapper, fragment validation, event-family admission, and app callers.  
Classification: bounded static source/call-chain audit with focused wrapper tests. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Inventory rows

The current direct-syntax inventory contains five `commit_obligation_batch` append rows. Each method forwards its already-built `AtomicEventBatch` to an EventStore. All five compare submitted events to their retained `OwnerAuthorizedFragment.event_specs` and check expected stream revisions against the fragments. The methods differ in their owner/stream scope and governed-contract checks.

| Wrapper | Owner/stream checks | Contract admission in wrapper | App caller evidence |
| --- | --- | --- | --- |
| `ConstructionProductionAuthority.commit_obligation_batch` | Requires non-empty owner fragments, Construction principal strings, Construction stream prefix, exact fragment/event/visibility equality, and matching expected revisions. | Checks `inf:construction-maintenance-state-expiry@1` for maintenance event types. The Construction due terminal pair has no direct contract check in this method. | `SemanticSettlementAuthority.settle_registered_construction_maintenance_state_action`. Due settlement/cancellation builder APIs have no caller found in `backend/app`. |
| `EcologyHazardAuthority.commit_obligation_batch` | Requires non-empty Ecology-owned fragments, Ecology stream prefix, exact fragment/event/visibility equality, and matching expected revisions. | Selects frost or drought lifecycle contract when corresponding event names are present, then checks the exact submitted family. | `EcologyTemporalConsumer.advance`. |
| `EconomyAuthority.commit_obligation_batch` in `econ1_economy_runtime.py` | Requires non-empty wage-owner fragments, wage stream prefix, exact fragment/event/visibility equality, and matching expected revisions. | Requires `inf:economy-wage-accrual-obligation@1` for the full submitted batch. | No caller was found under `backend/app`. Tests invoke the API. |
| `EconomyAuthorityService.commit_obligation_batch` in `economy_runtime.py` | Requires non-empty Economy-owner fragments, exact Economy ledger stream, exact fragment/event/visibility equality, and matching expected revisions. | No direct catalog operation check in this wrapper. Temporal producers plan from registered scheduled-transfer and tax lifecycle contracts before invoking it. | `EconomyTemporalConsumer.advance`. |
| `SurvivalAuthority.commit_obligation_batch` | Requires non-empty Survival-owner fragments, Survival stream prefix, exact fragment/event/visibility equality, and matching expected revisions. | Requires `inf:survival-state-expiry@1` for the full submitted batch. | `ContinuityMergeAuthority` released-state settlement and `SemanticSettlementAuthority` state-action cancellation. |

The call-site inventory classifies these as append-forwarding methods because their argument is the local `batch` parameter and contains no resolvable event literals. Event candidates must be traced from the fragment builders and coordinators that supply these batches. The owner principal in a fragment and `IdempotencyRecord.principal_ref` remain values carried by the batch. These wrapper checks do not provide caller-authenticated L3 authority at the common append boundary.

## Verification

The seven-module focused wrapper/lifecycle selection returned `100 passed, 1 warning`, including owner fragment integrity, coordinator zero-write behavior, Construction due settlement/cancellation, Construction maintenance, Ecology frost, Economy scheduled transfer and wage, and Survival lifecycle. Raw output: `F:/paralls-verification/thread-a/h7-obligation-forwarding-wrapper-tests-20261213-01/pytest.log`.

The classification covers these five wrapper rows only. The remaining direct append-site families, aliases, dynamic dispatch, candidate-event mappings, shared EventStore capability ruling, full backend, Harness `all`, integration, deployment, and M8 remain open.
