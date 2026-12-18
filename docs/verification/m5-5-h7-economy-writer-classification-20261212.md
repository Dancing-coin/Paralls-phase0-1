# M5-5 H7 Economy persisted-writer classification

Date: 2026-12-12  
Scope: A mixed worktree `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; continuation of H-A-875/H-A-876.  
Classification: static source and AST evidence. No runtime, EventStore, schema, Pack or Owner contract was changed.

## Counts

The preceding four-file scan found 268 occurrences of 92 distinct strings beginning with `gameplay.economy.`. The literal surface includes commands, persisted event names, schema identifiers, dynamic prefixes and read/projection references.

The follow-up batch scan covers `economy_runtime.py`, `econ1_economy_runtime.py` and `phase4_commerce.py` and found 62 candidate rows representing 38 distinct event types.

| Evidence shape | Rows | Distinct event types | Interpretation |
|---|---:|---:|---|
| `event_specs` | 39 | 24 | Explicit event entries in a fragment or batch specification. Persisted-writer candidate. |
| `event_mapping` | 4 | 4 | Event type selected by a settlement-plan mapping. Persisted-writer candidate when the plan is committed. |
| `command_payload_event_type` | 5 | 5 | Event type carried into a command payload later converted to an atomic batch. Persisted-writer candidate. |
| `event_type_kwarg` | 14 | 12 | Event type passed to a helper or fragment builder. Candidate input whose callers need tracing. |

The first three shapes union to 29 distinct event types. Nine additional types occur only as helper parameters. The remaining 54 literals from the 92-name source surface were not found in a persisted batch candidate row. They remain command, schema, projection, replay, validation or dynamic-prefix references until a separate append path proves otherwise.

## Candidate event types and registry state

Among the 38 persisted-batch candidates, the current registry probe reports one explicit legacy FactType-domain mapping and one schema-derived mapping. The other 36 candidates are currently unmapped by the probed `FACT_TYPE_REGISTRY` path. None of the 38 candidates is returned by `create_stormnight_event_schema_registry()`.

| Registry result | Count | Event types |
|---|---:|---|
| Explicit legacy FactType domain `economy` | 1 | `gameplay.economy.account_credited` |
| Schema-derived FactType domain `economy` | 1 | `gameplay.economy.production_output_market_eligible@1` |
| Unmapped by the current FactType probe | 36 | All remaining candidate types in the raw CSV |
| Exact registration in the probed Stormnight factory | 0 | None |

The schema-derived eligibility event has a registration helper, but the Stormnight factory does not call that helper. The legacy account mapping and schema-derived mapping identify registry visibility only. They do not establish the canonical v2 Owner, Pack FactType, stream, visibility, principal or EventSchema authorization contract.

## Writer disposition

The following paths are persisted-writer candidates because their source values enter an event specification, settlement-plan mapping or command payload that is converted to an atomic event batch.

- Account debit and credit events participate in package exchange, wage payment, tax payment, debt and other multi-stream settlement paths. The same event types have multiple callers, so this scan does not select one canonical Owner.
- Package-declared negotiated exchange, commerce obligation, delivery obligation, delivery payment settlement and compensation are present in Economy-owned fragments and append helpers.
- Tax obligation terminal events, tax payment settlement/reversal/compensation and scheduled-transfer obligation lifecycle events are represented by fragments. The fragment builders themselves do not append. Their persistence depends on the owner commit path that consumes the fragment.
- Dynamic quote publication is represented in an Economy-owned fragment and reaches `append_batch` through the quote publication path.
- Production output market eligibility constructs a command payload and `SettlementPlan` batch, then appends it directly. Its exact schema exists, but its factory registration is absent in the current probe.
- Legacy purchase, sale, period-close and wage events pass through `econ1_economy_runtime._settle`, which constructs a `SettlementPlan` and calls `append_batch`.

The helper-only group cannot be classified as read-only based on names alone. Its final persistence must be traced through fragment consumers or helper bodies. The nine types that appear only in this group are:

`gameplay.economy.business_period_closed`, `gameplay.economy.sale_posted`, `gameplay.economy.scheduled_transfer_obligation_cancelled`, `gameplay.economy.scheduled_transfer_obligation_expired`, `gameplay.economy.scheduled_transfer_policy_registered`, `gameplay.economy.scheduled_transfer_policy_revoked`, `gameplay.economy.tax_obligation_cancelled`, `gameplay.economy.tax_obligation_expired`, and `gameplay.economy.wage_overdue`.

`business_period_closed`, `sale_posted` and `wage_overdue` use the legacy `_settle` append helper. Scheduled-transfer policy registration/revocation reach `_append_scheduled_transfer_policy_event` and `append_batch`. Tax settlement fragments are consumed by `EconomyTemporalConsumer`; the cancellation and expiry builders have test callers but no production caller was found in the searched application tree. Scheduled-transfer cancellation/expiry builders likewise had no production caller found. These four terminal types remain builder outputs without demonstrated production persistence in the searched paths.

The type-level classification therefore has three distinct evidentiary levels. The 29 types in explicit event specs, event mappings or command payloads are batch-construction candidates. Of the nine helper-only types, five have a source path to an append helper or `EconomyTemporalConsumer`, while four terminal fragment outputs lack a production caller in the inspected app tree. A candidate name or fragment builder alone does not prove an exercised producer.

## Evidence and limits

Raw evidence is retained at `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/`.

- `economy-persisted-batch-candidates.csv` contains the 62 source rows and candidate kinds.
- `economy-runtime-registry-crosswalk.csv` contains the 92-literal registry crosswalk.
- `batch-candidate-summary.txt` records the 38-type candidate set.

The classification is source-level evidence. It does not prove that every builder has a production caller, that every append is accepted by a configured EventSchema registry, or that any event has a canonical Owner/Pack FactType mapping. No new writer, schema registration, FactType, or common-boundary enforcement is authorized by this report. H7 remains incomplete pending the event-to-Owner/FactType/stream/scope/visibility/principal mapping and the staged common-boundary ruling.
