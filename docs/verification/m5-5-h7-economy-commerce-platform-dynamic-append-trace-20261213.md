# M5-5 H7 Economy Commerce Platform dynamic append trace

Date: 2026-12-13  
Scope: resolve the dynamic `event_type` passed by `EconomyCommerceAuthority._commit` at the direct append site into its fixed caller events.  
Classification: static writer, caller, reader/replay, catalog and Pack audit with focused existing tests. No runtime, schema, Pack or shared EventStore implementation changed.

## Writer mapping

The `_commit` helper accepts one event type, payload and subject reference, builds one event spec and one matching `OwnerAuthorizedFragment`, then appends the batch. The fragment declares `authority_only`. The event uses `project`. Three public methods supply fixed event names.

| Writer method | Event | Governed contract |
| --- | --- | --- |
| `record_delivery_settlement` | `gameplay.economy.delivery_settlement_recorded@1` | `inf:economy-commerce-delivery-settlement@1` |
| `record_labor_period` | `gameplay.economy.organization_period_recorded@1` | `inf:economy-organization-labor-period@1` |
| `record_tax_regulation` | `gameplay.economy.tax_obligation_recorded@1` | `inf:economy-tax-regulation@1` |

The events use the `gameplay:economy:{subject_ref}` stream. `EconomyCommerceProjector.rebuild` consumes them and supports checkpoint-tail projection. Current source search found no app callers of the three public Economy Commerce writer APIs. The focused test suite exercises two append/projection paths and rejects invalid tax amounts before writing.

The static Inventory `recipe:inventory:commerce-delivery@1` names the delivery-settlement event as a target for `gameplay.inventory.transport_delivered@1`. The repository path found here defines recipe metadata and admission checks but has no app caller or append executor for that edge. It is recorded as target-contract evidence and does not add a producer to the event candidate.

The Population store projection assembler consumes `tax_obligation_recorded@1` as private input and redacts it before forming derived signals. That read path does not establish a producer. No same-named append path was found for the labor-period or tax-regulation records outside `EconomyCommerceAuthority`.

## H7 evidence

Each candidate has one exact governed contract in the Economy platform catalog partition. The other five governed-contract partitions have no exact match. The separate `register_general_economy_platform_event_schemas` helper declares all three exact v1 schemas and generated digests. The helper is used by tests and is absent from `create_stormnight_event_schema_registry`. Exact Pack FactType searches found no mapping.

The owner-input rows are `contract-only` under the current catalog-coverage rule. The CSV records schema declaration, contract scope, writer visibility and reader/projector evidence. Canonical Owner, FactType, primitive, stream identity, producer capability and transaction authority remain unset. Catalog owner metadata, recipe capability, code principal and local schema declarations do not independently establish those canonical mappings.

The direct append-payload classification resolves the `economy_commerce_platform.py:73` row to the three fixed caller event names. This is one append site with three alternatives, not three append sites. The direct inventory remains at 267 sites.

## December 15 SQLite follow-up

The separate general Economy registry admitted two distinct records for each of the three Commerce methods. After reopen, all six events rebuilt to the same Commerce projection by full replay and by a three-event checkpoint followed by the three-event tail. The governed catalog's replay references are family labels under `EconomyPlatformProjector`. The persistence probe calls `EconomyCommerceProjector.rebuild`.

The persisted events use `project` visibility. Their Owner fragments and governed contracts declare `authority_only`. The Stormnight registry returned `event_schema_unregistered` for each method and all rejected attempts preserved the initial snapshot. These results support direct Owner replay and keep production admission and the visibility mismatch open.

## Verification

- The focused Economy Commerce, Economy catalog, schema registry, Inventory consumer recipe and Population projection assembler modules returned `40 passed, 1 warning`.
- Each event matched one distinct contract ref in the Economy platform partition.
- Exact Stormnight factory lookup returned absent for all three. The separate general Economy schema helper declares each at v1.
- Exact Pack FactType searches found no mapping.
- The external owner-input CSV contains 207 unique rows across 26 columns with status counts 8 `canonical-evidence`, 120 `contract-only` and 79 `unmapped`.
- Harness `docs`, CSV, diff and post-ledger checks are recorded in H-A-1065 and H-A-1066 in `docs/v2-coordination/board.md`.

The current source shows a declared Inventory-to-Economy target edge without an app executor. It remains a missing implementation/caller fact for owner review. The full H7 set, canonical mappings and shared append-boundary authority ruling remain open.
