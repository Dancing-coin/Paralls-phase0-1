# M5-5 H7 ESM object settlement and learning disclosure append-row reconciliation

Date: 2026-12-14  
Scope: `ESMService.settle_object_interaction` and `publish_learning_disclosure` append sites, local schema declarations, and application callers.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event batches and callers

`settle_object_interaction` constructs one fixed `gameplay.esm.object_settled` event on a digest-scoped `gameplay:esm:object:` stream, with principal `authority:esm:object` and `authority_only` event visibility. The `main.py` player-input route reaches this writer only for controller-bound plaque inspection and worktable use/finish-use interactions after scope and spatial evidence checks and object-only policy admission. Invalid source or policy checks return before append. Exact retries and restore/recovery paths consume the original receipt.

`publish_learning_disclosure` constructs one fixed `gameplay.esm.personal_action_disclosed` event on a world/actor-digest learning stream, with the same principal and `actor_private` event visibility. `CharacterObjectExecution.execute` calls it after a committed object settlement only when the learning world is configured. The current character-agent execution route reaches this caller. Its source settlement and duplicate-receipt checks are reads.

Both event names have local `EventSchemaRegistration` version-1 declarations with digests `sha256:esm:object-settled:v1` and `sha256:esm:personal-action-disclosed:v1`. Those declarations are not exact entries in the central Stormnight factory. The source stream and visibility values are recorded as implementation evidence, while canonical mapping fields remain blank.

## Registry and snapshot evidence

Added both events as `unmapped` candidates. Exact central Stormnight EventSchema registrations, governed-contract/descriptor matches, and Pack FactType mappings were not found. The owner-input template retains local schema refs, versions, and digests as source evidence. Canonical Owner, FactType, stream pattern, projection scope, visibility mapping, producer capability, and transaction participants remain unset.

Append snapshot `20261214-76` carries forward all 271 rows and resolves both ESM append sites. The paired owner-input snapshot contains 446 unique events with 19 `canonical-evidence`, 176 `contract-only`, and 251 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-76/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-76/owner-input-template.csv`

## Verification and limits

- Source review confirmed both fixed event types, stream construction, principal, visibility, local schema refs/digests, and current application call paths.
- Catalog review found no exact central schema, governed contract/descriptor, or Pack FactType match for either event.
- Snapshot reconciliation retained 271 unique append source keys and added two unmapped candidates with canonical mapping fields unset.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `24a52895ae2a4037bcd6850e5ce1a74b`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
