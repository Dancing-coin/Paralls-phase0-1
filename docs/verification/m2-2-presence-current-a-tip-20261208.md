# M2-2 Presence current A-tip verification

## Scope and baseline

- Source: A branch `26fb92ff81b798fa96f3c9f4841b5d03a43661f9`.
- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`.
- Python: `D:/python/python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Raw output: `F:/paralls-verification/thread-a/presence-current-a-tip-20261208-01/`.
- All new temporary and verification paths used F drive.

## Commands and results

The focused command set was the eight existing Presence, Facility, siege-input, WebSocket and Morale production test files listed in the prior committed Presence acceptance. The command used `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`, `D:/python/python.exe -m pytest`, `-p no:cacheprovider`, and an F-drive `--basetemp`.

Result: `136 passed, 25 warnings`, exit `0`.

Presence-specific registered selections were run with `docs/verification/absorb-main-3bf3418e/compare_selection.py`.

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| `m2-2-presence-read-as` | 29 | 0 | 0 |
| `m2-2-presence-websocket-route` | 1 | 0 | 0 |
| `m2-2-facility-presence-source-contract` | 112 | 0 | 0 |
| `m2-2-facility-presence-event-time` | 2 | 0 | 0 |

Frozen baseline selections were run from `docs/verification/absorb-main-3bf3418e/`.

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

The first attempt used a non-existent `docs/verification/selection/` path for the frozen files. Those failed file lookups are retained in the raw logs and are excluded from the results above. The corrected invocation used the frozen baseline directory and completed all five selections with exit `0`.

## Coverage classification

- **已验证**: current-tip focused Presence production spawn and loopback coverage, historical qualification and scope rejection, durable reopen, session/actor binding, authoritative clock, source event time, and the four Presence selections plus frozen five selections.
- **仅静态**: broader EventSchema factory completeness and full producer/consumer inventory beyond the executed tests.
- **未覆盖**: full backend suite, Harness all, TCP/Uvicorn deployment acceptance as a separate deployment check, live Unreal, complete siege, complete U7/U9, and integration transplant.

This evidence is A-tip verification. It does not establish B's Morale branch as a shared baseline and does not claim Architecture v2 completion.
