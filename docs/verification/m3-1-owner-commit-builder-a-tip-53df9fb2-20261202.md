# M3-1 OwnerCommitBuilder current A-tip verification

Date: 2026-12-02

## Baseline and environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `53df9fb21f75c8ec65239ed4b501c9243ada43df`
- Python: `3.12.2`, existing interpreter `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output root: `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\`
- Pytest temporary files and Python bytecode cache were directed to that F-drive output root. The interpreter was read from D and not moved or modified.

## Focused verification

The five OwnerCommitBuilder consumer files returned `64 passed, 2 warnings` in `1.43s`, exit code `0`.

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider `
  --basetemp='F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\pytest-temp' `
  backend/tests/test_owner_commit_builder.py `
  backend/tests/test_ownership_runtime.py `
  backend/tests/test_credential_runtime.py `
  backend/tests/test_holdings_runtime.py `
  backend/tests/test_pool_runtime.py
```

Raw output: `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\focused.log`.

## Frozen selection verification

The five frozen selections used `docs/verification/absorb-main-3bf3418e/compare_selection.py` against the frozen baseline and current A worktree.

Command shape for each selection:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -B `
  docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo 'F:\codex-temp\paralls-v2-thread-a-bond-20261121' `
  --selection "F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\absorb-main-3bf3418e\<selection>.json" `
  --output "F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\<selection>"
```

| Selection | Result | Raw output |
|---|---|---|
| ownership | `selected=24 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\ownership\` |
| modifier | `selected=12 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\modifier\` |
| equipment | `selected=87 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\equipment\` |
| inventory | `selected=56 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\inventory\` |
| shared-replay | `selected=990 problems=0 improvements=0` | `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-53df9fb2\shared-replay\` |

## Scope and status

- **Verified**: current A-tip focused OwnerCommitBuilder consumers and five frozen regression selections.
- **Static only**: backend diff since the prior M3-1 verification at `c3c6ebb6` contains the Organization checkpoint-tail test addition and no backend production changes to the reviewed OwnerCommitBuilder paths.
- **Not run**: full backend, Harness all, production Gate configuration, deployment, live Unreal transport, and complete siege.
- **Conclusion**: M3-1 remains `待门禁`. This evidence does not authorize an integration/main merge and does not claim Architecture v2 completion.
