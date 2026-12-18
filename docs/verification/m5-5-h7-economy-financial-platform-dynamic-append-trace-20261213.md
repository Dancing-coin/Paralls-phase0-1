# M5-5 H7 Economy Financial Platform dynamic append trace

Date: 2026-12-13  
Scope: resolve the dynamic `event_type` passed by `EconomyFinancialPlatformAuthority._commit` at the direct append site into its four fixed caller events.  
Classification: static writer, caller, registry, catalog and Pack audit with focused existing tests. No runtime, schema, Pack or shared EventStore implementation changed.

## Writer mapping

The single `_commit` append site receives a fixed event name from each public authority method and passes one event spec to `build_atomic_event_batch`, attaches an owner fragment with the same event spec and authority-only visibility, then calls `GameplayEventStore.append_batch`.

| Writer method | Event | Governed contract |
| --- | --- | --- |
| `record_credit_facility` | `gameplay.economy.credit_facility_recorded@1` | `inf:economy-credit-collateral@1` |
| `record_insurance_policy` | `gameplay.economy.insurance_policy_recorded@1` | `inf:economy-insurance-contract@1` |
| `record_security_holding` | `gameplay.economy.security_holding_recorded@1` | `inf:economy-security-holding@1` |
| `record_insolvency_resolution` | `gameplay.economy.insolvency_resolution_recorded@1` | `inf:economy-insolvency-resolution@1` |

Each event is appended to `gameplay:economy:{subject_ref}` with `authority_only` visibility. The `EconomyFinancialPlatformProjector.rebuild` method consumes the four names and supports checkpoint plus tail reconstruction. Current source search found no callers of the four writer APIs under `backend/app`. The focused runtime tests exercise the methods and projector path.

## H7 evidence

Each event has one exact governed-contract catalog entry in the Economy platform partition. The other five catalog partitions have no matching refs. `register_general_economy_platform_event_schemas` declares each exact v1 event with a generated digest. That helper is called by tests and is not called by `create_stormnight_event_schema_registry`, which returns no exact registration for these names. Pack searches found no exact event-level FactType mapping.

The four H7 rows are `contract-only` under the current coverage rule. The CSV records the v1 declaration, source contract scope and observed writer visibility. Canonical Owner, FactType, primitive, stream identity, producer capability and transaction authority remain unset. The catalog `owner_ref`, operation family ref, event schema declaration and code principal remain implementation evidence and do not establish those canonical mappings.

The direct append-payload classification now resolves the `economy_financial_platform.py:265` helper row to these four caller event names. This is one append site with four fixed event alternatives, not four append sites. The 267-site inventory row count remains unchanged.

## Verification

- The four focused Economy Financial Platform, Economy catalog, schema registry and general Economy platform test modules returned `35 passed, 1 warning`.
- Exact catalog joins returned one contract ref per event, all from the Economy platform partition.
- Exact Stormnight factory lookup returned absent for every event. The v1 general Economy schema declarations were confirmed in their separate helper.
- Exact Pack FactType searches found no mapping.
- The external H7 CSV contains 204 unique rows across 26 columns with status counts 8 `canonical-evidence`, 117 `contract-only` and 79 `unmapped`.
- Harness `docs`, CSV, diff and post-ledger checks are recorded in H-A-1062 and H-A-1063 in `docs/v2-coordination/board.md`.

Economy writer discovery still has unresolved dynamic and helper-built append rows. The full H7 candidate set, canonical mappings and shared append-boundary authority ruling remain open.
