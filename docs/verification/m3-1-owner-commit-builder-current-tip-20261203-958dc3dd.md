# M3-1 OwnerCommitBuilder current A-tip verification

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested source commit: `7e114728d06ba575a26f5593970ae96e1d6460c7`; current evidence/documentation tip: `958dc3ddd5b667e0d67fd01a3c6d02a865914a79`
- Python `3.12.2`, SQLite `3.43.1`
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output root: `F:\paralls-verification\thread-a\m3-1-owner-commit-builder-current-tip-20261203-958dc3dd-01\`
- Verification temporary root: `F:\t-a-m3-1-owner-commit-builder-20261203-01\`

The verification shell removed inherited `GIT_CONFIG_*` variables before the test process. This avoids the empty `GIT_CONFIG_VALUE_0` failure observed in the prior full run. Existing user/untracked paths were excluded.

## Focused consumers

Command:

```powershell
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\t-a-m3-1-owner-commit-builder-20261203-01\pytest F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_owner_commit_builder.py F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_ownership_runtime.py F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_credential_runtime.py F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_holdings_runtime.py F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\tests\test_pool_runtime.py
```

Result: `64 passed, 2 warnings in 1.23s`, exit 0. Raw output: `focused.log` in the raw output root.

## Regression selections

The frozen baseline `docs/verification/absorb-main-3bf3418e/compare_selection.py` was run serially for each of the five required frozen selections:

| Selection | Result |
|---|---|
| Ownership | `selected=24 problems=0 improvements=0` |
| Modifier | `selected=12 problems=0 improvements=0` |
| Equipment | `selected=87 problems=0 improvements=0` |
| Inventory | `selected=56 problems=0 improvements=0` |
| Shared replay | `selected=990 problems=0 improvements=0` |

All 100 registered selections were also run serially at the tested source commit, totaling 752 selected node occurrences. Each comparison returned `problems=0 improvements=0`; all commands exited 0. The registered selection manifest does not include a dedicated OwnerCommitBuilder selection. Per-selection logs and output directories are under `F:\paralls-verification\thread-a\registered-selection-sweep-20261203-958dc3dd-01\`; frozen logs use the `frozen-<name>.log` names in the same directory. The environment is recorded in `environment.log`, totals in `summary.log`, and the run summary in `result.txt`.

## Scope and status

- **Verified**: current A-tip shared builder plus Ownership, Credential, Holdings, and Pool consumers; the five frozen selections; all currently registered selections.
- **Static**: `OwnerCommitBuilder` constructs the shared append envelope while preserving caller-provided transaction/idempotency/result digest and revision semantics. The five consumers are the four A-owned Owner writers plus the builder unit.
- **Not changed**: no production runtime, event schema, owner declaration, reader behavior, or persisted payload changed in this revalidation.
- **Not run**: full backend was last run at the same source commit `7e114728` and returned `5 failed, 11069 passed, 2 skipped, 2 xfailed`, exit 1. The recovery-measurement failure passed in isolation after clearing inherited `GIT_CONFIG_*`; full backend was not rerun. Harness all was not run.
- **Not covered**: production Gate values, deployment, live Unreal transport, complete siege, and any B-owned reader implementation.

`git diff --cached --check` passed. Final staged-additions P-1 scanned five credential-pattern families across 62 added lines with zero hits; raw output is `F:\paralls-verification\thread-a\m3-1-owner-commit-builder-current-tip-20261203-958dc3dd-01\p1-staged-final.log`.

M3-1 remains `待门禁`. This revalidation does not claim completion of M3-1 or Architecture v2.
