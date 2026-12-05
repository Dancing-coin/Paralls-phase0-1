# M2-2 Morale reader durable reopen and checkpoint-tail evidence

## Scope

This test-only increment exercises the already-wired Morale `GameplayReadAs` reader across a durable store reopen, a later Organization qualification revocation, and checkpoint-plus-tail replay. It does not add production behavior or complete M2-2/U7.

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested code commit: `fd7fbdae32ee3891fd56b648a7a500799b16b92f`
- Python: `3.12.2`, `D:\python\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- Raw output: `F:\paralls-verification\thread-a\morale-reader-reopen-checkpoint-tail-20261205-04\`

## Verified

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
D:\python\python.exe -m pytest backend/tests/test_morale_read_as.py backend/tests/test_organization_qualification_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\morale-reader-reopen-checkpoint-tail-20261205-04\pytest-tmp
```

Result: `45 passed, 1 warning`, exit code `0`.

The new case initializes Morale at tick 5, commits Organization qualification, saves a durable projection checkpoint, closes and reopens the SQLite store, then verifies an allowed historical Morale read. It records a revocation effective at tick 20 after reopen, compares full replay with checkpoint-plus-tail replay, and checks reads before and at revocation. The evidence covers the A-side reader/input composition and replay equality for this vector.

## Static-only and uncovered

- This does not verify B's full selector/session-binding matrix or cross-role and cross-faction vectors.
- It does not verify the full registered selection set, full backend suite, Harness `all`, production Gateway deployment, live Unreal transport, or the complete siege flow.
- M2-2/U7 and Architecture v2 remain incomplete.
- `integration` and `main` were not modified.

## Conclusion level

The named test vector is verified at the focused pytest depth. Broader M2-2/U7 acceptance remains open.

## Push scan

- P-1 scanned 167 staged additions across five credential-pattern families: credential_pattern_hits=0. Raw output: F:/paralls-verification/thread-a/morale-reader-reopen-checkpoint-tail-20261205-04/p1-scan.log.
- Final branch P-1 push scan output is stored at F:/paralls-verification/thread-a/morale-reader-reopen-checkpoint-tail-20261205-04/p1-branch-final.log.
