# M2-2 Morale shared-baseline composition check

## Baseline and scope

- A source baseline: `b3c2a0a74d948a64857daa2362ff589d4b99f7cd`.
- B dependency reviewed: `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`.
- B reader reviewed: `5d5f25660303ea785dae9bed4e3d20786180b07e`.
- B dependency is already represented in A's source state. Applying it directly to A produces a Pool context conflict because A contains the same compatibility closure.
- B reader was applied in an isolated F-drive worktree. Two overlapping hunks were resolved by retaining A's existing registry/Presence wiring and adding B's Morale reader assembly and tests.
- No A source, B-owned path, `integration`, or `main` ref was modified.

## Verified

- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the isolated A-based worktree were verified.
- Combined focused command ran `test_morale_read_as.py`, `test_m6_5_siege_runtime.py`, and `test_websocket_connection_context.py`.
- Result was `64 passed, 6 warnings`, exit `0`.
- B's registered `m2-2-b-morale-read-as-first-slice.json` selection returned `selected=9 problems=0 improvements=0`, exit `0`.
- The run exercised B's reader vectors together with A's bound production route and session/actor/clock handling.
- Raw output: `F:/paralls-verification/thread-a/morale-shared-reader-a-route-20261206-01/pytest.log` and `selection.log`.

## Interpretation

- **已验证**: A route plus B reader source can execute together after preserving A's existing overlapping registry and Presence wiring.
- **仅静态**: this is an isolated composition worktree, not a committed shared A+B baseline. The exact resulting tree has no commit SHA.
- **未验证**: B's independent frozen-selection report remains attributed to B's checkout. Checkpoint-backed Pool projection, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and Presence source completion remain outside this run.

## B handoff

B still needs to create or consume a shared committed baseline containing A's bound `morale_read` route and the reader assembly, then report that baseline SHA and reader SHA. The minimum vectors are production transport, session/actor binding, selector, cross-role and cross-faction isolation, historical granted/revoked/expired/unknown states, durable reopen, and checkpoint-plus-tail equivalence. Checkpoint-backed Pool projection should remain explicitly out of scope unless the migration contract is expanded.
