# M5-5 H7 Economy dynamic-prefix disambiguation

Date: 2026-12-14

## Scope

Rechecked two dynamic `gameplay.economy.*` string prefixes in the four-file Economy literal scan to distinguish command metadata and read/filter logic from persisted event candidates.

## Source evidence

- In `economy_runtime.py`, `_settle_family_exchange` interpolates `family_ref` into `GameplayCommandEnvelope.command_type` as `gameplay.economy.settle_{family_ref}`. Its only callers pass `declared_exchange@1` and `fixed_service_exchange@1`. The same method builds the persisted `event_specs` explicitly, including the fixed event `gameplay.economy.package_declared_negotiated_exchange_settled`. The dynamic command label therefore contributes no additional event type.
- In `econ1_economy_runtime.py`, `_settle` receives a concrete `event_type` from its callers and puts that value into the command payload. The `gameplay.economy.wage_` prefix occurs only in a subsequent `event.event_type.startswith(...)` condition that creates scoped wage outbox projections. It is a post-construction event filter, not an event constructor. The wage event values remain classified through their concrete writer calls.

## Resolution

Neither prefix adds a persisted event name beyond the existing 68-event append/owner-input reconciliation. The `settle_` occurrence is command metadata, and the `wage_` occurrence is an outbox projection filter. No writer classification, owner-input row, canonical mapping, or semantic decision changed.

## Verification

Static source inspection only. The current AST and snapshot reconciliation remains recorded in `m5-5-h7-economy-current-recheck-continuation-20261214.md`. No focused tests or runtime probe were needed because no runtime behavior changed.

## Remaining dependencies

The five Economy authority inputs, two semantic rulings, C-A-003 shared append-boundary decision, remaining H7 closure, and Architecture v2 acceptance remain open.
