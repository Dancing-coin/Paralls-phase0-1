# M2-2 Morale current A-tip composition verification

## Tested revision and environment

- A source HEAD: `a0c61a2290306b99ee5c73931749c6561ef91001`.
- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`.
- Python: `F:/codex-temp/thread-a-python312/Scripts/python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`.
- `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Current-run pytest and comparison artifacts are under `F:/paralls-verification/thread-a/m2-2-morale-a-current-tip-20261208-01/`.

## Focused composition

The current A tree was tested with Morale reader, component WebSocket, source-revision, production spawn/loopback TCP, siege assembly, session context, Organization qualification, Pool runtime/checkpoint and ASGI tests.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider `
  --basetemp 'F:\paralls-verification\thread-a\m2-2-morale-a-current-tip-20261208-01\pytest-temp' `
  backend/tests/test_morale_read_as.py `
  backend/tests/test_morale_websocket_read.py `
  backend/tests/test_morale_source_revision_read.py `
  backend/tests/test_morale_production_websocket.py `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_pool_runtime.py `
  backend/tests/test_pool_checkpoint.py `
  backend/tests/test_morale_refold_runtime.py `
  backend/tests/test_runtime_asgi.py
```

Result: `195 passed, 10 warnings in 69.99s`, exit `0`. The run includes bound actor/session and authoritative-clock reads, production spawn-child route, loopback TCP, historical qualification, durable reopen and checkpoint-tail reconstruction. Morale projection tests exercise saved Pool checkpoint consumption and conflicting-checkpoint rejection without writes.

## Registered and frozen selections

`docs/verification/absorb-main-3bf3418e/compare_selection.py` was run serially with a new output directory per manifest. Python and checkout import were checked before each invocation.

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| `m2-2-read-as-next-batch` | 34 | 0 | 0 |
| `m1-3-pool-checkpoint` | 18 | 0 | 0 |
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

All seven comparisons exited `0`. Exact stdout, environment probes and exit codes are preserved under `selections/` in the raw output directory.

The P-1 staged-additions scan checked five credential-pattern families across 83 added lines and found `credential_pattern_hits=0`. Raw result: `F:/paralls-verification/thread-a/m2-2-morale-a-current-tip-20261208-01/p1-scan.json`.

## Interpretation and remaining scope

- **Verified on A current tip**: A production route and Morale read composition, including bounded transport/session/clock coverage and A Pool checkpoint-tail projection.
- **Static only**: A and B have independent source histories. B reader commit `5d5f25660303ea785dae9bed4e3d20786180b07e` was not merged into this A tree. This run verifies A's current implementation and tests, not B's commit composition.
- **Not verified**: complete M2-2/U7, U9, full backend, Harness all, deployment, live Unreal and complete siege.
- **B publication state**: fresh `git ls-remote` returned `thread-b/m2-2-morale-read-20261129` at `8e83b7c6`, but no `thread-b/morale-read-as-20261203` at `8600f7f3`. B's reported `8600f7f3` test result remains separately attributable until that final ref is published or an exact combined checkout is provided.

This evidence does not claim M2-2/U7 or Architecture v2 completion. No integration, main or B ref was modified.
