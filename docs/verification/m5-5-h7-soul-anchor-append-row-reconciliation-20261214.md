# M5-5 H7 Soul anchor append-row reconciliation

Date: 2026-12-14  
Scope: resolve the `SoulAnchorAuthority.issue` append at `backend/app/gameplay/soul_runtime.py:109`, its event selection, source checks, and current H7 registry evidence.  
Classification: current-source static append audit. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Writer evidence

`SoulAnchorAuthority.issue` calls `_batch` once after a registered world/package/version policy, expected stream revision, unbound actor anchor state, active Presence receipt, resource pins, and source-cut consistency have been checked. `_batch` constructs exactly one `soul.anchor.bound` event on `gameplay:soul:anchor:{world_ref}:{actor_ref}` with the `soul.anchor_authority` principal and `authority_only` visibility.

Invalid policy, revision conflict, prior binding, absent Presence/resource sources, source-cut conflict, batch validation failure, and append rejection return rejected receipts. An idempotency hit validates the original receipt and returns its event without a second append. `projection` and `_original` validate the persisted event. The world replay participant admits the Soul anchor stream/event pair as a replay participant.

Current `backend/app` search found no construction or call to the `SoulAnchorAuthority` type. Tests directly exercise its `issue` method. Existing `SoulEffectAuthority` and `SoulFactAuthority` evidence covers their own event writers and replay consumers, not `soul.anchor.bound`.

## H7 mapping and paired snapshots

Exact `soul.anchor.bound` matches are absent from the current central EventSchema factory, Pack FactType catalogs, and governed-contract declarations. The event is added once to owner-input as `unmapped`. Canonical Owner, FactType, schema, stream, visibility, and producer-capability mapping fields remain unset. The source principal, stream, and visibility are recorded in the decision note as implementation evidence only.

Append snapshot `20261214-60` carries forward all 271 rows from `20261214-59` and resolves only `gameplay/soul_runtime.py:109`. The paired owner-input snapshot contains 418 unique candidates with status counts of 19 `canonical-evidence`, 176 `contract-only`, and 223 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-60/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-60/owner-input-template.csv`

## Verification

- Static source and exact-literal searches confirmed the one-event batch, the replay/read consumers, and the absence of exact schema/catalog/Pack declarations.
- Snapshot validation confirmed 271 append rows, one updated writer row, one new unique event candidate, and owner-input counts of 418 rows with no duplicate event keys.
- No focused pytest suite was run for this static-only reconciliation. Runtime code was not changed.

The broader H7 append inventory, shared append-boundary enforcement, full backend, Harness `all`, and Architecture v2 acceptance remain open.
