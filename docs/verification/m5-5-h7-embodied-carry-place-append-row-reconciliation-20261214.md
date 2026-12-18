# M5-5 H7 Embodied carry-place append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedCarryPlaceAuthorityService.settle_carry_place` at `backend/app/services/embodied_carry_place_authority_service.py:399`, its multi-stream event batch, current caller, and exact H7 catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event batch and caller

An accepted `settle_carry_place` call commits seven event instances across six fixed event types. It appends two `embodied.interaction_session.participant_observed` events, one `inventory.custody_changed`, one `embodied.carry.started`, one `scene.occupancy.changed`, one `embodied.place.settled`, and one `embodied.interaction_session.committed`.

The atomic batch writes to `session:{session_id}`, `inventory:possession:{asset_ref}`, `embodied:carry:{session_id}`, `scene:occupancy:{drop_target_ref}`, and `embodied:place:{session_id}`. The source assigns `session_public_safe` visibility to each event. A matching `godot_room` outbox entry accompanies each event, and projection refresh hints identify place, possession, and occupancy updates. Both are delivery/projection metadata.

`main.py::_handle_default_scene_pickup` calls the writer after resolving the configured pickup policy and starting the carry-place session. A matching in-memory idempotency receipt returns before a new append. Invalid possession, target, custody, session, participant observations, or rejected append produces no committed settlement batch.

## Registry and snapshot evidence

The current central Stormnight EventSchema registry has no version-1 registration for the six event types. The governed contract and descriptor catalogs have no exact event matches, and Pack exact-name searches returned no matches. Six new owner-input candidates were added as `unmapped`; schema identity, canonical Owner, FactType, stream, projection scope, visibility mapping, and producer capability remain unset. The source-level stream patterns and `session_public_safe` visibility are recorded as implementation evidence.

Append snapshot `20261214-67` carries forward 271 rows and updates only `services/embodied_carry_place_authority_service.py:399`. The paired owner-input snapshot has 432 unique events, with 19 `canonical-evidence`, 176 `contract-only`, and 237 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-67/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-67/owner-input-template.csv`

## Verification and limits

- Source and caller review confirmed the seven event instances, six unique event types, five write streams, and six matching outbox entries.
- A live Python probe of the current central schema and governed contract/descriptor catalogs returned no exact matches for the six event types. Pack exact-name searches returned no matches.
- Snapshot reconciliation confirmed 271 append rows, one updated source row, 432 unique owner-input events, and six new unmapped candidates.
- Static-only audit. No focused pytest suite was run. Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `e5066948bda94b0da57d8b6c90085f43`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
