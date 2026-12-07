# M2-2 Presence A-tip focused rerun

## Scope

This is an A-side focused rerun of the existing Presence breach/passability input path. It is separate from broader production TCP and schema evidence. It does not establish complete Presence production routing, M2-2/U7, U9, or Architecture v2 completion.

## Environment

- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Python: `D:/python/python.exe`, version 3.12.2
- `PYTHONPATH`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Verification output: `F:/paralls-verification/thread-a/m22-2-presence-a-tip-rerun-20261207-01/`

## Command and raw result

```powershell
$env:PYTHONPATH='F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend'
D:/python/python.exe -m pytest -q `
  backend/tests/test_siege_physical_input_runtime.py `
  backend/tests/test_websocket_connection_context.py `
  -k 'presence or passability or breach'
```

Observed result:

```text
6 passed, 22 deselected, 5 warnings in 3.16s
```

The command exited 0. The raw command output and environment record are retained under the verification directory above.

## Covered

- Presence breach/passability input acceptance
- Independent evidence validation
- Preservation of `event_time` and source revision
- Historical read through the bound actor and authoritative clock narrow path

## Not covered

- Complete Presence production writer and Gateway/L5 route
- Shared-baseline Morale reader composition
- Pool complete-event-stream projection and production checkpoint consumption
- Full M2-2/U7, U9, Harness all, deployment, live Unreal, and complete siege
- Formal production Gate value configuration

## Status

Focused A-side path: **已验证**. Complete Presence migration and M2-2/U7: **未完成**.
