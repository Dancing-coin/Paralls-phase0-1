# M2-3 Information time contract audit

## Scope and baseline

This unit audits the two recipient-private Information FactTypes through the existing production reader. A baseline is `cf8848070fab1f3fd7ce30630df446ebbed93f8f`. Fetched B reader branch remains `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. B's positive Morale reader remains unavailable at that revision.

The formal requirements are migration spec success standard 4, migration plan M2-3 and Architecture v2 `01-内核/04-三本账与投影.md` lines 44–69. They require principal-specific known time and `event_time <= known_time`, with freshness derived from the read tick. The documentation repository is read-only.

## Verified finding

The executable companion `m2-3-information-time-probe-20261205.py` uses existing test fixtures for source construction and signing, the real Pool-backed report source, Information publication, Social delivery, knowledge writer, pack loader and GameplayReadAs. It constructs no synthetic source event or reader replacement.

| Query | Report | Knowledge | Other principal |
|---|---|---|---|
| tick 15 | event 15, known 15, freshness 0 | absent | empty |
| tick 16 | event 15, known 15, freshness 1 | event 16, known 15, freshness 1 | empty |
| tick 20, delivery window expired | absent | absent | empty |

At tick 16 the knowledge fact violates the formal time ordering. The probe exits 1 with `violations=1` and `zero_writes=true`. Recipient isolation and the existing delivery expiry behavior were observed. These observations leave historical-role/faction reads unverified.

The three existing contract tests return `3 passed, 2 warnings`, exit 0. Two explicitly expect knowledge event time 16 and known time 15. Their success establishes current behavior and also reproduces the contract conflict. M2-3 time conformity remains blocked.

## Static cause and consumers

| Location | Observed responsibility |
|---|---|
| `information_runtime.py` lines 442, 462 | Knowledge payload and committed delivery must agree on `known_at_world_tick` |
| `information_runtime.py` lines 501–503 | View combines the knowledge event's persisted time with delivery-derived known time |
| `read_as.py` lines 115–117 | Shared projection copies these values from the domain view |
| `gameplay_read_as_session_service.py` line 47 | Authenticated adapter calls the shared reader |
| `main.py`, recorded in `production-readers.txt` | Production assembly and WebSocket projection output |
| `test_siege_information_runtime.py` lines 553–555, 692–693 | Existing expectations preserve the conflicting pair |

The rg evidence enumerates time-field matches in the domain runtime, shared reader and focused test file. AST evidence confirms the construction/call chain. This is a scoped inventory. Dynamic/plugin callers and every domain's readers were not enumerated. Runtime output was verified directly through GameplayReadAs. External WebSocket transport and visible scene were not exercised in this audit.

## Proposed B correction and dependency

Information runtime and its domain tests belong to B. H-A-015 requests B's domain-contract correction. The recommended projection contract sets knowledge `known_time` to the later of committed knowledge `event_time` and validated delivery `known_at_world_tick`. For this vector the knowledge view becomes event 16, known 16, freshness 0, while the report retains event 15, known 15, freshness 1. The knowledge fact first exists at its committed historical time. The original delivery timestamp remains available as provenance.

This is a proposed projection behavior change awaiting B implementation and review. Persistent event names, payloads, schema versions and timestamp values can be retained. Existing snapshots therefore remain available to the current reader. Backward compatibility of the proposed corrected reader still needs B's durable-reopen and checkpoint-tail tests. No runtime or existing assertion was changed by this audit.

B should register the changed assertions under P-2 before implementing the corrected contract. Required regression vectors include equal delivery/update ticks, delayed update, late idempotent retry, another recipient, before-update historical read, delivery expiry/revocation, durable reopen and checkpoint plus tail. B should record source revision and preserve zero-write reads. Once delivered, A can verify projection/session propagation and update the registered input selection to the agreed contract.

## Implemented ownership

```mermaid
flowchart LR
  B[Information Owner writer and view - current B] --> R[GameplayReadAs - current A]
  R --> S[Session adapter and WebSocket - current A]
  F[Formal time invariant] -.-> C[Knowledge view correction - proposed B]
  C -.-> R
```

## Observed sequence

```mermaid
sequenceDiagram
  participant W as Real writers
  participant E as EventStore
  participant R as GameplayReadAs
  participant V as Information view
  W->>E: report and delivery at tick 15
  W->>E: knowledge update at tick 16
  R->>V: recipient read as of tick 16
  V->>E: validate committed report, delivery and knowledge
  V-->>R: event 16, known 15 (current conflict)
  Note over V,R: Proposed correction awaits B delivery
```

## Observed data flow

```mermaid
flowchart TD
  D[Committed delivery known_at 15] --> V[Current Information knowledge view]
  K[Committed knowledge event_time 16] --> V
  P[Recipient and historical tick] --> V
  V --> O[ScopedFact event 16 / known 15]
  O --> A[Diagnostic invariant check]
  A --> X[One verified violation]
  D -.-> C[Proposed principal known time max with knowledge time]
  K -.-> C
```

## Commands and raw evidence

Evidence root is `F:/paralls-verification/thread-a/m2-3-information-time-20261205-01/`. Interpreter is `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, Python 3.12.2, SQLite 3.43.1. `app.__file__` was checked against this worktree's backend. No temporary directory was created by the in-memory probe or the three tests. Bytecode and pytest cache writing were disabled for the test invocation.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-pool-foundation-20261204\backend'
$env:PYTHONDONTWRITEBYTECODE = '1'
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -c "import app; print(app.__file__)"
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/m2-3-information-time-probe-20261205.py
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_siege_information_runtime.py::test_information_report_read_requires_report_and_delivery_known_by_as_of_tick backend/tests/test_siege_information_runtime.py::test_information_knowledge_read_requires_committed_private_chain_and_as_of_time backend/tests/test_siege_information_runtime.py::test_gameplay_read_as_projects_registered_information_fact_types -q -p no:cacheprovider
```

Raw files are `environment.txt`, `commits.txt`, `real-source-probe.json`, `real-source-probe-exit.txt`, `existing-contract-tests.txt`, `pytest-exit.txt`, `time-readers.txt`, `production-readers.txt` and `reader-ast.json`. The probe's nonzero exit is the expected diagnostic finding and remains a failed architecture invariant.

The first audit commit `733c4942c35ca37880a25b5a0d4a8286bbe42537` mistakenly reused `_report_source`, which appends a synthetic `gameplay.social.knowledge_observed` fixture. Its initial output is retained as `probe.json` and `probe-exit.txt`. The follow-up correction replaces that source with `PoolAuthorityService.initialize`, producing `gameplay.pool.initialized` at tick 10, then repeats report/delivery publication at 15 and knowledge update at 16. `real-source-probe.json` verifies the same single violation and zero writes with this real source. The three existing contract tests still use their original fixture and establish current assertions. The corrected probe supplies the production-writer evidence. Signing fixtures remain test-controlled. No live production environment was used.

## DoD and gaps

| Item | Evidence level |
|---|---|
| U1 Owner | Static, Information ownership retained |
| U2 FactTypes | Verified, both existing private declarations loaded |
| U3 schema/P-3 | Existing production factory used; no new event or graph assertion in this audit |
| U4 shared adoption | Verified, GameplayReadAs called with real committed inputs |
| U5 recovery | Durable reopen and checkpoint-tail not run in this unit |
| U6 readers | Static scoped rg/AST inventory |
| U7 visibility | Verified recipient isolation for this vector; time invariant fails; general U7 unfinished |
| U8 content/Resolver | Existing pack loaded; no new model or Resolver |
| U9 regression | Three existing tests verified; diagnostic reports one violation |
| U10 evidence | Commands, baseline and raw outputs recorded |
| U11 selection | Existing input selection contains these tests; no selection contract altered |

Frozen selections, backend full suite and harness all were not run for this documentation/diagnostic unit. Runtime code remains at baseline. M2-3 propagation to other migrated domains is not implemented. Production live clock, Presence historical sources and Morale reader remain outside this audit. No project-owner input is required to reproduce this conflict. B's domain correction is the next dependency for this specific Information unit.
