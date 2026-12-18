# M5-5 H7 Soul Effect original-history replay append-row reconciliation

Date: 2026-12-14  
Scope: classify `SoulEffectAuthority._replay_original` at `backend/app/gameplay/soul_effect_runtime.py:391` and determine whether its `append_batch(transaction)` call creates a production writer candidate.  
Classification: current-source replay-path audit. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Replay-only append evidence

`_replay_original` creates a local `GameplayEventStore` named `past`, iterates committed source transactions in order, and stops before the original Soul Effect event's global sequence. It appends each earlier transaction unchanged into that ephemeral prefix store, then compares the local result, copied transaction, source receipt, idempotency record, and source events against the original store.

This call replays complete transactions selected by their original producers. It does not construct event specs or select persisted event types for a new production transaction. The existing Soul Effect settlement writer and events are separately classified in H-A-1163. This row adds no event names and does not represent a production append endpoint.

## Paired snapshots

Append snapshot `20261214-59` carries forward all 271 rows from `20261214-58`, resolves only `gameplay/soul_effect_runtime.py:391` as replay-only, and leaves `resolved_event_literals` blank. The paired owner-input snapshot is byte-identical to snapshot `20261214-58`, retaining 417 unique candidates with status counts of 19 `canonical-evidence`, 176 `contract-only`, and 222 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-59/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-59/owner-input-template.csv`
- Existing producer evidence: `docs/verification/m5-5-h7-soul-effect-authority-append-row-reconciliation-20261214.md`

## Verification

- Source inspection confirmed that `past` is constructed locally and receives original transactions only up to, but excluding, the target event. The call has no producer-side event selection.
- Snapshot validation confirmed 271 append rows, one changed source key, and a byte-identical owner-input snapshot.

The remaining H7 append inventory, shared append-boundary enforcement, full backend, Harness `all`, and Architecture v2 acceptance remain open.
