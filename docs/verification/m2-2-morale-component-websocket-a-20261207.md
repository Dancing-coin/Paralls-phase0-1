# M2-2 Morale reader and component WebSocket acceptance

## Tested revision and provenance

- Tested A revision `1cb44bec81ec021ae1a551397741885cf51033fe`.
- A base `c94af88dff45042f5d7929a1335ec0bcfdecac78` already contains the runtime, registry, Pool event-time support and Organization qualification implementation.
- `71e1b639f615a6d41acf2cabe68a940f88a12d6a` adopts the B reader acceptance vectors and M6-5 reader test on the existing A runtime. B source is `5d5f25660303ea785dae9bed4e3d20786180b07e`, with dependency `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`. A retains its registered Facility parent `county_siege_facility@1.0.1` and its overlapping runtime implementation.
- `1cb44bec81ec021ae1a551397741885cf51033fe` adds ten component WebSocket cases, removes a duplicate test import and extends the existing selection from 14 to 24 nodes.
- Both new commits change tests and selection metadata. Applying them on an arbitrary older integration checkout requires the existing A runtime dependency closure. They do not constitute a standalone runtime delivery to integration.

## Environment

- Checkout `F:/codex-temp/paralls-v2-thread-a-bond-20261121`.
- Interpreter `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`.
- Verified `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py` before pytest.
- `TEMP`, `TMP` and pytest base temp point into the F-drive run directory. The relocated virtual environment retains references to its existing D-drive Python base and dependency source filenames. This run creates its selected temporary artifacts on F.
- Raw evidence `F:/paralls-verification/thread-a/morale-component-websocket-a-tip-20261207-01/` contains `head.txt`, `environment.log`, `pytest.log`, `pytest-exit-code.txt`, `selection.log`, `selection-exit-code.txt` and the selection batch artifacts.

## Commands and actual results

Run from the checkout root after the environment assertion.

```powershell
& $python -m pytest -q `
  backend/tests/test_morale_websocket_read.py `
  backend/tests/test_morale_read_as.py `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  --basetemp "$run/pytest-temp"

& $python docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo $repo `
  --selection docs/verification/selection/m2-2-read-as-next-batch.json `
  --output "$run/selection"
```

| Check | Actual result | Exit | Evidence level |
|---|---|---|---|
| Four focused files at A `1cb44bec` | `74 passed, 6 warnings in 10.52s` | 0 | 已验证 |
| Updated read-as selection | `selected=24 problems=0 improvements=0` | 0 | 已验证 |
| Same four files before adoption, isolated composition | `74 passed, 6 warnings in 10.50s` | 0 | 已验证 |
| Frozen five selections at this revision | 未运行 | — | 未覆盖 |
| Full backend and Harness all at this revision | 未运行 | — | 未覆盖 |

The isolated successful run is retained at `F:/paralls-verification/thread-a/morale-component-websocket-20261206-01/`. Results from separate runs are not added together. B's reported `176 passed` and frozen selection numbers remain B-checkout evidence.

## Executed WebSocket matrix

All ten new cases enter `main.component_app` through Starlette TestClient `/ws`, send JSON frames and consume the actual response frames. Bound cases perform the protocol-v2 trusted-local credential exchange and consume the accepted binding acknowledgement plus `websocket_session_bound`. The runtime uses real registered EventSchemas, Pool initialization and Organization qualification writes.

| Case | Query tick | Expected result |
|---|---|---|
| Granted faction and bound actor | 8 | One Morale fact with value `100`, Owner `Morale`, source revision 1 and event/known tick 5 |
| Unbound session | 8 | `websocket_session_required` |
| Actor outside bound actors | 8 | `morale_read_unavailable` |
| Other faction qualification | 8 | `morale_read_unavailable` |
| Missing qualification | 8 | `morale_read_unavailable` |
| Grant expires at tick 8 | 8 | `morale_read_unavailable` |
| Revocation recorded at tick 8, historical query before it | 7 | The historical Morale fact remains readable |
| Revocation effective at tick 8 | 8 | `morale_read_unavailable` |
| Query beyond authoritative tick 10 | 11 | `morale_read_unavailable` |
| Authoritative clock unavailable | 8 | `morale_read_unavailable` |

Each case compares the complete gameplay store snapshot before and after the read. This verifies zero gameplay writes for both allowed and rejected reads. The other focused files cover qualified role/faction reads, historical qualification, SQLite reopen, generic checkpoint + tail equivalence and existing route behavior.

## Initial failed attempt and transport boundary

The first test draft used `main.app` without entering its lifespan. All ten cases failed with `AttributeError` for missing `app.state.runtime_process`. The raw failed run is retained at `F:/paralls-verification/thread-a/morale-websocket-transport-20261206-01/` with exit 1. Root-cause inspection found that `main.app` is the production ASGI wrapper in `services/runtime_asgi.py`, while the existing session tests deliberately use `main.component_app`.

The accepted test follows that component seam. It exercises ASGI WebSocket frames and the application envelope-to-reader path in one process. Production lifespan, IPC to the spawned child, TCP/Uvicorn transport and deployed actor binding remain unverified for this Morale matrix. Earlier handoff references to a production matrix must be read with this boundary. This evidence does not close the production spawn-child gate.

## Delivery and remaining work

- 已验证 — A now supplies a committed route-plus-reader acceptance checkout, replacing the previous request that B first create one. B can use `1cb44bec` to compare reader vectors and report branch compatibility.
- 仅静态 — The two test commits have no runtime behavior changes. The production ASGI wrapper forwards envelopes to a separate runtime process. Its Morale-specific qualification/read path still needs its own verification.
- 未覆盖 — U9, full regression, Harness all, deployment, live Unreal, the complete siege workflow, and the production spawn-child Morale matrix. U1–U8 and U10–U11 receive only the focused evidence above and are not asserted complete for the migration unit.
- Presence remains a separate delivery review. Existing A evidence is `m2-2-facility-presence-source-contract-20261201.md` and `m2-2-presence-read-as-20261205.md`. Their source/time claims must be checked against an explicit delivery SHA before assigning a current input blocker.
- No new project-owner input is identified for this bounded Morale acceptance increment. A owns the remaining production transport investigation. M2-2/U7 remains open.
