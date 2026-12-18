# M3-3 Debt replay regression on current B worktree

- Date: 2026-12-18
- B worktree: `F:\codex-temp\paralls-v2-thread-b-debt-contract-20261121`
- Branch and base: `thread-b/morale-read-20261203` at `cd5e70e0265f64dc1531d95582ca00b30b5efd11` (`2026-12-03 00:11:46 +0800`)
- Scope: B-owned Debt duplicate replay handling. The B branch was clean before this change. Its existing board and coordination records end on 2026-12-03 and do not reflect A's 2026-12-18 recommendation or this verification.

## Change

Added one parameterized regression to `backend/tests/test_debt_runtime.py` for all seven Debt command paths: issue, pay, cancel, overdue, default, reverse cancellation, and correct payment. After a successful command, the test corrupts the replay result's first committed event ID, retries the identical command, expects `owner_replay_event_missing`, and asserts that the event stream is unchanged.

The Debt runtime already routes these operations through the shared `replay_duplicate` helper. No runtime behavior changed. The regression makes the Debt integration boundary explicit and covers all seven public command paths. The edited test file SHA-256 is `AF8741913E77EC7278E7B210A8C345C1288974E8610FDBB86FF14A54FB7502F1`.

## Verification

- Before the test addition, Debt, Contract, and INF-2AL public-milling tests passed: `41 passed, 1 warning`.
- After the addition, the same focused suite passed: `48 passed, 1 warning`, exit `0`.
- `git diff --check -- backend/tests/test_debt_runtime.py` passed in the B worktree.
- Raw evidence: `G:\paralls-verification\thread-b\contract-debt-current-b-20261218-03\`. Pytest log SHA-256 `648437497BAC8A0FB29F69B4210FD5F69858C44374939BDBC454CC43226DB718`; JUnit SHA-256 `98C54C46FEB495A83CB846873C0474906C31FA400591624EA167D817B481B379`.

## Limits and coordination state

This closes only the added Debt replay-regression slice. It does not close M3-3, validate concurrent or durable-reopen behavior, or establish application Gateway reachability. The B board remains at its 2026-12-03 state. A's M0-5 recommendation remains an A-side proposal pending the lead's API ruling, revision semantics, migration scope, and `shared_contracts.py` assignment. No B board, runtime source, commit, push, or merge was changed.
