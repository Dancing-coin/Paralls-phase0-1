# M5-5 H7 owner-input and append-literal reconciliation

Date: 2026-12-14  
Scope: audit owner-input event names absent from append-source resolved literals after version-suffix normalization, then classify the reverse differences against current writers and callers.  
Classification: static source and snapshot reconciliation.

## Nine owner-input events absent from snapshot 85 literals

The owner-input snapshot contains 449 rows and 440 unique event names after removing `@version` suffixes. Snapshot 85 has 271 append-source rows. The following nine names were present in the owner-input set but absent from resolved append-source literals.

| Event | Writer and append evidence |
| --- | --- |
| `gameplay.construction_production.maintenance_state_expired` | `ConstructionProductionAuthority.build_maintenance_state_expiry_fragment` creates the event. The Construction lifecycle commit path checks owner-fragment equality and the maintenance lifecycle contract before forwarding the batch to `GameplayEventStore.append_batch`. |
| `gameplay.construction_production.maintenance_state_obligation_settled` | The same expiry fragment adds the terminal event to the same owner batch as `maintenance_state_expired`. |
| `gameplay.construction_production.maintenance_state_obligation_cancelled` | `build_maintenance_state_dispel_fragment` creates the cancellation event with the maintenance dispel fact. The Construction owner commit path forwards the accepted fragment batch. |
| `gameplay.construction_production.process_started@1` | `with_production_process` adds this event on accepted run start before `_append_run_batch` appends the extended batch. The same start batch contains `process_step_done@1`. |
| `gameplay.construction_production.process_failed@1` | `with_production_process` adds this event on accepted run failure before `_append_run_batch` appends the extended batch. |
| `gameplay.survival.obligation_settled` | Survival lifecycle fragments supply this event to `SurvivalAuthority.commit_obligation_batch`, which validates exact owner-fragment event, visibility, and revision equality before appending. |
| `gameplay.survival.obligation_cancelled` | The Survival cancellation fragment supplies this event through the same validated owner commit path. |
| `gameplay.survival.obligation_retry_scheduled` | The Survival retry fragment supplies this event through the same validated owner commit path. |
| `gameplay.survival.obligation_compensated` | The Survival compensation fragment supplies this event through the same validated owner commit path. |

Source and call-chain evidence confirms all nine events can reach persistence through their owner append routes. Read-only references in the surrounding code were excluded. The Construction lifecycle trace and Production Process trace already contain the fragment, schema, contract, and caller evidence. The Survival obligation lifecycle trace records its lifecycle fragment-to-append paths. Canonical mapping fields remain unset.

## Reverse differences

Two append-source literals were already represented in owner-input but had qualifiers embedded in the `resolved_event_literals` value. `embodied.interaction_session.participant_observed` is a real persisted event, including two instances in the handoff batch. `scene.occupancy.changed` is persisted in carry/place and custody batches, with the stow occurrence conditional on source occupancy. The qualifiers now remain in each row's resolution details while the literal field contains only the event type.

`economy.random.command.requested@1` is a durable authority-only command-trigger receipt written by `EconomyRandomCommandService.submit`. It precedes Economy's separate random anchor/result facts. H-A-1009 already records this receipt separately from Gameplay Economy candidates, so it remains the sole append-source event outside the current owner-input set.

## Snapshot update and validation

Snapshot `20261214-86` preserves all 271 append-row keys and updates eight cells across three lifecycle append rows and two literal-normalization rows. The paired snapshot `20261214-85` owner-input CSV remains unchanged with 449 rows and SHA-256 `d13a8a2dd3fe76ea64bdd8ecaba8af6b57a0ded33f6f60ab938d08dcb2624979`.

After normalizing `@version` suffixes, the owner-input set has 440 unique event names and the append-source set has 441. There are zero owner-input names missing from append-source literals. The only append-source-only name is `economy.random.command.requested`, the separately classified command-trigger receipt.

Snapshot validation confirmed 271 unchanged append-row keys, 449 owner-input rows, an unchanged paired owner-input SHA-256, and the normalized set difference above. Harness `docs` passed all six checks and cleanup, exit `0`, run ID `7596a0d230c14ca1825fad01f24c8f31`. `git diff --check` passed with existing line-ending conversion notices. `.harness` has no run artifacts.

H7 canonical mapping, shared EventStore capability enforcement, pending authority and semantic decisions, full backend, Harness `all`, and Architecture v2 acceptance remain open.
