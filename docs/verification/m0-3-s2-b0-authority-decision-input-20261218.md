# M0-3 S-2 B0 authority decision input

- Date: 2026-12-18
- Worktree: `thread-a/ownership-bond-followup-20261121`
- Scope: decision input for the six B0 fields and their recoverable publication path
- This file records current evidence and alternatives. It does not select an Owner or change runtime behavior.

## Current implementation evidence

The six B0 fields are `last_update_tick`, `activity_phase`, `fatigue`, `need_pressure`, `next_due_tick`, and `starvation_credit`.

`WorldContinuityRuntime.confirm_population_cadence()` currently performs these steps:

1. Compute and validate the cadence projections.
2. Commit all six values into `PopulationHotState` with `commit_batch_atomic()`.
3. For each actor, call `DailyRhythmRuntime.publish_state()`.
4. Update due indexes and construct the cadence receipt.
5. `RuntimeCadencePublisher._confirm()` then saves the receipt checkpoint and periodic full recovery checkpoint.

Population cadence facts and Daily Rhythm facts use separate streams and separate append transactions. The four registered Daily Rhythm FactTypes cover `fatigue`, `need_pressure`, `starvation_credit`, and `activity_phase`. The scheduling fields `last_update_tick` and `next_due_tick` are not in that FactType mapping.

Recovery validates the Population cadence event, stream revision, global sequence, record digest, delivered outbox entry, receipt, kernel digest and recovery state. It does not validate a joint transaction containing the Population cadence event and each Daily Rhythm event.

## Failure evidence

The current-A production-equivalent probe injected one `DailyRhythmRuntime.publish_state()` failure after the hot-state commit.

- First attempt: `RuntimeError:rhythm_append_failed`.
- Population cadence stream: one durable event.
- `latest_confirmation`: empty.
- `confirmed_tick`: `0`.
- Hot row: advanced to `last_update_tick=60`, `revision=1`.
- Retry after restoring Daily Rhythm publication: `ValueError:hot_state_revision_conflict`.
- Receipt and recovery checkpoint: absent.

The focused recovery suite passed 53 tests with 4 warnings. Existing historical production-assembly evidence also shows cadence and Daily Rhythm as distinct transactions, while restart can recover the six values and complete an outstanding Daily Rhythm update when the interruption occurs before that update.

## Decision alternatives

### Treatment A: Population-owned durable hot state with Daily Rhythm as a recoverable projection

Population remains the durable source for all six fields. Daily Rhythm owns its four public FactType projections. The scheduling fields remain Population-only recovery fields unless a later Owner contract promotes them.

Required implementation and acceptance contract:

- Move the six-field mutation behind a durable Population confirmation boundary so an append failure cannot leave an installed unconfirmed hot row.
- Keep Daily Rhythm publication retryable from the confirmed Population cadence record.
- Define whether a failed Daily Rhythm append blocks confirmation or creates a durable projection obligation.
- Add a recovery test proving no hot-state revision advances before the Population confirmation succeeds.
- Add a replay test proving a delivered Population cadence can regenerate exactly one Daily Rhythm update per actor.

### Treatment B: Joint Owner transaction for Population and Daily Rhythm

Population and Daily Rhythm remain separate logical domains, but the confirmation operation writes one durable transaction containing the Population cadence record and all actor Daily Rhythm records. The transaction becomes the shared recovery anchor.

Required implementation and acceptance contract:

- Define the transaction owner and principal.
- Define stream revision CAS for the Population stream and every Daily Rhythm actor stream.
- Define retry identity and duplicate replay for the complete multi-stream batch.
- Define checkpoint and outbox delivery semantics for partial external publication.
- Add failure tests for each append stage, restart, and exact retry across all affected streams.

## Owner decision required

The responsible architecture owner must choose Treatment A or Treatment B, then assign the implementation owner for the shared transaction or Population confirmation boundary. Until that decision exists, changing append order or introducing a cross-stream transaction would be an unapproved semantic change.

## Evidence references

- `docs/verification/m0-3-current-a-recheck-20261218.md`
- Board evidence H-A-1289, H-A-1656 and H-A-1658
- Focused suite: `backend/tests/test_population_durable_cadence_recovery.py`, `backend/tests/test_population_long_session_recovery.py`, `backend/tests/test_population_process_outbox_recovery.py`
