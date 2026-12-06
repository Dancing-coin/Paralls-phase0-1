# M6-5 casualty-to-Morale production read composition

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested code base: `fead5d835619f6ab4a40f9110f7fd61e72156b42`, plus the test-only change described here.
- Python: `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output: `F:\paralls-verification\thread-a\morale-route-casualty-20261206-01\`

## Composition verified

Extended `backend/tests/test_websocket_connection_context.py::test_morale_read_uses_bound_actor_scope_and_authoritative_world_clock` to use the actual `build_m6_5_siege_runtime` assembly. The test commits four Organization roster members and their alive facts, commits one member's casualty at tick 7, dispatches the committed transaction through the production M6-5 L5 dispatcher, and reads through the bound `morale_read` WebSocket route at tick 8. The route returns an accepted Morale fact with value `75.00` and `event_time=7`. Existing assertions in the same test continue checking actor binding, future-tick rejection, and read-only behavior.

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_websocket_connection_context.py -q --basetemp F:\paralls-verification\thread-a\morale-route-casualty-20261206-01\pytest-temp-final
```

Result: `13 passed, 6 warnings in 4.06s`, exit `0`. Raw log: `F:\paralls-verification\thread-a\morale-route-casualty-20261206-01\pytest-final.log`.

The M6-5 production wiring selection returned `selected=6 problems=0 improvements=0`, exit `0`. Command used `docs/verification/absorb-main-3bf3418e/compare_selection.py` with `docs/verification/selection/m6-5-production-wiring.json`; raw summary: `F:\paralls-verification\thread-a\morale-route-casualty-20261206-01\selection.log`.

## Limits and B follow-up

This is an A-side production composition test. It does not exercise B's Morale `GameplayReadAs` implementation on a shared baseline, nor the complete selector, cross-role/faction, historical grant/revoke/expiry/unknown, durable reopen, or checkpoint + tail reader matrix. B should apply the bounded A input delivery `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, reconcile its reader with A's `morale_read` route, then report exact baseline and reader SHAs plus those vectors. B should also state whether checkpoint-backed Pool projection is needed. No B-owned code, `integration`, `main`, or external docs were changed.

Full backend, Harness `all`, deployment, live Unreal, complete siege, and U9 were not run. M2-2/U7 and M6-5 remain incomplete.

The first local assertion expected `75`; the actual Pool wire value is `75.00`. The assertion was corrected to the established Decimal output and the complete test file was rerun successfully. Both runs are retained in the raw output directory.
