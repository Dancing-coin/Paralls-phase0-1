# M2-2 R-B-002 / R-B-003 current A-tip revalidation

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested source: `6cdf23dcf8305711025db6d36147910f1754125a`
- Python: `3.12.2` from `F:/codex-temp/thread-a-python312/Scripts/python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output: `F:/paralls-verification/thread-a/morale-input-current-6cdf23dc-20261206-01/`

## Verified

Command, run from the A worktree with `PYTHONPATH` set to its `backend` directory:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\morale-input-current-6cdf23dc-20261206-01\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py
```

Result: `74 passed, 2 warnings in 1.31s`, exit `0`.

| Input | Result | Evidence level |
|---|---|---|
| `PoolAuthorityService.initialize(event_time=...)` | Optional timestamp is validated, persisted, and included in the idempotency digest. Existing calls without the argument remain valid. | Verified by focused tests |
| Organization reference `organization:garrison:east@1` | Accepted by the qualification key and stream path. Malformed references remain rejected. | Verified by focused tests |
| Qualification history | Grant, revoke, durable reopen, `as_of_tick`, authoritative-tick bounding, and checkpoint + tail reconstruction are covered by the focused suite. | Verified by focused tests |

## Fresh A-tip revalidation

- Re-run against A code HEAD `6cdf23dcf8305711025db6d36147910f1754125a` on 2026-12-06 using `D:\python\python.exe` (Python `3.12.2`), SQLite `3.43.1`, and `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- Environment check resolved `app.__file__` to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Exact command: `D:\python\python.exe -m pytest -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-input-current-a-tip-6cdf23dc-20261206-03\pytest-temp -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py`.
- Result: `74 passed, 1 warning in 1.27s`, exit `0`.
- Raw output: `F:/paralls-verification/thread-a/morale-input-current-a-tip-6cdf23dc-20261206-03/environment.log`, `pytest.log`, and `exit-code.txt`.
- The current `backend/` and `packs/` trees are identical to the previously verified M3-1 code tree at `dbb56728e7ab603512d625c00c8ad9be7d101b81`. The 133-manifest registered-selection result at `c246f195` is reusable for this same code tree and remains explicitly prior evidence, not a rerun in this invocation. The M3-1 and frozen-selection evidence has the same source-tree basis.

## B branch compatibility check

- Refreshed `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`.
- That reader tip has `PoolAuthorityService.initialize` without `event_time` and has no `organization_qualification_runtime.py`.
- Compatibility commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` is a direct child of the reader tip. Its evidence/documentation follow-up is `8bf965e3c34dea987427596bfa1d9fc091d96e75`.
- No B-owned path, `integration`, or `main` was modified.

This is A-side input evidence. It does not establish B's positive `GameplayReadAs` reader acceptance. B should consume the bounded delivery, then rerun selector/session, cross-role and cross-faction, expiry and unknown, durable reopen, and checkpoint + tail tests.

## U1–U10 and remaining scope

Only the A-owned input contracts for R-B-002 and R-B-003 were tested. No U item or Architecture v2 completion claim follows from this report. Full backend, Harness `all`, integration application, deployment, live Unreal, complete siege, and B's positive M2-2/U7 reader acceptance were not run.
