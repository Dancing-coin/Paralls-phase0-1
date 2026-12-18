# M5-5 H7 Embodied handoff append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedHandoffAuthorityService.settle_handoff` event batch, app reachability, and exact H7 catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event batch and app reachability

`settle_handoff` builds six event instances across five fixed types in one append batch. It writes two `embodied.interaction_session.participant_observed` events, one `inventory.custody_changed`, one `ownership.right_transferred`, one `embodied.handoff.settled`, and one `embodied.interaction_session.committed`. The four streams are `session:{session_id}`, `inventory:possession:{asset_ref}`, `ownership:right:{asset_ref}`, and `embodied:handoff:{session_id}`. Six `godot_room` outbox entries mirror the event payloads, and three projection refresh hints identify handoff, possession, and ownership projections. These are delivery and projection metadata.

The authority is constructed and seeded in `main.py`. No current `backend/app` call to `settle_handoff` was found. `_handle_embodied_handoff_probe` returns `session_access_unavailable` before settlement because the network path cannot supply trusted participant observations. Thus the service writer and test path exist, while current application ingress does not invoke this settlement batch. The authority-event adapter for `embodied.handoff.settled` is a consumer.

Idempotent receipt replay, admission rejection, and failed append do not create a new committed handoff batch.

## Registry and snapshot evidence

The exact unprefixed event `ownership.right_transferred` is distinct from registered `gameplay.ownership.right_transferred`; the prefixed event's schema, contracts, and Pack mapping do not map onto the unprefixed handoff event. Exact central Stormnight EventSchema, governed-contract/descriptor, and Pack FactType matches were not found for `ownership.right_transferred` or `embodied.handoff.settled`. Added both as `unmapped` owner-input candidates with canonical fields unset.

Existing `embodied.interaction_session.participant_observed`, `inventory.custody_changed`, and `embodied.interaction_session.committed` candidates remain `unmapped`. Their prior writer evidence is retained and the handoff source plus current app reachability are recorded. No canonical mapping fields were inferred.

Append snapshot `20261214-69` carries forward all 271 rows and resolves the handoff append site. The paired owner-input snapshot contains 436 unique event candidates with 19 `canonical-evidence`, 176 `contract-only`, and 241 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-69/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-69/owner-input-template.csv`

## Verification and limits

- Source review confirmed the six event instances, five types, four streams, outbox entries, and projection hints.
- App source search found service construction and an intentionally rejecting network probe, with no current app call to `settle_handoff`.
- Catalog review distinguished the unprefixed event from the existing prefixed Ownership event and found no exact canonical mapping for the unprefixed type or the handoff event.
- Snapshot reconciliation retained 271 append rows, resolved one source row, and added two unmapped candidates without changing existing statuses or canonical fields.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `1c3747f256dc404e80befbc433a67fca`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves one H7 append row. The handoff settlement remains without a current app ingress. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
