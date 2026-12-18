# M5-5 H7 Economy multi-contract transaction matrix

Date: 2026-12-13  
Scope: the six Economy event types with more than one governed contract in the current A worktree.  
Classification: revised static source and contract-metadata audit. Contract overlap records coverage facts and does not by itself establish semantic conflict or require a ruling. No source, Pack, EventStore, common-boundary, ref, commit or push change was made.

## Evidence boundary

The source candidate set is the 38-event Economy persisted-batch inventory. The governed-contract crosswalk contains 26 matched event types. Six event types occur in more than one contract. The crosswalk supplies contract owner, projection scope, stream patterns and replay reader metadata, but it does not establish a canonical v2 Owner, Pack FactType or EventSchema mapping.

The raw crosswalk is `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-governed-contract-crosswalk.csv`. The append candidates are recorded in `economy-persisted-batch-candidates.csv` in the same directory. Source append and settlement paths are in `backend/app/gameplay/economy_runtime.py`, `backend/app/gameplay/econ1_economy_runtime.py` and `backend/app/gameplay/phase4_commerce.py`.

## Overlap matrix

| Event type | Contract overlap | Observed owner and scope metadata | Stream, writer or reader evidence | Mapping fields not established by overlap |
|---|---|---|---|---|
| `gameplay.economy.account_debited` | Commerce delivery, government tax, wage payment, reinforced-mill purchase, package-declared exchange, simple debt settlement | Catalog entries name Economy and Econ1 Economy with `authority_only` or `mixed` scope, and Debt for simple debt settlement. Direct-writer audit also found fixed-offer purchase outside this crosswalk. | Observed writers use `gameplay:economy`; batches and source evidence vary. Readers include Economy, Econ1 and Debt projections. | Canonical Owner, FactType, EventSchema, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping |
| `gameplay.economy.account_credited` | Same six catalog entries as `account_debited` | Same catalog metadata spread. The legacy FactType-domain mapping does not establish canonical identity. | Observed writers use `gameplay:economy`; batches and source evidence vary. Readers include Economy, Econ1 and Debt projections. | Canonical Owner, FactType, EventSchema, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping |
| `gameplay.economy.dynamic_quote_published` | Weather-front quote and weather-front quote fanout | Both catalog entries name Economy and `project` scope. | Generic publication appends one event. The weather-front single-quote path delegates to it. Fanout writes two quote-specific updates in one batch. Economy projection reads the event stream. | Canonical Owner, FactType, EventSchema, identity/stream, scope/visibility and authorized producer |
| `gameplay.economy.package_declared_negotiated_exchange_settled` | Reinforced-mill purchase and package-declared exchange | Both catalog entries name Economy and `authority_only` scope. | Generic and declared/fixed-service family paths append the event in atomic account debit/account credit/exchange batches on `gameplay:economy`. Reinforced-mill purchase calls the generic settlement. | Canonical Owner, FactType, EventSchema, identity/stream, scope/visibility and authorized producer |
| `gameplay.economy.tax_obligation_settled` | Government tax payment and tax-obligation lifecycle | Both catalog entries name Economy and `authority_only` scope. | Payment and obligation lifecycle references name separate contract/replay paths. Those references alone do not establish distinct canonical identities. | Canonical Owner, FactType, EventSchema, identity/stream, authorized producer and transaction mapping between payment and obligation lifecycle |
| `gameplay.economy.wage_accrued` | Branch-work wage admission and wage-accrual obligation | Both catalog entries name Econ1 Economy and `project` scope. | Obligation, commerce-labor, production-evidence and legacy paths write worker wage streams. Production-evidence accrual uses actor-scoped event visibility. Provenance and companion batch events differ. | Canonical Owner, FactType, EventSchema, identity/stream, authorized producer and visibility contract |

## Direct append evidence

- `economy_runtime.py` emits debit and credit pairs in exchange, purchase, tax and governed settlement batches. It also emits `tax_obligation_settled` in tax settlement and obligation terminal paths.
- `econ1_economy_runtime.py` emits `wage_accrued` through both direct settlement plans and the `_settle` helper. The same runtime emits wage debit and credit pairs.
- `phase4_commerce.py` maps debit and credit events into debt settlement plans. This is a writer path, not only a reader reference.
- `economy_runtime.py` constructs `dynamic_quote_published` event specifications and commits them through the quote publication path.
- The same Economy event literal reaches atomic batches from multiple source paths. This confirms overlap at the persisted-writer candidate level. It does not establish a canonical mapping, a semantic conflict or a requirement to split the event.

## Ruling packet

The Goal 2 H7 mapping requires authoritative per-event canonical Owner, FactType, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping. The contract crosswalk provides implementation metadata for some fields, while current source traces add writer-path evidence. Neither alone establishes the required canonical mapping. Multiple contract entries do not prescribe an event split, a shared identity rule or a semantic ruling. The shared EventStore capability decision remains a separate open boundary item.

H7 remains open for complete per-event mapping, writer/reader closure and the staged shared EventStore capability decision. Source traces recorded on 2026-12-13 are in `m5-5-h7-economy-account-credit-debit-source-evidence-20261213.md`, `m5-5-h7-economy-dynamic-quote-source-contract-20261213.md` and `m5-5-h7-economy-package-exchange-wage-source-contract-20261213.md`.
