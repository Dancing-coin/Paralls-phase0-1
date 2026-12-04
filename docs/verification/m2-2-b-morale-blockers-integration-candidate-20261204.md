# M2-2 Morale input blockers on the current integration candidate

## Candidate scope

- Current `origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- Pool dependency: `9b7999289b4474f81d5802e134efd62f1803842a`, whose parent is the current integration SHA. It adds the Pool runtime, production EventSchema registration, `OwnerCommitBuilder` use, and optional Pool initialization `event_time` with idempotency and persistence coverage.
- Organization reference dependency: `9761ce2f836c134dd838a60f94ba70a301b10d4b`, also directly based on the current integration SHA. It accepts `organization:garrison:east@1`, rejects malformed references, and verifies durable reopen/read.
- The commits are independent from one another and can each be cherry-picked onto the observed integration base. The isolated combined candidate was `b8a5a781265643aa19a9f61a6c6120d2a09520a1`, with Pool commit `ca26eb95` followed by the Organization reference change.
- Organization qualification authority, EventSchema registration, historical reader and replay dependencies are already present in the observed integration tree. No qualification core commits need to be reintroduced for these two blockers.

## Verification

- Verification worktree: `F:/codex-temp/ta-morale-input-mergeverify-20261204-01/`.
- Python `3.12.2`; SQLite `3.43.1`; `PYTHONPATH` pointed to the candidate worktree's `backend`; `app.__file__` resolved to `F:/codex-temp/ta-morale-input-mergeverify-20261204-01/backend/app/__init__.py`.
- `python -m pytest -q --basetemp F:/paralls-verification/thread-a/morale-input-mergeverify-20261204-01/pytest-temp/pytest backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py` returned `62 passed, 2 warnings`, exit `0`. Raw output: `F:/paralls-verification/thread-a/morale-input-mergeverify-20261204-01/focused.log`.
- `compare_selection.py` using the A-branch manifests against the isolated candidate returned `selected=2 problems=0 improvements=0` for Pool initialization event time and `selected=31 problems=0 improvements=0` for Organization qualification.
- Frozen selections returned ownership `24`, modifier `12`, equipment `87`, inventory `56`, and shared-replay `990`, each with `problems=0 improvements=0`. Raw result directories are under `F:/paralls-verification/thread-a/morale-input-mergeverify-20261204-01/selection-*/`.
- The first comparison attempt referenced a manifest path absent from the integration-based checkout and stopped with `FileNotFoundError` before running tests. The successful rerun read manifests from the A worktree and ran all cases against the isolated candidate repository.

## Scope limits

- The full backend suite and Harness all were not run on this candidate.
- These results verify the A input dependencies only. B's positive `GameplayReadAs` reader, selector/session/authoritative-clock wiring, cross-role and cross-faction behavior, and checkpoint-plus-tail reader acceptance remain outstanding.
- `integration` and `main` were not modified. The candidate commits are presented for the merge executor to review and transfer.
