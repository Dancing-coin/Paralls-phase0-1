# M5-5 H7 Survival need and consumption source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.survival.need_tick` and `gameplay.survival.consumption_accepted` in the H7 owner-input template.  
Classification: direct runtime source-contract evidence. The original `unmapped` join status is preserved.

## Direct writer evidence

`SurvivalAuthority` declares the runtime principal `actor_gameplay.survival_domain`.

- `settle_tick` computes the next `NeedState`, optionally carries a `ConsumptionPlan`, and submits exactly one `gameplay.survival.need_tick` event.
- `build_due_tick_fragment` creates the same event for the due-tick owner fragment used by cross-domain settlement.
- `settle_consumption` requires accepted reservation references and submits exactly one `gameplay.survival.consumption_accepted` event.
- Both paths use `build_atomic_event_batch` with the stream `gameplay:survival:{actor_ref}`, the current stream head as the expected revision, project visibility, command and causation metadata, and pinned revisions. The tick path pins `survival` to the authoritative tick. The consumption path carries the plan's pinned revisions.
- Both paths perform exact idempotency replay checks before appending. A reused key with changed command, causation, correlation, actor or payload inputs is rejected without a second write.

## Projection and replay evidence

`SurvivalProjector.rebuild` recognizes both event types. `need_tick` updates `(actor_ref, need_ref)` with value and `last_tick`, and retains a validated consumption plan when present. `consumption_accepted` validates the actor and need fields and advances the source revision vector for its stream. `SurvivalAuthority.projector(checkpoint_at=...)` rebuilds from a checkpoint and tail.

The bakery mirror reads `gameplay.survival.need_tick` as a read-only presentation source. It is not an additional writer. Cross-domain due-tick settlement uses `build_due_tick_fragment` and the Survival owner principal.

## Classification boundary

The rows use `source-contract-evidence` while retaining `evidence_status=unmapped`. Current source evidence does not provide a Survival Pack FactType, a central EventSchema registry declaration, or an authenticated L3 producer capability for either event. No FactType identity, primitive, schema identity or capability was inferred from the event prefix, runtime principal or projector behavior.

The direct evidence is recorded in `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. Focused tests returned `60 passed, 2 warnings`; raw output is `F:/paralls-verification/thread-a/h7-survival-need-consumption-tests-20261213-01/pytest.log`.
