# M5-5 H7 Economy reader/replay crosswalk

Date: 2026-12-12  
Scope: the 38 persisted-batch candidate event types identified in `m5-5-h7-economy-writer-classification-20261212.md`.  
Classification: static source-path and test-hit inventory. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Result

The crosswalk searched each candidate event type across `backend/app` and `backend/tests`, excluding the four writer/catalog files used to form the candidate set from the application-side reader count. A reader-side hit means a matching path whose filename indicates replay, consumer, projection, obligations, or one of the known Economy mirror/authority consumers. It is a source-path indicator, not proof that the event is consumed at runtime or that the reader is authoritative.

| Static result | Event types |
|---|---:|
| Application reader/replay candidate path hit | 24 of 38 |
| Test-file hit | 34 of 38 |
| No application reader/replay candidate path hit | 14 of 38 |
| No application reader/replay candidate path or test-file hit | 2 of 38 |

The two event types with neither a separate reader/replay candidate path nor a test-file hit in the searched tree are `gameplay.economy.delivery_obligation_updated` and `gameplay.economy.tax_payment_reversal_requested`. This is a limitation of the exclusion rule, not proof that the event is unread. `tax_payment_reversal_requested` is also referenced by compensation logic inside `economy_runtime.py`, which was excluded from the separate reader-file count because it is one of the candidate writer files. The other twelve events without a separate application reader-path hit have test references, but the references do not establish production replay or read authority.

The application-side positive set includes account debit/credit, tax and scheduled-transfer obligation lifecycle, wage lifecycle, dynamic quote publication, legacy bakery settlement events, and the identified generic Economy consumers. The exact path list is retained in the raw CSV.

## Evidence and limits

Raw evidence is `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-reader-replay-crosswalk.csv`. The input candidate set is `economy-persisted-batch-candidates.csv` in the same directory.

The scan does not prove that every hit is an active production reader, that a reader handles every payload version, that replay and live consumption agree, or that same-file reads cover a complete consumer contract. It also does not establish a canonical Owner, Pack FactType, stream, scope, visibility, principal or EventSchema authorization mapping, and it does not classify the 54 non-batch literals from the earlier 92-name inventory. H7 remains incomplete pending authoritative event-to-domain mapping, capability enforcement and complete writer/read/replay closure.
