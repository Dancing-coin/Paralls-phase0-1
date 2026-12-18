# M5-5 H7 Frost Farm bound-command trace

Date: 2026-12-13  
Scope: one previously unlisted persisted-event type found in the 267-call append inventory.  
Classification: static current-source trace with focused worktree tests. No runtime, schema, Pack, or shared-boundary behavior changed.

## Persisted event path

`FrostFarmAuthority.settle` in `backend/app/gameplay/frost_farm_runtime.py` updates the supplied `GameplayCommandEnvelope.payload` with stream `effect.plot.plot_ref` and event type `farm.crop_frost_evaluated`, then passes the bound command through `SettlementPlan.from_command_envelope(...).to_atomic_event_batch()` to `GameplayEventStore.append_batch`.

The batch schema version comes from `command.command_version`. The test command uses version 1. The source path does not assign a distinct authenticated Owner capability or a formal EventSchema registration. `frost_farm_manifest()` declares package maturity `sample`, event `farm.crop_frost_evaluated`, and schema label `farm.crop_frost_evaluated:v1`; that manifest label is not a central EventSchema registration.

Static search found no caller of `FrostFarmAuthority.settle` under `backend/app`. The only call sites found are `test_frost_farm_settlement.py` and `test_frost_farm_replay_and_projection.py`. The latter covers generic full/checkpoint-tail projection equality and scoped output. The writer is therefore recorded as a sample API candidate without a production caller found in the searched app tree.

Current registry probes report no exact Stormnight factory registration, no `FACT_TYPE_REGISTRY` mapping, and no matching `GovernedAuthorityContractCatalog` contract. The package manifest is a sample descriptor, not an event-level canonical FactType mapping. Canonical Owner, FactType, EventSchema identity/digest, visibility contract, and authenticated producer capability remain unresolved.

The external owner-input CSV now includes this event as one additional `unmapped` candidate with `source-contract-evidence`. The canonical mapping fields remain blank. The CSV has 128 unique rows and 26 columns. The prior 89-name crosswalk slice is unchanged.

## Verification and limits

`python -m pytest -q backend/tests/test_frost_farm_settlement.py backend/tests/test_frost_farm_replay_and_projection.py` returned `4 passed, 1 warning`.

This closes the trace for one sample append path only. It does not establish that the 267-call inventory is otherwise complete or close H7 canonical mappings, common EventStore capability enforcement, integration, deployment, or M8.
