# M5-5 H7 Economy runtime metadata crosswalk

Date: 2026-12-12  
Scope: the 38 persisted-batch candidate event types from the Economy writer classification.  
Classification: static AST extraction from the candidate writer functions. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Observed implementation metadata

The extraction follows the candidate rows back to their enclosing writer functions and records literal or class-level values visible in those functions. It reports implementation metadata only. A principal string is the current runtime submitter or fragment owner field. It is not treated as a canonical v2 Owner declaration.

| Observed field | Candidate event types with a value | Interpretation |
|---|---:|---|
| Principal or fragment owner string | 38 of 38 | Every candidate has an implementation principal path. Two account events are emitted by multiple principals. |
| Stream literal | 29 of 38 | The remaining values are dynamic variables, helper-derived streams or functions whose stream is supplied outside the candidate function. |
| Visibility literal | 23 of 38 | The remaining values are inherited from an event or helper, or are outside the extracted function body. |
| `projection_scope` literal | 12 of 38 | The field is attached to selected governed contract calls and is absent from many fragment builders. |

The observed principal families are `actor_gameplay.economy_domain`, `actor_gameplay.econ1_economy_domain`, and `actor_gameplay.government_institution_adapter`. `gameplay.economy.account_credited` and `gameplay.economy.account_debited` occur under all three families in the current source. `gameplay.economy.tax_due_recorded` is emitted by the government institution adapter. The remaining candidates are emitted through the Economy or legacy Econ1 implementation principals.

The source shows multiple implementation stream patterns. Economy-owned settlement events commonly use `gameplay:economy`. Wage lifecycle events use worker-specific `gameplay:economy:wage:{worker_ref}` streams. Legacy purchase and sale events use buyer or seller-specific Economy streams. Tax settlement reads a government treasury stream while writing the Economy stream. Commerce payment paths also pin Inventory and Economy streams. These vectors demonstrate cross-stream implementation dependencies and do not decide v2 ownership.

The extracted visibility values include `authority_only`, `project`, and `mixed`. The current source therefore has event-level visibility variation inside the same event family. The `mixed` value appears on legacy multi-stream wage settlement metadata. This is implementation evidence and does not establish a registered visibility policy or principal capability.

## Evidence and limits

Raw evidence is `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-runtime-metadata-crosswalk.csv`. The input candidate set is `economy-persisted-batch-candidates.csv` in the same directory.

The extraction does not prove that a principal is an Owner, that a stream is an Owner stream, or that a visibility value is authorized by an EventSchema. Dynamic values, inherited helper metadata, same-file reads, and cross-owner transaction semantics require caller-level review. The current FactType probe still maps only `account_credited` explicitly and `production_output_market_eligible@1` through schema-derived domain inference. H7 remains incomplete pending authoritative Owner/FactType/EventSchema mapping and the staged common-boundary capability ruling.
