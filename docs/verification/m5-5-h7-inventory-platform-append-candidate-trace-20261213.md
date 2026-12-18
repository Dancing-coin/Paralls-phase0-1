# M5-5 H7 Inventory platform append candidate trace

Date: 2026-12-13  
Scope: resolve the two dynamic append-helper rows in `InventoryPlatformAuthority` and reconcile their persisted event candidates.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append rows

| Source row | Resolved event candidates | Writer-path evidence |
| --- | --- | --- |
| `inventory_platform_runtime.py:174` `_commit` | `item_instantiated@1`, `lot_created@1`, `container_recorded@1`, `reservation_opened@1`, `reservation_consumed@1`, `reservation_released@1`, `reservation_expired@1`, `lot_split@1`, `lot_merged@1` | The fixed caller methods are `record_item`, `record_lot`, `record_container`, `open_reservation`, `split_lot`, and `merge_lots`. `transition_reservation` constructs the three terminal reservation events from its `Literal["consumed", "released", "expired"]` status. |
| `inventory_platform_runtime.py:184` `_commit_custody` | `custody_recorded@1`, `custody_transferred@1`, `custody_consumed@1` | The fixed callers are `record_custody`, `transfer_custody`, and `consume_custody`. Each constructs an atomic two-stream batch for the asset and container streams. |

The app-tree caller search found no calls to these Inventory platform writer APIs under `backend/app`. The focused runtime tests exercise container, item, lot, recorded custody, opened reservation, lot split, and lot merge writes. Transfer/consumption custody and reservation terminal transitions remain statically traced writer candidates without a test invocation in this selection.

The projector and schema helper also mention `custody_lost@1` and `custody_rejected@1`, but no direct writer method in this source emits either event. Those reader/schema references were not counted as producers. The unversioned `gameplay.inventory.item_instantiated` event from the legacy runtime remains a distinct candidate from `gameplay.inventory.item_instantiated@1`.

## Candidate registry evidence

Added 12 unique event candidates to the cumulative H7 owner-input CSV. The six-partition contract join found one exact contract for each of `item_instantiated@1`, `lot_created@1`, `container_recorded@1`, `custody_recorded@1`, and `reservation_opened@1`. The other seven have no exact contract. All 12 have direct v1 declarations in `register_general_inventory_platform_event_schemas`, with digest `sha256:general-inventory-platform:{event_type}:v1`. The Stormnight factory has no exact registration for these versioned events, and no exact Pack FactType mapping was found. Canonical Owner, FactType, primitive, stream, producer capability, and cross-owner transaction fields remain unset.

The cumulative owner-input CSV now has 273 unique event rows across 26 columns. Status counts are 11 `canonical-evidence`, 150 `contract-only`, and 112 `unmapped`. A current-source join against all six governed-contract catalog partitions found zero distinct-contract-count mismatches.

Created append-payload snapshot `20261213-07` from `20261213-06`. It retains 271 unique source keys and updates only the two Inventory platform helper rows. The dynamic `_commit` source row now lists its nine direct caller event types. `_commit_custody` retains its distinct row with its three fixed event types.

## Verification and limits

Python 3.12.2 runtime and presentation tests returned `5 passed, 2 warnings`. The runtime selection covers the sampled event writers and checkpoint/tail replay described above. The current `backend/app` search found no callers for these platform writer APIs.

This resolves the two source rows only. It does not establish production invocation, canonical Owner/FactType mapping, authenticated producer capability, shared append-boundary enforcement, the remaining H7 append-site families, full backend acceptance, Harness `all`, or M8.

Evidence snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261213-07/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261213-07/owner-input-template.csv`

## Current-head follow-up — 2026-12-14

Added a registry-backed focused runtime test in `backend/tests/test_inventory_platform_runtime.py` for the writer paths that were previously only statically traced. The test invokes `transfer_custody`, `consume_custody`, and `transition_reservation` for each of `consumed`, `released`, and `expired`. It verifies the custody transfer's two-stream pinned revisions and duplicate stream rows, the custody consumption event rows, all three terminal reservation event types and projected statuses, and checkpoint-plus-tail equivalence.

Verification on current A worktree HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` with the working-tree test change:

- `python -m pytest -q backend/tests/test_inventory_platform_runtime.py` — 4 passed.
- `git diff --check -- backend/tests/test_inventory_platform_runtime.py` — passed.

This upgrades those candidates from static writer-path evidence to focused authority-method append evidence. It does not establish production caller reachability, canonical Owner or FactType mapping, producer capability, or shared append-boundary enforcement.
