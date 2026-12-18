# M5-5 H7 Social Delivery append candidate trace

Date: 2026-12-13  
Scope: resolve two dynamic `event_specs` append sites in `SocialDeliveryAuthority`; classify the legacy recorded event separately.  
Classification: static source, registry, contract-catalog, Pack, caller and replay audit with focused tests. No runtime, schema, Pack, or common EventStore implementation changed.

## Append-site classification

`SocialDeliveryAuthority.record_delivery` at `backend/app/gameplay/p5/social_delivery.py:74-198` passes `_RECORDED` to `build_atomic_event_batch`, then commits the resulting batch with `self._store.append_batch`. `_RECORDED` resolves to `gameplay.social.delivery_recorded@2`. The current Government public-milling delivery caller invokes this method after source, recipient, temporal grant and window admission.

`SocialDeliveryAuthority.expire_delivery` at `social_delivery.py:200-296` passes `_EXPIRED` to `build_atomic_event_batch`, then appends the resulting batch. `_EXPIRED` resolves to `gameplay.social.delivery_expired@1`. The current Government public-milling expiry caller invokes it with the source-bound recipient and temporal authorization.

`gameplay.social.delivery_recorded@1` appears in the compatibility set and replay decoder. No current writer emits it. It is excluded from the persisted-writer candidates.

The recorded and expired events both have explicit registrations in `SOCIAL_DELIVERY_EVENT_SCHEMAS` and are present in `create_stormnight_event_schema_registry()`. Neither exact event name occurs in `GovernedAuthorityContractCatalog.contracts()` or the Pack FactType registry. The source uses the `authority:p5:social-delivery` principal, recipient-scoped delivery stream, actor visibility policy and `GameplayEventStore.append_batch` receipt. These runtime details do not supply canonical v2 Owner, FactType or producer-capability mappings.

The existing `append-payload-classification.csv` rows for `SocialDeliveryAuthority.record_delivery` and `expire_delivery` now record the resolved event names and identify the constants behind the dynamic `event_specs` expressions. H-A-1046 added the two events to the H7 owner-input CSV with the exact factory schema versions and digests. No canonical Owner, FactType or producer capability was inferred.

## Readers and replay

`SocialDeliveryAuthority.view_for` and `_social_delivery_participant` consume the recorded and expired lifecycle. Checkpoint and replay readers also accept the legacy `delivery_recorded@1` type. Those reader references were kept distinct from current append evidence.

## Verification

- `test_p5_social_delivery.py`, `test_social_delivery_caller.py`, `test_information_production_wiring.py`, and `test_information_replay_checkpoint.py` returned `65 passed, 5 warnings`.
- Direct registry probes found factory registrations for both current writer events, zero exact governed-contract refs, and zero Pack FactType literal mappings.
- After recording H-A-1043 and H-A-1044, Harness `docs` passed all six checks and cleanup, exit `0`, run ID `f6f6f9e00fd040f4a28e386ab1ce1856`. `git diff --check` passed and `git status --short -- .harness` was empty.
- This closes two Social Delivery append classifications and their owner-input rows. The remaining append-site families, broader H7 owner-input reconciliation, canonical mappings, common append-boundary capability ruling and Architecture v2 acceptance remain open.
