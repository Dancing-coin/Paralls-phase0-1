# A-owned Bond WebSocket route recheck

Date: 2026-12-12  
A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`  
Branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: mixed A worktree. No source code or refs changed for this recheck.

`docs/v2-coordination/BOUNDARIES.md` assigns `backend/app/main.py` to the A main thread. The existing `ownership_bond_read` WebSocket route uses the active bound session, verifies actor membership, rejects future `as_of_tick`, and delegates projection to `GameplayReadAs`. The route was already present, so no additional route was added.

## Environment

- Python: `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Temporary directory: `F:\t`.

## Verification

From the A worktree `backend` directory:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP='F:\t'; $env:TMP='F:\t'; $env:TMPDIR='F:\t'
& 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py::test_ownership_bond_read_requires_bound_actor_and_preserves_private_historical_scope tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical --basetemp 'F:\paralls-verification\thread-a\bond-main-exclusive-final-20261212-01\pytest-temp'
```

Result: `5 passed, 6 warnings in 5.13s`, exit `0`. Warnings are Starlette/AnyIO/FastAPI deprecations. Tests assert subject and target can read, an outsider cannot, an unbound session is rejected, historical reads preserve event state, and durable events survive reopen.

Raw output: `F:/paralls-verification/thread-a/bond-main-exclusive-final-20261212-01/pytest.log`; exit code: `exit.txt`.

## Scope

This is current mixed-worktree verification, not an isolated commit, clean-checkout or integration result. It does not close M1-1, prove complete P-3 delivery, or establish full backend, Harness `all`, deployment or M8 acceptance. The A worktree contains unrelated pre-existing changes, all retained. No commit, push, merge, or ref movement occurred.

## Fresh route/read verification — 2026-12-12, run 02

The test suite was rerun after the A ownership clarification. `backend/app/main.py` is A-owned, and the existing route implementation remains in the retained A worktree diff. No source change was needed.

- Python `3.12.2`, SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- From the A `backend` directory, `python -m pytest -q -p no:cacheprovider tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py tests/test_morale_production_websocket.py --basetemp F:\paralls-verification\thread-a\bond-exclusive-main-followup-20261212-01\pytest-temp` returned `24 passed, 10 warnings in 53.34s`, exit `0`.
- The suite covers subject/target reads, outsider denial, active session/actor binding, historical visibility, invalid/future read rejection, zero writes on reads, and loopback TCP durable reopen.
- Environment and raw output: `F:\paralls-verification\thread-a\bond-exclusive-main-followup-20261212-01\environment.log` and `pytest.log`; exit status is in `pytest-exit.txt`.

This is mixed A-worktree evidence only. It does not establish an isolated commit, clean checkout, complete M1-1/P-3, full backend, Harness `all`, integration, deployment or M8 acceptance. No code, commit, push, merge or ref movement occurred in this rerun.

## Evidence documentation gate — 2026-12-12

After recording the fresh route/read suite, `scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\bond-route-docs-final-20261212-01` passed all six checks, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`; run ID `49207b9626a84d84b13ac431a501ac02`. Export: `F:\paralls-verification\thread-a\bond-route-docs-final-20261212-01\`; raw CLI output: `F:\paralls-verification\thread-a\bond-route-docs-final-20261212-01-cli.log`. This validates documentation consistency only.

## Post-ledger documentation gate — 2026-12-12

After H-A-840 was added, the docs Harness passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`; run ID `dbff4593e935421e860ae75cd634e479`. Export: `F:\paralls-verification\thread-a\bond-route-docs-post-ledger-20261212-01\`; raw CLI log: `F:\paralls-verification\thread-a\bond-route-docs-post-ledger-20261212-01-cli.log`. Documentation consistency only.

## 2026-12-12 A-owned main.py route follow-up

`backend/app/main.py` is A-owned under the unified-thread boundary. The existing `ownership_bond_read` production WebSocket route already performs exact input validation, active session and lease validation, bound-actor membership, authoritative-tick validation, and `GameplayReadAs` projection. It was not necessary to alter `main.py` in this pass, and its pre-existing worktree edits were preserved.

Environment: Python `3.12.2`; `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.

Focused command:

```powershell
python -m pytest -q backend/tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical backend/tests/test_websocket_connection_context.py::test_ownership_bond_read_requires_bound_actor_and_preserves_private_historical_scope
```

Result: `2 passed, 5 warnings in 4.74s`, exit `0`. The cases cover unbound rejection, subject and target reads, outsider rejection, historical as-of read, future/invalid unavailable result, and durable reopen through the existing production route. Raw output: `F:/paralls-verification/thread-a/bond-main-exclusive-route-20261212-01/pytest.log`.

This is current mixed-worktree verification. It is not a commit, clean-checkout, integration or M8 result. No refs were changed.

## H7 candidate crosswalk refresh

The interrupted `...-04` output directory contained the prepared input CSV and script but no generated summary. The script was then run successfully. It retained prior candidates and added the legacy direct-right transfer event, yielding `candidate_event_names=89`, `scanned_source_files=2411`, `facttype_yaml_records=33`, with exact schema-module hits `42`, runtime hits `86`, test hits `82`, Pack literal hits `2`, and exact FactType schema-ref hits `2`. This remains a static candidate crosswalk, not complete writer-family closure or H7 capability enforcement.

Raw artifacts: `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261212-04/` (`event-crosswalk.csv`, `summary.txt`, `source-sha256.txt`, `facttype-schema-index.csv`).

Documentation gate after H-A-869: `scripts/verification/harness.py --profile docs` passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`, run ID `6608402ccfef4c30b3ec9dd4e47c6abc`. The Harness-owned temporary run root was explicitly set to `F:\t` and removed by cleanup. Export and raw output are under `F:/paralls-verification/thread-a/bond-route-h7-docs-f-explicit-20261212-01/`; Python 3.12.2 and A-worktree import identity were checked. An earlier run using the machine default temp root reported `D:\codex-temp\user-temp` and also passed cleanup; its owned run directory no longer exists. No persistent D-drive artifact remains from either run.
