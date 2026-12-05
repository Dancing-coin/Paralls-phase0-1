# M3-1 OwnerCommitBuilder current A-tip gate increment

## Code and environment

- Tested A code commit: `04ad9e7235992e2283ed292b4f83e42d8984a65e` on `thread-a/ownership-bond-followup-20261121`.
- Python: `3.12.2`; SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- `backend/` and `packs/` are unchanged from code tree `dbb56728e7ab603512d625c00c8ad9be7d101b81`. This evidence commit adds only gate documentation and a selection manifest.

## Focused verification

Command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\m31-ownerbuilder-current-20261206-01\pytest-tmp backend\tests\test_owner_commit_builder.py backend\tests\test_ownership_runtime.py backend\tests\test_credential_runtime.py backend\tests\test_credential_replay_integrity.py backend\tests\test_holdings_runtime.py backend\tests\test_pool_runtime.py backend\tests\test_organization_qualification_runtime.py backend\tests\test_morale_refold_runtime.py backend\tests\test_morale_read_as.py backend\tests\test_production_process_adapter.py backend\tests\test_construction_production_run_receipts.py
```

Result: `202 passed, 2 warnings in 4.57s`, exit `0`. The run covered direct builder shape/revision contracts and migrated Ownership, Credential, Holdings, Pool, Morale, Production Process and durable receipt consumers.

Raw environment and pytest output are under `F:\paralls-verification\thread-a\m31-ownerbuilder-current-20261206-01\environment.log` and `focused.log`.

## OwnerCommitBuilder registered selection

Added `docs/verification/selection/m3-1-owner-commit-builder.json` with seven regression nodes covering direct batch semantics, explicit and omitted read revisions, and retry/rejection behavior in migrated Owners. The frozen-baseline comparison command was:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe docs\verification\absorb-main-3bf3418e\compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\m3-1-owner-commit-builder.json --output F:\paralls-verification\thread-a\m31-ownerbuilder-selection-20261206-01\selection
```

Result: `selected=7 problems=0 improvements=0`, exit `0`. Raw comparer output is `F:\paralls-verification\thread-a\m31-ownerbuilder-selection-20261206-01\compare.log`.

## Gate status and limits

- This closes the missing M3-1 U11 selection registration and verifies its selected nodes at the current A code tree.
- All 132 pre-existing registered manifests (852 node occurrences) were previously run at `dbb56728`; the `backend/` and `packs/` trees are unchanged between that code state and `04ad9e72`. Those prior results are recorded in `docs/verification/m3-1-current-tip-registered-selections-20261206-dbb56728.md` and were not rerun here.
- The full backend at `49a900dd` returned `5 failed, 11,164 passed, 2 skipped, 2 xfailed`, exit `1`, as documented in `docs/verification/full-backend-current-tip-20261206-49a900dd.md`. This evidence does not claim a full-suite pass.
- U1–U10 have not been reassessed as a complete checklist. Harness `all`, deployment, live Unreal transport, complete siege, and integration application were not run. M3-1 remains `待门禁`, and Architecture v2 remains incomplete.

## Fresh verification rerun

- Run root: `F:/paralls-verification/thread-a/m31-final-20261206-7b57d9be/`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` under the A worktree.
- Focused command completed with `202 passed, 2 warnings`, exit `0`; comparer rerun in `selection-rerun` completed with `selected=7 problems=0 improvements=0`, exit `0`.
- The first attempt in this run used an already-created comparer output directory and returned `FileExistsError`; it was rerun with a unique output directory. That setup failure is retained in `selection.log` and is not a product test failure.
