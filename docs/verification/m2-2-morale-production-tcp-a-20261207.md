# M2-2 Morale production loopback TCP acceptance

## Scope and revision

Acceptance `58fb5ff2e47bcdc514fdeae7700020e0ff436211`, parent `00181283886c7023bbaf5a865558c268ddd512a8`. Three files changed with 139 insertions and 1 deletion.

| File | Change |
|---|---|
| `backend/tests/test_morale_production_websocket.py` | Real loopback TCP HTTP/WebSocket acceptance with two production lifespans |
| `docs/verification/selection/m2-2-read-as-next-batch.json` | Register the node, selection grows from 29 to 30 |
| `docs/v2-coordination/board.md` | Register the test-only unit |

The approved Morale, Organization qualification, session-binding and authoritative-clock contracts supply the inputs. Production runtime, event schemas and rule packs received no changes in this increment. This evidence follow-up updates this file, board, handoff and daily.

## Environment and reproducible commands

Exact-commit raw root is `F:/paralls-verification/thread-a/m22-morale-tcp-committed-58fb5ff2-20261207-01/`. `environment.json` records Python 3.12.2, SQLite 3.43.1 and the A-worktree `app.__file__`. An existing F temp directory is verified. TMPDIR, TEMP and TMP all point there. Before each pytest/comparison invocation, `run.py` checks Python, import origin and F tempfile location.

```powershell
$python = 'F:/codex-temp/paralls-g0-py312/Scripts/python.exe'
$root = 'F:/paralls-verification/thread-a/m22-morale-tcp-committed-58fb5ff2-20261207-01'
$env:PYTHONPATH = 'F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend'
$env:TMPDIR = "$root/temp"
$env:TEMP = "$root/temp"
$env:TMP = "$root/temp"
& $python "$root/run.py"
```

The retained runner executes six focused files with `-q --tb=short -p no:cacheprovider` and absolute F basetemp, then serially invokes `compare_selection.py --repo <A> --selection <manifest> --output <unique-root>` for every registered manifest and frozen five.

- `backend/tests/test_morale_production_websocket.py`
- `backend/tests/test_morale_websocket_read.py`
- `backend/tests/test_morale_read_as.py`
- `backend/tests/test_organization_qualification_runtime.py`
- `backend/tests/test_population_durable_cadence_recovery.py`
- `backend/tests/test_morale_refold_runtime.py`

| Check | Observed result | Level |
|---|---|---|
| Six focused files | 99 passed, 10 warnings in 45.35s, exit 0 | 已验证 |
| Registered selections | 133 manifests, 885 selected-node executions, problems 0, improvements 0 | 已验证 |
| Frozen ownership | 24/0/0 | 已验证 |
| Frozen modifier | 12/0/0 | 已验证 |
| Frozen equipment | 87/0/0 | 已验证 |
| Frozen inventory | 56/0/0 | 已验证 |
| Frozen shared-replay | 990/0/0 | 已验证 |
| Orchestrator | exit 0, HEAD unchanged, source diff empty | 已验证 |

Frozen rows show selected/problems/improvements. Registered counts include repeated nodes across manifests. `aggregate-summary.json` records all 138 comparisons and their raw output directories. `focused.log`, exit files, `orchestrator.log`, environment and per-command import logs preserve original output. `source-diff-after.log` confirms unchanged backend, packs and registered selections.

## Verified behavior and limits

The new node seeds Morale initialization at tick 0 and an Organization-issued granted qualification for the approved faction. It opens an owned ephemeral listener on 127.0.0.1 and serves actual production `main.app` through Uvicorn using the registered WebSocket protocol. HTTP health identifies a real child process distinct from the test process.

An unbound WebSocket request returns `websocket_session_required`. Trusted local HTTP enrollment returns the credential used for actual WebSocket binding. The bound actor reads Morale 100 with exact FactType, Native Morale owner, source revision 1, event/known time 0, freshness 0 and full confidence. Actor mismatch, role mismatch and a huge future tick return `morale_read_unavailable`. A permitted read succeeds again after those rejections.

The full sequence repeats after server shutdown and durable reopen with a distinct spawned child. Both children exit with code 0, no live child and execution credit 0. Seeded Morale/qualification streams are byte-equivalent at the event-model level after each lifespan. Startup may append its own world/Facility events. The assertion protects seeded authority streams and preserves their original event order and contents.

Cross-faction and historical revoke/expiry/unknown boundaries remain covered by adjacent production TestClient cases. The new TCP node tests active-grant actor/role/future boundaries. Historical transition coverage over actual TCP was not added. Loopback transport is verified within one host. Deployment, TLS, remote network behavior and live game presentation remain unverified.

## Precommit attempts

Working-tree raw root `F:/paralls-verification/thread-a/m22-morale-tcp-working-00181283-20261207-01/` contains `focused.log` with `1 passed, 10 warnings in 9.33s` and `adjacent.log` with `99 passed, 10 warnings in 47.74s`. Both commands exited 0. Environment checks verified Python 3.12.2, A import and existing F temp. No fixture or invocation correction was needed in this unit. Earlier historical-clock fixture corrections and C-temp fallback remain documented in `m2-2-morale-production-history-a-20261207.md`.

## Static wiring evidence

| Location | Relationship and level |
|---|---|
| `backend/tests/test_morale_production_websocket.py:236` | New TCP acceptance entry, 仅静态 attribution |
| `backend/tests/test_morale_production_websocket.py:273` | Owned Uvicorn listener and lifecycle helper, 仅静态 attribution |
| `backend/app/main.py:5650` | Production Morale message handler, 仅静态 attribution |
| `backend/app/gameplay/read_as.py:169` | Qualification lookup followed by historical Morale projection, 仅静态 attribution |
| `backend/app/gameplay/morale_refold_runtime.py:210` | Historical projection reads full event stream, 仅静态 attribution |

The runtime behavior above is exercised by tests. Exhaustive AST consumer enumeration and P-3 registry enumeration were not repeated in this test-only unit. It adds no event type or payload field.

## Unit DoD

| Item | Status and limit |
|---|---|
| U1 | 仅静态, approved Native Morale and Organization ownership reused |
| U2 | 已验证 existing FactType and output fields in focused reads |
| U3 | No schema change performed, exhaustive P-3 not repeated |
| U4 | 已验证 approved authority and production transport in the focused matrix |
| U5 | 已验证 scoped zero-write rejection and durable reopen, no R2 runtime change performed |
| U6 | 已验证 TCP read matrix, complete consumer inventory retains prior/static evidence |
| U7 | Partial, Morale loopback transport verified, complete visibility migration open |
| U8 | No content or Resolver migration performed |
| U9 | Registered/frozen selections verified, current full backend and Harness all not run |
| U10 | 已验证 exact revision, raw logs, limits and handoff recorded |
| U11 | 已验证 new node registered and exercised in the 30-node selection |

## Broader gates and next dependency

Earlier full backend at `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` returned `5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Harness all failed at docs, later profiles unexecuted. H-A-552 retains the shared-checker escalation. This unit did not repeat those broad commands. No exact-parent comparison for the five broad failures has been performed.

No new Morale input is required from B for this reader path. Production Pool projection still reads full streams and has no checkpoint consumer. Generic checkpoint + tail evidence does not establish Pool checkpoint consumption. Complete graph projection, production child writer dispatch, live Unreal, deployment and complete siege remain unverified. M2-2/U7/U9 and Architecture v2 remain open.

`git revert 58fb5ff2e47bcdc514fdeae7700020e0ff436211` is the statically assessed rollback. It was not executed. Transplantation requires A's existing runtime dependencies. An independently applicable runtime dependency closure was not established by this test-only unit. Integration and main were outside the write scope.
