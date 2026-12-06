# M2-2 Presence historical qualification over production TCP

## Revision and scope

Acceptance commit `61ed5c8e8aa1d476516b962d25ce0eb7ea5275f4`, parent `bd3fb90cba712f61d4c4de3ae4689a30c2b7c96b`, contains 118 insertions and 6 deletions across four files.

| File | Increment |
|---|---|
| `backend/tests/test_presence_production_websocket.py` | Three parameterized historical qualification cases and shared existing TCP exercise |
| `docs/verification/selection/m2-2-presence-read-as.json` | Register three cases, 26 to 29 nodes |
| `docs/verification/selection/m2-2-read-as-next-batch.json` | Register three cases, 31 to 34 nodes |
| `docs/v2-coordination/board.md` | Record this unit |

This test-only unit exercises existing approved Organization qualification, Facility source, independent Presence assessment, persisted world cadence, session binding and production TCP contracts. Existing fixed-tick TCP and TestClient coverage remains exercised. Production runtime, event schema and rule-pack changes are 未做.

## Environment and reproduction

Exact-commit raw root `F:/paralls-verification/thread-a/m22-presence-tcp-history-committed-61ed5c8e-20261207-01/` retains `run.py`, `environment.json`, focused/import logs, per-selection logs and output directories. The runner checks Python 3.12.2, SQLite 3.43.1, A-worktree `app.__file__`, exact HEAD and existing F tempfile directory. Each pytest/comparison receives A/backend PYTHONPATH and verified TMPDIR, TEMP and TMP on F.

```powershell
$python = 'F:/codex-temp/paralls-g0-py312/Scripts/python.exe'
$root = 'F:/paralls-verification/thread-a/m22-presence-tcp-history-committed-61ed5c8e-20261207-01'
$env:PYTHONPATH = 'F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend'
$env:TMPDIR = "$root/temp"
$env:TEMP = "$root/temp"
$env:TMP = "$root/temp"
& $python "$root/run.py"
```

The retained runner executes `python -m pytest` with `-q --tb=short -p no:cacheprovider` and an absolute F basetemp against seven files, then serially invokes `compare_selection.py --repo <A> --selection <manifest> --output <unique-F-path>` for every registered manifest and the frozen five.

- `backend/tests/test_presence_production_websocket.py`
- `backend/tests/test_place_passability_runtime.py`
- `backend/tests/test_siege_physical_input_runtime.py`
- `backend/tests/test_facility_gate_layered_runtime.py`
- `backend/tests/test_facility_integrity_runtime.py`
- `backend/tests/test_morale_production_websocket.py`
- `backend/tests/test_organization_qualification_runtime.py`

## Exact-commit results

Seven focused files returned `121 passed, 26 warnings in 80.95s`, exit 0. All 133 registered manifests completed, covering 893 selected-node executions with problems 0 and improvements 0. Frozen comparisons returned the following results.

| Selection | selected | problems | improvements |
|---|---|---|---|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

All 138 comparisons exited 0. `orchestrator-exit.txt` is 0, the orchestrator reached its DONE marker, and `source-diff-after.log` is empty. Exact acceptance HEAD remained unchanged.

## Verified historical matrix

The three new cases cover explicit revoked and unknown successor records and an exclusive expiry boundary. Each begins with signed Facility impacts and an independently signed Presence passability assessment at tick 0. Expiring grants end at tick 86400. Revoked/unknown cases append an Organization successor at tick 86400 using the original grant, expected revision 1 and existing schema event constant.

The existing production population mode, roster and persisted cadence advance through ticks 86400 and 172800. The test asserts confirmed tick 172800 and window start 86400 before opening production TCP.

Each case opens the real production Uvicorn HTTP/WebSocket app with a real spawned child. Trusted HTTP enrollment and WebSocket binding precede reads. Qualified reads at ticks 0 and 86399 return the exact Presence fact, value, source revision, event/known time and freshness. Reads at ticks 86400 and 172800 return `presence_read_unavailable` for the relevant revoked/expired/unknown state. A future query is denied, and a subsequent authorized historical read at 86399 still succeeds.

Existing unbound, wrong-actor, missing-qualification, wrong-organization, wrong-place and cross-faction rejections remain exercised. The entire matrix repeats after durable reopen through a distinct child. Restored cadence advances to at least 259200 after the first lifespan and 345600 after the second. Protected authority streams preserve exact event contents and ordering, and every seeded event remains identical by event ID. Production startup may append world/Facility events outside these protected streams. Children exit 0, no live child remains, execution credit is 0 and startup/shutdown failure flags are checked.

## Precommit evidence

Working-tree root `F:/paralls-verification/thread-a/m22-presence-tcp-history-working-bd3fb90c-20261207-01/` retains focused `5 passed, 24 warnings in 41.28s` and adjacent `121 passed, 26 warnings in 81.37s`, both exit 0. Environment checks verify Python 3.12.2, SQLite 3.43.1, A import and F tempfile. Import ordering was adjusted between these two checks. No fixture or invocation correction was required during this unit. An event-name draft was corrected to the existing schema constant during source inspection before testing. Earlier unit corrections remain attributed to their original evidence.

## Static attribution and limits

| Location | Attribution |
|---|---|
| `backend/tests/test_presence_production_websocket.py:54` | Existing authoritative setup now accepts optional qualification end tick, 仅静态 |
| `backend/tests/test_presence_production_websocket.py:198` | Parameterized historical qualification matrix, 仅静态 |
| `backend/tests/test_presence_production_websocket.py:354` | Durable cadence restoration assertion across TCP lifespans, 仅静态 |
| `backend/app/gameplay/read_as.py:206` | Existing historical qualification and Presence read boundary, 仅静态 |
| `backend/app/main.py:5709` | Existing production Presence handler, 仅静态 |

The executed tests establish the matrix described above. Exhaustive AST consumer inventory, P-3 registry enumeration and production runtime/schema changes are 未做 in this increment. No new B input is required for this accepted reader path.

## Unit DoD

| Item | Status and limit |
|---|---|
| U1 | 仅静态, approved Owner assignments reused |
| U2 | 已验证 existing FactType identity and output fields |
| U3 | Schema changes and exhaustive P-3 audit 未做 |
| U4 | 已验证 existing signed authorities, session binding and production TCP in this matrix |
| U5 | 已验证 scoped rejection zero writes and durable reopen, production R2 change 未做 |
| U6 | 已验证 historical/isolation reader matrix, exhaustive inventory not repeated |
| U7 | Partial, historical Presence qualification over advancing-world TCP verified, complete visibility migration open |
| U8 | Content and Resolver migration 未做 |
| U9 | Focused and registered/frozen selections 已验证, current full/Harness 未做 |
| U10 | Exact revision, raw paths and limitations recorded, H-A-556 registered |
| U11 | Three cases registered and exercised in both 29-node Presence and 34-node next-batch selections |

## Broader gates and handoff

Earlier full backend at `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` returned `5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Harness all failed at docs and later profiles were unexecuted. Exact-parent attribution remains unverified. Evidence is `m2-2-presence-schema-full-a-20261207.md`, with shared-checker escalation H-A-552. This test-only unit did not repeat those broad gates.

Production Pool projection still consumes complete event streams. Generic checkpoint + tail evidence does not establish a production Pool checkpoint consumer. Production child writer dispatch, complete graph projection, remote deployment, live Unreal and full siege remain unverified. M2-2/U7/U9 and Architecture v2 remain open.

Static rollback is `git revert 61ed5c8e8aa1d476516b962d25ce0eb7ea5275f4`. It was not executed. Transplanting this test unit requires existing A runtime dependencies. A minimal independently applicable runtime dependency closure was not established here.
