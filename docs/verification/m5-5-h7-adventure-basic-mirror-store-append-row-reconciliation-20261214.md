# M5-5 H7 Adventure Basic mirror-store append-row reconciliation

Date: 2026-12-14  
Scope: resolve `gameplay/adventure_basic_mirror_runtime.py:51` and distinguish the mirror outbox adapter from scenario event producers.  
Classification: current-source trace with focused runtime tests.

## Source mapping

`AdventureBasicMirrorEventStore.append_batch` validates the supplied `AtomicEventBatch`, adds a `GameplayOutboxEntry` and a `ProjectionRefreshHint`, then delegates to `GameplayEventStore.append_batch`. The gameplay event list is carried in the normalized batch supplied by the caller. Event selection and payload construction occur in each scenario's command path before this adapter receives the batch. The server-selected scenario route invokes existing authority operations and dispatches committed outbox entries.

The outbox topic `gameplay.committed` describes mirror delivery routing. The adapter's append record does not select an additional gameplay event type. `AdventureBasicScenario2._append_fixture_event` at its separate append site is a scenario event producer and remains independently classified in the append crosswalk.

## Reconciliation and verification

Append snapshot `20261214-13` retains 271 unique source rows and changes only `gameplay/adventure_basic_mirror_runtime.py:51` from `20261214-12`. The paired owner-input snapshot `20261214-13` has 304 candidates across 26 columns. It carries forward the 304-event registry without adding a candidate for the mirror adapter. The generic/helper append-resolution count fell from 48 to 47.

`test_adventure_basic_mirror_runtime.py` returned `4 passed, 6 warnings` on Python 3.12. Tests cover outbox delivery after committed authority operations, scenario-2 settlement handling, and the server-selected mirror route.

The H7 append row for the mirror adapter is resolved. Other source rows, canonical mappings, shared append-boundary enforcement, full backend verification, Harness `all`, and M8 remain outstanding.
