# M2-2 R-B-002 / R-B-003 B-baseline direct-child verification

## Scope and ancestry

- Verified implementation commit: `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` (`fix(morale): add historical qualification inputs`).
- Its parent is exactly B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. The commit changes only Pool runtime/tests and Organization qualification runtime/schema/registry/tests, making it a bounded direct-child delivery for B.
- The A branch tip during this verification was `6a923036d95085a9d2696285dbe5ec61349ca361`. The tested implementation SHA is independently based on B's reader tip and is not an ancestor of the A branch tip.

## Environment

- Detached verification worktree: `F:\codex-temp\a-rb002-rb003-a94f98bb-verify`, removed after the run.
- Python executable: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`, version `3.12.2 (tags/v3.12.2:6abddd9, Feb  6 2024, 21:26:36) [MSC v.1937 64 bit (AMD64)]`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\a-rb002-rb003-a94f98bb-verify\backend`.
- `app.__file__=F:\codex-temp\a-rb002-rb003-a94f98bb-verify\backend\app\__init__.py`.
- The historical task-card Python path under `D:\Temp` no longer exists. The matching Python 3.12.2 environment on F: was used. Test and raw outputs stayed on F:.

## Verified

- Command: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q F:\codex-temp\a-rb002-rb003-a94f98bb-verify\backend\tests\test_pool_runtime.py F:\codex-temp\a-rb002-rb003-a94f98bb-verify\backend\tests\test_organization_qualification_runtime.py --basetemp F:\paralls-verification\thread-a\rb002-rb003-a94f98bb-20261206-02\pytest-temp`.
- Result: `60 passed, 2 warnings in 1.08s`, exit code `0`.
- Raw pytest log: `F:\paralls-verification\thread-a\rb002-rb003-a94f98bb-20261206-02\pytest.log`.
- The tests cover backward-compatible optional Pool initialization `event_time`, persistence and idempotency binding, hierarchical Organization reference acceptance, malformed-reference rejection, and qualification history reopen/reconstruction cases in the two complete test files.

## Status and limits

- The two reported input blockers have a verified direct-child code delivery for B. B can consume exactly `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` on its `8e83b7c6` tip without taking the A branch tip.
- This does not verify B's positive `GameplayReadAs` reader. B still needs selector/session and cross-role/faction coverage, historical grant/revoke/expiry/unknown behavior, durable reopen, and checkpoint + tail reader validation.
- No B-owned path, `integration`, or `main` was modified. Full backend, Harness `all`, deployment, live Unreal, and complete siege were not run.
