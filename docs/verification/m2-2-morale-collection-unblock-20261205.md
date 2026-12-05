# M2-2 Morale collection unblock

## Change

Added `backend/app/gameplay/m6_5_siege_runtime.py` as the minimal A-owned content
binding required by `test_morale_read_as.py`. It exposes the pinned 1.0.2 Morale /
Presence pack paths, registered owner domains, and deterministic resolver handlers.
It does not add the M6-5 production dispatcher, Gateway routing, or Presence writer.

## Verification

- Python 3.12.2, import path `F:/codex-temp/a-pool-foundation-20261204/backend/app/__init__.py`.
- `pytest backend/tests/test_morale_read_as.py -q` → `4 passed, 2 warnings`.
- Organization qualification and Pool regression run → `62 passed, 2 warnings`.
- The previous collection error `ModuleNotFoundError: app.gameplay.m6_5_siege_runtime` is resolved.

## Evidence level

The Morale reader's four focused tests are verified. This does not verify a
production M6-5 dispatcher, Gateway/L5 wiring, Presence production input,
Morale checkpoint-tail integration, U7, or the backend full suite. The module
is a minimal dependency closure and has not been tested as an independent
integration commit outside this branch history.

## Uncovered

Production Gate values and siege flow remain uncovered. The approved gate-v1
values are recorded as content guidance only and are not reported as a passing
production Gate verification.

## Post-commit selection verification

Commit `d650f363` was verified with the required current-worktree import path
and Python 3.12.2. Raw outputs are under
`F:/paralls-verification/thread-a/m2-2-morale-20261205-02/`.

| Selection | Result | Evidence level |
|---|---:|---|
| `m2-2-read-as-session.json` | `selected=21 problems=0 improvements=0` | verified |
| `m2-2-read-as-inputs.json` | `selected=19 problems=0 improvements=0` | verified |
| `m2-2-organization-qualification.json` | `selected=33 problems=0 improvements=0` | verified |

These runs verify the committed content binding and existing session, input, and
qualification contracts. They do not establish Morale U7 completion,
checkpoint-plus-tail replay, Presence production input, M6-5 Gateway/L5 dispatch,
or production Gate execution.
