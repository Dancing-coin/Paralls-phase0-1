# Architecture v2 Process Core Implementation Plan

> **For agentic workers:** Execute these tasks in order and keep each slice independently testable.

**Goal:** Add replayable stepwise Process lifecycle reconstruction for events persisted by their initiating domain Owner.

**Architecture:** A shared pure projector consumes an explicit Owner event-type mapping and committed gameplay events. The domain Owner retains authorization, persistence, EventSchema, idempotency, and input revision responsibilities.

**Tech Stack:** Python 3.12.2, Pydantic models already used by the backend, pytest.

**Spec:** `docs/superpowers/specs/2026-12-02-architecture-v2-process-core-design.md`

## Global Constraints

- Do not modify `event_store.py`, `models.py`, `main.py`, or files owned by thread B.
- Do not create a Process gameplay Owner or platform event stream.
- Preserve existing domain event writers and event names.
- Use an explicit EventSchema mapping supplied by the initiating Owner.
- All test runs use the A worktree backend on Python 3.12.2.

## Review Focus

- A lifecycle event from an undeclared event type must not enter the projection. Pin with an explicit unmapped event test.
- Step indices must advance contiguously and completed steps must survive interruption and cancellation. Pin with step-order and preservation tests.
- A `step_done` without its durable Owner receipt reference must be rejected. Pin with a missing-receipt test.
- Resume must restart at exactly the next incomplete step. Pin with a mismatched-resume test.
- No event may mutate a terminal process. Pin with post-terminal tests.

---

### Task 1: Define Process lifecycle projection

**Files:**
- Create `backend/app/gameplay/process_runtime.py`
- Create `backend/tests/test_process_runtime.py`

**Interfaces:**
- Consumes `GameplayEvent` values and a complete mapping from lifecycle operation names to event type strings.
- Produces immutable `ProcessProjection` values keyed by process id.
- `ProcessProjector.rebuild(events, event_types)` rebuilds from an event iterable without storage side effects.

- [x] Write tests for start plus contiguous steps and verify RED.
- [x] Write tests for interrupt/resume and preservation of completed steps and open obligations.
- [x] Write tests for terminal completion/cancellation, missing receipt, skipped step, mismatched resume, and post-terminal events.
- [x] Implement strict lifecycle payload validation and deterministic projection.
- [x] Run the Process and temporal-consumer test set under Python 3.12.2 with `PYTHONPATH` set to this worktree's `backend`.
- [x] Review the diff for accidental storage or domain writer changes.

### Task 2: Record contract and integration boundary

**Files:**
- Update `docs/verification/m1-5-process-contract-discovery-20261202.md`
- Update `docs/v2-coordination/board.md`
- Append an entry to `docs/v2-coordination/handoff.md`
- Append the A-to-B scope notice to `docs/v2-coordination/comms/2026-12-02-thread-a.md`

- [x] Record that lifecycle persistence is in the initiating Owner stream and list the current projector API.
- [x] Record event-type mapping and receipt ownership as integration inputs for domain adapters.
- [x] Keep temporal scheduler, Pool settlement, migration families, and production Gate inputs explicitly open.
- [x] Verify documentation paths and A/B file-boundary notice before commit.

### Task 3: Verify and deliver

- [x] Confirm Python is exactly 3.12.2 and `app.__file__` is inside the A worktree.
- [x] Run focused Process tests and relevant existing temporal contract tests.
- [x] Store raw outputs under a unique new directory under `F:/paralls-verification/thread-a/`.
- [x] Write evidence with exact commands, outputs, commit SHA, and uncovered work.
- [x] Commit only explicit A-owned paths and evidence.
- [x] Push only the A branch after checking protocol requirements and secret scan output.

## Known scope gap

This unit does not complete M1-5. Temporal tick identity, scheduler dispatch, catch-up, exit evaluation, Pool settlement, and at least three concrete domain family migrations remain required.

### Task 4: Recoverable lifecycle checkpoint

**Files:** `backend/app/gameplay/process_runtime.py`, `backend/tests/test_process_runtime.py`, existing Process evidence and coordination records.

- [x] Add checkpoint-tail equivalence tests across lifecycle boundaries and reproduce missing API failures.
- [x] Reuse `ProjectionCheckpoint` and existing EventStore save/load, adding Process cache identity, mapping/digest validation and typed state decoding.
- [x] Feed decoded state into the existing lifecycle reducer, preserving full-history entry point behavior.
- [x] Test durable SQLite reopen, malformed cache, mapping mismatch, tail overlap/revision and rejected replay zero mutation.
- [x] Run the focused six-file Process/temporal suite and frozen selections with logs on F.
- [x] Independent bounded review, explicit staging, secret scan, commit and push A branch (`7191eb44`).

Committed-tip full backend completed with `4 failed, 11007 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Exact failures, prior comparison and child-shell Git environment cleanup are recorded in `docs/verification/m1-5-process-checkpoint-20261202.md`. All registered unit selections and Harness all remain unrun.

Review focus extends to terminal values after JSON conversion, checkpoint metadata compatibility, ordered tail validation, and preservation of completed steps/open obligations. Full backend and Harness all remain merge-gate work if unexecuted.

### Task 5 completed selection follow-up

- [x] Run all 95 registered unit selections on fixed HEAD `433952b5` and preserve manifest hashes/raw logs.
- [x] Diagnose two A input-contract selections with invalid runner-relative paths, correct metadata, and freshly execute all 143 nodes.
- [x] Record initial and corrected results separately in `docs/verification/m1-5-all-unit-selections-20261202.md`.

The original sweep has 93 zero-difference results and two collection failures. Fresh corrected selections have `112/0/0` and `31/0/0`. Full backend retains four failures and Harness all remains unrun. First production domain adapter design/implementation remains the next Process task.
