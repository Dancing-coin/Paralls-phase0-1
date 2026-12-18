# M5-5 H7 Pool Runtime append-row reconciliation

Date: 2026-12-14  
Scope: `PoolAuthorityService._append` at `backend/app/gameplay/pool_runtime.py:765`, all operation callsites that supply its dynamic `event_specs`, current app-tree wrappers, projection/replay readers, and schema/catalog/Pack evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

The shared helper persists the `event_specs` supplied by seven APIs. `initialize` emits `gameplay.pool.initialized`. `adjust` always emits `gameplay.pool.adjusted` and may add one `gameplay.pool.threshold_crossed` per threshold that changes state. `integrate` delegates to `adjust`, so it adds no event type. `reserve`, `release`, and `set_bound` emit `reserved`, `released`, and `bound_changed`. `consume` emits `consumed` and may also add conditional threshold crossings. The complete event set for this append row is `initialized`, `adjusted`, `reserved`, `released`, `consumed`, `bound_changed`, and `threshold_crossed`.

Each event uses the configured Pool FactType string as its stream, schema version 1, and `authority_only` visibility. The owner and transaction principal are configurable by wrappers. The default is `owner:pool`; current wrappers use Morale or Facility principals. `_append` submits one OwnerAuthorizedFragment with the same events and revision data through `OwnerCommitBuilder` and the existing `GameplayEventStore`. The fragment authorizes and pins the write. It does not add a second persisted domain event.

Current app-tree calls reach Pool initialization and adjustment through `MoraleRefoldAuthority` after a casualty and `FacilityIntegrityAuthority` after admitted gate-impact input. The Morale refold initializes its FactType stream when absent. `FacilityGateLayeredAuthority.initialize` also uses `PoolAuthorityService.initialize`, but no current app-tree caller to that API was found. The generic reserve, release, consume, bound-change, and integrate methods have no current app-tree callers. `FacilityGateLayeredAuthority` constructs its own adjusted/threshold event batch for gate impacts, which remains a separate writer path and append row.

`PoolProjector.rebuild` consumes all seven event types. Morale projection, Facility Integrity reads, threshold/impact obligations, and checkpoint/replay references are consumers. The current event family and reader occurrences do not change the producer's batch selection.

## Registry evidence and mapping boundary

The current Stormnight factory registers all seven event types at v1 with their exact `sha256:architecture-v2:pool:{event_type}:v1` digests. Pack FactTypes reference the shared `gameplay.pool@1` schema alias across 12 checked YAML declarations covering Morale and several Facility Gate pools. All seven event candidates therefore carry exact schema/Pack evidence. The six current governed-contract partitions have zero exact matches.

The `gameplay.pool@1` alias and configurable `owner_ref` span multiple domains and FactTypes. The FactType itself becomes the event stream id. These facts do not establish one canonical Owner, FactType, producer capability, or stream identity for the generic Pool writer. The five previously absent event names were added as `canonical-evidence`, with canonical mapping fields blank. Existing `adjusted` and `threshold_crossed` candidates remain single rows and were updated with this shared producer path.

## Snapshot reconciliation

Append snapshot `20261214-48` retains 271 source rows and changes only `pool_runtime.py:765` from `20261214-47`. The paired owner-input snapshot grows from 393 to 398 unique events across 26 columns. The five additions have exact factory/Pack evidence and zero exact contract refs. Status counts are 19 canonical-evidence, 175 contract-only, and 204 unmapped.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-48/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-48/owner-input-template.csv`

## Verification and limits

Pool runtime, checkpoint, Facility Integrity, Morale refold/production WebSocket, Facility Gate layered, and M6-5 tests returned `131 passed, 9 warnings` on Python 3.13.5. Harness `docs` passed all six checks and cleanup. `git diff --check` passed with existing CRLF conversion notices, and `.harness` remained clean. The full backend and Harness `all` remain unverified. This resolves one append row and adds five schema/Pack-evidenced candidates. H7 canonical Owner/FactType closure, producer capability, shared append-boundary enforcement, integration, deployment, and Architecture v2 acceptance remain open.
