# M5-5 H7 Economy governed-contract crosswalk

Date: 2026-12-12  
Scope: the 38 persisted-batch candidate event types from the Economy writer classification.  
Classification: static evaluation of `GovernedAuthorityContractCatalog.contracts()` against the candidate event set. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Coverage

| Catalog result | Count |
|---|---:|
| Candidate event types with at least one governed contract entry | 26 of 38 |
| Candidate event types with no governed contract entry | 12 of 38 |
| Candidate event types covered by more than one contract | 6 of 38 |

The twelve candidates with no catalog entry are:

`gameplay.economy.account_opened`, `gameplay.economy.business_period_closed`, `gameplay.economy.clearing_revalidated`, `gameplay.economy.commerce_obligation_recorded`, `gameplay.economy.delivery_obligation_updated`, `gameplay.economy.purchase_posted`, `gameplay.economy.sale_posted`, `gameplay.economy.scheduled_transfer_obligation_cancelled`, `gameplay.economy.scheduled_transfer_obligation_expired`, `gameplay.economy.scheduled_transfer_obligation_opened`, `gameplay.economy.scheduled_transfer_obligation_settled`, and `gameplay.economy.wage_overdue`.

The matched set includes the Economy wage payment, commerce-delivery payment, government tax payment, package-declared exchange, public-project budget reservation, dynamic quote, production-output market eligibility, scheduled-transfer policy, tax-obligation, branch-work wage and wage-accrual contracts. Account debit and credit are cross-family events and appear in multiple contracts, including the debt settlement contract.

Each matched catalog entry supplies an implementation-level `owner_ref`, contract kind, projection scope, stream patterns, receipt reader and replay reader. The extracted catalog therefore provides useful admission and reader metadata for 26 candidates. Six candidates have more than one contract because the same event participates in multiple settlement or lifecycle paths.

## Boundary with other registries

The catalog match is separate from the FactType and EventSchema probes. The current FactType probe still gives an explicit legacy domain only to `gameplay.economy.account_credited`, a schema-derived domain to `gameplay.economy.production_output_market_eligible@1`, and no direct FactType mapping for the other 36 candidates. None of the 38 candidates is returned by the probed `create_stormnight_event_schema_registry()` factory.

Consequently, a governed contract entry proves that the current source has admission metadata and named readers for that event path. It does not prove canonical v2 Owner declaration, Pack FactType registration, EventSchema factory registration or append capability enforcement. Multiple contract entries establish metadata overlap only. They do not by themselves establish conflicting event identities, require an event split or require a semantic ruling. Goal 2 still requires the authoritative per-event Owner, FactType, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping for trusted capability closure.

## Evidence and limits

Raw evidence is `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-governed-contract-crosswalk.csv`. The candidate input is `economy-persisted-batch-candidates.csv` in the same directory. The catalog source is `backend/app/gameplay/governed_contract_catalog.py` in the A worktree.

H7 remains incomplete pending authoritative event-to-Owner/FactType/EventSchema mapping, classification of the twelve uncatalogued candidates, per-event cross-owner transaction mapping where applicable and the staged common-boundary capability ruling.

## Bounded runtime verification

The existing governed-contract lookup, Economy catalog, production-output eligibility and tax-obligation suites returned `56 passed, 1 warning`, exit `0`, on the current A worktree with Python `3.12.2`, SQLite `3.43.1` and the A-worktree import path. Raw output is `F:/paralls-verification/thread-a/economy-h7-contract-crosswalk-tests-20261212-01/pytest.log`.

This verifies the existing catalog and the selected Economy contract paths. It does not turn the 26 catalog matches into canonical v2 Owner declarations or close the 12 uncatalogued candidates.
