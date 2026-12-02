# M1-5 production run receipt prerequisite

## Design and scope

Base is `82526d9911ddaa86e7f331448c7cb484a51f4f2f`. The user authorized autonomous Thread A implementation and domain-owned Process persistence. A chose a bounded Construction/Production receipt repair before introducing lifecycle event batches. File ownership notice is in `comms/2026-12-02-thread-a.md`.

The three run writers previously checked selected request fields against one committed event and returned the stored receipt directly. Corrupted transaction identity, event vector, sequence range or resulting revision vector could therefore be reported as a successful retry. This slice calls the existing shared `replay_duplicate` helper before the domain's existing request comparisons. Errors use the existing rejected-append path.

The digest used here is the persisted idempotency record's digest. This validates persisted receipt integrity. Full new-request equality remains limited to each writer's existing field comparisons and needs further design for Process migration. Legacy v1 event/receipt shapes remain readable through the existing APIs. No event schema change is required by this slice.

## Architecture

```mermaid
flowchart LR
    C[Existing production commands] --> A[ConstructionProductionAuthority]
    A --> R[Shared replay_duplicate]
    R --> S[Existing EventStore transaction and receipt]
    A --> D[Existing domain request comparisons]
    P[Planned Process lifecycle batch adapter] -.-> A
```

## Interaction

```mermaid
sequenceDiagram
    participant C as Production caller
    participant A as Domain authority
    participant R as Shared replay validation
    participant S as EventStore
    C->>A: Retry existing run command
    A->>S: Find stored receipt
    A->>R: Validate receipt against durable transaction
    R->>S: Read record, transaction and committed events
    R-->>A: Verified duplicate or validation error
    A->>A: Apply existing request field comparisons
    A-->>C: Duplicate receipt or rejected result
```

## Data flow

```mermaid
flowchart TD
    I[Retry arguments] --> V[Existing domain comparisons]
    E[Stored record, transaction, events, receipt] --> R[Shared integrity validator]
    R --> V
    V --> O[Duplicate receipt]
    R --> X[Rejected result with zero writes]
    V --> X
    L[Deferred Process lifecycle and scheduler inputs]
```

## Execution evidence

### Provenance and environment

**已验证** RED/GREEN and selection execution used the uncommitted working tree atop `82526d9911ddaa86e7f331448c7cb484a51f4f2f`. Raw output is under `F:/paralls-verification/thread-a/m1-5-run-receipts-20261202-82526d99-r1/`. `tracked-input.diff` preserves the tracked code input. `selection-manifest.json` records all 101 selection hashes and base HEAD. The serial runner checked unchanged tracked diff before each comparison. These selection results are working-tree evidence. Following commit `b327ab57e24337e82d58715ef7285b43d068b4bf`, a separate 19-file focused rerun returned `219 passed, 2 warnings`, exit 0 in 4.94s (`committed-focused.log`, `committed-environment.log`).

Python was exactly `3.12.2`, SQLite `3.43.1`. `app.__file__` was `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. `PYTHONPATH` pointed to this backend. TEMP/TMP and pytest basetemp were on F. Bytecode and pytest cache writing were disabled. The selection child environment removed inherited `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` entries after the earlier run diagnosed invalid inherited configuration. Environment logs precede every comparison.

### Commands and actual results

From the A worktree root, the relevant reproducible commands are below. The focused file list is retained in `focused-files.txt`. Historical RED used the new receipt test alone before the runtime repair. Final focused verification uses the full list.

```powershell
$env:PYTHONPATH = (Join-Path $PWD 'backend')
$env:TEMP = 'F:/paralls-verification/thread-a/m1-5-run-receipts-20261202-82526d99-r1'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTEST_ADDOPTS = '-p no:cacheprovider'
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -c 'import sys,app,pathlib,sqlite3; assert sys.version_info[:3]==(3,12,2); assert pathlib.Path(app.__file__).is_relative_to(pathlib.Path.cwd()/"backend"); print(sys.version); print(app.__file__); print(sqlite3.sqlite_version)'
$receiptFiles = Get-Content (Join-Path $env:TEMP 'focused-files.txt')
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -m pytest -q @receiptFiles --basetemp=F:/paralls-verification/thread-a/m1-5-run-receipts-20261202-82526d99-r1/final-focused-temp
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' F:/paralls-verification/thread-a/m1-5-run-receipts-20261202-82526d99-r1/run_selections.py
```

The selection runner is a single-use recorded command with unique output paths. Reproduction requires a fresh output root. Exact comparator commands are retained per entry in `selection-results.json`.

| Stage | Raw output | Result | Exit |
|---|---|---|---|
| Initial RED | `red.log` | 16 failed, 5 passed | 1 |
| Corrected fixture RED | `red2.log` | 15 failed, 6 passed, 2 warnings | 1 |
| Receipt + existing start/finish GREEN | `green.log` | 38 passed, 2 warnings | 0 |
| Final construction/recipe/bakery/Process focused suite | `focused.log` | 219 passed, 2 warnings, 5.38s | 0 |
| Fresh precommit rerun of the same 19 files | `precommit-focused.log` | 219 passed, 2 warnings, 5.78s | 0 |
| Frozen ownership | `frozen-ownership.log` | selected=24 problems=0 improvements=0 | 0 |
| Frozen modifier | `frozen-modifier.log` | selected=12 problems=0 improvements=0 | 0 |
| Frozen equipment | `frozen-equipment.log` | selected=87 problems=0 improvements=0 | 0 |
| Frozen inventory | `frozen-inventory.log` | selected=56 problems=0 improvements=0 | 0 |
| Frozen shared-replay | `frozen-shared-replay.log` | selected=990 problems=0 improvements=0 | 0 |
| All 96 registered selections | `selection-results.json`, `unit-*.log` | 707 selected node occurrences, problems=0 improvements=0 | all 0 |
| New receipt selection, included above | `unit-m1-5-production-run-receipts.log` | selected=21 problems=0 improvements=0 | 0 |

Initial RED included one fixture slot-capacity error. The fixture was corrected to two slots before `red2.log`, where all 15 failures reproduced corrupted receipt acceptance. Six valid retry/reopen tests already passed. Later final tests also assert full `export_snapshot()` equality on rejection and construct a new authority after actual SQLite close/reopen. Param IDs were subsequently made descriptive. The focused and selection runs include these final tests.

The five frozen selections total 1,169 node occurrences. The 96 registered selections total 707. Overlapping selections are counted independently. No full-backend run was performed for this repair. Earlier full results at code `7191eb44` retain their separate provenance and exit 1 with four failures. Harness all was not run.

## Caller evidence and compatibility

**仅静态** `callers-rg.txt` records `rg -n 'settle_start_run|settle_finish_run|settle_recipe_production_failure|run_started|run_finished|run_failed@1' backend/app scripts`. `callers-ast.json` contains 121 syntactic call sites across parsable Python files under backend/app, backend/tests and scripts. Five application calls are Bakery start/failure/finish at lines 224/241/286 and package-backed Production delegation at lines 5952/6081. Dynamic invocation completeness is unverified.

**仅静态** existing event consumers include `ConstructionProductionProjector`, `bakery_mirror_source.py`, `semantic_registry.py`, `semantic_authority.py` and production evidence readers. Receipt count remains one in each of the three writers. Shared replay validation checks that exact declared event type and the persisted transaction, event ids, sequence range and resulting stream revisions. Old v1 event payloads and receipt shapes use the same APIs. A changed start/finish command still reaches the existing `idempotency_key_reused` domain check.

**已验证** valid exact retries preserve their original receipt vectors after later same-stream activity and SQLite reopen. Five receipt mutations across all three writers return `owner_replay_transaction_mismatch` with unchanged snapshot, event list, stream head and stored transaction.

**未核实** arbitrary damaged database rows, production authenticated command assembly, dynamic consumers, migration of historical saves and full request equality. The persisted digest supplies transaction/receipt consistency. Existing request comparisons cover only selected fields. New request payload canonicalization remains pending.

## Changed files and unit DoD

Runtime and data changes are `backend/app/gameplay/construction_production_runtime.py` (+44/-3), new `backend/tests/test_construction_production_run_receipts.py` and new `docs/verification/selection/m1-5-production-run-receipts.json`. Companion plan, evidence, comms, board, handoff and daily records carry delivery status. Unassigned runtime/test scope was notified in comms under the user's full authorization. Bilateral ownership agreement is unverified.

| Item | Status for this bounded prerequisite |
|---|---|
| U1 | 仅静态，existing Production authority reused. Complete domain Owner declaration/classification未核实 |
| U2 | 仅静态，existing domain facts consumed. Process domain FactType registration未做 |
| U3 | 仅静态，existing event types retained. Production Process EventSchema/P-3 extension未做 |
| U4 | 已验证，all three retry branches reuse `owner_runtime_base.replay_duplicate` |
| U5 | 已验证，receipt corruption rejection and exact retry/reopen. Complete G3 R1/R2/R3 evidence未核实 |
| U6 | 已验证，219 focused tests. 读取方清单仅静态，dynamic completeness未核实 |
| U7 | 面向主体的 reader/visibility migration未做 |
| U8 | Package/Resolver migration未做 |
| U9 | 已验证，frozen five plus all 96 registered selections, zero differences. Production migration probe未做 |
| U10 | 已验证，raw evidence and scope documented. Merge gates remain pending |
| U11 | 已验证，21-node receipt selection registered and executed, including 15 rejection regressions |

## Review, decisions and rollback

One independent read-only final review found no Critical, Important or Minor findings in this slice. Its scope and lead disposition are recorded in `final-review.txt`. Reviewer did not run tests. Lead verified execution through the raw logs and comparator records.

Ruling recorded for this slice — repair receipt integrity before adding Process lifecycle events. Existing receipt cardinality and downstream revision consumers require a separate compatibility design. Full request equality, production Process adaptation and arbitrary database corruption remain open. Treating this prerequisite as a completed migration would hide these missing gates.

The repair introduces no persistent format conversion. `git revert b327ab57e24337e82d58715ef7285b43d068b4bf` can revert it independently while later work does not depend on its helper. P-1 staged additions scan found zero pattern hits (`p1-scan.log`, with the required disclosure column). `.harness` has no changes. M1-5 still needs domain adapters, lifecycle production EventSchemas, command/receipt authority, temporal scheduling, Pool settlement and three concrete migrations. Production Gate parameters, deployment, live Unreal transport and full siege remain unverified.
