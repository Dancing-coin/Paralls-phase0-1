# M5-5 H7 StatusTag append-row reconciliation

Date: 2026-12-14  
Scope: the direct append sites in `StatusTagAuthorityService.apply` and `StatusTagAuthorityService.migrate_time`, current callers, and exact H7 registry evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event selection and callers

`StatusTagAuthorityService.apply` delegates event selection to `_event_for` and commits one event after authority, idempotency, temporal, and lifecycle validation. Accepted operations select `gameplay.status_tag.applied`, `gameplay.status_tag.stack_changed`, `gameplay.status_tag.removed`, or `gameplay.status_tag.expired`. Invalid/conflicting transitions and exact idempotency retries do not append a new event. `main.py` calls `apply` through the status command path. `StatusTemporalConsumer.submit_expiration_request` delegates expiration to the same writer.

`StatusTagAuthorityService.migrate_time` constructs one `gameplay.status_tag.time_migrated` event after idempotency and revision checks, deriving updated expiries from the committed projection. The current temporal migration flow calls this method through `StatusTemporalConsumer`. The outer world-temporal migration receipt is a separate event batch and is outside this owner append row.

`BakeryTheftInvestigationSlice._ordered_conflict_batch` includes an already-selected `gameplay.status_tag.applied` event in the preview transaction ordering, then forwards the batch to its target store. It does not select a new status event type. Status projection and replay references are consumers.

## Registry and snapshot evidence

The `StatusTagProjector._EVENTS` set is projection admission metadata. It is not an EventSchema registration. The current central Stormnight EventSchema registry has no version-1 registration for these five event names. The current governed contract and descriptor catalogs return no exact event matches, and Pack exact-name searches return no matches. All five candidates remain `unmapped`, with canonical Owner, FactType, schema identity, stream, visibility, and producer capability fields unset.

Append snapshot `20261214-62` carries forward 271 rows and updates only `gameplay/status_tags.py:366` and `gameplay/status_tags.py:435`. The paired owner-input snapshot reaches 424 unique candidates, with 19 `canonical-evidence`, 176 `contract-only`, and 229 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-62/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-62/owner-input-template.csv`

## Verification and limits

- Source and caller review confirmed the five event candidates and separated the outer temporal-migration receipt and preview-batch forwarding path.
- A live Python probe of the current central schema and governed contract/descriptor catalogs returned no exact matches for the five events. Pack exact-name search returned no matches.
- Snapshot validation confirmed 271 append rows, exactly two updated source rows, 424 unique owner-input candidates, and the expected evidence-status counts.
- Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `1b917f4808374cc2ae5983fece52dfa3`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
