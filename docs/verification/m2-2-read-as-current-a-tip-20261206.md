# M2-2 `read_as` current A-tip verification

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- A HEAD at verification: `dd2067b5c7bd8e408e4bedc055cf3c0e09663bd7`
- Python: `3.12.2`, interpreter `F:\\codex-temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- `PYTHONPATH`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`

## Verified

The A-side focused selection contained 14 pytest nodes and returned `14 passed, 6 warnings` with exit code `0`. Raw runner output is `F:/paralls-verification/thread-a/m22-read-as-current-a-20261206-153121/batch-0000.log`.

The selection manifest `docs/verification/selection/m2-2-read-as-next-batch.json` was executed with the A-side current tree and returned `selected=14 problems=0 improvements=0`. It includes Information recipient-private reads, Morale historical qualification reads, Presence historical reads, durable reopen, checkpoint-plus-tail reconstruction, and WebSocket session/authoritative-clock routes.

The A-side evidence verifies Information report and knowledge reads, Morale historical qualification and clock boundaries, Presence historical qualification and isolation boundaries, durable reopen, checkpoint-plus-tail reconstruction, and A-side route tests for bound actor scope and authoritative clock. Unavailable-source and unavailable-qualification tests are negative boundaries and do not prove every production source exists.

## B reader evidence kept separate

B's independent Morale reader slice is recorded in `docs/verification/m2-2-b-morale-read-as-20261206.md` on B's branch. Its reported focused result is `176 passed, 6 warnings`, Morale selection `selected=9 problems=0 improvements=0`, and frozen selections `24/12/87/56/990` with zero differences. That result is not attributed to this A-tip evidence.

B's reader implementation is `5d5f25660303ea785dae9bed4e3d20786180b07e`, with B's applied compatibility dependency `89e9e5f7`. The bounded A input closure remains `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, whose parent is B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`.

## B actions required

B should report the exact baseline and reader SHA used for its acceptance run, then verify or explicitly defer Morale production transport, session/actor binding, selector isolation, historical grant/revoke/expiry/unknown, durable reopen, checkpoint-plus-tail reader equivalence, and whether checkpoint-backed Pool projection is required. U9 and broader gates must be reported separately. B must not claim complete M2-2/U7 or Architecture v2 from the focused slice.

## U1-U10 status

| Unit | Status | Evidence or gap |
|---|---|---|
| U1 contract | Verified for this A-side read set | Current selection and prior read contract |
| U2 Owner/FactType semantics | Verified at tested reader boundary | Registered Information, Morale and Presence mappings |
| U3 authoritative facts | Partial | Tested inputs and historical source reads, not every production writer |
| U4 EventSchema/P-3 | Partial | Existing mappings exercised, full migration gate not rerun |
| U5 rules package | Partial | Tested assembled readers, complete package gate not rerun |
| U6 read paths | Partial | A-side routes tested, B transport acceptance separate |
| U7 `read_as` | Partial | A-side positive and negative paths pass, complete cross-branch gate open |
| U8 replay | Partial | Durable reopen and generic checkpoint-plus-tail pass, checkpoint-backed Pool projection open |
| U9 probe | Not run | No authenticated production probe in this run |
| U10 evidence | Verified for this slice | This file, selection manifest and F-drive raw output |

## Not covered

This evidence does not establish M2-2/U7, M3-1, Architecture v2, integration application, full backend green status, Harness `all`, deployment, live Unreal transport, or complete siege. No `integration` or `main` ref was changed.

