# M5-5 H7 Population cadence source-contract evidence

Date: 2026-12-13  
Scope: direct source-contract evidence for `population.cadence.admitted` and `population.cadence.revoked` in the H7 owner-input template.  
Classification: static control-plane/source-contract evidence. No runtime, Pack, EventStore, common-boundary, ref, commit, push or merge change was made.

## Direct source evidence

`RuntimeCadencePublisher.__call__` emits `population.cadence.admitted` through the existing `GameplayEventStore` append path with principal `world_runtime.cadence`. The event uses the project-visible stream `population-cadence:{world_ref}` and carries a durable cadence record whose identity is `cadence_id`. The record binds the world, window start/end, policy and selector revisions, base revision vector, temporal pins, projection digest and the compact authority-event template. The same transaction creates the population outbox entry used for delivery.

`RuntimeCadencePublisher._restore` and `parse_population_checkpoint` rebuild the cadence projection from the admitted stream and its checkpoint/tail history. Recovery validates the stream, contiguous revision, event type, event identity, record digest, outbox anchor and delivered state before restoring the hot projection. Economy, Inventory and Resource readers validate the admitted stream and use the cadence identity and revision vector as durable input pins.

`RuntimeCadencePublisher.revoke_cadence` emits `population.cadence.revoked` with principal `world_admin` under the explicit contract `world-admin:population-cadence-revocation@1`. The event uses the project-visible stream `population-cadence-revocation:{world_ref}` and carries `cadence_id`, `world_ref`, `source_cadence_event_id`, `reason_code` and the authority contract reference. The operation requires the world-admin principal, supports exact idempotent replay and rejects a changed payload under the same command key.

Economy and Inventory consumers read the revocation stream, pin its revision in their append read set and reject a cadence that has a matching revocation. This establishes a durable control-plane input boundary for cadence admission and revocation.

No EventSchema registry declaration was found for either cadence event. The current H7 join has no exact Pack FactType and the Stormnight factory does not register either event. The source principals identify control-plane writers, not canonical gameplay Owners or L3 producer capabilities.

## Template treatment

The external owner-input rows now record:

- event class `control-plane`
- project stream patterns and `cadence_id` identity
- project scope and visibility
- cadence and revocation transaction participants
- bounded runtime reader and checkpoint/tail replay references

Both rows retain their original `unmapped` evidence status and use `source-contract-evidence` as the decision status. The template does not assign a canonical Owner, FactType, primitive, EventSchema identity or producer capability.

Evidence artifact: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. CSV validation reports 89 data rows and 26 columns per row.

The focused cadence, durable recovery, Economy/Inventory consumer and world-admin revocation suite returned `65 passed, 5 warnings` under Python `3.12.2`. Raw output is retained at `F:/paralls-verification/thread-a/h7-population-cadence-tests-20261213-01/pytest.log`.

H7 remains open for authoritative classification of the Population activation family, canonical FactType decisions for all unmapped candidates, central EventSchema registration and the staged shared EventStore capability decision.
