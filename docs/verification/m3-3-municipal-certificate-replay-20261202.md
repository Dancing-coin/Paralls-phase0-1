# M3-3 municipal certificate replay boundary

## Scope

Audited the A-owned `OwnershipAuthorityService.grant_municipal_drought_assessment_certificate` retry path. When the advisory lookup failed while an idempotency record existed, the path returned `idempotency_key_reused` before validating the durable receipt. The regression test covers a corrupted receipt with a missing advisory and requires fail-closed rejection with zero writes.

## Change

`ownership_runtime.py` now validates an existing certificate receipt through `replay_duplicate` before returning the legacy `idempotency_key_reused` result for missing or invalid advisory inputs. The normal exact-retry path remains unchanged.

## Evidence

- Commit: pending at evidence authoring time.
- Baseline reproduction: the new regression returned `idempotency_key_reused` instead of `ownership_replay_event_count_mismatch`.
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused command: `python -m pytest -q backend/tests/test_inf4u_municipal_drought_assessment_certificate.py backend/tests/test_inf_municipal_drought_closed_loop.py`.
- Result: `12 passed, 2 warnings`.
- Supplementary ownership regression command: `python -m pytest -q backend/tests/test_ownership_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_inf4u_municipal_drought_assessment_certificate.py backend/tests/test_inf_municipal_drought_closed_loop.py`.
- Supplementary result: `25 passed, 2 warnings`.
- Raw output: `F:\paralls-verification\thread-a\m3-3-municipal-certificate-replay-20261202-1\environment.log` and `pytest.log`.

## Limits

This closes one A-owned replay boundary only. M3-3 overall, M2-2/U7 positive Morale/Presence readers, M1-5 Process contracts, full backend, Harness all, production Gate values, deployment, live Unreal transport and complete siege remain unverified.
