# M5-5 H7 Survival apply-effect-state append-row reconciliation

Date: 2026-12-14  
Scope: `SurvivalAuthority.apply_effect_state` append site at `backend/app/gameplay/survival_runtime.py:502`, its conditional event batch, direct authority wrappers and semantic route, and registry/catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

Every accepted `apply_effect_state` call appends one `gameplay.survival.state_applied` event. When `EffectLifecycleEvaluator.resolve` produces a scheduled expiry obligation, the same atomic batch also appends `gameplay.survival.obligation_opened`. Both events use `gameplay:survival:{actor_ref}`, project visibility, and one `world.survival.scoped_projection` outbox entry per event. The latter is delivery metadata, not another domain event.

The writer checks Survival principal, target identity, registered semantic owner contract, current stream revision, effect-lifecycle result, required expiry schedule, and the corresponding governed operation before constructing the batch. Idempotent exact retries return the prior batch; changed-key reuse, failed admission, failed evaluation, contract mismatch, and append rejection do not create a second domain event.

`SemanticSettlementAuthority.settle_closed_survival_state` routes registered semantic state proposals through this writer. Survival weather-front and owner-bound environment adapters also delegate to it. No direct app-tree caller to those named Survival wrapper APIs was found. The generic registered-state adapter is present in `SemanticSettlementAuthority`, though no external call to that route was found under `backend/app`. Survival projection, semantic state readers, obligation scheduling and lifecycle fragments, and world replay consume the resulting events.

## Registry evidence and mapping boundary

`gameplay.survival.state_applied` has six exact governed-contract refs: `inf:survival-state-expiry@1`, `inf:weather-front-survival-cold@1`, `inf:weather-front-survival-dehydration@1`, `inf:weather-front-survival-heat@1`, `inf:weather-front-survival-hydration@1`, and `inf:owner-bound-environment-consumer@1`. It is classified `contract-only`. The existing `gameplay.survival.obligation_opened` row retains its five lifecycle/weather contract refs and `contract-only` status.

Neither event has an exact central Stormnight EventSchema registration or Pack FactType mapping. Canonical Owner, FactType, primitive, schema identity, stream identity, projection scope, visibility mapping, producer capability, and transaction participants remain unset. Contract owner metadata and the implementation's project stream/visibility do not establish canonical mappings.

## Snapshot reconciliation

Append snapshot `20261214-55` carries forward all 271 source keys from `20261214-54` and updates only `survival_runtime.py:502`. The paired owner-input snapshot adds one new event candidate and updates the existing obligation-opening row, reaching 417 unique candidates. Status counts are 19 `canonical-evidence`, 176 `contract-only`, and 222 `unmapped`. No duplicate event keys were found.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-55/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-55/owner-input-template.csv`

## Verification and limits

The Survival state-obligation, lifecycle-contract, semantic-state-action, owner-bound environment consumer, Ecology adoption, and four weather-front Survival tests returned `114 passed, 1 warning`. Harness `docs` and final diff checks are recorded in the A board. Full backend, Harness `all`, shared append-boundary enforcement, canonical H7 identity closure, integration, deployment, and Architecture v2 acceptance remain open.
