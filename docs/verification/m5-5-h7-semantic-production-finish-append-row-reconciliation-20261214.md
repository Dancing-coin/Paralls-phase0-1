# M5-5 H7 Semantic production-finish append-row reconciliation

Date: 2026-12-14  
Scope: resolve `SemanticSettlementAuthority.settle_production_finish` at `semantic_authority.py:1247` and `_settle_closed_production_finish` at `semantic_authority.py:1359` against their fragment construction and process-tracking branches.  
Classification: current-source append-row reconciliation. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Persisted event selection

Both methods construct one `gameplay.construction_production.run_finished` event through the Construction Production due-finish fragment and replace its event specification with the semantic settlement payload.

At both direct `self.store.append_batch(batch)` sites, the `tracks_process` branch has already returned through `ConstructionProductionAuthority.commit_semantic_process_finish`. That existing Production Owner append path extends the one-event batch with the bounded Process lifecycle events when a qualifying Process exists. Those event types are already covered by the separate `construction_production_runtime.py:6136` append row and by the existing Process candidates. They are not additional event types at these two direct semantic append rows.

The open semantic method validates exact retry receipts, command payload identity, semantic snapshot/target, privacy scope, and expected revision before building the fragment. The closed-rule path validates replay/idempotency, closed rule membership and owner mapping, then snapshot/target, privacy, and revision before constructing the fragment. Rejected conditions return before the direct append. The public method is called by tests in the current app-tree search; no production `backend/app` caller was found. The private closed helper is reached through its public method. Projection and replay references are consumers.

## H7 mapping and paired snapshots

The existing `gameplay.construction_production.run_finished` candidate remains `contract-only` with two exact governed-contract refs, no exact Pack FactType mapping, no canonical Owner/FactType identity, and no exact Stormnight factory registration. The Process event candidates remain unchanged and are supported by their separate writer trace.

Append snapshot `20261214-58` carries forward all 271 rows from `20261214-57` and updates only the two semantic append rows at lines 1247 and 1359. The paired owner-input snapshot is byte-identical to snapshot `20261214-57`, retaining 417 candidates with status counts of 19 `canonical-evidence`, 176 `contract-only`, and 222 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-58/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-58/owner-input-template.csv`
- Existing Process event trace: `docs/verification/m5-5-h7-production-process-event-writer-candidate-trace-20261213.md`

## Verification

- `python -m pytest -q --basetemp=F:\paralls-verification\thread-a\h7-semantic-production-finish-append-tests-20261214-01 -o tmp_path_retention_policy=none -o tmp_path_retention_count=0 backend/tests/test_infra_semantic_cross_domain.py backend/tests/test_infra_general_semantic_rule.py backend/tests/test_production_process_adapter.py backend/tests/test_m1_5_process_terminal_owner_receipts.py` returned `66 passed, 5 warnings`.
- The snapshot check confirmed 271 append rows, exactly two changed source keys, and a byte-identical paired owner-input file.

The broader H7 append inventory, shared append-boundary enforcement, full backend, Harness `all`, and Architecture v2 acceptance remain open.
