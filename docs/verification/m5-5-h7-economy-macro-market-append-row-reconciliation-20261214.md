# M5-5 H7 Economy Market and Macro append-row reconciliation — 2026-12-14

## Scope

Resolved the remaining generic append-path descriptions for the three Economy Market Platform rows and two Economy Macro Platform rows in the current H7 append crosswalk. This is source/caller/consumer and snapshot evidence. No runtime, schema, Pack, canonical mapping, or shared EventStore policy changed.

## Writer and consumer mapping

| Writer | Persisted event | Source and consumer evidence |
| --- | --- | --- |
| `EconomyMarketAuthority.record_quote` | `gameplay.economy.market_quote_recorded@1` | Constructs the fixed quote event, appends to the quote stream with project visibility, and is consumed by `EconomyMarketProjector.rebuild`. No `backend/app` caller was found. |
| `EconomyMarketAuthority.record_order` | `gameplay.economy.market_order_recorded@1` | Constructs the fixed order event, appends to the order stream with project visibility, and is consumed by `EconomyMarketProjector.rebuild`. No `backend/app` caller was found. Its contract and canonical mapping remain subject to the existing owner ruling. |
| `EconomyMarketAuthority.record_clearing` | `gameplay.economy.market_clearing_recorded@1` | Rebuilds quote/order projection state, pins the source revision vector, then appends the fixed clearing event with project visibility. `EconomyMarketProjector.rebuild` consumes it. No `backend/app` caller was found. |
| `EconomyMacroPlatformAuthority.append_population_aggregate_signal` | `gameplay.economy.population_aggregate_signal_recorded@1` | Validates a public Population aggregate event at its exact source revision, then appends one public regional Economy signal. Macro projection and replay consume it. No `backend/app` caller was found. |
| `EconomyMacroPlatformAuthority.close_regional_macro_period` | `gameplay.economy.regional_macro_period_closed@1` | Reads regional signals, derives the close projection, then appends one authority-only regional Economy close event. Macro projection and replay consume it. No `backend/app` caller was found. |

The exact governed-contract and schema/Pack gaps remain as recorded in the existing Market and Macro trace reports. In particular, this row-resolution update does not settle the contract for `market_order_recorded@1` or establish canonical authority for `population_aggregate_signal_recorded@1`.

## Snapshot reconciliation

Append snapshot `20261214-87` retains all 271 rows and changes only the `resolution` cells for the five rows above from generic fixed-event helper descriptions to the source/caller/consumer mapping in this report. Paired owner-input snapshot `20261214-85` is unchanged.

The Economy event sets still match exactly across 33 append rows and 68 owner-input names. There are zero append-only and zero owner-input-only names. Classification remains 47 `contract-only` and 21 `unmapped`; decision counts remain 61 `source-contract-evidence`, five `authority-input-required`, and two `semantic-ruling-required`.

Reproducible update script and manifest are in `F:/paralls-verification/thread-a/economy-macro-market-append-resolution-20261214-01/`. The new append CSV is `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-87/append-payload-classification.csv`. The manifest records input, output, source, owner-input, and full-backend-log hashes and asserts that only the five intended rows changed.

The full backend suite passed on this A worktree as recorded in H-A-1203. This update does not close the five Economy authority inputs, two semantic rulings, C-A-003, full H7 append-family closure, or Architecture v2 acceptance.
