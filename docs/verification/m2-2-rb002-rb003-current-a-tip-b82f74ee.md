# M2-2 R-B-002 / R-B-003 current A-tip revalidation

## Baseline

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `b82f74ee768c2cf4fd3dd916ddd672303113bb5b`
- Python: `3.12.2` from `D:\python\python.exe`
- SQLite: `3.43.1`
- Import: `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Integration checked after `git fetch origin --prune`: `cd79102589670d64ac8d8b342dd91673c4d710e3`

## Command and result

```text
D:\python\python.exe -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py
63 passed, 1 warning in 0.75s
exit code: 0
```

Raw output: `F:/paralls-verification/thread-a/morale-blockers-current-b82f74ee-20261205-01/focused.log`.

## Verified

- Pool initialization accepts an optional `event_time`, preserves existing callers, persists the timestamp, and binds it into idempotency.
- Organization qualification accepts `organization:garrison:east@1`, rejects malformed references, and preserves durable historical reads.

## Static and integration boundary

- Minimal candidates for the merge executor are `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled at `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. None is an ancestor of current `origin/integration`.
- This is A-side interface evidence. It does not establish B reader acceptance or integration inclusion.
- Full backend, Harness `all`, deployment, live Unreal transport and complete siege were not run.
