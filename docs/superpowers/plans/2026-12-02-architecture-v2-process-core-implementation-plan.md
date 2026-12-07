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

### Task 6 brief — production run receipt prerequisite

Base `82526d9911ddaa86e7f331448c7cb484a51f4f2f`. Scope is Construction/Production start, finish and failure duplicate-receipt integrity. Design companion is `docs/verification/m1-5-production-run-receipts-20261202.md`.

Ruling — repair existing receipt validation before selecting the first Process domain adapter. The current one-event receipt contract requires explicit compatibility design before adding Process events. This slice validates committed receipts and preserves current event shapes. It leaves full request-payload retry comparison and the Process adapter for subsequent work.

- [x] Add three-writer corruption regressions and real durable-reopen exact retry tests. Run RED and retain raw output on F.
- [x] Reuse `owner_runtime_base.replay_duplicate` at each duplicate branch before reading prior event payload. Map validation errors through existing rejected-append results.
- [x] Run receipt, construction, recipe, bakery and Process tests. Run frozen five and register a meaningful receipt selection.
- [x] Record exact working-tree/commit provenance, U1–U11, limitations and review. Commit explicit paths as `b327ab57`; A-branch push is recorded in the following delivery operation.

Expected RED is accepted corrupted receipts. Expected GREEN is a rejected result and unchanged events, outbox, stream revisions and persisted transaction. Valid retries retain the original receipt vector after later stream activity and SQLite reopen.

Task 6 final execution returned `219 passed, 2 warnings` across 19 files, freshly repeated before commit. Frozen five selections total 1,169 occurrences and all 96 registered selections total 707 occurrences, each with zero problems/improvements. The independent final review found no findings. Full backend and Harness all were not run for this repair. Delivery commit follows in handoff H-A-371. Complete M1-5 migration remains open.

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

### Task 7: Package completion retry entry

Design extends the receipt prerequisite in `docs/verification/m1-5-production-run-receipts-20261202.md`, including its architecture, interaction and data-flow diagrams. Authorized by the user's continuing Thread A mandate. Static inspection found `settle_recipe_production_finish` returns before reaching the repaired `settle_finish_run` duplicate branch. The package entry must validate the original receipt against the original transaction and its single `run_finished` event before inspecting the existing run/tick predicates. It reuses `_validated_run_replay` and the existing rejection path. Persisted formats and request equality retain the existing contract.

Ruling — repair this normal package entry before extending Process event batches, because otherwise production retry bypasses the prerequisite. Input revision authority remains a separate migration requirement. A recipe's duration is a parameter and must never supply a new Process source revision.

- [x] Reproduce corrupted receipts and a coherently substituted transaction/event type at the package entry, retaining the valid retry and changed-tick behavior test.
- [x] Call the shared validator from the package finish duplicate branch.
- [x] Run focused package, receipt and Process tests and register the regression selection.
- [ ] Record fresh results, scope and pending migration work, review, commit and push A.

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
