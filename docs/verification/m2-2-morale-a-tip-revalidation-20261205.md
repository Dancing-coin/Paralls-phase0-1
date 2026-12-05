# M2-2 Morale current A-tip revalidation

## Scope

Revalidate the A-owned Morale historical `GameplayReadAs` path, Organization qualification history, Pool initialization event time, and bound WebSocket read route against the current A worktree. This evidence covers A code only and does not establish B acceptance or completion of M2-2/U7.

## Baseline and command

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `22ad220284ac5dfe4e76a1d3615fdf1ddfb8d560`
- Python: `D:\python\python.exe`, version `3.12.2`
- SQLite: `3.43.1`
- Import check: with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Command: `D:\python\python.exe -m pytest backend/tests/test_morale_read_as.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_websocket_connection_context.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-a-tip-20261205-03\pytest-tmp`
- Result: `81 passed, 5 warnings in 5.73s`, exit code `0`.
- Raw output: `F:\paralls-verification\thread-a\morale-a-tip-20261205-03\focused.log`.

## Classification

- **Verified:** focused A-side Morale reader, qualification history, Pool timestamp input, and session-route tests pass together at the stated A worktree HEAD.
- **Static only:** fetched B branch `origin/thread-b/m2-2-morale-read-20261129` is `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. Its `read_as.py` contains unavailable-reader errors but no positive Morale reader branch. The current A implementation is not yet accepted on B's shared baseline.
- **Still uncovered:** B-side positive selector/session and cross-role/faction acceptance, B checkpoint + tail reader selection, integration cherry-pick review and verification, full backend, Harness `all`, deployment, live Unreal transport, and complete siege.

No `integration` or `main` reference was changed. The A worktree contains unrelated user changes and untracked items which were preserved.
