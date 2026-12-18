# M5-5 H7 Inventory runtime append candidate trace

Date: 2026-12-13  
Scope: resolve Inventory runtime append-payload candidates and update the external H7 owner-input and append-payload inventories.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append rows

| Source row | Persisted event candidates | Writer-path evidence |
| --- | --- | --- |
| `inventory_runtime.py:1182` `reserve_item` | `gameplay.inventory.reservation_created` | Constructs a fixed one-event batch. The app search found callers in the phase-4 commerce and bakery reference paths. |
| `inventory_runtime.py:1267` `consume_reservation` | `gameplay.inventory.reservation_consumed` | Constructs a fixed one-event batch. The app search found bakery reference callers. |
| `inventory_runtime.py:1312` `release_reservation` | `gameplay.inventory.reservation_released` | Constructs a fixed one-event batch. The app search found a bakery reference caller. |
| `inventory_runtime.py:1522` `record_reinforced_mill_flour_output_receipt` | `gameplay.inventory.mill_flour_output_received@1` | Validates certified mill output before constructing the receipt. No caller was found under `backend/app`. The exact candidate has one governed contract. |
| `inventory_runtime.py:1686` `record_grain_harvest_custody_receipt` | `gameplay.inventory.grain_harvest_received@1` | Validates the grain-harvest source before constructing the receipt. No caller was found under `backend/app`. The exact candidate has one governed contract and a separate INF-3AB schema declaration. |
| `inventory_runtime.py:1931` `settle_harvest_to_custody` | `gameplay.inventory.harvest_received@1` | Resolves admitted harvest-to-custody content before constructing the receipt. No caller was found under `backend/app`. The exact candidate has one closed-family contract. |
| `inventory_runtime.py:2847` `_append` | `container_created`, `item_instantiated`, `item_moved`, `commerce_capacity_reserved`, `output_received` | This helper serializes caller-supplied fixed batches. Its five source methods are `create_container`, `instantiate`, `move`, `reserve_commerce_capacity`, and `record_output_receipt`. App call sites exist for these methods in reference gameplay and phase-4 commerce paths. The helper remains one source row, while the five event candidates remain distinct. |

The already-resolved `settle_production_output_custody` row at line 2296 remains separate. `production_output_received@1` is the generic certification-custody event and is distinct from `mill_flour_output_received@1`.

## Candidate registry evidence

Added 11 unique persisted event candidates to the cumulative H7 owner-input CSV. Exact six-partition catalog joins found one contract each for the mill-flour, grain-harvest, and harvest-to-custody candidates. The other eight have no exact governed contract. The Stormnight factory has exact registrations for `container_created`, `item_instantiated`, and `item_moved`. The grain-harvest schema helper declares version 1 with digest `sha256:inf3ab:inventory:grain-harvest-received:v1`; this declaration is not a Stormnight factory registration. No exact Pack FactType mapping was found for the 11 additions. Canonical Owner, FactType, primitive, stream, producer capability, and cross-owner transaction fields remain unset.

The cumulative owner-input CSV now contains 261 unique event rows across 26 columns. The candidate status counts are 11 `canonical-evidence`, 145 `contract-only`, and 105 `unmapped`. The 11 new rows individually reconcile against all six contract partitions and the current Stormnight factory registration.

Created the versioned 271-row append-payload snapshot `20261213-06` from `20261213-05`. It updates only the seven Inventory source rows above. The six direct writer rows map to their fixed events, while the helper row retains its shared-helper identity and lists its five caller-resolved events. All other source keys and values are unchanged.

## Verification and limits

Python 3.12.2 focused Inventory, reservation, incremental authority, production-output custody, mill-flour, grain-harvest, and harvest-to-custody suites returned `55 passed, 2 warnings`.

Static reconciliation confirmed 271 unique append source keys, exactly seven changed Inventory rows, and no missing or newly introduced source keys. The owner-input validation confirmed 261 unique event names and 26 columns, with zero distinct-contract-count mismatches across the six current catalog partitions. These source traces do not establish canonical Owner/FactType mapping, authenticated producer capability, shared append-boundary enforcement, the remaining H7 append-site families, full backend acceptance, Harness `all`, or M8.

Evidence snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261213-06/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261213-06/owner-input-template.csv`
