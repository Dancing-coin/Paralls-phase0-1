# M5-5 H7 Economy Platform runtime append candidate trace

Date: 2026-12-13  
Scope: classify the eight event types passed to `EconomyPlatformAuthority._commit` in `backend/app/gameplay/economy_platform_runtime.py`.  
Classification: source, call-site, reader and catalog evidence. No Economy runtime, schema, Pack, Owner declaration, or shared append boundary changed.

## Persisted candidates

| Event | Candidate origin | App caller evidence | Governed contract | EventSchema helper | Pack FactType | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `currency_issuance_recorded@1` | `record_currency_issuance` | No app caller; macro projector reads it | `inf:economy-currency-issuance@1` | General Economy v1 declaration | No exact mapping | `contract-only` |
| `population_market_signal_recorded@1` | `record_population_market_signal` | No app caller | None | General Economy v1 declaration | No exact mapping | `unmapped` |
| `fx_fixing_recorded@1` | `record_fx_fixing` | No app caller; macro projector reads it | `inf:economy-fx-fixing@1` | General Economy v1 declaration | No exact mapping | `contract-only` |
| `ledger_posted@1` | `record_ledger_posting` | No app caller | `inf:economy-account-ledger@1` | General Economy v1 declaration | No exact mapping | `contract-only` |
| `hold_recorded@1` | `record_hold` | No app caller | None | General Economy v1 declaration | No exact mapping | `unmapped` |
| `obligation_recorded@1` | `record_obligation` | No app caller | `inf:economy-hold-obligation@1` | General Economy v1 declaration | No exact mapping | `contract-only` |
| `organization_recipe_accepted@1` | `accept_ogs_organization_commitment` | No app caller; test-only invocation found | None | General Economy v1 declaration | No exact mapping | `unmapped` |
| `government_recipe_accepted@1` | `accept_ogs_government_enforcement` | No app caller; test-only invocation found | None | General Economy v1 declaration | No exact mapping | `unmapped` |

The append-payload inventory row at `economy_platform_runtime.py:135` resolves to these eight fixed event names. `_commit` creates one authority-only event batch on `gameplay:economy:{subject_ref}` and pins source revision metadata when the caller supplies it. The exact catalog contracts cover currency issuance, FX fixing, account ledger posting and hold obligations. The remaining four events have no exact governed-contract entry in the six searched catalog partitions.

`register_general_economy_platform_event_schemas` declares version 1 schemas for all eight event names. That helper is distinct from the Stormnight factory, where no exact registrations were found. Exact Pack FactType mapping was also absent for all eight. The CSV therefore leaves canonical Owner, FactType, stream identity and producer capability fields empty, including for rows with contract evidence.

`EconomyPlatformProjector.rebuild` consumes all eight event types. The macro projector also reads currency issuance and FX fixing. `organization_government_social_recipes.py` provides read-only admission vocabulary for the two recipe paths. Those recipe checks do not append, and no current `backend/app` caller of the Economy acceptance APIs was found. Tests exercise API behavior but do not establish production app callers. No matching replay participant registration was found for this owner-local projector.

The H7 owner-input CSV now has 220 unique rows across 26 columns. Status counts are 8 `canonical-evidence`, 127 `contract-only`, and 85 `unmapped`. The direct append-payload classification remains at 267 rows and its `economy_platform_runtime.py:135` entry now resolves all eight candidates.

## Verification and limits

The exact six-partition contract joins, Stormnight factory search, Pack FactType search, source call-site search, and projector/replay registration search are recorded in the external owner-input and append-payload CSVs. Focused tests and Harness `docs` are recorded in the A board after completion.

This source trace does not establish canonical v2 mappings or producer authority for any candidate. The four contract gaps require authority input before canonical mappings can be assigned. Full 267-site closure, shared append-boundary capability enforcement, broader Architecture v2 acceptance, full backend, Harness `all`, integration and deployment remain open.
