# M2-2 Presence production spawn transport acceptance

## Revision and environment

- Acceptance commit `4fe19acbfb3b3a44f13a5666dd4de5927b44a39d`, parent `1d978ca5180f38a63970821bb1d1ae94e4c59e49`, on `thread-a/ownership-bond-followup-20261121`.
- This increment adds `backend/tests/test_presence_production_websocket.py` and expands the Presence and next-batch selections to 25 and 26 nodes. Existing A runtime dependencies are required when transplanting this test commit. An independently applicable runtime dependency closure has not been certified here.
- Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, version 3.12.2, SQLite 3.43.1. Each invocation verifies `app.__file__` under this A worktree's `backend`. All new output, TEMP, TMP and pytest temporary directories use F.
- Focused and failed first-selection evidence is retained under `F:/paralls-verification/thread-a/presence-production-committed-4fe19acb-20261207-01/`. Corrected selection evidence is under `F:/paralls-verification/thread-a/presence-production-committed-4fe19acb-20261207-02/`.

## Executed commands and results

Run from `F:/codex-temp/paralls-v2-thread-a-bond-20261121`, with the environment verified before each invocation.

```powershell
$env:PYTHONPATH = "$repo/backend"
$env:TEMP = $temp
$env:TMP = $temp
& $python -c "import app,sys,sqlite3; print(sys.version); print(app.__file__); print(sqlite3.sqlite_version)"

& $python -m pytest `
  backend/tests/test_presence_production_websocket.py `
  backend/tests/test_place_passability_runtime.py `
  backend/tests/test_siege_physical_input_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  backend/tests/test_morale_production_websocket.py `
  -q --tb=short -p no:cacheprovider "--basetemp=$run/pytest-temp"

# $temp uses a short absolute path with forward slashes.
$env:PYTEST_ADDOPTS = "-p no:cacheprovider --basetemp=$temp/$name"
& $python docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo $repo --selection $selection --output "$run/selection-$name"
```

| Check at `4fe19acb` | Actual result | Exit | Level |
|---|---|---|---|
| Eight focused files | `128 passed, 6 warnings in 23.65s` | 0 | 已验证 |
| Presence selection | `selected=25 problems=0 improvements=0` | 0 | 已验证 |
| Next-batch read-as selection | `selected=26 problems=0 improvements=0` | 0 | 已验证 |
| Facility/Presence source contract | `selected=112 problems=0 improvements=0` | 0 | 已验证 |
| Presence WebSocket route | `selected=1 problems=0 improvements=0` | 0 | 已验证 |
| Frozen Ownership | `selected=24 problems=0 improvements=0` | 0 | 已验证 |
| Frozen Modifier | `selected=12 problems=0 improvements=0` | 0 | 已验证 |
| Frozen Equipment | `selected=87 problems=0 improvements=0` | 0 | 已验证 |
| Frozen Inventory | `selected=56 problems=0 improvements=0` | 0 | 已验证 |
| Frozen shared-replay | `selected=990 problems=0 improvements=0` | 0 | 已验证 |

All nine listed selections completed with exit 0. The remaining 129 registered manifests also completed serially with exit 0, problems 0 and improvements 0 under `F:/paralls-verification/thread-a/presence-production-all-registered-4fe19acb-20261207-01/`. Combining the first four rows with those 129 covers all 133 registered manifests and 881 selected-node executions. Nodes may repeat between manifests. The frozen five selections separately cover 1,169 selected-node executions. `aggregate-summary.json` records exact manifest coverage and confirms unchanged backend, packs and selection source at `4fe19acb`. Full backend and Harness all were not run at this commit.

## Executed authority and transport boundary

The fixture loads the registered Facility Gate profiles and initializes the actual layered Facility authority. Fourteen signed v2 ram impacts exhaust durability and latch durability, then lower integrity to 20. The test observes a committed Pool `breach` entry event. It verifies that the Presence stream remains empty until an independently signed Presence assessment is committed. The resulting passability event links the final impact and assessment event IDs.

The input's `physics_tick` varies from 0 through 14. Authoritative world event time remains 0, independently supplied by the existing world-tick provider. Organization qualification is explicitly issued at tick 0 using the registered hierarchical organization reference.

After the seed ledger is closed, two production `main.app` lifespans spawn real child processes and reopen the same durable store. HTTP trusted-local enrollment issues credentials passed unchanged into WebSocket session binding. The production `presence_read` route returns the registered gate-03 passability fact with Owner Presence, source revision 1, event and known time 0, freshness 0 and full confidence.

The matrix covers unbound access, a qualified actor outside the binding, an actor lacking qualification, wrong organization, wrong place, a future tick and a separately bound actor from another faction. A successful read after rejection confirms route usability. Child PID/health, clean exit 0, zero execution credit and unchanged authority-seeded streams are asserted across both lifespans.

This scope is production ASGI TestClient plus spawned-child IPC reading authority-preseeded facts. TCP/Uvicorn deployment, live Unreal, production writer dispatch through the child and advancing-world historical transitions within that child remain unverified. Historical qualification and Presence source-time behavior retain the separately executed companion-test coverage. Production EventSchema factory completeness requires its own registry/graph evidence.

## Earlier failures and invocation correction

The first development-only node run returned `1 failed, 6 warnings in 1.40s`. The new assertion expected an empty tuple while `read_stream` returns an empty list. The new assertion was corrected to `[]`. The next run returned `1 passed, 6 warnings in 8.76s`, followed by a final precommit node run of `1 passed, 6 warnings in 8.51s`. These runs are retained under `presence-production-spawn-20261207-01/`, `presence-production-spawn-20261207-02/` and `presence-production-precommit-20261207-01/` in the thread-A F-drive evidence root.

The first exact-commit selection attempt returned `selected=25 problems=1 improvements=0`, with `1 failed, 24 passed, 6 warnings in 6.65s` and exit 1. Child startup raised `RuntimeProcessError: FileNotFoundError`. The invocation supplied unquoted Windows backslashes in the `PYTEST_ADDOPTS` string. `shlex.split` removed the backslashes, producing a drive-relative pytest directory below `backend/`. The recorded `temp-path-diagnostic.log` preserves the original and parsed arguments and the observed malformed directory.

The corrected invocation uses `F:/pv-a-presence-4fe19acb-20261207-02/<selection>` for pytest base temp. The same committed Presence node then passed in both the 25-node Presence and 26-node next-batch selections. Test and runtime source stayed at `4fe19acb`. Two independent in-process startup diagnostics also completed, with raw output retained under `presence-selection-startup-diagnostic-20261207-01/` and `-02/`. These diagnostics are recorded separately from production acceptance.

## Source and consumer evidence

The first committed-run root contains `source-time-rg.log`, `route-rg.log`, `reader-rg.log` and `coverage-rg.log`. These are static `rg` inventories, alongside the executed tests above.

- `backend/app/main.py` dispatches `presence_read` with actor, organization, place and historical tick. Session binding, actor scope and authoritative world-clock checks precede the reader.
- `backend/app/gameplay/read_as.py` uses Organization `qualification_at` and Presence `state_at` to obtain historical authority-backed facts. Denied, unknown and revision-zero sources yield no fact.
- Existing source-time contract is recorded in `m2-2-facility-presence-source-contract-20261201.md`. Historical reader behavior is recorded in `m2-2-presence-read-as-20261205.md`. Statements that the route was absent apply to those older revisions. Current production transport is exercised by the new test.
- Historical implementation SHAs include `8b2a854339019ac0c0a49a38b2dcc05430b6644f` for the Presence reader and `cfa4911fba6b79f6e54df675e34dee0f41fe28ff` for the bound route. They identify provenance. Independent applicability of that runtime closure remains unverified.

## Unit DoD and remaining coverage

| Item | Status for this increment |
|---|---|
| U1 | 仅静态，existing Facility, Presence and Organization ownership reused |
| U2 | 已验证，registered Gate profiles and passability fact used |
| U3 | 未做，this test increment introduces no event/schema migration. Complete graph visibility remains outside this test |
| U4 | 已验证，signed authority inputs, explicit qualification, enrollment and session binding |
| U5 | 已验证，committed source linkage and unchanged seeded streams after reads/reopen |
| U6 | 已验证，focused authority, reader and transport tests |
| U7 | 部分已验证，production Presence child transport added to direct historical-reader coverage |
| U8 | 未做，package migration is outside this increment |
| U9 | 部分已验证，focused regression and recorded selections. Full backend and Harness all pending |
| U10 | 已验证，scope, failed attempts, commands, raw paths and limitations recorded |
| U11 | 已验证，Presence 24→25 and next-batch 25→26 registered nodes |

No additional Morale input is required from B for this acceptance path. B can review Presence using the exact A acceptance checkout and the established Organization/source-time contracts. TCP/deployment, live Unreal, complete siege and complete U9 remain unverified. M2-2/U7 and Architecture v2 remain open.

## Rollback and delivery checks

`git revert 4fe19acbfb3b3a44f13a5666dd4de5927b44a39d` removes the test and two manifest additions. This rollback assessment is static. An actual revert has not been executed.

Delivery checks are recorded in the committed-run root as `p1-scan.log`, `staged-check.log` and `delivery-checks.log`. The evidence commit contains only this report, board, handoff and daily updates.

Automatic approval review rejected cleanup of two owned F-drive temporary directories with `blocked by policy` before execution. `owned-cleanup-status.json` records the exact targets and `not_executed` status. Those directories and the remaining-selection temporary root `F:/pv-a-preg-4fe19acb-1207-01` remain. Verification logs are retained. No alternate deletion was attempted.
