# M5-5 H7 Economy canonical mapping gap and multi-contract audit

Date: 2026-12-12  
Scope: the 12 Economy persisted-batch candidates without a `GovernedAuthorityContractCatalog` entry, plus the Economy candidates covered by more than one governed contract.  
Classification: static registry and catalog audit. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Canonical mapping result

The 12 candidates remain without a complete v2 mapping in the current A worktree.

| Candidate set | Governed contract | Exact EventSchema in `create_stormnight_event_schema_registry()` | Pack FactType exact event row | Canonical Owner declaration/native subdomain | Separate lifecycle metadata |
|---|---:|---:|---:|---:|---:|
| `account_opened`, `business_period_closed`, `clearing_revalidated`, `commerce_obligation_recorded`, `delivery_obligation_updated`, `purchase_posted`, `sale_posted`, `wage_overdue` | no | no | no | no | no |
| `scheduled_transfer_obligation_opened`, `scheduled_transfer_obligation_settled`, `scheduled_transfer_obligation_cancelled`, `scheduled_transfer_obligation_expired` | no | no | no | no | `policy:economy_scheduled_account_transfer@1` |

The EventSchema registry factory contains one Economy-namespaced registration, `economy.random.command.requested@1`. The four scheduled-transfer events are present in the obligation lifecycle registry and replay participant metadata, but that registry does not establish a canonical Owner, FactType, EventSchema registration or shared EventStore capability authorization. `REGISTERED_OWNER_DECLARATIONS` includes `Economy` as an allowed identifier but has no Economy declaration, and `REGISTERED_OWNER_NATIVE_SUBDOMAINS` has no Economy entry. The current Pack FactType files contain no exact rows for the 12 event names.

The source-level producer, implementation principal, stream, reader and test evidence for each row remains in `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-uncatalogued-candidate-trace.csv`. This audit does not infer an Owner from implementation principal strings such as `actor_gameplay.economy_domain` or `actor_gameplay.econ1_economy_domain`.

## Multi-contract Economy events

The current governed catalog covers six Economy event candidates through more than one contract.

| Event | Contract refs | Observed contract metadata and limits |
|---|---|---|
| `gameplay.economy.account_debited` | `inf:economy-commerce-delivery-payment@1`, `inf:economy-government-tax-payment@1`, `inf:economy-wage-payment@1`, `inf:industrial-facility-reinforced-mill-flour-output-purchase@1`, `inf:package-declared-negotiated-exchange@1`, `inf:simple-debt-settlement@1` | Catalog entries name Economy, Econ1 Economy and Debt, with `authority_only` or `mixed` scope. Direct-writer audit found a fixed-offer path outside these entries. Overlap does not decide canonical Owner or identity. |
| `gameplay.economy.account_credited` | same six refs as `account_debited` | Same catalog metadata spread. The legacy FactType-domain mapping does not establish canonical Owner or identity. |
| `gameplay.economy.package_declared_negotiated_exchange_settled` | `inf:industrial-facility-reinforced-mill-flour-output-purchase@1`, `inf:package-declared-negotiated-exchange@1` | Both entries name Economy and `authority_only`. Generic and family settlement paths use this event in atomic exchange batches. Different contract boundaries do not by themselves imply different identities. |
| `gameplay.economy.tax_obligation_settled` | `inf:economy-government-tax-payment@1`, `inf:economy-tax-obligation@1` | Both entries name Economy and `authority_only`. Contract and replay references differ, which does not by itself establish a semantic conflict. |
| `gameplay.economy.dynamic_quote_published` | `inf:weather-front-economy-quote-fanout@1`, `inf:weather-front-economy-quote@1` | Both entries name Economy and project scope. Source tracing distinguishes generic single-event publication, delegated single quote and fanout batch. |
| `gameplay.economy.wage_accrued` | `inf:branch-work-wage-admission@1`, `inf:economy-wage-accrual-obligation@1` | Both entries name Econ1 Economy and project scope. Source tracing found multiple admission paths with differing provenance and actor-scoped visibility on production-evidence accrual. |

Catalog overlap is metadata evidence only. It does not establish whether a shared event is one Owner fact, separate facts or a cross-owner transaction, and it does not itself require a semantic ruling. Goal 2 requires per-event canonical Owner, FactType, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping. Those fields must be established from authoritative source and domain evidence before trusted capability closure can be assessed.

## Remaining decision inputs

- A canonical event-to-Owner, FactType, EventSchema, stream, scope, visibility and producer-principal table for the 12 uncatalogued candidates.
- Per-event canonical mappings, including the actual cross-owner transaction boundary and receipt relationship where source evidence shows multiple owners participate.
- The staged-migration ruling for capability enforcement at the shared `GameplayEventStore` append boundary.

No source, Pack, common boundary, ref, commit or push changed in this audit.
