# M5-5 H7 Street combat settlement append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedAuthoritySettlementService.settle_street_combat`, its durable EventStore batch, and current app ingress.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Persisted event and caller

When a durable street store is configured and volatile settlement accepts the attempt, `settle_street_combat` builds one fixed `gameplay.embodied.street_settled@1` event on `gameplay:embodied:street-owner` with principal `authority:embodied:street-owner`. The service constructs the same event spec twice so the second batch result digest includes the final receipt identity. Only the second batch is appended. A volatile-only service has no persisted event at this site.

`main.py` constructs the service with the shared `GameplayEventStore`. The authenticated `street_combat_attempt` route validates the active encounter, current Presence/LifeState/faction sources, and physical contact receipt, then reaches this writer through `DurableEmbodiedCombatAdapter`. A rejected admission, invalid source, invalid contact evidence, volatile rejection, or failed append does not create a committed event. Receipt queries and replay validation are consumers.

## Registry and snapshot evidence

Added one `gameplay.embodied.street_settled@1` owner-input candidate as `unmapped`. Exact central Stormnight EventSchema, governed-contract/descriptor, and Pack FactType matches were not found. The writer constructs version 1, but the candidate has no exact central schema identity, canonical Owner or FactType, stream mapping, projection scope, visibility mapping, or producer capability.

The same event literal appears in the writer, canonical combat authority receipt validation, and replay participant configuration. The latter references validate and replay the original writer event, so they were not classified as additional producers.

Append snapshot `20261214-74` carries forward all 271 rows and resolves the durable street-combat writer. The paired owner-input snapshot contains 444 unique events with 19 `canonical-evidence`, 176 `contract-only`, and 249 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-74/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-74/owner-input-template.csv`

## Verification and limits

- Source review confirmed the fixed event, stream, principal, double construction/final append sequence, and conditional durable path.
- App review traced the authenticated combat attempt through the durable adapter to this writer.
- Snapshot reconciliation retained 271 unique append source keys and added one unmapped candidate.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `c81f206769384d12a5fecf15fd2ed83d`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
