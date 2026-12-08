# M1-1 Bond scoped FactType and private read slice — 2026-12-08

## Commit and scope

- Code commit `465306c72c8094dbb7f3d780d3a0239b6473e9ef`, parent `7a9ebd229e079e76550a3ed7dc2158696c7d2362`.
- The commit introduces the Ownership Bond collection FactType and package, registers Bond events in the production EventSchema factory, routes Bond commands through a per-scope FactType revision stream, reads current and historical Bond facts through `GameplayReadAs`, limits facts to the subject or target, and pins Credential v3 issuance to the matching Bond scope revision.
- Legacy Bond events on `gameplay:ownership` remain readable by the Ownership projector and the historical reader. Legacy historical events without `world_tick` do not produce historical facts.
- The commit changes no Owner classification and no shared EventStore/model files. It does not implement production Morale/Presence Bond selectors or complete M1-1.

## Verification bound to the exact commit

The commit was checked in a detached worktree at `F:/codex-temp/a-bond-verify-465306c7`. Python was `3.12.2`, SQLite was `3.43.1`, and `app.__file__` resolved inside that detached worktree. `PYTHONPATH` pointed to its `backend`; pytest basetemp and captured output were on F:.

| Check | Command/scope | Result | Raw output |
|---|---|---|---|
| Focused behavior | 13 Ownership/Bond/Credential/reference-chain/LandRight/M6-5 test files | `236 passed, 5 warnings`, exit 0 | `F:/paralls-verification/thread-a/bond-commit-465306c7-20261208-01/pytest.log` |
| Frozen Ownership | `docs/verification/absorb-main-3bf3418e/ownership.json` using `compare_selection.py` | `selected=24 problems=0 improvements=0`, exit 0 | `F:/paralls-verification/thread-a/bond-commit-465306c7-selections-20261208-01/ownership.log` |
| Frozen shared-replay | `docs/verification/absorb-main-3bf3418e/shared-replay.json` using `compare_selection.py` | `selected=990 problems=0 improvements=0`, exit 0 | `F:/paralls-verification/thread-a/bond-commit-465306c7-selections-20261208-01/shared-replay.log` |

Full backend, all registered selections, Harness all, U9, deployment, live Unreal, complete siege, and integration composition were not run. The numbers above belong to detached commit `465306c7`, not the earlier uncommitted workspace and not integration.

## Bond tests and policy

The new Bond FactType tests are in `test_ownership_bond_fact_type_stream.py` and `test_ownership_bond_read_as.py`. They cover scope-to-stream identity, independent scope revisions, legacy projector replay, private subject/target reads, outsider exclusion, historical grant/revoke/expiry, durable reopen, and checkpoint-plus-tail reconstruction.

The user selected a single visibility policy for all five Bond types: private, readable by the Bond subject or target. The selector is implemented at the current `GameplayReadAs` principal boundary. It is not wired into Morale or Presence selectors because those have their own qualification contracts.

## Credential v3 concurrency test correction

The first current-worktree run produced `233 passed, 3 failed` in `test_issue_pins_ownership_head_from_the_event_snapshot[bond-v3-*]`. Inspection showed that the v3 test still used a title transfer as its concurrent writer. Once Credential v3 pins `fact:ownership:s-asset%3Atitle:bonds`, a legacy title transfer does not advance that scope stream. A valid scoped update also must preserve the original Bond so the exact command retry can still qualify.

The commit updates the v3 fixture to grant a distinct ownership Bond in the same scope stream. It advances the pinned revision while leaving the original Bond active. The final assertion preserves the v1/v2 title-transfer expectation and asserts that v3 does not mutate the legacy title right. Exact-commit rerun returns `236 passed, 5 warnings`.

## Migration status

- Verified in this slice: scoped Bond FactType and revision streams, package/schema discovery, current private read, exercised historical read, legacy projector compatibility, Credential v3 CAS, and exact-commit focused/frozen-selection checks.
- Static or partial: old-stream historical migration is safe only when stored event times exist; legacy no-time history is omitted from historical reads. Formal transfer direction still has a conflict between high-level Bond primitive text and detailed EventSchema, recorded in `m1-1-bond-formal-contract-audit-20261208.md`.
- Not established: that all historical archives have the required times, complete Bond FactType declaration acceptance against the formal Owner tables, broad reader completeness, full U7/U8, U9, U10 rollback evidence for the whole slice, all registered selections, full backend, Harness all, integration, deployment, live Unreal, or complete siege.
- M1-1 remains open. This commit is not a claim of complete Bond migration or Architecture v2 completion.


## Published A-tip rerun

The documentation reconciliation commit `61f6a3c8c994e8b33dd16ba431317b0ab14bde4a` has the same backend and packs tree as the Bond code commit `465306c7`. A fresh checkout-local run at the published tip returned `262 passed, 5 warnings` for the listed combined suite and `224 passed, 5 warnings` for the Bond-focused subset. Bond expiry, Ownership and shared-replay selections returned `12/0/0`, `24/0/0` and `990/0/0`. Raw output is under `F:/paralls-verification/thread-a/bond-published-61f6a3c8-20261208-04/`, `F:/paralls-verification/thread-a/bond-published-61f6a3c8-20261208-03/`, and `F:/paralls-verification/thread-a/bond-published-61f6a3c8-selections-20261208-01/` through `...-02/`. These are current published-tip bounded results and do not close the unit-wide gates listed above.
