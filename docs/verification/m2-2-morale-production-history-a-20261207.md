# M2-2 Morale production historical qualification clock

## Scope and revision

Acceptance `55e38cd46c05648cadcd9013a221e9fbc038aaf5`, parent `34446ff10ff248dffe23da2a0e1961b9231a387b`. Three files changed with 138 insertions and 3 deletions.

| File | Change |
|---|---|
| `backend/tests/test_morale_production_websocket.py` | Three production historical qualification cases and optional freshness assertion |
| `docs/verification/selection/m2-2-read-as-next-batch.json` | Register three cases, selection grows from 26 to 29 nodes |
| `docs/v2-coordination/board.md` | Register the test-only unit |

The evidence follow-up changes this file, board, handoff and daily. Runtime, event schemas and rule packs have no changes in this increment.

## Environment and commands

Exact-commit raw root is `F:/paralls-verification/thread-a/m22-morale-clock-committed-55e38cd4-20261207-01/`. `environment.json` records Python 3.12.2, SQLite 3.43.1, A import `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py` and an existing `temp/` directory under the raw root. TMPDIR, TEMP and TMP all point there. Before each pytest or comparison command, retained `run.py` verifies Python, A import and F tempfile location.

```powershell
$python = 'F:/codex-temp/paralls-g0-py312/Scripts/python.exe'
$root = 'F:/paralls-verification/thread-a/m22-morale-clock-committed-55e38cd4-20261207-01'
$env:PYTHONPATH = 'F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend'
$env:TMPDIR = "$root/temp"
$env:TEMP = "$root/temp"
$env:TMP = "$root/temp"
& $python "$root/run.py"
```

The runner executes these files using `-q --tb=short -p no:cacheprovider` and an absolute F basetemp.

- `backend/tests/test_morale_production_websocket.py`
- `backend/tests/test_morale_websocket_read.py`
- `backend/tests/test_morale_read_as.py`
- `backend/tests/test_organization_qualification_runtime.py`
- `backend/tests/test_population_durable_cadence_recovery.py`
- `backend/tests/test_morale_refold_runtime.py`

It then runs compare_selection.py serially over all registered manifests and frozen five, records every result and asserts unchanged HEAD. Post-run comparison confirmed unchanged backend, packs and manifests.

| Check | Observed result | Level |
|---|---|---|
| Six focused files | 98 passed, 6 warnings in 37.49s, exit 0 | 已验证 |
| Registered selections | 133 manifests, 884 selected-node executions, problems 0, improvements 0 | 已验证 |
| Frozen ownership | 24/0/0 | 已验证 |
| Frozen modifier | 12/0/0 | 已验证 |
| Frozen equipment | 87/0/0 | 已验证 |
| Frozen inventory | 56/0/0 | 已验证 |
| Frozen shared-replay | 990/0/0 | 已验证 |
| Orchestrator | exit 0, HEAD unchanged | 已验证 |

Frozen rows show selected/problems/improvements. Their total is 1169. Manifest execution counts include repeated nodes across selections. `aggregate-summary.json` lists all 138 comparisons and their raw directories. `focused.log`, `focused-exit.txt`, `orchestrator.log`, `orchestrator-exit.txt` and per-command import checks retain original outputs.

## Verified behavior

Three cases cover revoked, expired and unknown qualifications. The fixture uses real WorldContinuityRuntime, production roster loader, RuntimeCadencePublisher and PopulationCadenceDriver. Morale initialization and grant are committed at tick 0. Cadence advances to 86400, the qualification changes or expires, then cadence advances to 172800.

Each case starts actual main.app twice with a real spawn child, HTTP enrollment and WebSocket binding. Reads at ticks 0 and 86399 return Morale 100, event/known time 0 and corresponding freshness. Ticks 86400 and 172800 return morale_read_unavailable. A huge future tick is also unavailable. In these inactive cases its error alone cannot attribute rejection specifically to clock validation. Earlier active-grant acceptance independently tests future-time rejection.

Allowed historical reads repeat after rejection. Children exit cleanly with released execution credit at zero. Durable reopen preserves all seeded event contents, Pool/Morale and Organization streams receive zero additional writes, and confirmed world time continues beyond 172800 after startup. Production legitimately appends cadence and other startup events.

## Corrected attempts

Precommit root `F:/paralls-verification/thread-a/m22-morale-clock-a-34446ff1-20261207-01/` uses parent 34446ff1 plus the uncommitted test.

| Log | Observed result | Correction |
|---|---|---|
| focused.log | 3 failed, 6 warnings in 1.45s | Use production roster loader instead of main.population_roster before assembly |
| focused-retry.log | 3 failed, 6 warnings in 11.80s | Scope zero writes to Morale/qualification streams and preserve prior events by ID, allowing legitimate cadence advancement |
| focused-corrected.log | 4 errors, 6 warnings in 1.39s | Fix nonexistent basetemp parent |
| focused-corrected-02.log | 4 passed, 6 warnings in 28.99s | F temp directory was missing, tempfile fell back to C:/Users/User/AppData/Local/Temp |
| adjacent.log | 98 passed, 6 warnings in 38.54s | Create and verify F temp directory and set all three variables |

The C fallback departed from F-only placement. That attempt lacks F-isolation evidence. No D allocation was observed for these attempts. No unidentified C files were deleted. The exact-commit run verifies the existing F temp directory. Corrections affected the new fixture and invocation only.

The first documentation-generation command subsequently failed on a regex-group indexing error before any write. File-existence and diff checks confirmed no partial documentation changes. The corrected generator then produced this evidence.

## Static call evidence

| Location | Relationship |
|---|---|
| backend/tests/test_morale_production_websocket.py:120 | New production history test |
| backend/tests/test_morale_production_websocket.py:241 | Optional freshness assertion in read helper |
| backend/app/main.py:388 | Default production clock advances by a window |
| backend/app/main.py:843 and :852 | Restored publisher confirmed tick feeds cadence driver |
| backend/app/main.py:5650 and :5696 | Bound Morale route passes authoritative world time into read_as |
| backend/app/gameplay/read_as.py:170 | Morale qualification lookup before historical projection |
| backend/app/gameplay/organization_qualification_runtime.py:111 | recorded/effective history, expiry and future rejection |
| backend/app/world_runtime/population_driver.py:287 | Production cadence loop |

Relationships above are scoped rg/source attribution, marked 仅静态. Behavior is exercised by the acceptance matrix. Exhaustive AST consumer enumeration was not repeated in this test-only unit.

## U1–U11

| Item | Status and limit |
|---|---|
| U1 | 仅静态, approved Native Morale and Organization declarations reused |
| U2 | 已验证 existing FactType within focused reads |
| U3 | No schema change performed, production startup exercised, exhaustive P-3 not repeated |
| U4 | 已验证 existing authority/store/cadence/read_as paths in focused matrix |
| U5 | Focused reopen and read rejection evidence, runtime R2 change not performed |
| U6 | 已验证 historical reader matrix, complete consumer inventory retains prior/static evidence |
| U7 | Partial, production child historical qualification verified, full visibility migration open |
| U8 | Content/Resolver migration not performed, existing content reused |
| U9 | Selections verified, earlier full backend/Harness failed, current full/Harness not rerun |
| U10 | 已验证 changed files and evidence recorded |
| U11 | 已验证 three cases registered and executed in 29-node unit selection |

## Broader gates and handoff

Earlier full backend at `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` returned 5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings, exit 1. Harness all failed at docs, later profiles unexecuted. See `m2-2-presence-schema-full-a-20261207.md` and shared-checker escalation H-A-552. No fresh exact-parent comparison exists. This test-only increment did not repeat full backend or Harness.

No new Morale input is required from B for this path. Pool projection still consumes full streams without a production checkpoint consumer. Actual TCP transport, deployment, production child writer dispatch, complete graph projection, live Unreal and full siege remain unverified here. Generic checkpoint + tail evidence does not establish production Pool checkpoint consumption.

Rollback `git revert 55e38cd46c05648cadcd9013a221e9fbc038aaf5` is a static assessment. It was not executed. Transplantation requires existing A runtime dependencies and matching Facility package version. Minimal independently applicable runtime closure is unverified.

Next A-owned unit is actual loopback TCP transport acceptance through existing production spawn-child and enrollment paths. Shared-checker work stays escalated. M2-2/U7/U9 and Architecture v2 remain open.
