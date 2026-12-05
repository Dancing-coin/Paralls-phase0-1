# M2-2 Morale production `read_as` assembly

## Scope

This unit wires the existing production session reader to the pinned
`county_siege_morale_presence@1.0.2` package and its
`county_siege_facility@1.0.0` parent. It combines the Information and Morale
FactType registries and constructs `MoraleRefoldAuthority` from the versioned
pack model parameters and Pool bounds. No new Owner, event schema, writer,
Gateway/L5 dispatcher, or Gate impact source is introduced.

## Evidence

| Item | Result | Level |
|---|---|---|
| Python | `Python 3.12.2` from `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` | verified |
| Import path | `F:/codex-temp/a-pool-foundation-20261204/backend/app/__init__.py` | verified |
| Production module import | `import app.main` succeeded | verified |
| Morale and session tests | `25 passed, 6 warnings` | verified |
| Command | `PYTHONPATH=F:/codex-temp/a-pool-foundation-20261204/backend python -m pytest -q backend/tests/test_morale_read_as.py backend/tests/test_gameplay_read_as_session_service.py` | verified |
| Full U7 route with a live qualified Morale event stream | not run | not verified |
| Gateway/L5 writer dispatch, Presence input, Gate impact source | not implemented in this unit | blocked / uncovered |
| Backend full suite | not run in this unit | not verified |

## Boundary notes

The modified `backend/app/main.py` is a shared cross-file. The change is
limited to reader assembly in `_reset_runtime_state`, after the existing
Information pack load. Session binding and authoritative-clock checks remain
owned by `GameplayReadAsSessionService`.

This commit does not establish Morale U7 completion. A live qualified read,
checkpoint-tail at the session boundary, production Gateway/L5 dispatch,
Presence production source, and Gate impact verification remain open.
