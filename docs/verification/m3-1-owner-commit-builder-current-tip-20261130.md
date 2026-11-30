# M3-1 OwnerCommitBuilder current-tip verification (2026-11-30)

## Baseline

- A worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Verified HEAD: `066ceebc1888d957059b0ae4da0c179686ee535c`
- Python: `D:/Temp/paralls-g0-py312/Scripts/python.exe`, version `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `PYTHONPATH`: current A worktree `backend/`
- `TEMP` and `TMP`: `F:/paralls-verification/thread-a/m3-1-all-selections-current-20261130-01/`

## Focused verification

Command:

```powershell
& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q `
  --basetemp F:\paralls-verification\thread-a\m3-1-all-selections-current-20261130-01\focused-recheck-basetemp `
  backend/tests/test_owner_commit_builder.py `
  backend/tests/test_ownership_runtime.py `
  backend/tests/test_credential_runtime.py `
  backend/tests/test_holdings_runtime.py `
  backend/tests/test_pool_runtime.py
```

Result: `64 passed, 2 warnings in 0.99s`, exit `0`. The warnings are the existing Starlette/httpx and AnyIO deprecations. Raw output: `F:/paralls-verification/thread-a/m3-1-all-selections-current-20261130-01/focused-command-recheck.log`.

## Registered selection sets

The current verification directory contains 90 registered JSON selection files. All 90 completed with exit `0`, totaling 502 selected nodes. Every selection reported `problems=0 improvements=0`. The full per-selection summary and individual invocations/results are retained under `F:/paralls-verification/thread-a/m3-1-all-selections-current-20261130-01/selection-summary.txt` and its `selections/` subdirectory.

This registered-selection run is broader than the five frozen regression selections. No current-tip full backend suite or Harness all run was performed in this verification.

The frozen five selections were last run at A tip `b8081e24` with `ownership/modifier/equipment/inventory/shared-replay = 24/12/87/56/990`, all zero differences. `git diff --stat b8081e24..066ceebc -- backend packs` is empty, so the runtime and pack inputs are unchanged between that frozen run and this tip. The 90 registered selection sets above were run at `066ceebc`.

## U1-U10 status for this verification unit

| DoD | Status |
|---|---|
| U1 | Not done in this revalidation; no Owner classification or declaration changed |
| U2 | Not done in this revalidation; no FactType or schema changed |
| U3 | Not applicable to revalidating the existing shared builder; no new runtime behavior or domain writer was added |
| U4 | Verified for the focused OwnerCommitBuilder, Ownership, Credential, Holdings, and Pool consumers |
| U5 | Not done; outside this current-tip revalidation |
| U6 | Not done; no external documentation repository audit was performed |
| U7 | Not done; no new subject-facing reader was added |
| U8 | Not done; no new cross-domain integration was added |
| U9 | Verified at selection depth: five frozen results remain applicable because `backend/` and `packs/` are unchanged from `b8081e24`, and all 90 registered selections ran at this tip. Full backend was not run |
| U10 | Verified; environment, commands/results, raw output locations, and limitations are recorded here |

## M3-1 status

- **Reverified:** the OwnerCommitBuilder, Ownership, Credential, Holdings, and Pool focused consumers; all 90 registered selections; Python/SQLite versions; A-worktree import path.
- **Static/current unit scope:** this is a current-tip revalidation of the existing shared builder contract. It adds no runtime behavior and does not establish unrelated U1-U10 requirements.
- **Not run:** full backend, Harness all, production Gate configuration, deployment, live Unreal transport, and complete siege.
- M3-1 remains `待门禁`. This evidence does not authorize merging to `integration` or `main` and does not claim Architecture v2 completion.

