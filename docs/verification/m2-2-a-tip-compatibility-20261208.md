# A-tip Morale/Presence/Pool/Organization compatibility verification

- Source: `ecfabc1bd026d22c3dffbcdb07ad8fe544a4a837` on `thread-a/ownership-bond-followup-20261121`.
- Environment: Python `3.12.2` from `D:\python\python.exe`, SQLite `3.43.1`, `PYTHONPATH` set to this worktree `backend`, and `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw output: `F:\paralls-verification\thread-a\morale-followup-20261208-01\pytest.log`.

## Command and result

```text
python -m pytest -q backend/tests/test_morale_read_as.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_source_revision_read.py backend/tests/test_morale_websocket_read.py backend/tests/test_morale_production_websocket.py backend/tests/test_pool_checkpoint.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_presence_production_websocket.py backend/tests/test_population_presence_production.py backend/tests/test_population_presence_replay_participant.py backend/tests/test_m6_5_siege_runtime.py
179 passed, 25 warnings in 78.36s (0:01:18)
exit 0
```

The run covers A-owned historical read contracts, production loopback routes, Pool checkpoint/runtime behavior, Organization qualification, Facility/Presence production reads, and the M6-5 composition tests. It does not prove B's reported reader SHA is part of this checkout.

## Limits

- B's `5d5f2566`/`8600f7f3` report remains outside this A checkout. The current remote still exposes `thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`, so no final B combination was independently replayed here.
- Frozen five selections, full backend, Harness all, deployment, live Unreal, complete siege and U7/U9 remain outside this run.
- No integration, main or B branch was modified.

Conclusion level: **A-owned focused verification only**.
