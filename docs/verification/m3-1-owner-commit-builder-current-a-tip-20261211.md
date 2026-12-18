# M3-1 OwnerCommitBuilder current A worktree verification

Date: 2026-12-11

## Scope and environment

- A branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD during the run: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Verification target: the current mixed, uncommitted A worktree. This does not verify an isolated commit or clean checkout.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Temporary paths, pytest basetemp, and logs were under `F:\paralls-verification\thread-a\m31-ownerbuilder-current-a-20261211-01\`.
- Raw environment, focused output, selection output and exit-code files are retained in that directory.

## Focused verification

The following focused suite was run from the A `backend` directory with `-B -p no:cacheprovider` and the F-drive basetemp:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m31-ownerbuilder-current-a-20261211-01\pytest-temp tests\test_owner_commit_builder.py tests\test_ownership_runtime.py tests\test_credential_runtime.py tests\test_credential_replay_integrity.py tests\test_holdings_runtime.py tests\test_pool_runtime.py tests\test_organization_qualification_runtime.py tests\test_morale_refold_runtime.py tests\test_morale_read_as.py tests\test_production_process_adapter.py tests\test_construction_production_run_receipts.py
```

Raw result: `253 passed, 2 warnings in 5.91s`, exit `0`. Warnings are the existing Starlette/httpx and AnyIO deprecations shown in `focused.log`.

## Registered selection

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\absorb-main-3bf3418e\compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\m3-1-owner-commit-builder.json --output F:\paralls-verification\thread-a\m31-ownerbuilder-current-a-20261211-01\selection
```

Raw result: `selected=7 problems=0 improvements=0`, exit `0`.

## Coverage limits

- This verifies the selected shared batch-builder and migrated-consumer paths in the A mixed worktree only.
- Full backend, all registered selections, Harness all, exact-commit checkout, integration, M8 and the complete U1–U10 review were not run in this check.
- M3-1 remains `待门禁`. This run does not close U5/U6 across every Owner or the full Architecture v2 target.
- No source changes, commits, pushes, merges, or ref changes were made for this verification.

## Current A-worktree refresh — H-A-778

On 2026-12-11, the focused suite was rerun against the current mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, without changing source code. The same 11-file focused command returned `255 passed, 2 warnings in 9.59s`, exit `0`. The registered M3-1 selection returned `selected=7 problems=0 improvements=0`, exit `0`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved inside the A worktree. Raw logs are under `F:/paralls-verification/thread-a/m31-ownerbuilder-current-a-20261211-02/`.

This refresh establishes current mixed-worktree tests only. M3-1 remains awaiting the broader U1–U10 gate, and does not establish clean-checkout, commit, integration, full-backend, Harness-all, or M8 completion. No ref changed.
