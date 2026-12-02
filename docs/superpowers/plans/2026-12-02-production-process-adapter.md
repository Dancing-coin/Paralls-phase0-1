# Production Process adapter execution plan

Design source is `docs/superpowers/specs/2026-12-02-production-process-adapter-design.md`. Implementation is authorized by the continuing Thread A mandate. This plan starts after the package finish receipt repair.

## Task 1 — register scope and enumerate consumers

- [ ] Notify `construction_production_runtime.py`, `governed_contract_catalog.py`, dedicated Production Process adapter/schema module and corresponding tests in A comms.
- [ ] Enumerate all receipt cardinality and hardcoded revision assumptions through rg/AST in app, tests, scripts and probes. Preserve exact output on F.
- [ ] Inspect frozen failed nodes before changing any existing assertion and register any applicable P-2 claim first.
- [ ] Record the exact baseline SHA, Python 3.12.2, SQLite version and A import path.

## Task 2 — Production lifecycle registration and atomic start

- [ ] Write failing tests at the admitted recipe start entry for start facts, initial source revisions, same-transaction result/receipt references and reject-zero-write.
- [ ] Declare the Owner-scoped lifecycle EventSchemas and mapping without adding an Owner.
- [ ] Extend the governed contract and descriptor event allowance after enumerating consumers.
- [ ] Add lifecycle events in the real package start transaction and make replay validate legacy/new vectors.
- [ ] Ensure the domain revision projection accounts for additional lifecycle events.
- [ ] Verify P-3 FactType discovery and source/visibility consistency.

## Task 3 — completion and failure

- [ ] Write failing completion/failure/retry tests at real package entries.
- [ ] Append terminal lifecycle facts atomically with the original domain outcome.
- [ ] Preserve old singleton run/receipt behavior for legacy starts and low-level producers.
- [ ] Test stale revisions, duplicate keys, missing receipts/results and failure compensation evidence.

## Task 4 — replay, review and delivery

- [ ] Resolve committed step references through EventStore and shared receipt validation, then reuse ProcessProjector.
- [ ] Test actual SQLite reopen and full/checkpoint-tail equivalence across lifecycle boundaries.
- [ ] Register selection containing rejection and replay nodes.
- [ ] Run focused tests, frozen five and every registered selection, then full backend serially. Record failures and attribution without changing test contracts to conceal them.
- [ ] Obtain one final independent bounded review, verify explicit staged paths and P-1, commit and push A only.
- [ ] Record U1–U11, exact evidence, SHA and remaining families/scheduler/Pool work in board, handoff and daily.
