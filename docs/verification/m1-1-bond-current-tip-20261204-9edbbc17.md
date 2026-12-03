# M1-1 Bond current-tip revalidation

## Scope and result

This is a current-tip revalidation of the Bond lifecycle contract and its Pool/Organization blockers. It does not complete M1-1 or Architecture v2.

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested tip: `9edbbc17dad6c5a61d6d567f29f475c8fce72216`
- Python: `3.12.2`; SQLite: `3.43.1`
- `PYTHONPATH`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, and verification output were under `F:/paralls-verification/thread-a/`.

## Focused runtime tests

Command:

```powershell
& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\a-continuation-20261204-052221-temp\pytest backend/tests/test_ownership_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_ownership_bond_temporal_consumer.py backend/tests/test_temporal_mapping_contract.py backend/tests/test_population_durable_cadence_recovery.py backend/tests/test_credential_runtime.py backend/tests/test_credential_v2_event_schema.py backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py
```

Raw console output: `F:/paralls-verification/thread-a/a-continuation-20261204-052221/focused-pytest.log`.

Result: `165 passed, 6 warnings` in 6.88 seconds. The warnings are existing Starlette/httpx/AnyIO and FastAPI `on_event` deprecations.

This run includes B's R-B-002 and R-B-003 cases. Pool initialization's optional `event_time` persists and participates in idempotency, Morale forwards casualty event time, and `organization:garrison:east@1` survives durable reopen and reads through the same reference. Malformed Organization references remain rejected.

## Frozen selections

The frozen comparison runner was `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Raw per-batch logs, results, and JUnit files are under `F:/paralls-verification/thread-a/a-continuation-20261204-052221/`.

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| M1-1 Bond expiry | 12 | 0 | 0 |
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

The six runs completed with exit code 0. The 1,181 selected nodes include overlapping selections and are not a unique-node count.

## Static contract recheck

- `backend/app/gameplay/ownership_runtime.py:527-530,869-872,1370-1392` enforces the formal Bond-type key set on new writes. The projector at line 196 calls the same normalizer without write-time schema enforcement, preserving historical extension attributes during rebuild. `test_bond_attributes_reject_keys_outside_the_type_contract_without_write` and `test_bond_projection_preserves_legacy_extension_attributes` passed.
- `backend/app/gameplay/ownership_bond_temporal_consumer.py:9-60` checks durable confirmed Population pins and submits Ownership expiry at the confirmed world tick. `backend/app/main.py:857,882-884` constructs and advances this consumer in cadence assembly. `test_due_bond_expiry_is_committed_at_confirmed_world_tick_and_retries_stably` and `test_application_cadence_assembly_registers_the_ownership_expiry_consumer` passed.
- The earlier static-only delta in `m1-1-bond-formal-delta-audit-20261128.md` described the pre-consumer and open-key state. Its dated recheck addendum records the current implementation and this verification.

## Remaining verification

- The equivalent-code full backend run at documentation commit `ee29275dbe21f7da98b81dd7b74cc253245831b6` returned `4 failed, 11,113 passed, 2 skipped, 2 xfailed`, exit code `1`. The code diff from this evidence's tested tip `9edbbc17` was empty. Failure attribution is in `docs/verification/full-backend-current-tip-20261204-ee29275d.md`.
- Harness all, deployment, production Gate values, live Unreal transport, and complete siege were not run.
- This evidence does not close all M1-1 criteria or U1–U10, and does not establish Architecture v2 completion or merge readiness.
- B's positive Morale `GameplayReadAs` reader and checkpoint + tail reader verification remain outstanding. The fixes for R-B-002/R-B-003 are on A's branch and are not yet in `integration`.
- P-1 scanned the five staged documentation additions across assignment-shaped secrets, AWS access keys, GitHub tokens, JWTs, and private-key headers: `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/a-continuation-20261204-052221/p1-scan.log`.
