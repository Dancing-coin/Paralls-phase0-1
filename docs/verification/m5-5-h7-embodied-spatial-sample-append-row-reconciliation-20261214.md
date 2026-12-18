# M5-5 H7 Embodied spatial sample append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedSpatialSource.accept`, its fixed event batch, local schema evidence, and current WebSocket ingress.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event and caller

`EmbodiedSpatialSource.accept` selects one fixed `SPATIAL_SAMPLE_SCHEMA.event_type`, `world.embodied.spatial_sample_admitted`. It writes one version-1 event to `world:embodied-spatial:{digest(actor_id)}` with principal `authority:embodied_spatial_source` and `authority_only` visibility.

The current `main.py` `embodied_spatial_sample` WebSocket route calls `accept` after payload parsing. The writer validates the controller binding and epoch, configured actor/scope identity, sample tick progression, time window, spatial bounds, and movement continuity before append. Exact retries return the existing committed receipt. Rejected checks and failed appends do not create an accepted sample event. `read` consumes the current event to provide source evidence to ESM/Embodied settlement paths.

The source declares a local version-1 `EventSchemaRegistration` with digest `sha256:embodied-spatial-sample-v1`. It is not an exact central Stormnight factory entry.

## Registry and snapshot evidence

Added `world.embodied.spatial_sample_admitted` as an `unmapped` owner-input candidate with local schema ref/version/digest retained as source evidence. Exact central Stormnight registration, governed-contract/descriptor, and Pack FactType mappings were not found. Observed stream and visibility remain in the source evidence notes, while canonical Owner, FactType, stream mapping, projection scope, visibility mapping, producer capability, and transaction participants remain unset.

Append snapshot `20261214-77` carries forward all 271 rows and resolves this source append site. The paired owner-input snapshot contains 447 unique events with 19 `canonical-evidence`, 176 `contract-only`, and 252 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-77/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-77/owner-input-template.csv`

## Verification and limits

- Source review confirmed one fixed event, local schema version/digest, stream/principal/visibility, admission gates, and WebSocket caller.
- Catalog review found no exact central schema, governed contract/descriptor, or Pack FactType mapping.
- Snapshot reconciliation retained 271 unique append source keys and added one unmapped candidate.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `279f24857d9b4f68ba04bd6204caf197`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
