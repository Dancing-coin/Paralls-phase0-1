# M3-3 activation pending retry contract

- Baseline commit: `3593b9c3a014e18527716d372d64a152d67b7b1e`.
- Changed `ProfileActivationAuthority.record_pending` so a prior committed event with a different request payload preserves the established `idempotency_key_reused` result. Invalid transaction or receipt structure still returns `owner_replay_transaction_mismatch`.
- This keeps the public retry error stable while preserving zero-write rejection and receipt integrity validation.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` under the A worktree.

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest backend/tests/test_infra_activation_dehydration_expiry.py backend/tests/test_infra_activation_overheated_expiry.py backend/tests/test_population_continuity.py -v
```

Result: `59 passed, 2 warnings in 3.95s`, exit code 0. Raw output: `F:\paralls-verification\thread-a\activation-pending-replay-fix-20261202-3593b9c3\`.

This closes the two current-tip activation pending retry assertion failures only. The earlier full backend run remains a failed merged-state run and was executed before this fix. Full backend, Harness all, frozen selections, production Gate values, deployment, live Unreal transport, and complete siege are not verified by this change.
