# Machine durable writer and Facility v2 migration

Date: 2026-12-11

## Scope and verification target

- A branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Code and tests are in the mixed, uncommitted A worktree. No commit, push, merge, or ref update was made.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and `app.__file__` resolves inside that A worktree.
- Raw final run: `F:\paralls-verification\thread-a\a-machine-facility-final-20261211-01\`.

## Implementation

- Added `commit_machine_transition()` to `backend/app/gameplay/machine_runtime.py`. The domain adapter supplies FactType, stream, principal, visibility, current/target states, condition and revision, authoritative tick, expected stream revision, source revision vector, and evidence references. The primitive does not infer an Owner or source authority.
- A true/unknown/locked decision appends one Machine v2/v1 event with `event_time` set to the supplied authoritative tick. The append pins source revisions and checks them atomically. A false condition returns an unchanged decision with no append. Stale source revision returns a rejection with no write. Idempotency is keyed by FactType, tick, condition identity/revision, and the source revision vector. An exact prior receipt is replayed before checking whether its source heads have since advanced.
- Facility Gate now writes `gameplay.machine.transitioned@2` for new latch transitions inside its existing Pool/latch atomic transaction. It uses the shared Machine evaluator, includes the exact Pool adjustment event in `evidence_refs`, and retains authority-only visibility. `gameplay.machine.transitioned@1` and its `{from,to}` payload remain readable as historical Facility data.
- The Facility latch projector strictly reads both v1 and v2 payload shapes, checks the state chain and transaction receipt, and verifies v2 evidence against the matching Pool adjustment event. Facility schema registration is additive and preserves the v1 digest.

## Verification

- TDD RED for the missing generic commit API: `a-machine-writer-red-20261211-01/pytest.log` showed two expected `ImportError` failures before implementation.
- TDD RED for stale source result semantics: `a-machine-stale-red-20261211-01/pytest.log` showed the stale result was incorrectly represented as `unchanged` before the return type was corrected.
- TDD RED for replay after a source stream advances: `a-machine-replay-stale-red-20261211-01/pytest.log` showed the receipt was rejected before duplicate lookup was moved ahead of stale-head validation.
- TDD RED for condition revision identity: `a-machine-condition-revision-red-20261211-01/pytest.log` showed a changed condition revision reused an idempotency key before the condition reference/revision were added to the input identity.
- TDD RED for Facility event migration: `a-facility-machine-v2-red-20261211-01/pytest.log` showed the writer still emitted schema version 1.
- The final focused command ran `test_machine_runtime.py`, `test_facility_gate_layered_runtime.py`, and `test_gameplay_event_schema_registry.py`; result `71 passed, 6 warnings`, exit `0`.
- The M1-6 selection comparison returned `selected=36 problems=0 improvements=0`, exit `0`. The manifest now includes generic commit, stale rejection, retry, durable reopen, changed-condition revision, Facility v2 write and Facility v1 historical replay nodes.
- Related selection comparisons returned Facility Presence `selected=112 problems=0 improvements=0` and M6-5 layered execution `selected=29 problems=0 improvements=0`, both exit `0`; raw outputs are under `F:\paralls-verification\thread-a\a-machine-related-selections-20261211-01\`.
- The durable reopen test verified event time, v2 event persistence, Machine replay result, and receipt persistence through SQLite close/reopen.
- A fresh Harness docs profile after all ledger/evidence edits returned `overall_docs_passed=True`, all six checks proved, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:\paralls-verification\thread-a\a-machine-docs-final-20261211-03\`; the internal run-scope and reports were also under F and cleanup passed. Runner output is `F:\paralls-verification\thread-a\tmp-a-machine-docs-final-20261211-03b.log`.
- An earlier Harness attempt reported internal run-scope on D. Cleanup passed and a read-only check confirmed that exact path no longer exists. The first export attempt was rejected before Harness execution because its destination was pre-created with a log. A separate `runpy` invocation initially missed `scripts/verification` on `sys.path` and stopped before creating a run-scope; the final invocation added that path and passed. These diagnostics remain under F.
- The Harness runner's reported internal run-scope was `D:\codex-temp\user-temp\paralls-harness-f934e21b3db540b3a5bb168fe0d23b2d`; Harness reported cleanup passed and a read-only check confirmed that exact path no longer exists. The initial export attempt failed before Harness execution because its destination was pre-created with a log; that small F-rooted diagnostic folder remains at `F:\paralls-verification\thread-a\a-machine-docs-20261211-01\`.

## Verification limits

- These results apply to the mixed A worktree. No independent commit or integration state was tested.
- The generic writer is not yet a production route. Facility uses the shared evaluator and adds its v2 event to the existing multi-stream batch so Pool and latch facts remain atomic.
- Machine-specific checkpoint-plus-tail reconstruction and checkpoint deletion/rebuild equivalence remain unimplemented.
- The LifeState writer still emits its existing `gameplay.character.life_state_changed@1/@2` contracts. This unit does not migrate LifeState or its replay readers.
- The generic primitive trusts its domain adapter to supply the authoritative current state and accurately identify all source streams. It verifies the supplied stream revisions against the store and binds those revisions to the atomic append.
- Full backend, Harness all, clean checkout, integration, deployment, and M8 were not run.
