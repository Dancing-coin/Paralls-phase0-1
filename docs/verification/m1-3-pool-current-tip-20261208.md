# M1-3 Pool current-tip bounded verification — 2026-12-08

- Source A tip: `ec90764c1177571221c30e4ddcc95c8d7f6c4c17`. No code changes were made for this evidence unit.
- Environment: Python 3.12.2 (`D:\python\python.exe`), SQLite 3.43.1, `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`, `PYTHONPATH` pointed at the current A worktree.
- Focused command: `python -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_pool_checkpoint.py backend/tests/test_morale_refold_runtime.py backend/tests/test_organization_qualification_runtime.py`.
- Focused result: `81 passed, 1 warning` in 1.30s, exit 0. Raw output: `F:/paralls-verification/thread-a/m13-pool-current-tip-20261208-02/`.
- Registered `m1-3-pool.json`: `selected=51 problems=0 improvements=0`, exit 0. Raw output: `F:/paralls-verification/thread-a/m13-pool-selection-20261208-03/`.
- Registered `m1-3-pool-checkpoint.json`: `selected=17 problems=0 improvements=0`, exit 0. Raw output: `F:/paralls-verification/thread-a/m13-pool-checkpoint-selection-20261208-03/`.
- Verified bounded behavior includes Pool writer rejection/idempotency, event-time initialization and integration, casualty refold, checkpoint split equivalence, conflict rejection, SQLite reopen, non-empty tail, historical Morale reads and zero-write rejection.
- U1/U2 static preservation. U3 selected compatibility only. U4/U5/U6 bounded verified by the focused suite and selections. U7/U8 unperformed. U9 full backend and Harness remain unverified and have prior environment/domain failures. U10 actual revert/transplant not run. U11 registered selections executed.
- This is current-tip bounded evidence only. It does not establish completion of M1-3, U7, U9, or Architecture v2. Production D6 budget, automatic checkpoint scheduling, complete Pool reader integration and deployment/live Unreal remain open.
- No new B input is required for this A-owned verification. B still needs to publish a correct shared Morale composition SHA and complete its remaining U7 production session/actor binding and Pool projection evidence.
