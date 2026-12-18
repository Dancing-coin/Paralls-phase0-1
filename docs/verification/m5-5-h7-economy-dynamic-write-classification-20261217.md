# M5-5 H7 Economy dynamic-write classification

Date: 2026-12-17  
Scope: classify the current Economy `append_batch` surface by fixed event selection, batch forwarding, read/replay/reference use, command metadata, schema declarations, and dynamic prefixes.  
Classification: static AST and bounded in-repository caller evidence. No Economy runtime, EventStore policy, schema, Pack mapping, or test source changed.

## Source identity

The scan covers the four sources used by the H7 refresh.

| Source | SHA-256 |
| --- | --- |
| `backend/app/gameplay/economy_runtime.py` | `b3b5f7166296d65febe715921f9be64092a0fb5a80889fd337cddfd86a5d1a18` |
| `backend/app/gameplay/econ1_economy_runtime.py` | `4e913b2c978ddc805493df6ddb359fe0a56a1650b7e6b5325f03f9f063c7a315` |
| `backend/app/gameplay/phase4_commerce.py` | `13f24903a953b7dc25921a738b587f65f01aeb47c3f7dce38114f135668fd961` |
| `backend/app/gameplay/event_schema_registry.py` | `447f566ac45441e745d5851a2052f9d31dbae6e5f9584e5e1a6f1049b22d50b7` |

The four-file scan returns 268 literal occurrences and 92 distinct `gameplay.economy.*` strings. It finds 24 direct `append_batch` call sites. The raw scan and function contexts are retained in `G:/paralls-verification/thread-a/h7-economy-append-context-20261217-01/`.

## Append boundary classification

Thirteen call sites contain fixed Economy event literals or fixed command metadata in the enclosing function. Eleven call sites receive a prebuilt batch, fragment, event collection, or dynamic event value and therefore require caller or helper tracing before assigning an event producer.

### Fixed event selection observed at or immediately around the append site

- `settle_random_business` selects `random_entropy_anchor_created@1` and `random_result_committed@1` in separate batches.
- `settle_package_declared_negotiated_exchange` selects `account_debited`, `account_credited`, and `package_declared_negotiated_exchange_settled`.
- `open_tax_obligation` selects `account_opened`, `tax_due_recorded`, `tax_obligation_opened`, and the conditional `tax_obligation_payer_bound`.
- `record_production_output_market_eligibility` selects `production_output_market_eligible@1`.
- `_settle_family_exchange` selects the same debit, credit, and negotiated-exchange events. Its interpolated `settle_{family_ref}` value is command metadata.
- `publish_dynamic_quote` and `settle_weather_front_quote_fanout` select `dynamic_quote_published`.
- `open_wage_obligation` selects `wage_obligation_opened`.
- `settle_production_evidence_wage_accrual` selects `wage_accrued`.
- `settle_scheduled_procurement` selects `purchase_posted`.
- `pay_wage` selects `wage_paid`, `account_debited`, and `account_credited`.
- `phase4_commerce.commit_candidate` selects `clearing_revalidated`. Its `clearing_revalidate` value is command metadata.

The same fixed literals also occur in rebuild, projection, lifecycle, contract, or replay branches. Those consumer occurrences do not create additional writers.

### Batch and fragment forwarding sites

The following append sites call the common store with values assembled elsewhere.

- Economy obligation batch commit forwards a supplied `AtomicEventBatch`.
- Commerce delivery payment and tax payment helpers forward owner-authorized fragments.
- Public project budget helper forwards a settlement plan selected by its caller.
- Account settlement forwards caller-provided `event_specs`.
- The Economy `_append` helper forwards an already-built event list. Its two current callers construct `dynamic_order_submitted` and `tax_due_recorded` respectively.
- Econ1 obligation commit forwards a supplied batch.
- Econ1 wage `_settle` forwards a concrete `event_type` supplied by its callers. The `wage_` prefix is only a later outbox filter.
- Both Phase 4 fragment commit helpers forward their fragments. Their callers provide the event mapping and proposal set.

These forwarding sites are producer-path evidence for their callers or fragments. They are not independent event identities and must not be counted as extra producers.

## Non-writer literal groups

- Command labels include `open_account`, `pay_wage`, `settle_scheduled_procurement`, `publish_dynamic_quote`, `clearing_revalidate`, and related command identifiers. They describe ingress metadata.
- Schema-only names are the 19 `@1` strings declared in `event_schema_registry.py`. A declaration does not establish a current append call, Pack FactType, or canonical Owner.
- `settle_` is an interpolated command prefix used by `_settle_family_exchange`.
- `wage_` is an event-type filter used after Econ1 event construction.
- Rebuild, projection, lifecycle, replay, contract, and validation references remain read or reference evidence even when they share the same literal as a writer.

## Reconciliation with the H7 ledger

The append-source and owner-input snapshots still reconcile to the same 68 Economy event names. Existing classification remains 47 `contract-only` and 21 `unmapped`. The scan adds no event name and does not change any canonical Owner, FactType, primitive, stream, source authority, scope, visibility, capability, or production-reachability field.

The five authority-input rows remain `government_recipe_accepted@1`, `hold_recorded@1`, `organization_recipe_accepted@1`, `population_aggregate_signal_recorded@1`, and `population_market_signal_recorded@1`. The two semantic rulings remain `market_order_recorded@1` and `purchase_posted`. C-A-003 still covers the shared append-boundary ownership and capability decision.

## Limits and verification

This is static source evidence. It does not prove external callers, dynamic dispatch outside the scanned forms, production deployment reachability, or the pending canonical and authority decisions. No focused pytest was required because no runtime or test source changed.

The source scan inputs and machine outputs are retained at `G:/paralls-verification/thread-a/h7-economy-append-context-20261217-01/`. A Harness `docs` run and `git diff --check` are required after this ledger entry.
