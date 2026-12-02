# M2-2 Organization qualification current-tip verification

Date: 2026-12-02

A branch: `thread-a/ownership-bond-followup-20261121`

Tested HEAD: `a4ed28b87b47095158093955bcfca2a5b2281504`

## Verified

- Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` at `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py --basetemp F:\paralls-verification\thread-a\org-qualification-a4ed28b8-current-tip-20261202-02\pytest-temp -p no:cacheprovider`
- Result: `33 passed, 2 warnings` in `0.43s`, exit code `0`.
- Raw output: `F:/paralls-verification/thread-a/org-qualification-a4ed28b8-current-tip-20261202-02/pytest.log` and `environment.log`.

The tested contract persists explicit Organization-issued `granted`, `revoked`, and `unknown` qualification records, validates the durable receipt and full history, uses half-open effective tick intervals, and answers historical queries through `qualification_at(as_of_tick, authoritative_tick)`. The project owner confirmed that only Organization authority may explicitly issue qualification commands. The command does not accept a caller-supplied principal and writes under the fixed `actor_gameplay.organization_domain` principal.

## Static-only findings

- Command: `rg -n "OrganizationQualificationAuthority|qualification_at" backend/app backend/tests`.
- Raw output: `F:/paralls-verification/thread-a/org-qualification-a4ed28b8-current-tip-20261202-02/qualification-callers-rg.txt`.
- The scan finds the runtime definitions and test call sites. It finds no application-layer production assembly invoking `OrganizationQualificationAuthority.record` and no production consumer invoking `qualification_at`.
- This scan covers `backend/app` and `backend/tests`. It does not establish runtime integration through Gateway/L5 or external transports.
- `backend/app/main.py` is a shared-boundary file under `docs/v2-coordination/BOUNDARIES.md`. Its current organization setup does not assemble this qualification command. Any production wiring there requires the thread coordination and ownership record specified by the boundary protocol.

## Status and uncovered work

- The Organization historical input contract is implemented and focused-test verified.
- Production command assembly and its authenticated Organization authority context are not implemented or verified. The explicit issuer decision does not identify an authenticated external principal or authorize deriving one from role assignment, role-term scheduling, membership delegation, or a garrison roster.
- B still owns Morale/Presence positive `GameplayReadAs`, selector/session/authoritative-clock integration, cross-role and cross-faction reads, and reader-side durable reopen and checkpoint + tail replay validation.
- M2-2/U7 remains incomplete. This evidence does not verify production Gate values, full backend, Harness all, deployment, live Unreal transport, or complete siege.
