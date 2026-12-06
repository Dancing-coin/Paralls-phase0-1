# M2-2 Presence production loopback TCP acceptance

## Scope and revision

Acceptance `695ca21b5dfb29c66f3467c7287ba7ae17421204`, parent `6eb957da501fcbf8622a416e1e7a122c2447c05e`. Four files changed with 130 insertions and 3 deletions.

| File | Change |
|---|---|
| `backend/tests/test_presence_production_websocket.py` | Share authority setup and add actual TCP HTTP/WebSocket acceptance across two production lifespans |
| `docs/verification/selection/m2-2-presence-read-as.json` | Register the node, 25 to 26 nodes |
| `docs/verification/selection/m2-2-read-as-next-batch.json` | Register the node, 30 to 31 nodes |
| `docs/v2-coordination/board.md` | Register this test-only unit |

Existing approved signed Facility inputs, independent Presence assessment, Organization qualification, session binding and clock contracts supply all inputs. The increment changes tests and registration metadata. The prior spawn-node assertions are preserved through a shared setup helper.

## Environment and commands

Exact-commit raw root `F:/paralls-verification/thread-a/m22-presence-tcp-committed-695ca21b-20261207-01/` retains the runner, environment, import checks, focused output and comparison output. Python 3.12.2, SQLite 3.43.1 and A-worktree `app.__file__` are checked. TMPDIR, TEMP and TMP point to an existing F directory, verified before each pytest/comparison invocation.

```powershell
$python = 'F:/codex-temp/paralls-g0-py312/Scripts/python.exe'
$root = 'F:/paralls-verification/thread-a/m22-presence-tcp-committed-695ca21b-20261207-01'
$env:PYTHONPATH = 'F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend'
$env:TMPDIR = "$root/temp"
$env:TEMP = "$root/temp"
$env:TMP = "$root/temp"
& $python "$root/run.py"
```

The retained runner uses `python -m pytest` with `-q --tb=short -p no:cacheprovider` and absolute F basetemp for these seven focused files. It then invokes `compare_selection.py --repo <A> --selection <manifest> --output <unique-root>` serially for each registered manifest and the frozen five.

- `backend/tests/test_presence_production_websocket.py`
- `backend/tests/test_place_passability_runtime.py`
- `backend/tests/test_siege_physical_input_runtime.py`
- `backend/tests/test_facility_gate_layered_runtime.py`
- `backend/tests/test_facility_integrity_runtime.py`
- `backend/tests/test_morale_production_websocket.py`
- `backend/tests/test_organization_qualification_runtime.py`

## Exact-commit results

| Check | Actual result | Level |
|---|---|---|
| Seven focused files | 118 passed, 14 warnings in 54.93s, exit 0 | 已验证 |
| Registered selections | 133 manifests, 887 selected-node executions, problems 0, improvements 0 | 已验证 |
| Frozen ownership | 24/0/0 | 已验证 |
| Frozen modifier | 12/0/0 | 已验证 |
| Frozen equipment | 87/0/0 | 已验证 |
| Frozen inventory | 56/0/0 | 已验证 |
| Frozen shared-replay | 990/0/0 | 已验证 |
| Orchestrator and source identity | Exit 0, unchanged HEAD, empty backend/packs/selection diff | 已验证 |

Frozen rows show selected/problems/improvements. Registered counts include repeated nodes across manifests. `aggregate-summary.json` records all 138 comparisons and their raw output directories. `focused.log`, import/environment logs, exit files, `orchestrator.log` and `source-diff-after.log` retain original evidence. Both updated selections were exercised, with Presence 26 and next-batch 31 nodes.

## Verified behavior

Fourteen signed registered ram impacts exhaust both protection layers and breach integrity. Damage alone leaves the Place stream empty. An independent signed Presence assessment produces a passable event at tick 0 with pinned impact and assessment source event IDs.

The new node opens an owned ephemeral 127.0.0.1 listener with production Uvicorn HTTP/WebSocket protocol and actual `main.app`. HTTP health identifies the real spawned child. Trusted HTTP enrollment supplies the credential used for WebSocket session binding. An unbound read returns `websocket_session_required`.

The bound qualified actor reads the exact Presence FactType, passable value, Presence owner, revision 1, event and known time 0, freshness 0 and full confidence. Wrong actor, missing qualification, wrong organization, wrong place and a huge future tick return `presence_read_unavailable`. A separately bound authorized actor from another faction is denied. Allowed reads still succeed after rejections.

The complete TCP sequence repeats after durable reopen with a distinct spawned child. Both children exit 0 with no live process and execution credit 0. Seeded authority streams retain exact event contents and order across both lifespans. Production startup can append world/Facility events outside those protected streams. Startup/shutdown failure flags are checked.

## Precommit evidence

Working-tree root `F:/paralls-verification/thread-a/m22-presence-tcp-working-6eb957da-20261207-01/` records focused `2 passed, 12 warnings in 16.71s` and adjacent `118 passed, 14 warnings in 56.83s`, both exit 0. Environment checks verified Python 3.12.2, SQLite 3.43.1, A import and F temp. Only import ordering changed between those checks. This unit required no fixture or invocation correction. Earlier corrections remain attributed to their original reports.

## Static wiring attribution

| Location | Relationship and level |
|---|---|
| `backend/tests/test_presence_production_websocket.py:47` | Shared authoritative setup, 仅静态 attribution |
| `backend/tests/test_presence_production_websocket.py:185` | New TCP acceptance, 仅静态 attribution |
| `backend/tests/test_presence_production_websocket.py:192` | Owned Uvicorn lifecycle, 仅静态 attribution |
| `backend/app/main.py:5709` | Production Presence message handler, 仅静态 attribution |
| `backend/app/gameplay/read_as.py:206` | Qualification lookup and historical Presence read, 仅静态 attribution |
| `backend/app/gameplay/place_passability_runtime.py:379` | Historical state reconstruction, 仅静态 attribution |

Runtime behavior is exercised by the tests above. Exhaustive AST consumer and P-3 registry enumeration were not repeated for this test-only increment.

## Unit DoD and remaining work

| Item | Status and limit |
|---|---|
| U1 | 仅静态, existing approved Owner assignments reused |
| U2 | 已验证 exact existing FactType and output fields |
| U3 | Schema changes 未做, exhaustive P-3 audit not repeated |
| U4 | 已验证 signed authorities and production transport in this matrix |
| U5 | 已验证 scoped rejection zero writes and durable reopen, runtime R2 changes 未做 |
| U6 | 已验证 TCP read/isolation matrix, complete consumer inventory retains prior evidence |
| U7 | Partial, Presence TCP and session/actor/faction paths covered, complete visibility migration remains open |
| U8 | Content and Resolver migration 未做 |
| U9 | Focused and all registered/frozen selections 已验证, current full/Harness 未做 |
| U10 | 已验证 exact revision, raw paths, limitations and H-A-555 handoff recorded |
| U11 | 已验证 new node registered and exercised in both selections |

The TCP node uses fixed tick 0. Historical revoked/expired/unknown transitions retain adjacent component evidence. Advancing-world Presence history over the production child/TCP boundary remains uncovered. Full graph projection, production child writer dispatch, deployment, live Unreal and complete siege remain unverified. Production Pool reads still consume full event streams, and generic checkpoint-tail evidence does not establish Pool checkpoint consumption.

Earlier full backend at `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` returned `5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Harness all stopped at docs with exit 1 and later profiles unexecuted. Exact-parent attribution for those failures remains unverified. Shared-checker escalation H-A-552 stays open. This unit did not repeat those broad gates.

No new B input is required for this accepted reader path. M2-2/U7/U9 and Architecture v2 remain open. Static rollback is `git revert 695ca21b5dfb29c66f3467c7287ba7ae17421204`, which was not executed. Transplantation requires the existing A runtime dependencies. An independent runtime dependency closure was not established in this test-only unit.
