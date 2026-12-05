# M2-2 Morale WebSocket session route evidence

## Scope

A adds the `morale_read` envelope route in `backend/app/main.py` for the already registered garrison Morale FactType. The route binds the actor to the websocket session, uses the authoritative session world clock, delegates historical qualification and Pool projection to `GameplayReadAs`, and performs no writes.

## Environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Pre-commit worktree: A worktree with unrelated user files preserved
- Python: `3.12.2` from `D:\python\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`

## Verified

Command:

```powershell
D:\python\python.exe -m pytest backend/tests/test_websocket_connection_context.py backend/tests/test_morale_read_as.py backend/tests/test_morale_refold_runtime.py backend/tests/test_organization_qualification_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-route-regression-20261205-02\pytest-tmp
```

Result: `63 passed, 5 warnings`, exit code `0`.

The route vector verifies bound actor scope, authoritative world tick forwarding, historical `as_of_tick`, definition lookup, unauthorized actor rejection, future-tick rejection, and a zero-write snapshot. The underlying Morale/Organization suites include durable reopen and checkpoint-plus-tail vectors.

## Static-only and uncovered

- The route is wired to the existing A-side `M6_5SiegeRuntime.read_as` object. B still owns the broader positive selector/session acceptance and must verify its reader against the shared baseline.
- Cross-role and cross-faction matrix, production Gateway deployment, full backend, Harness `all`, live Unreal transport, and complete siege were not run.
- This evidence does not establish M2-2/U7 completion or Architecture v2 completion.
- `integration` and `main` were not modified.

## Classification

The focused route and regression vector are verified. Broader integration remains pending gate review.