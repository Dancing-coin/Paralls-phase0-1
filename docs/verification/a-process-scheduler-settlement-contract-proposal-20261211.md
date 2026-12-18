# Process Scheduler and Settlement Contract Proposal

Date: 2026-12-11
Status: proposal, no runtime change

## Durable identity

- Non-tick process operations use `process_id + step_index`.
- Tick process operations use `process_id + scheduled_world_tick`.
- One committed Process event per identity. Duplicate requests replay the original receipt and digest.

## Scheduler and catch-up

A scheduler owner supplies an authoritative world-tick namespace, current authoritative tick, cadence, and catch-up budget. It dispatches each missed scheduled tick in ascending order. A tick outside the declared process window is rejected or produces the versioned exit event. Ticks are never merged across scheduled identities.

## Pause and handoff

Pause records the current completed step, open obligations and input revision vector. Handoff records the new owner/domain reference, source revision fence and next scheduled tick. Resume must validate the pause/handoff receipt and refuse stale source revisions with zero writes.

## Exit conditions

Each Process definition supplies a versioned `exit_condition_ref`, input schema and source revision vector. A change to an exit input triggers a new evaluation at the next authoritative tick. Unknown input leaves the process pending and does not settle Pool outputs.

## Pool settlement

A terminal Process event references a Pool settlement request/receipt, source revision and quantity unit. The Pool owner remains the sole quantity writer. The Process transaction may include an owner-authorized settlement fragment, but may not directly rewrite Pool state. Settlement identity is `process_id + scheduled_world_tick + settlement_ref` and must be idempotent.

## Required external inputs

Scheduler owner: tick namespace, cadence, backlog budget and late-tick policy. Domain owner: process definition/exit-condition IDs, input FactTypes/revisions, pause/handoff authority and terminal effects. Pool owner: settlement request fields, units, source revision and receipt contract. Until these are supplied, only Process projector/replay and existing Production adapter vectors can be verified.
