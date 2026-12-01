# M3-3 activation replay current-tip verification

- Commit: `1b3f8b55`.
- Scope: A-owned activation retry and source/presence replay paths after the pending-retry correction. This is a focused slice, not M3-3 completion.
- Environment: Python `3.12.2`; SQLite `3.43.1`; A-worktree `app.__file__` was verified.
- Command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_infra_activation_dehydration_expiry.py backend/tests/test_infra_activation_survival_expiry.py backend/tests/test_infra_activation_overheated_expiry.py backend/tests/test_infra_activation_profile_region_assignment.py backend/tests/test_population_activation_sources.py backend/tests/test_population_activation_presence_service.py -q` with `PYTHONPATH` set to the A worktree backend.
- Raw output: `F:\paralls-verification\thread-a\m3-3-activation-current-tip-20261202-1b3f8b55\focused.log`.

Result: `79 passed, 1 xfailed, 2 warnings` in `7.55s`, exit code `0`.

Static review confirms the reviewed activation direct idempotency reads either call shared receipt validation before duplicate replay or validate the complete source/resource transaction. No additional A-owned bypass was identified. The earlier malformed `record_pending` receipt behavior is covered by commit `29fd5697` and the corresponding focused evidence.

This does not verify B-owned paths, common storage boundaries, M2-2/U7, M1-5, full backend, Harness all, production Gate values, deployment, live Unreal transport, or complete siege.
