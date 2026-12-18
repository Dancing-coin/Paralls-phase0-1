# M5-5 H7 Economy candidate-family trace

Date: 2026-12-12  
Scope: A mixed worktree `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; seven Economy candidates in the 89-name crosswalk, current registry probe, source and consumer search, and focused tests.  
Classification: current worktree tests verified; event paths and current registry state statically verified; H7 authorization and full Economy writer closure remain incomplete.

## Candidate set and mappings

The existing 89-name crosswalk includes seven `gameplay.economy.*` event candidates: `account_credited`, `account_debited`, `dynamic_quote_published`, `package_declared_negotiated_exchange_settled`, `production_output_market_eligible@1`, `purchase_posted`, and `wage_accrued`.

The current A registry probe reports:

| Event | Schema declaration | Stormnight factory | `FACT_TYPE_REGISTRY` result |
|---|---|---|---|
| `account_credited` | no exact EventSchema | no | domain `economy` via explicit legacy mapping |
| `account_debited` | no exact EventSchema | no | unmapped |
| `dynamic_quote_published` | no exact EventSchema | no | unmapped |
| `package_declared_negotiated_exchange_settled` | no exact EventSchema | no | unmapped |
| `production_output_market_eligible@1` | yes, exact schema declaration | no | domain `economy` via schema-derived mapping |
| `purchase_posted` | no exact EventSchema | no | unmapped |
| `wage_accrued` | no exact EventSchema | no | unmapped |

The `register_inf2ao_production_output_market_eligibility_event_schemas()` helper exists, but `create_stormnight_event_schema_registry()` does not call it. Separately, `register_general_economy_platform_event_schemas()` declares a different platform-event bundle, but that helper is not called by this factory either. A `FACT_TYPE_REGISTRY` domain result does not itself establish the canonical v2 Owner or Pack FactType for a persisted event.

## Writer, reader and replay evidence

- `account_debited` and `account_credited` are emitted by legacy `econ1_economy_runtime.py`, current `economy_runtime.py`, and multi-stream settlement code. Additional cross-domain use is in `phase4_commerce.py`. The event names alone do not identify one single writer principal or canonical FactType.
- `dynamic_quote_published` is written by `EconomyAuthorityService` and is consumed by Ecology's weather/market projection path. Source tests include `test_ecology_consumer_platform.py` and `test_infra_ecology_weather_front_economy_quote_fanout.py`.
- `package_declared_negotiated_exchange_settled` is committed with account debit/credit in exchange settlements. The focused declared-exchange tests exercise this combined event batch.
- `production_output_market_eligible@1` is written by the INF-2AO Economy eligibility authority. The exact schema is declared at `event_schema_registry.py:108-120`; its registration helper is at `:571-580`. Its current tests verify the EventSchema helper/contract, but the Stormnight factory probe shows it is absent there.
- `purchase_posted` and `wage_accrued` are legacy `econ1_economy_runtime.py` outputs. Wage evidence is read by production wage consumer paths.
- Account events are reduced by Economy projection code. `EconomyTemporalReplayParticipant` has explicit debit/credit replay tests. The source search and exact callsites are retained in `F:/paralls-verification/thread-a/economy-h7-current-20261212-01/economy-family-rg.log`.

The focused seven-file suite returned `79 passed, 1 warning in 2.23s`, exit `0`. It covers INF-2AO eligibility, declared exchange, production wage consumer, Economy legacy settlement, tax/account admission, Ecology quote consumption, and Economy temporal replay. This validates those current mixed-worktree paths only. It does not establish EventStore L3 authorization, all event-family closure, production graph delivery, clean-checkout or integration behavior.

Registry probe raw output is `F:/paralls-verification/thread-a/economy-h7-current-20261212-01/registry-probe.log`. It confirms A-worktree `app.__file__`, schema declaration, factory registration and FactType-domain results for the seven candidates. Pytest output and F-rooted temp are in the same directory.

## H7 disposition and limits

The candidate-family trace reveals incomplete schema/domain registration for several persisted economy events and separate legacy/current writer paths. No Owner or FactType mappings were fabricated from event prefixes or runtime class names. Additional economy event names appear in dynamic/helper append paths beyond these seven candidates; the 89-name crosswalk therefore remains a candidate subset rather than complete Economy writer closure.

No runtime, schema, Pack, test, or reference file was changed. The common EventStore capability decision and staged producer migration remain outstanding. The H7 audit must continue with the remaining Economy dynamic writers and the other event families before mandatory capability enforcement can be activated.

## Economy source-literal surface follow-up — H-A-875

An AST scan of `economy_runtime.py`, `econ1_economy_runtime.py`, `phase4_commerce.py`, and `event_schema_registry.py` found 268 occurrences of 92 unique strings beginning `gameplay.economy.`. The values include command names, persisted-event names, schema declarations and dynamic prefixes, so the 92 count is a source-literal surface rather than a writer count. Joining these strings to the current A registries found 21 declared schema literals, 22 FactType-domain mappings, and zero exact registrations in `create_stormnight_event_schema_registry()`. That factory result is specific to the factory probed. It does not classify other registries or prove each literal is a persisted FactType.

Raw CSV with source lines, containing functions, schema flag, factory membership and FactType-domain result: `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-runtime-registry-crosswalk.csv`. AST literal inventory: `economy-runtime-literals.csv`; counts: `registry-summary.txt` and `summary.txt`. A-worktree import identity is recorded in both summaries. This widens the candidate source set for event-by-event classification; no writer or Owner closure is claimed.
