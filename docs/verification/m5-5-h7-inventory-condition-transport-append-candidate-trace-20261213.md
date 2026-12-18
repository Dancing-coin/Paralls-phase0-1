# M5-5 H7 Inventory condition and transport append candidate trace

Date: 2026-12-13  
Scope: resolve the dynamic `_commit` append row in `InventoryConditionTransportAuthority` and reconcile its persisted event candidates.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append row

The row `inventory_condition_transport.py:77` is the authority's shared `_commit` helper. `record_condition` supplies the fixed event `gameplay.inventory.condition_recorded@1`. `begin_transport` supplies `gameplay.inventory.transport_in_transit@1`. `transition_transport` constructs `gameplay.inventory.transport_{status}@1` from the bounded `Literal["delivered", "lost", "rejected"]`, yielding three additional candidates.

The current `backend/app` search found no callers of `record_condition`, `begin_transport`, or `transition_transport`. The original focused test directly exercises condition recording, transport initiation, delivery transition, and full/checkpoint-tail replay. A 2026-12-14 follow-up now also invokes both lost and rejected transitions through the authority append path and checks their projected terminal status and full/checkpoint-tail replay equivalence.

The projector recognizes condition and all transport events, while `inventory_consumer_platform.py` reads `transport_delivered@1` for Economy and Organization consumer recipes. Those consumer reads are not additional producers. The source authority has one shared append site for this family.

## Candidate registry evidence

Added five unique event candidates to the cumulative H7 owner-input CSV. Exact joins against all six current `GovernedAuthorityContractCatalog` partitions found one contract for the condition event and one shared transport contract for each of the four transport events. All five have version 1 declarations in `register_general_inventory_platform_event_schemas`, with digest `sha256:general-inventory-platform:{event_type}:v1`. None has an exact Stormnight factory registration or Pack FactType mapping. Canonical Owner, FactType, primitive, stream, producer capability, and cross-owner transaction fields remain unset.

The cumulative owner-input CSV now has 278 unique event rows across 26 columns. The five added rows each reconcile to one exact governed contract and retain `contract-only` status because neither exact Pack FactType nor Stormnight factory mapping exists.

Created append-payload snapshot `20261213-08` from `20261213-07`. It retains 271 unique source keys and updates only the Inventory condition/transport helper row.

## Verification and limits

Python 3.12.2 focused condition/transport and Inventory platform tests returned `5 passed, 2 warnings` for the original selection. On 2026-12-14, the combined condition/transport and Inventory platform selection returned `8 passed, 1 warning` in 0.66 seconds. This follow-up executes `lost` and `rejected` through the authority append path and confirms the event type, projected terminal status, and full/checkpoint-tail projection equivalence. The raw log is `F:/paralls-verification/thread-a/inventory-transport-terminal-followup-20261214-01/pytest.log`. Static source and registry reconciliation confirmed the five bounded candidates, their one-contract counts, their general schema declarations, the absence of a Stormnight factory mapping, and the lack of app-tree callers for these writer APIs.

This resolves one append source row. It does not establish production invocation, canonical Owner/FactType mapping, authenticated producer capability, shared append-boundary enforcement, the remaining H7 append-site families, full backend acceptance, Harness `all`, or M8.

Evidence snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261213-08/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261213-08/owner-input-template.csv`
