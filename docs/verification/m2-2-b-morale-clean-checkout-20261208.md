# B Morale reader clean-checkout recheck

- B branch: `thread-b/morale-read-as-20261203`
- Tested commit: `8600f7f30b5cdaed94707ca2a6362a489633b5f0`
- Checkout: detached worktree `F:/codex-temp/a-verify-b-morale-8600f7f3-20261208`
- Python: `D:/python/python.exe`, Python 3.12.2
- SQLite: 3.43.1
- `PYTHONPATH`: `F:/codex-temp/a-verify-b-morale-8600f7f3-20261208/backend`
- `app.__file__`: `F:/codex-temp/a-verify-b-morale-8600f7f3-20261208/backend/app/__init__.py`
- Raw evidence: `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`

## Verified

The nine-file focused suite listed in B's M2-2 evidence was run from the detached checkout. Result: `176 passed, 5 warnings in 17.97s`, exit code `0`. The original B run reported six warnings. The clean-checkout run is independently captured in `focused.log`.

Frozen selections from `docs/verification/absorb-main-3bf3418e/` returned:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

Each selection command exited `0`. Raw batch logs and selection metadata are in the corresponding `run-<selection>-20261208-02/` subdirectory under the raw evidence directory.

## Scope and remaining gaps

This recheck establishes that B's published final commit is reachable and that its reported focused suite and frozen selections reproduce from a clean detached checkout. It does not close M2-2/U7. The focused suite includes WebSocket connection-context tests, but B's own evidence says Morale production WebSocket session/actor binding and delivery-aware principal propagation remain unverified. The Pool projector still reads full EventStore history and does not consume its checkpoint, so Pool checkpoint-backed projection remains open. U9, full backend, Harness all, production deployment, live Unreal transport and complete siege were not run.

The first selection-runner invocation created output directories before invoking a runner that requires a nonexistent output path. It exited with `FileExistsError` before running selection nodes. The selections were rerun successfully into fresh, unique output directories listed above. No source or tracked files were changed in the B checkout.

## Conclusion level

- Verified: clean-checkout focused tests and all five frozen selections at B commit `8600f7f30b5cdaed94707ca2a6362a489633b5f0`.
- Static/report reconciliation: transport binding and Pool checkpoint-consumption gaps remain, based on B's evidence and inspected tests.
- Not verified: U7 completion, U9, full backend, Harness all, deployment, live Unreal transport and complete siege.
