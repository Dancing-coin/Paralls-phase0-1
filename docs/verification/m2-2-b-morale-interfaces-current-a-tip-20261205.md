# M2-2 B Morale interface current A-tip verification

## Snapshot

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `b96e5f3e26b223171bc11c914e03cbf1fc04c9e4`
- Python: `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output: `F:\paralls-verification\thread-a\morale-interface-current-tip-b96e5f3e-20261205-01\`

## Verified

Command:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\morale-interface-current-tip-b96e5f3e-20261205-01\pytest-temp' backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py
```

Result: `62 passed, 2 warnings`, exit code 0, in `1.18s`.

The tested A-tip code provides the B-requested optional `event_time` on Pool initialization. The timestamp participates in the idempotency digest, is persisted, and is restored after durable reopen. Organization qualification accepts valid hierarchical references such as `organization:garrison:east@1`, rejects malformed references, and supports durable reopen and historical lookup against the same reference.

The original independent integration candidates remain `9b7999289b4474f81d5802e134efd62f1803842a` for the Pool/OwnerCommitBuilder/EventSchema/time foundation and `9761ce2f836c134dd838a60f94ba70a301b10d4b` for hierarchical Organization references. H-A-460 records their base, isolated combined verification, and the merge-executor handoff. This current-tip run does not replace that dependency-closure review.

## Static-only and remaining work

- A current-tip test coverage is verified for R-B-002 and R-B-003.
- B must consume the reviewed dependency closure on its shared baseline before it can claim positive Morale `GameplayReadAs` reader acceptance.
- Cross-role and cross-faction positive reads, historical selector/session/clock binding, expiration and revocation behavior at the reader, and B's checkpoint-plus-tail reader validation were not run here.
- Full backend, Harness `all`, production deployment, live Unreal transport, and complete siege flow were not run.
- No runtime code, `integration`, or `main` ref changed in this revalidation.
