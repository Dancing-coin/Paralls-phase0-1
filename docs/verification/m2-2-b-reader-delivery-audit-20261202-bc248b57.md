# M2-2 B reader delivery audit

Date 2026-12-02

## Baseline

- A worktree `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- A HEAD `bc248b576e35256b142d0d8a1106e534d2989268`
- Python `3.12.2`
- SQLite `3.43.1`
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output `F:\paralls-verification\thread-a\m2-2-b-reader-delivery-audit-20261202-bc248b57\`

## A-owned input contract verification

Command

```text
set PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py backend/tests/test_m6_5_siege_runtime.py::test_morale_read_as_waits_for_historical_qualification backend/tests/test_m6_5_siege_runtime.py::test_presence_read_as_waits_for_authoritative_source
```

Result `34 passed, 6 warnings`, exit code 0.

The Organization contract supplies `gameplay.organization.membership_qualification_recorded@1`, role and faction selectors, half-open effective ticks, source stream and revision, authoritative tick bounds, unknown handling, durable receipt validation and checkpoint-compatible reconstruction. The existing Facility/Production and Presence input contracts are available from the current A history.

## B branch audit

`origin/thread-b/m2-2-morale-read-20261129` resolves to `8e83b7c63a135cf274e00d0220a9f05a802b39ed` after `git fetch origin --prune`. Its `read_as.py` contains the shared unavailable-boundary implementation, but no positive Morale or Presence reader, selector/session binding, authoritative-clock wiring, or checkpoint and tail reader implementation.

Static call-site scan of `backend/app/gameplay` and `backend/tests` found `qualification_at` only in its A-owned runtime and tests. Positive `GameplayReadAs` consumers exist for Information. Morale and Presence tests intentionally assert `read_as_fact_type_reader_unavailable`.

## Status

- Verified. A-owned Organization and Facility/Production input contracts remain executable and consumable.
- Static only. The B branch and call-site inventory were inspected by `git show` and `rg`. No B code was merged.
- Blocked. M2-2/U7 still requires B to implement positive Morale and Presence `GameplayReadAs`, connect selectors, session binding and authoritative clock, and validate cross-role, cross-faction, historical, expiry or revocation, unknown, durable reopen and checkpoint plus tail replay behavior.
- Uncovered. Production Gate values, full backend, Harness all, deployment, live Unreal transport and complete siege.

No integration or main branch was modified. No external documentation repository was modified.
