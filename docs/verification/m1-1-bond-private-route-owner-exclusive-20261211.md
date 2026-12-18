# M1-1 Bond private-read WebSocket route under A ownership

Date: 2026-12-11  
A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`  
Branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: current mixed A working tree, including pre-existing uncommitted code and tests. No commit, push, merge, or ref movement.

The current coordination boundary already assigns `backend/app/main.py` to A after the unified A-main-thread decision. The older “shared/unassigned” wording is historical and does not apply. This verification confirms the existing `ownership_bond_read` route and its tests under that ownership. It does not attribute the mixed working-tree changes to a standalone commit.

## Verification environment

- Python: `3.12.2` from `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- SQLite: `3.43.1`.

## Focused tests

Command, run from the A `backend` directory:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -m pytest -q tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py tests/test_morale_production_websocket.py --basetemp 'F:\paralls-verification\thread-a\bond-private-route-owner-exclusive-20261211-02\pytest-temp' -p no:cacheprovider
```

Result: `24 passed, 10 warnings in 41.43s`, exit `0`. The tests cover private read visibility for subject/target, third-party denial, historical tick behavior, expiration/revocation, bound-session and actor checks, and loopback TCP durable reopen. Warnings are framework deprecations. Raw output: `F:\paralls-verification\thread-a\bond-private-route-owner-exclusive-20261211-02\pytest.log`.

The registered private-route selection `docs/verification/selection/m1-1-bond-private-read-route.json` returned `selected=5 problems=0 improvements=0`, exit `0`. Command: `compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-1-bond-private-read-route.json --output F:\paralls-verification\thread-a\bond-private-route-owner-exclusive-20261211-03\selection`. Raw output: `F:\paralls-verification\thread-a\bond-private-route-owner-exclusive-20261211-03\selection.log`.

An initial pytest invocation was run from the repository root with backend-relative test paths and therefore reported `no tests ran` / missing test file, exit `4`. It is retained at `F:\paralls-verification\thread-a\bond-private-route-owner-exclusive-20261211-01\pytest.log` and is not counted as verification. The corrected command above ran from `backend`.

## Boundary and remaining scope

`backend/app/main.py` is A-owned under the unified-thread boundary in `docs/v2-coordination/BOUNDARIES.md` and `PROTOCOL.md`. This route is validated only in the current mixed A worktree. No isolated commit or clean-checkout test was performed. The selection and focused suite do not establish all M1-1 success criteria, complete P-3 graph delivery, full backend, Harness `all`, integration, deployment configuration, or M8.

The documentation Harness was run after updating the A board, handoff, daily, and this evidence file. The final recorded run used `scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\bond-private-route-docs-final-20261211-04` and returned `overall_docs_passed=True`, all six checks proved, cleanup passed, and exit `0`. Its run report is in the export directory; the raw CLI log is `F:\paralls-verification\thread-a\tmp-bond-private-route-docs-final-20261211-04\harness.log`.

## Current A-worktree refresh — 2026-12-12

At the same mixed A worktree and HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, the focused command was rerun from the A `backend` directory:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'D:\python\python.exe' -m pytest -q tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py tests/test_morale_production_websocket.py --basetemp 'F:\paralls-verification\thread-a\tmp-bond-main-exclusive-focused-20261212-01\pytest-temp' -p no:cacheprovider
```

Result: `24 passed, 9 warnings in 47.84s`, exit `0`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved to the A worktree. Raw output is `F:\paralls-verification\thread-a\tmp-bond-main-exclusive-focused-20261212-01\pytest.log`.

The registered Bond private-route selection was rerun with `compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-1-bond-private-read-route.json --output F:\paralls-verification\thread-a\bond-main-exclusive-selection-20261212-01`; it returned `selected=5 problems=0 improvements=0`, exit `0`. Raw output is `F:\paralls-verification\thread-a\tmp-bond-main-exclusive-focused-20261212-01\selection.log`.

After recording H-A-792 and the initial refresh entry, docs Harness returned all six checks proved, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`; export `F:\paralls-verification\thread-a\a-main-exclusive-docs-20261212-01\`, raw CLI log `F:\paralls-verification\thread-a\tmp-a-main-exclusive-docs-20261212-01\harness.log`. The final docs check after this refresh was separately rerun on 2026-12-12 and is reported in the A-thread turn record. No source code, commit, push, merge, or ref was changed.

## Fresh A-worktree verification — 2026-12-12, run 02

The ownership boundary was checked against `docs/v2-coordination/BOUNDARIES.md`, which assigns `backend/app/main.py` to A. The existing route was not changed. Fresh verification used the F-drive Python environment and output root.

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused command from the A `backend` directory: `python -m pytest -q tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py tests/test_morale_production_websocket.py --basetemp F:\paralls-verification\thread-a\bond-main-exclusive-20261212-02\pytest-temp -p no:cacheprovider`.
- Result: `24 passed, 10 warnings in 49.27s`, exit `0`. Raw output: `F:\paralls-verification\thread-a\bond-main-exclusive-20261212-02\pytest.log`.
- Correct selection command from the A repository root: `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-1-bond-private-read-route.json --output F:\paralls-verification\thread-a\bond-main-exclusive-20261212-02\selection-corrected`.
- Result: `selected=5 problems=0 improvements=0`, exit `0`. Raw output: `F:\paralls-verification\thread-a\bond-main-exclusive-20261212-02\selection-corrected.log`.
- The first selection invocation referenced nonexistent `scripts/verification/compare_selection.py` and exited `2`; it is an uncounted failed attempt, logged at `F:\paralls-verification\thread-a\bond-main-exclusive-20261212-02\selection.log`. The repository script was then located with `rg --files` and the corrected command above passed.

This remains mixed-worktree verification at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b`. No isolated commit, clean checkout, complete P-3, full backend, Harness `all`, integration, deployment or M8 verification is implied. No source code, commit, push, merge or ref changed.
