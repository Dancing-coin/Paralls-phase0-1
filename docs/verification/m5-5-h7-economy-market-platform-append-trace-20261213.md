# M5-5 H7 Economy Market Platform append trace

Date: 2026-12-13  
Scope: resolve the quote, order and clearing writer methods in `EconomyMarketAuthority`, then compare their exact persisted event names with H7 registries and catalog contracts.  
Classification: static writer, caller, reader/replay, catalog and Pack audit with focused existing tests. No runtime, schema, Pack or shared EventStore implementation changed.

## Writer mapping

Each public Market method passes one fixed event name to `_build_batch` and appends the resulting batch. The owner fragment repeats that event and records project visibility.

| Writer method | Persisted event | Exact governed contract | Stream pattern in contract |
| --- | --- | --- | --- |
| `record_quote` | `gameplay.economy.market_quote_recorded@1` | `inf:economy-quote-order@1` | `gameplay:economy:market:quote:{subject_ref}` |
| `record_order` | `gameplay.economy.market_order_recorded@1` | None | None |
| `record_clearing` | `gameplay.economy.market_clearing_recorded@1` | `inf:economy-deterministic-clearing@1` | `gameplay:economy:market:clearing:{subject_ref}` |

`EconomyMarketProjector.rebuild` consumes all three records. The clearing writer reads the current projection and pins the quote/order stream revision vector into its batch. Current `backend/app` search found no callers of `record_quote`, `record_order` or `record_clearing`. Tests exercise the quote/order/clearing append sequence, duplicate and revision behavior, and checkpoint-tail projection.

## Catalog gap requiring owner input

The `inf:economy-quote-order@1` catalog row lists only `market_quote_recorded@1`. The same owner-local authority persists `market_order_recorded@1`, and clearing reads those orders to construct matches. The order event has no exact governed contract in any of the six catalog partitions. Its source occurrence in a sibling contract family is insufficient to assign the missing contract or canonical FactType.

Owner input is needed on whether `market_order_recorded@1` should be added to `inf:economy-quote-order@1`, or whether it requires a separate exact governed contract with its own canonical FactType and producer capability. Both decisions must establish the event's authority and visibility contract. No choice is inferred in the CSV. The event remains `unmapped` with canonical fields blank.

All three names have exact v1 declarations in `register_general_economy_platform_event_schemas`, a helper used by tests and separate from the Stormnight factory. None has a Stormnight factory registration or exact Pack FactType mapping. The quote and clearing rows remain `contract-only`. Their observed stream, projection and visibility evidence does not establish canonical v2 stream identity or Owner mappings.

The external append-payload classification now resolves the `economy_market_platform.py` rows for `record_quote`, `record_order` and `record_clearing` to their respective fixed event names. The direct syntax inventory remains 267 rows.

## Verification

- `test_economy_market_platform.py`, `test_economy_platform_catalog.py` and `test_gameplay_event_schema_registry.py` returned `28 passed, 1 warning`.
- The six-partition catalog join found one Economy platform contract for quote and clearing. It found no contract for order.
- Exact Stormnight factory lookup returned absent for all three. The separate general Economy schema helper declares each at v1.
- Exact Pack FactType searches found no mapping.
- The external H7 owner-input CSV contains 210 unique rows across 26 columns with status counts 8 `canonical-evidence`, 122 `contract-only` and 80 `unmapped`.
- Harness `docs`, CSV, diff and post-ledger checks are recorded in H-A-1068 and H-A-1069 in `docs/v2-coordination/board.md`.

The order contract assignment is an explicit owner-review item. Economy writer discovery, canonical mappings and the shared append-boundary authority ruling remain open.
