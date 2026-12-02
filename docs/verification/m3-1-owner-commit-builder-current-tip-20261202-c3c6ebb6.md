# M3-1 OwnerCommitBuilder current-tip verification

Date: 2026-12-02

## Baseline and environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `c3c6ebb6de22298d093aa098d2277f79b5baa091`
- Python: `3.12.2`, `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output root: `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\`

The worktree also contains pre-existing untracked `Godot/` and `backend/0`. They were preserved and excluded from the commit.

## Focused verification

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& D:\Temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider `
  --basetemp F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\pytest-temp `
  backend/tests/test_owner_commit_builder.py `
  backend/tests/test_ownership_runtime.py `
  backend/tests/test_credential_runtime.py `
  backend/tests/test_holdings_runtime.py `
  backend/tests/test_pool_runtime.py
```

Result: `64 passed, 2 warnings`, exit code `0`. Warnings are the existing Starlette/httpx and AnyIO deprecations. Raw output: `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\focused.log`.

## Frozen selection verification

All runs used `docs/verification/absorb-main-3bf3418e/compare_selection.py` against the frozen baseline and current A worktree. Results:

| Selection | Result | Raw output |
|---|---|---|
| ownership | `selected=24 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\ownership\` |
| modifier | `selected=12 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\modifier\` |
| equipment | `selected=87 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\equipment\` |
| inventory | `selected=56 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\inventory\` |
| shared-replay | `selected=990 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-tip-20261202-c3c6ebb6\shared-replay\` |

## Scope and status

- **Verified**: current-tip focused consumers for `OwnerCommitBuilder`, Ownership/Bond, Credential, Holdings, and Pool. Current-tip frozen regression selections are zero-difference.
- **Static only**: this revalidation confirms the existing shared-builder call paths. No Owner classification, FactType, EventSchema, reader contract, or production behavior was changed in this unit.
- **Not run**: full backend, Harness all, production Gate configuration, deployment, live Unreal transport, and complete siege.
- **Conclusion**: M3-1 remains `待门禁`. This evidence does not authorize an integration/main merge and does not claim Architecture v2 completion.
