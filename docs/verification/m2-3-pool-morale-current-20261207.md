# M2-3 Pool/Morale current-tip validation — 2026-12-07

## Baseline

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Commit at verification start: `f5a7b0d4`
- Python: `D:\python\python.exe`, version 3.12.2
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite: 3.43.1
- Raw output: `F:\paralls-verification\thread-a\m2-3-pool-morale-current-20261207-01\`

## Verified

Command, after setting `PYTHONPATH` to the current A worktree `backend`:

```text
D:\python\python.exe -m pytest -q backend/tests/test_pool_checkpoint.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py backend/tests/test_morale_websocket_read.py
```

Raw result:

```text
42 passed, 5 warnings in 8.06s
```

The tests cover Pool checkpoint reconstruction at every split, conflict rejection, SQLite reopen, non-empty tail folding, writer-after-reopen idempotency, exact Decimal preservation, Morale refold behavior, read-as behavior, and the existing WebSocket reader contract.

## Static or bounded only

- This run verifies the A-owned Pool/Morale code paths in the current worktree.
- It does not prove the B shared-baseline composition, production session/actor binding, delivery-aware principal propagation, or complete Pool reader integration.
- No frozen selection or shared-replay result is attached to this run.

## Unverified and still open

- Full M2-2/U7 Morale acceptance on the shared baseline.
- Presence production authority, Gate configuration, and complete Gateway/L5 path.
- U9 full backend/Harness all, deployment, live Unreal, and complete siege.
- Integration transplant of this A worktree.

This evidence is current-tip merged-state evidence. It is not independent slice evidence and does not establish Architecture v2 completion.
