# M1-3 Pool integrate input revision rollback and reapplication

Date: 2026-12-08

## Scope

The implementation commit is `8e69e0ee43900c9d711c78841bb6ff8ba029be83`, with parent `1214dc4cbf0a552824720668e01b5e00d776c1f3`. The test and evidence follow-up is `13a192388bf067d5a6c0c1d00ae7a02dc25601d4`, with parent `43ca9ac49de206ed6b2afb0bbdc097cca8f752ca`.

This check covers `backend/app/gameplay/pool_runtime.py` and `backend/tests/test_pool_runtime.py`. No production source was changed in the A worktree.

## Rollback and reapplication

At exact `13a19238`, the focused Pool suite passed with `24 passed, 2 warnings`.

Reverting `13a19238` succeeded in an isolated checkout. Reverting all of `8e69e0ee` conflicted in `docs/v2-coordination/daily/2026-12-08-thread-a.md` and `docs/v2-coordination/handoff.md`, which had been updated after that commit. The second full-commit revert was aborted. The rollback was scoped to the implementation and test paths by applying the inverse patch from `8e69e0ee` to those two paths. Their contents matched the corresponding paths at `1214dc4c`, confirmed by `git diff --quiet` returning 0.

The rolled-back focused suite passed with `23 passed, 2 warnings`.

The forward patch from `8e69e0ee` and the test-only change from `13a19238` were then reapplied to the same paths. Both matched their contents at `13a19238`, confirmed by `git diff --quiet` returning 0. The focused suite passed again with `24 passed, 2 warnings`.

This verifies rollback and restoration of the implementation and test paths. It does not establish a conflict-free full-commit revert or independent transplant of coordination and evidence changes.

## Environment and commands

The applied, rolled-back, and reapplied phases used Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH` set to the isolated checkout's `backend`, and `app.__file__` inside that checkout. The fresh current-A-tip check used the same Python and SQLite versions, with `PYTHONPATH` set to the A worktree's `backend` and `app.__file__` inside that worktree. Pytest ran from each checkout root with cache disabled and a unique F-drive `--basetemp` for each phase.

```powershell
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp <unique-F-drive-path> backend/tests/test_pool_runtime.py
```

| Phase | Result | Raw output |
|---|---|---|
| Applied at `13a19238` | `24 passed, 2 warnings`, exit 0 | `F:/paralls-verification/thread-a/m13-pool-u10-20261208-01/applied.log` |
| Rolled back to the `1214dc4c` implementation and test paths | `23 passed, 2 warnings`, exit 0 | `F:/paralls-verification/thread-a/m13-pool-u10-20261208-01/reverted.log` |
| Reapplied to the `13a19238` implementation and test paths | `24 passed, 2 warnings`, exit 0 | `F:/paralls-verification/thread-a/m13-pool-u10-20261208-01/reapplied.log` |
| Fresh current A tip 8ea76c4d16699c06a2758af84316b9e464bee8cd | 24 passed, 2 warnings, exit 0 | F:/paralls-verification/thread-a/m13-pool-u10-20261208-02/pytest.log |

The temporary worktree was removed after verification. Raw logs and per-run pytest databases remain under the F-drive evidence directory. No test output was written to D:.

## M1-3 status

U10 is verified for the implementation and test paths in this slice. M1-3 remains open for a production dispatcher and an authorized Owner, non-zero rate, world-window cadence, and scheduling contract. This run does not close U7, U9, deployment, live Unreal, or the full siege path. The full-backend and Harness results remain as reported in H-A-620.

