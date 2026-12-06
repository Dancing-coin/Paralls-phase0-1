# M2-2 Morale and read-as current A-tip verification

## Baseline and environment

- Branch `thread-a/ownership-bond-followup-20261121`
- Code/documentation HEAD `948c3aa194c53963807d31cb64f0d1c6256b25f0`
- Python `3.12.2`, interpreter `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`
- SQLite `3.43.1`
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Raw evidence `F:/paralls-verification/thread-a/morale-b-current-a-tip-20261206-03/`

## Verified on the A checkout

The nine-file Morale, Pool, Organization qualification, event persistence, Information replay, M6-5 and WebSocket focused command returned `177 passed, 6 warnings`, exit `0`.

The following selections were run serially with `compare_selection.py`. Every result returned `problems=0 improvements=0`.

| Selection | Selected |
|---|---:|
| `m2-2-read-as-next-batch.json` | 14 |
| M6-5 registered selections | 3, 5, 3, 8, 19, 29, 26, 6 |
| Ownership / Modifier / Equipment / Inventory / shared-replay frozen selections | 24 / 12 / 87 / 56 / 990 |

The focused route test includes the production M6-5 assembly, a four-member Organization roster, one casualty at event time 7, L5 dispatch, and bound-session `morale_read` at tick 8. The returned Decimal wire value is `75.00`.

## B report boundary

B's Morale reader commit is `5d5f25660303ea785dae9bed4e3d20786180b07e` with dependency `89e9e5f7`. Its `176 passed` and `9/0/0` reader selection remain evidence from the B checkout. This A run verifies A's current route and the compatible assembled behavior in the A tree. A shared checkout containing both exact implementations is still required before M2-2/U7 can be closed.

## Historical correction

The earlier raw run `F:/paralls-verification/thread-a/morale-route-casualty-20261206-01/` recorded `1 failed, 12 passed` because its test expected the wire string `75` while the established Decimal serializer returns `75.00`. The assertion is now `75.00`, and the current focused file and the nine-file combination pass. The earlier result remains retained as a failed historical run.

## Not covered

This evidence does not establish a shared A+B baseline, checkpoint-backed Pool projection, U9, full backend, Harness `all`, deployment, live Unreal transport, complete siege, Presence source completion, or Architecture v2 completion. No `integration` or `main` ref was changed.
