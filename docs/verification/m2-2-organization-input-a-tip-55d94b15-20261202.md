# M2-2 Organization qualification input at A tip `55d94b15`

Date: 2026-12-02

## Current A-owned contract

The A branch already provides `gameplay.organization.membership_qualification_recorded@1` through `OrganizationQualificationAuthority.record` and `qualification_at`. It records explicit `granted`, `revoked`, or `unknown` states, half-open effective tick intervals, source stream/revision, compare-and-swap revision, supersedes link, and a durable transaction receipt. Historical reads require both `as_of_tick` and `authoritative_tick`. Missing or invalid history and reads beyond the authoritative tick return `unknown`. Revoked or expired known grants return `denied`.

The stream is explicit input. `gameplay.organization.role_assigned` has no effective world tick or revoke lifecycle. `gameplay.organization.role_term_recorded` describes scheduled work terms. Neither event can be inferred as historical faction or role qualification. The existing garrison roster/delegation stream serves Morale roster reconstruction and also does not establish selector qualification.

## Current-tip verification

- A branch: `thread-a/ownership-bond-followup-20261121`
- A HEAD: `55d94b150a9ddb979ed5103b083dc6b324b923f1`
- Python: `3.12.2` from the existing `D:\Temp\paralls-g0-py312\Scripts\python.exe` interpreter
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- Corrected focused command:

```powershell
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q -p no:cacheprovider `
  --basetemp='F:\paralls-verification\thread-a\m2-2-org-a-tip-55d94b15-rerun-20261202-01\pytest-temp' `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_organization_government_social_platform_runtime.py `
  backend/tests/test_m6_5_siege_runtime.py `
  backend/tests/test_presence_owner_admission.py `
  backend/tests/test_place_passability_runtime.py `
  backend/tests/test_population_presence_replay_participant.py
```

- Fresh current-tip result: `111 passed, 6 warnings in 8.27s`, exit code 0. The six-file command ran after verifying Python `3.12.2`, SQLite `3.43.1`, and the A-worktree import path.
- The qualification tests cover grant/revoke/unknown, half-open expiry, authoritative-tick bounds, durable receipt/replay, and durable checkpoint plus tail equivalence after reopen.
- An initial invocation referenced nonexistent `backend/tests/test_presence_runtime.py` and exited 4 before collecting tests. The path was corrected to the existing `test_presence_owner_admission.py`, then the full focused command above passed. No source files changed between attempts.
- Raw output and environment: `F:/paralls-verification/thread-a/m2-2-org-a-tip-55d94b15-rerun-20261202-01/`. This run directed temporary files and bytecode cache to F. The existing Python executable was read from D and not moved or modified. `call-sites.log` is the fresh static `rg` output.

## Static call graph and handoff boundary

`rg -n "OrganizationQualificationAuthority|qualification_at\(|membership_qualification_recorded|role_assigned|role_term_recorded" backend/app backend/tests` finds the qualification event/schema and runtime definitions, with calls to `record` and `qualification_at` only in `backend/tests/test_organization_qualification_runtime.py`. No application command assembly currently invokes the qualification writer or historical reader. The output also locates the distinct role assignment and work-term producers.

The B branch fetched for this audit, `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`, is still based on a state before the A qualification delivery and contains only documentation for this reader task. A's input is available on the pushed A branch, but it is not in B's current branch ancestry. B must consume the A delivery through the normal integration baseline or its approved branch coordination before claiming implementation against it.

## Acceptance classification

- **Verified**: A-owned qualification lifecycle, authoritative tick bound, receipt validation, durable reopen, checkpoint plus tail replay, and focused Organization/Presence input regression at the current A tip.
- **Static only**: no application-level qualification producer/reader caller found by `rg`; `role_assigned`, role-term, delegation, and garrison roster do not encode the required temporal selector qualification contract.
- **Still owned by B**: positive Morale/Presence `GameplayReadAs`, selector/session/authoritative-clock connection, cross-role/cross-faction behavior, historical reads, expired/revoked/unknown results, durable reopen, and checkpoint plus tail reader replay.
- **Not established**: production qualification command assembly, complete M2-2/U7, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege.

This evidence does not close M2-2/U7 or establish Architecture v2 completion.
