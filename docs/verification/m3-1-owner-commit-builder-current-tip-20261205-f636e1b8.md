# M3-1 OwnerCommitBuilder current A-tip revalidation

## Scope

This rerun checks the OwnerCommitBuilder consumers and the adjacent Pool and Organization qualification interfaces at the current A tip. It does not close M3-1 or claim Architecture v2 acceptance.

- Tested A commit: `f636e1b85c70fdf313b8fa405316cbdda4d01f08`
- Python: `3.12.2` at `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Pytest basetemp and raw output are on F:.

## Verification

Command:

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:PYTHONDONTWRITEBYTECODE = '1'
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\m31-current-f636e1b8-20261205-01\pytest-tmp' backend/tests/test_owner_commit_builder.py backend/tests/test_ownership_runtime.py backend/tests/test_credential_runtime.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_production_process_adapter.py backend/tests/test_construction_production_run_receipts.py
```

Result: `105 passed, 1 warning in 1.65s`, exit code `0`.

Environment output and exact pytest output are in `F:\paralls-verification\thread-a\m31-current-f636e1b8-20261205-01\environment.log` and `focused.log`.

## Evidence limits

- The earlier post-fix evidence at source commit `50d65c275bcc95b5fe22a85f15ca449c0d9da5ec` records all 132 registered selection manifests (852 node occurrences) and frozen five selections `24/12/87/56/990` with zero differences. The backend source is unchanged between `50d65c27` and this documentation-only tip `f636e1b8`, so that is reusable exact-code evidence, not a selection rerun at this tip. See `m3-1-production-reopen-regression-20261205.md` and its raw output under `F:\paralls-verification\thread-a\m31-postfix-20261205-01\`.
- The registered-selection run at `50d65c27` is scoped selection evidence. It does not replace the full backend, Harness `all`, U1-U10 reassessment, deployment, live Unreal transport, or complete siege.
- M3-1 remains `待门禁`. This record does not claim Architecture v2 completion or integration readiness. No integration or main ref was modified.
