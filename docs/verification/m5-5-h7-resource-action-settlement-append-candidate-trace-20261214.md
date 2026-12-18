# M5-5 H7 Resource body action-settlement append candidate trace

Date: 2026-12-14  
Scope: reconcile `gameplay/resource_body_runtime.py:1063` with the Resource body action-settlement writer, its command callers, and the current H7 candidate registry.  
Classification: current-source reconciliation and focused tests. No runtime or registry code changed.

## Source mapping

`ResourceBodyActionSettlementService.settle` returns before append when an action is rejected. An accepted action appends two fixed events atomically across the resource and action streams:

- `gameplay.resource.adjusted` records the stamina cost and action reference on the Resource stream.
- `gameplay.action.settled` records the action, stamina resource, cost, and required body function on the action stream.

The caller chain is present in the current app tree. `AdventureBasicScenario2.swing_sword` calls the service, `AdventureBasicMirrorRuntime` selects it as the scenario-2 canonical operation, and `backend/app/main.py` exposes the server-configured live-probe route when the scenario is enabled. `SkillPathGameplayGate.settle` also delegates to the service after validating the skill evaluation. These are separate call paths into the same writer.

The H7 owner-input registry contained neither event. Exact joins against the six governed-contract partitions found zero contracts for both. Exact searches found no central EventSchema, Stormnight factory registration, or Pack FactType mapping. Both new owner-input rows remain `unmapped` / `writer-candidate`, with canonical mapping fields unset. `soul_sources.py` reads and validates the resource/action receipt. The Resource adjusted event also has separate same-name writer paths in `patch_rule_settlement.py` and the trusted-local probe in `main.py`; these are not attributed to this append row. Replay-participant references for Resource adjustment are read-side evidence.

## Reconciliation and verification

Versioned append snapshot `20261214-05` retains 271 unique source rows and changes only `gameplay/resource_body_runtime.py:1063` from snapshot `20261214-04`. The resolution records the two fixed event types and the atomic cross-stream batch. The paired owner-input snapshot `20261214-05` contains 298 unique candidates across 26 columns, adding the two events. Exact contract-count reconciliation across all six partitions found zero mismatches. The new rows have zero governed contracts, no exact factory registration, and no exact Pack FactType mapping.

Focused `test_resource_body_runtime.py`, `test_skill_action_gameplay_gate.py`, and `test_adventure_basic_scenario2.py` returned `42 passed, 2 warnings` on Python 3.12. Snapshot reconciliation confirmed the append source-key set is unchanged and only the target row changed. The current owner-input status counts are 11 `canonical-evidence`, 155 `contract-only`, and 132 `unmapped`.

This closes the H7 source-row mapping for `ResourceBodyActionSettlementService.settle`. It does not establish canonical ownership, authenticated producer capability, common append-boundary enforcement, remaining H7 rows, full backend verification, Harness `all`, or M8.
