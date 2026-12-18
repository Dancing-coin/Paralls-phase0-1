# M5-5 H7 current candidate canonical-registry coverage snapshot

Date: 2026-12-12  
Scope: the current 89-name A candidate crosswalk from the 267 append-site inventory.  
Classification: static registry/catalog join. No source, Pack, common-boundary or ref change was made.

## Snapshot

| Measure | Count |
|---|---:|
| Candidate event names | 89 |
| Exact event-type registrations in `create_stormnight_event_schema_registry()` | 1 |
| Candidates covered by at least one `GovernedAuthorityContractCatalog` entry | 34 |
| Exact Pack FactType mapping text | 2 |
| Runtime source exact hits | 86 |
| Test source exact hits | 82 |

The exact Pack FactType count uses the current crosswalk's `exact_schema_ref_fact_types` field. Generic schema-family references such as `gameplay.pool@1`, `place@v1` and `ownership.bond@1` are not treated as event-level mappings. The governed-contract count reports catalog metadata coverage and does not establish canonical v2 Owner identity or append authorization.

The one exact Stormnight event-type registration is a factory membership result. EventSchema helper declarations, schema-family aliases, runtime stores without a supplied registry and legacy/control-plane events remain separate categories. A runtime or test filename hit is source evidence and does not prove an exercised producer, authoritative reader or replay equivalence.

## Evidence

The joined per-event CSV and summary are retained at `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/`. The input candidate crosswalk is `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261212-04/event-crosswalk.csv`.

## 2026-12-13 governed-contract catalog reconciliation — H-A-1017

The owner-input CSV was expanded after this 89-name snapshot and now contains 127 unique event candidates. The 89-name crosswalk remains a separately identifiable slice. An exact event-name join of the 127 rows against the current `contracts`, `organization_government_social_platform_contracts`, `inventory_platform_contracts`, `ecology_platform_contracts`, `economy_platform_contracts`, and `closed_family_contracts` partitions found 3 `canonical-evidence`, 75 `contract-only`, and 49 `unmapped` rows, with zero category or contract-count mismatches against the reconciled CSV. The 89-name intersection independently remains 3, 50, and 36.

The reconciliation corrected 16 rows from `unmapped` to `contract-only` and corrected four distinct-contract counts. It also distinguished four Government platform append APIs with no production caller found in the searched `backend/app` tree from two branch-preview-only events written to creator-debug scenario streams. The 16 corrections and their limits are detailed in `m5-5-h7-governed-contract-coverage-reconciliation-20261213.md`.

Focused branch-preview, inspection promotion, OGS descriptor/runtime/schema and recipe-acceptance tests returned `91 passed, 2 warnings`. This remains catalog and bounded source-path evidence. It does not close the 267 append-site writer-family inventory, canonical Owner/FactType/stream/scope/visibility/principal mapping, shared EventStore capability enforcement, integration, deployment, or M8.

H-A-1018 identified one additional sample event in the append-site trace outside the earlier `gameplay.*` extraction. The owner-input CSV now has 128 unique candidates with counts 3 `canonical-evidence`, 75 `contract-only`, and 50 `unmapped`. The new `farm.crop_frost_evaluated` row is unmapped with zero governed contracts. Its trace is in `m5-5-h7-frost-farm-bound-command-trace-20261213.md`.

This snapshot narrows the producer and registry inventory. It does not close the event-to-Owner/FactType/EventSchema/stream/scope/visibility/principal mapping or the common EventStore capability ruling.
