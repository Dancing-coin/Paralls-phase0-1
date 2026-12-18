# M5-5 H7 Population Continuity owner-fragment append-row reconciliation

Date: 2026-12-14  
Scope: `ContinuityMergeAuthority.merge_world_plan` at `backend/app/population_continuity/batch.py:1323` and `merge_capability_gated_inspection` at `:2023`, their owner-fragment batch construction, callers, and exact H7 event mappings.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event flow

`merge_world_plan` accepts one supply or inspection candidate after policy, source revision, activation-lock, and owner-mapping checks. It asks the owning domain authority to build an `OwnerAuthorizedFragment`, binds that fragment into an atomic batch, and commits the batch. The Government inspection fragment carries `gameplay.government.inspection_recorded` and adds `gameplay.government.inspection_obligation_created` when an inspection fails. The Organization supply fragment carries `gameplay.organization.commerce_commitment_accepted`.

`merge_capability_gated_inspection` validates the frozen capability and inspection candidate, then commits a Government inspection fragment with capability provenance. It uses the same recorded and conditional obligation event selection. The inspection scoped-projection outbox entry is delivery metadata. Owner projection and replay paths consume the events.

The current application supply executor reaches `merge_world_plan` through `merge_schedule_gated_supply`. No current `backend/app` caller to the inspection branch or `merge_capability_gated_inspection` was found. Tests exercise those inspection paths.

These append rows bind events selected by the Government and Organization owners. The Population Continuity merge service owns cross-owner validation, transaction composition, source pins, and commit coordination.

## Registry and snapshot evidence

The central Stormnight EventSchema registry has no version-1 registration for these three event types. The governed contract catalog has two exact refs for `inspection_recorded`, three for `commerce_commitment_accepted`, and none for `inspection_obligation_created`. No exact descriptors or Pack FactType mappings were found. Existing candidate statuses and canonical fields are preserved. The candidates remain `contract-only` or `unmapped` according to their existing catalog evidence.

Append snapshot `20261214-65` carries forward 271 rows and updates only `population_continuity/batch.py:1323` and `:2023`. The paired owner-input snapshot remains at 424 unique events, with status counts 19 `canonical-evidence`, 176 `contract-only`, and 229 `unmapped`. Three existing event candidates now include these fragment-batch paths. No event candidate was added.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-65/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-65/owner-input-template.csv`

## Verification and limits

- Source and call-graph searches confirmed three distinct event outcomes, the supply app path, and the lack of current application calls to the inspection-specific methods.
- A live Python probe of the current central schema and governed contract/descriptor catalogs returned the exact counts recorded above. Pack exact-name searches returned no matches.
- Snapshot reconciliation confirmed 271 append rows, exactly two updated source rows, 424 unique owner-input candidates, and no new event candidate.
- Static-only audit. No focused pytest suite was run. Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `6a4a3573866146df85ce231ef43226a1`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
