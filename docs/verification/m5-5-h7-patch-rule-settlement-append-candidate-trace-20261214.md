# M5-5 H7 Patch-rule settlement append-candidate trace

Date: 2026-12-14  
Scope: resolve `gameplay/patch_rule_settlement.py:240` and reconcile its resource adjustment and settlement receipt events with the current H7 candidate registry.  
Classification: current-source and app-caller audit with focused tests. No runtime, schema, or Pack code changed.

## Source mapping

`GameplayPatchRuleSettlementService.evaluate_and_settle` validates a proposal-only evaluation and returns without append when there are no effect proposals. The supported proposals are `resource.consume`. For each accepted effect, `_append` adds one `gameplay.resource.adjusted` event to the actor Resource stream with a negative delta and `reason_ref=patch_rule`. It then adds one `gameplay.patch.rule_settled` event to the actor patch-settlement stream. Both event classes are committed in the same atomic batch. The Resource event count follows the accepted effect count; the patch settlement receipt appears once per non-empty settlement.

The Resource adjustment shares an event name with other writer paths, including `ResourceBodyActionSettlementService.settle`, the trusted-local probe, and Gameplay patch rule settlement. These remain distinct source paths. The patch-rule settlement event is fixed at this source site. A search of `backend/app` found only this service's definition and export, with no production caller. The focused tests call the service directly and establish its bounded source behavior, not application production use.

The owner-input registry already contained `gameplay.resource.adjusted`; its notes now include this additional writer path. `gameplay.patch.rule_settled` was absent and is added as an unmapped writer candidate. Exact joins across the six governed-contract partitions found zero contracts for both events. Exact searches found no central EventSchema, Stormnight registration, or Pack FactType mapping for `gameplay.patch.rule_settled`. Canonical ownership, FactType, stream, scope, visibility, producer capability, and cross-owner transaction semantics remain unset.

## Reconciliation and verification

Append snapshot `20261214-11` retains 271 unique source rows and changes only `gameplay/patch_rule_settlement.py:240` from `20261214-10`. The resolution records one Resource adjustment per admitted resource effect plus one patch settlement event in the same atomic batch. The paired owner-input snapshot has 303 unique candidates across 26 columns. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 137 `unmapped`. The cumulative owner-input CSV matches snapshot `20261214-11` byte-for-byte.

`test_gameplay_patch_rule_settlement.py` returned `3 passed, 2 warnings` on Python 3.12. The test module exercises supported resource-consume proposals, rejected/unsupported proposals, and atomic settlement behavior.

This closes the H7 source-row mapping for `GameplayPatchRuleSettlementService._append`. It does not establish a production caller, canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
