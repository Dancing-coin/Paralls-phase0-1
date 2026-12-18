# M5-5 H7 Population Presence spawn/despawn append-row reconciliation

Date: 2026-12-14  
Scope: `PopulationPresenceAuthority.spawn` and `despawn` in `backend/app/population_continuity/presence_runtime.py`, their batch construction and current application callers, and H7 registry evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event writer evidence

`spawn` can commit one `population.presence.spawned` event after validating the expected Presence revision, a committed Activation source, no existing active incarnation, and an empty LifeState stream. Its atomic batch pins the Activation source revisions and LifeState absence. Exact idempotency replay returns the original receipt. The production `PopulationActivationPresenceService.commit_and_spawn` flow reaches this writer through `main.py::submit_population_activation_presence`.

`despawn` can commit one `population.presence.despawned` event after validating the current Presence revision and active incarnation. Exact idempotency replay returns the original receipt. No current `backend/app` caller to `despawn` was found.

Both event types use the `presence:{world_ref}` stream and project visibility through `build_atomic_event_batch`. Invalid source, lifecycle, revision, replay, and append outcomes do not add a committed event. The Presence projection/history and world replay participant reconstruct these events; equipment, combat, LifeState, Identity Continuity, and Soul source checks consume them.

## Registry and snapshot evidence

Both event types have exact central Stormnight EventSchema version-1 registrations. Their digests are `sha256:population:presence-spawned:v1` and `sha256:population:presence-despawned:v1`. The current governed-contract and descriptor catalogs have no exact event matches, and exact Pack FactType searches return no matches. Both candidates were added as `unmapped` with schema-only evidence and canonical Owner, FactType, stream, projection-scope, and producer-capability mappings unset.

Append snapshot `20261214-66` carries forward 271 rows and updates only `population_continuity/presence_runtime.py:113` and `:133`. The paired owner-input snapshot has 426 unique events, with status counts 19 `canonical-evidence`, 176 `contract-only`, and 231 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-66/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-66/owner-input-template.csv`

## Verification and limits

- Source and call-graph searches confirmed the two fixed event selectors, the production spawn application ingress, and the absence of an app-tree despawn caller.
- A live Python probe confirmed exact central schema registrations and returned no governed-contract or descriptor matches. Pack exact-name searches returned no matches.
- Snapshot reconciliation confirmed 271 append rows, two updated source rows, 426 unique owner-input candidates, and two new schema-only unmapped events.
- Static-only audit. No focused pytest suite was run. Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `291838e0f04d4c4fa0539840a4a701f2`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
