# M2-2 Morale production spawn transport acceptance

## Revision and environment

- Tested commit `0928778e5d20bff533a955f8d1dfe715acfe1df7`, parent `92aa86aa3f21025844ebfd99e6486b1f42f53ade` on A branch `thread-a/ownership-bond-followup-20261121`.
- Change consists of `backend/tests/test_morale_production_websocket.py` and one selection update. Existing A runtime dependencies remain necessary when transplanting this test commit.
- Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, version 3.12.2, SQLite 3.43.1. Before each pytest invocation, `PYTHONPATH` and verified `app.__file__` resolve to this A worktree's `backend`. TEMP, TMP and pytest base temp use F-drive directories.
- Raw committed-run evidence `F:/paralls-verification/thread-a/morale-production-committed-0928778e-20261207-01/` contains environment, HEAD, pytest output/exit code, selection output/exit code and batch artifacts.

## Executed commands and results

Run from `F:/codex-temp/paralls-v2-thread-a-bond-20261121` after setting the environment above.

```powershell
& $python -m pytest -q `
  backend/tests/test_morale_production_websocket.py `
  backend/tests/test_morale_websocket_read.py `
  backend/tests/test_morale_read_as.py `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  backend/tests/test_runtime_asgi.py `
  --basetemp "$run/pytest-temp"

& $python docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo . `
  --selection docs/verification/selection/m2-2-read-as-next-batch.json `
  --output "$run/selection"
```

| Check | Actual result | Exit | Level |
|---|---|---|---|
| Six focused files at `0928778e` | `92 passed, 6 warnings in 47.28s` | 0 | 已验证 |
| Expanded registered selection at `0928778e` | `selected=25 problems=0 improvements=0` | 0 | 已验证 |
| Same six files before commit | `92 passed, 6 warnings in 46.77s` | 0 | 已验证，工作区 |
| Same selection before commit | `selected=25 problems=0 improvements=0` | 0 | 已验证，工作区 |
| First corrected production-only run | `1 passed, 6 warnings in 7.93s` | 0 | 已验证，工作区 |

Precommit combined logs are in `F:/paralls-verification/thread-a/morale-production-acceptance-20261207-01/`. The corrected single-node run is in `F:/paralls-verification/thread-a/morale-production-spawn-20261207-02/`. Counts from these separate executions are recorded individually.

## Executed production boundary

The test seeds a durable ledger through the actual Morale initialization and Organization qualification authorities at tick 0, then closes it before startup. Both lifespans start `main.app` and its unchanged spawn child. Real HTTP trusted-local enrollment issues credentials consumed unchanged by `/ws` binding. The existing production world clock supplies the authoritative tick.

Each lifespan verifies an unbound rejection, an allowed read, an independently qualified actor outside the binding, a bound actor lacking qualification, a wrong role, a future tick and a separate wrong-faction session. Repeating the allowed read verifies the route remains usable after rejections. The successful fact has Owner Morale, value 100, source revision 1 and event/known time 0.

After each shutdown the child has exited with code 0 and execution credit is zero. Reopening the durable store confirms all preseeded Morale and qualification events are identical. Startup is allowed to write its own world/Facility streams. Complete-store zero-write assertions and historical expiry/revocation/unknown-clock cases remain in the companion component and direct-reader tests executed in the same focused run.

This verifies production ASGI lifespan and IPC with TestClient. TCP/Uvicorn, deployed credentials and live Unreal inputs remain unverified. The production case reads preseeded historical facts at tick 0. Advancing-world historical transitions are covered only by the companion component/direct-reader cases.

## Failed setup and root cause

The initial production-only attempt returned `1 failed, 6 warnings in 4.83s`, exit 1, before message dispatch. Evidence is retained in `F:/paralls-verification/thread-a/morale-production-spawn-20261207-01/`. The child reported `RuntimeProcessError: ValueError`.

An independent in-process startup diagnostic using a fresh owned F-drive fixture exposed `daily_rhythm_owner_append_rejected` from `WorldContinuityRuntime` initialization. Diagnostic output is retained in `F:/paralls-verification/thread-a/morale-production-startup-diagnostic-20261207-01/diagnostic.log`.

The original test persisted the limited Stormnight EventSchema registry into its seed ledger. Production startup also writes DailyRhythm events, absent from that registry. The corrected fixture uses the same `DurableGameplayEventStore(path)` construction as production `main._reset_runtime_state`. Production EventSchema factory completeness is outside this test's evidence. No runtime source change was required.

## DoD and remaining gates

| Item | Status for this increment |
|---|---|
| U1 | 仅静态，existing Morale and Organization ownership reused |
| U2 | 已验证，registered Morale fact returned through existing builder |
| U3 | 未做，no schema or visibility migration in this test increment |
| U4 | 已验证，real enrollment and session/actor binding through child |
| U5 | 已验证，seeded streams unchanged after reads and durable reopen |
| U6 | 已验证，focused reader and adjacent ASGI acceptance |
| U7 | 部分已验证，production Morale transport added to existing historical-reader evidence |
| U8 | 未做，no package migration in this increment |
| U9 | 部分已验证，focused tests and one registered selection only |
| U10 | 已验证，failed setup, scope and evidence recorded |
| U11 | 已验证，registered selection expanded from 24 to 25 nodes |

Frozen five selections and all other registered selections were not rerun at this commit. Full backend, Harness all, deployment, complete siege and live Unreal were not run. M2-2/U7 and Architecture v2 remain open. No new input is required from B for this Morale transport increment. Presence needs a separate exact-revision source/time and transport review against existing A code.

## Safety and rollback

The two-path test-only commit can be reverted with `git revert 0928778e5d20bff533a955f8d1dfe715acfe1df7`. This is a static rollback assessment, not an executed revert. P-1 five-pattern scan found zero matches, so there are no matched-substring/public-status rows. The enrollment bootstrap string is a controlled fixture value. Cached diff checks passed. Existing unrelated untracked files were excluded from staging.
