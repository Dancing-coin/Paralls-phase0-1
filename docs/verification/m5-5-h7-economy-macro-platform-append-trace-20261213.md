# M5-5 H7 Economy Macro Platform append trace

Date: 2026-12-13  
Scope: resolve the Population aggregate-signal and regional macro-period close append paths in `EconomyMacroPlatformAuthority`.  
Classification: static writer, source, caller, reader/replay, catalog and Pack audit with focused existing tests. No runtime, schema, Pack or shared EventStore implementation changed.

## Writer mapping

`append_population_aggregate_signal` reads a public `gameplay.population.aggregate_published@1` event at its exact stream revision, projects its fields into an Economy signal payload, and appends `gameplay.economy.population_aggregate_signal_recorded@1` on the regional Economy stream with public visibility. `close_regional_macro_period` reads the existing regional signals, derives a close record and appends `gameplay.economy.regional_macro_period_closed@1` to the same regional stream with authority-only visibility.

`EconomyMacroProjector.rebuild` consumes both events. `EconomyMacroPlatformAuthority.replay` supports full and checkpoint-plus-tail reconstruction. Current source search found no caller of either public writer API under `backend/app`. The focused tests exercise public-source admission, stale-source rejection, deterministic close, idempotency, revision conflict and checkpoint replay.

## H7 evidence and owner input

`regional_macro_period_closed@1` has one exact contract in the Economy platform catalog and a v1 declaration in the separate general Economy schema helper. It has no Stormnight factory registration or exact Pack FactType mapping, so it is `contract-only` under the current coverage rule.

`population_aggregate_signal_recorded@1` has no exact contract in any of the six catalog partitions, no EventSchema helper declaration, no Stormnight factory registration and no exact Pack FactType mapping. It remains `unmapped`. The public Population source stream and the writer's code principal are implementation evidence. They do not establish canonical Owner, FactType, producer capability or a canonical cross-owner admission contract.

Owner input is needed to establish whether the Economy signal event is an admitted canonical fact derived from Population aggregate publication, and if so to name its exact contract, schema, Pack FactType and producer authority. No mapping is inferred in the CSV.

The direct append-payload classification now resolves the two `economy_macro_platform.py` rows to their fixed event names. They remain two append sites, and the 267-site inventory count is unchanged.

## Verification

- `test_economy_macro_platform.py`, `test_economy_platform_catalog.py` and `test_gameplay_event_schema_registry.py` returned `28 passed, 1 warning`.
- The six-partition contract join found one Economy contract for macro close and no exact contract for the Population aggregate signal.
- Exact Stormnight factory lookup returned absent for both events. Only the macro-close event has the separate v1 schema-helper declaration.
- Exact Pack FactType searches found no mapping.
- The external H7 CSV contains 212 unique rows across 26 columns with status counts 8 `canonical-evidence`, 123 `contract-only` and 81 `unmapped`.
- Harness `docs`, CSV, diff and post-ledger checks are recorded in H-A-1071 and H-A-1072 in `docs/v2-coordination/board.md`.

Economy writer discovery, canonical mappings and the shared append-boundary authority ruling remain open.
