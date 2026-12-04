# Production Process terminal receipt implementation plan

**Goal**
Make every Production @2 finish produce a replayable Process terminal receipt through the Production Owner, while providing an explicit additive repair for older single-event finishes.

**Architecture**
Existing Production @2 batches remain the canonical transaction shape. Frost and Semantic callers submit their validated finish batch to the Production Owner adapter. A separate idempotent reconciliation entry point appends missing lifecycle facts for a validated historical result without rewriting it.

**Tech stack**
Python 3.12.2, existing gameplay EventStore, existing Production Process event schema, pytest, and the frozen Architecture v2 selection runner.

**Design**
`docs/verification/m1-5-process-terminal-owner-design-20261204.md`

## Global constraints

- Keep event types and Owner classification unchanged.
- Keep the recipe-production @1 contract and receipts readable.
- Keep Process lifecycle receipts in the Production Owner stream and principal.
- Do not change `event_store.py`, `models.py`, `economy_runtime.py`, or `inventory_runtime.py`.
- Use explicit git paths and write verification output under a new F-drive directory.

## Files

- Modify `backend/app/gameplay/production_process_runtime.py` for reconciliation and cross-transaction replay validation.
- Modify `backend/app/gameplay/construction_production_runtime.py` for Frost finish delegation and Production-owned semantic finish append.
- Modify `backend/app/gameplay/semantic_authority.py` to delegate active @2 finishes while preserving its @1 path.
- Add `backend/tests/test_m1_5_process_terminal_owner_receipts.py` for Semantic/Frost @2 completion, exact retry, reconciliation, replay, and zero-write rejection.
- Add `docs/verification/selection/m1-5-process-terminal-owner.json` to register the new regression nodes.
- Update `docs/v2-coordination/board.md`, `handoff.md`, `comms/2026-12-04-thread-a.md`, and `daily/2026-12-04.md` with scope and evidence.

## Tasks

### Task 1 — Reproduce terminal receipt gaps

- [x] Add a Semantic @2 finish test using the existing descriptor-bound package fixture.
- [x] Add tests for both Frost finish paths against an active @2 process.
- [x] Add an immutable legacy single-event @2 finish fixture and a reconciliation test.
- [x] Run each new test and capture the expected RED behavior before production edits.

### Task 2 — Route new @2 terminal commits through Production

- [x] Add a Production-owned batch entry point that validates a Semantic finish proposal and calls the existing Process adapter.
- [x] Preserve idempotency digest, pinned/read revisions, and scoped-projection outbox when the Process vector is added.
- [x] Route both Frost finish paths and both Semantic finish paths through the Production writer only when the existing run is @2.
- [x] Keep the existing @1 transaction shape and Semantic authority path intact.
- [x] Run exact retry tests and verify the full event vector and principal.

### Task 3 — Add explicit historical reconciliation

- [x] Validate the source result is committed, has a matching @2 `run_started`, is an un-reconciled singleton `run_finished`, and has an active Process projection.
- [x] Append only `process_step_done` and `process_completed` under the Production principal, with stable source references and deterministic idempotency.
- [x] Validate the source/result pair during full replay and checkpoint-plus-tail replay.
- [x] Verify invalid and repeated migration inputs have zero additional writes.

### Task 4 — Complete targeted verification and evidence

- [x] Run focused Production Process, Semantic, Frost, EventSchema and replay tests with Python 3.12.2 and A-worktree `app.__file__` verification.
- [x] Run the updated registered Process selection, all registered selections, and the five frozen selections serially.
- [x] Run the backend full suite because persisted event replay and transaction composition changed. Record exact result and every failure.
- [x] Run `git diff --check` and verify the changed paths against BOUNDARIES and the comms notice.
- [x] Record unit-specific verification status. The terminal-receipt slice does not complete broader M1-5 acceptance.

## Review focus

- Exact retry after the stream head advances returns the original receipt and writes nothing.
- Semantic @2 result events are committed with Production principal and keep their semantic evidence and outbox.
- @1 legacy history remains unchanged.
- Reconciliation is explicit, additive, deterministic, and fail-closed.
- Checkpoint-plus-tail replay equals a full rebuild after reconciliation.
