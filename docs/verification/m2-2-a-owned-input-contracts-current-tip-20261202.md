# M2-2 A-owned historical input contracts current-tip verification

Date: 2026-12-02
A branch: `thread-a/ownership-bond-followup-20261121`
A HEAD: `2d38f92350720aeed0b33af60f889a7acdba1be4`

## Verified

- Python `3.12.2` from `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py` with `PYTHONPATH` set to the A worktree `backend` directory.
- Seven focused files covering Pool/Morale, Organization qualification, Facility/Presence, Place passability and replay participants returned `112 passed, 6 warnings in 5.11s`, exit code 0.
- `git diff --check` returned exit code 0. It emitted line-ending warnings for pre-existing edited coordination documents.

Command, run from the A worktree root:

```text
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q --disable-warnings --basetemp F:\paralls-verification\thread-a\m2-2-a-owned-input-contracts-current-tip-20261202-2d38f923\pytest-tmp backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_presence_owner_admission.py backend/tests/test_population_presence_replay_participant.py
112 passed, 6 warnings in 5.11s
```

Raw output and environment records are under `F:\paralls-verification\thread-a\m2-2-a-owned-input-contracts-current-tip-20261202-2d38f923\`.

## Static-only evidence

- An AST scan parsed all 617 Python files under `backend/app` and found no direct-name call to `qualification_at`. The result is stored in `qualification-call-ast.log` in the raw output directory.
- The input contract and implementation provide Organization-owned grant, revoke and expiry intervals, source stream/revision, durable receipt validation, historical `as_of_tick` folding and fail-closed `unknown`. They do not provide the B-owned subject-facing `GameplayReadAs` integration.

## Not covered

- No Morale/Presence positive `GameplayReadAs` reader, selector evaluation, session binding, cross-role/cross-faction isolation, or subject-facing expiry test ran in this verification.
- No frozen five-group comparison, full backend suite, Harness all, production Gate values, deployment, live Unreal transport, or complete siege run was performed.
- M2-2/U7 remains incomplete until B connects and verifies the subject-facing reader, including durable reopen and checkpoint + tail replay.
