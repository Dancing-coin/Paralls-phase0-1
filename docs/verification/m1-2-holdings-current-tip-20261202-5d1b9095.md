# M1-2 Holdings current A-tip verification

## Baseline

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`.
- Branch: `thread-a/ownership-bond-followup-20261121`.
- Verified code HEAD: `5d1b90954036591d738ecc6e21e53dd09217ef59`.
- Python: `3.12.2 (tags/v3.12.2:6abddd9, Feb  6 2024, 21:26:36) [MSC v.1937 64 bit (AMD64)]`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Python environment: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- Raw output directory: `F:\paralls-verification\thread-a\m1-2-holdings-current-tip-20261202-5d1b9095-fenv-rerun\`.

## Verified on this code tip

- Command: `python -m pytest -q backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py --basetemp <F-drive-run-directory>`. Result: `24 passed, 2 warnings in 0.46s`, exit code 0. Raw log: `holdings-pytest.log`.
- Holdings frozen selection via `docs/verification/absorb-main-3bf3418e/compare_selection.py` and `docs/verification/selection/m1-2-holdings.json`: `selected=24 problems=0 improvements=0`, exit code 0. Raw output: `holdings-selection/`.
- Ownership frozen selection via the same comparator and `docs/verification/absorb-main-3bf3418e/ownership.json`: `selected=24 problems=0 improvements=0`, exit code 0. Raw output: `ownership-selection/`.
- Frozen `shared-replay.json` selection: `selected=990 problems=0 improvements=0`, exit code 0. All 25 serial batch logs and result files are under `shared-replay-selection/`. Raw summary: `shared-replay-selection.log`.
- `environment.log` records Python, SQLite, and the imported A-worktree app path.

## Scope and remaining work

- These results verify the merged A branch state at the listed HEAD. They are not detached per-commit slice evidence and do not establish that M1-2's complete unit DoD is met.
- The current Holdings primitive and tests remain available. Production migration of existing Inventory commands into Holdings/Pool FactTypes still requires `inventory_runtime.py`, a shared boundary in `BOUNDARIES.md`. No Inventory production integration was attempted.
- Static status from `BOUNDARIES.md` and the task board remains applicable. Resolver consumption, production Holdings rules, full M1-2 U1–U11 completion, all registered selections, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege are not established by this run.
- An earlier incomplete attempt is retained at `F:\paralls-verification\thread-a\m1-2-holdings-current-tip-20261202-5d1b9095-fenv\`. This evidence reports only the successful `-rerun` output above.

## Conclusion

Current-tip focused tests and the Holdings, Ownership, and shared-replay frozen selections passed. M1-2 remains blocked on the shared `inventory_runtime.py` production integration and its remaining unit requirements. This evidence does not claim Architecture v2 completion or merge readiness.
