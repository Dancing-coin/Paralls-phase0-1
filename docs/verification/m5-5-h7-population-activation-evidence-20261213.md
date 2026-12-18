# M5-5 H7 Population activation source-contract evidence

Date: 2026-12-13  
Scope: direct source-contract evidence for `population.activation.committed`, `population.activation.pending_recorded` and `population.activation.released` in the H7 owner-input template.  
Classification: static control-plane/source-contract evidence. No runtime, Pack, EventStore, common-boundary, ref, commit, push or merge change was made.

## Direct source evidence

`ProfileActivationAuthority.commit` emits `population.activation.committed` on `population:{world_ref}` with project visibility. The event carries the profile identity digest, world, package and policy revisions, scope grant, cadence class and activation reason. Production composition binds the activation source reader and presence service to the configured population activation producer, whose current default is `population:siming`. `ActivationSourceReader` validates schema version `1`, the exact stream and profile/world payload, the original producer principal, the idempotency receipt, transaction membership and the historical lifecycle cut.

`PopulationActivationPresenceService.commit_and_spawn`, LifeState readers, combat readers, survival readers and replay participants consume the committed activation as the source event for downstream admission and resource work. The activation source reader supports current-grant reads and grant-independent historical recovery while preserving the original event identity and revision vector.

`ProfileActivationAuthority.record_pending` emits `population.activation.pending_recorded` on the same project-visible population stream under `world_runtime.activation_authority`. The payload records the profile, world, lock, change, pending kind, plan digest, privacy scope, optional obligation and binding references. The closed `ActivationObligationBindingContract`, lock projection and `pending_projection` rebuild the durable pending row and reject forged binding references.

`ProfileActivationAuthority.release_lock` emits `population.activation.released` on the same stream under `world_runtime.activation_authority`, carrying the profile, lock and pending change references. `_replay_lifecycle` uses exact `replay_duplicate` validation for retries. The lock projection and pending projection apply the release only after validating transaction principal, stream order and the referenced lock.

All three events use schema version `1` through the existing batch builder and project visibility. No production EventSchema registry declaration was found for these lifecycle events. A test composes an explicit activation schema registration, but that opt-in test registration is not a production central-factory mapping. The current H7 join has no exact Pack FactType, and the source principals identify lifecycle/control-plane writers rather than canonical gameplay Owners or L3 producer capabilities.

## Template treatment

The external owner-input rows now record:

- event class `control-plane`
- `population:{world_ref}` stream and event-specific profile/change identity
- project scope and visibility
- activation, lock, pending and lifecycle transaction participants
- bounded source, projection, replay and downstream reader references

All three rows retain their original `unmapped` evidence status and use `source-contract-evidence` as the decision status. The template does not assign a canonical Owner, FactType, primitive, EventSchema identity or producer capability.

Evidence artifact: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. CSV validation reports 89 data rows and 26 columns per row.

The focused Population activation, Presence admission, handoff continuity, activation lease and obligation-binding suite returned `91 passed, 1 xfailed, 5 warnings` under Python `3.12.2`. Raw output is retained at `F:/paralls-verification/thread-a/h7-population-activation-tests-20261213-01/pytest.log`.

H7 remains open for authoritative classification of Population lifecycle events, canonical FactType decisions for the unmapped activation family, central EventSchema registration and the staged shared EventStore capability decision.
