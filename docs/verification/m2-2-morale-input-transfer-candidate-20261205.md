# M2-2 Morale input dependency transfer candidate

## Scope

This candidate makes the two reported Morale input interfaces available from the shared integration base. It contains no Morale reader or production route implementation.

- Baseline: `cd79102589670d64ac8d8b342dd91673c4d710e3` (`origin/integration` at verification time).
- Narrow implementation commits: `9b7999289b4474f81d5802e134efd62f1803842a` (timestamped Pool initialization) and `9761ce2f836c134dd838a60f94ba70a301b10d4b` (hierarchical Organization reference validation).
- Candidate branch: `thread-a/morale-input-dependencies-20261205`.
- Candidate tip: `81776b2b95aa6e8c970fe001b3efb7c7e489450d`.
- The candidate tip is assembled from the two implementation commits and their merge commits `6d26fe40` and `81776b2b`. Relative to the baseline, the changed paths are `event_schema_registry.py`, `organization_qualification_runtime.py`, `owner_runtime_base.py`, `pool_event_schema.py`, `pool_runtime.py`, and the three corresponding test files. The candidate does not include later A migration commits.

## Verified

On the candidate worktree `F:\codex-temp\paralls-v2-morale-inputs-transfer-20261205`, Python `3.12.2` and SQLite `3.43.1` were used. `app.__file__` resolved to that worktree's `backend\app\__init__.py`.

Command, from the candidate worktree root:

```powershell
$env:TEMP='F:\paralls-verification\thread-a\morale-input-transfer-81776b2b-20261205-01'
$env:TMP=$env:TEMP
$env:PYTHONPYCACHEPREFIX="$env:TEMP\pycache"
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='F:\codex-temp\paralls-v2-morale-inputs-transfer-20261205\backend'
& 'D:\python\python.exe' -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py --basetemp "$env:TEMP\pytest-temp" --junitxml "$env:TEMP\junit.xml"
```

Result: `62 passed, 1 warning in 1.85s`, exit code `0`.

Raw output and environment record: `F:\paralls-verification\thread-a\morale-input-transfer-81776b2b-20261205-01\` (`pytest.log`, `import.log`, `environment.txt`, and `junit.xml`). All verification temporary files and logs were directed to F:.

## Delivery boundary

- This verifies the input dependency candidate on its own branch. It does not verify application to `integration` or B's full Morale `GameplayReadAs` acceptance.
- B still needs to run the positive reader, cross-role/faction selector cases, historical and expired qualification cases, session/clock checks, durable reopen, and checkpoint + tail replay against the shared baseline.
- The full backend run at A tip `8aab4ee18bcafcec202498dd764e7011fa2742c5` returned `4 failed, 11165 passed, 2 skipped, 2 xfailed, 226 warnings`, exit `1`. Those failures were not compared against the parent and cannot be attributed by this evidence. See `full-backend-current-tip-20261205-8aab4ee1.md`.
- Harness `all`, deployment, live Unreal transport, and complete siege remain unverified.
- No `integration` or `main` ref was modified.
