# M2-2 Organization qualification issuer entry audit

Date: 2026-12-02

A branch: `thread-a/ownership-bond-followup-20261121`

Tested HEAD: `51a3831eccc40f8417367fd945a0993507872dff`

## Verified

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py --basetemp F:\paralls-verification\thread-a\organization-qualification-issuer-audit-20261202-51a3831e\pytest-temp -p no:cacheprovider`
- Result: `33 passed, 2 warnings` in `0.42s`, exit code `0`.
- Raw output: `F:\paralls-verification\thread-a\organization-qualification-issuer-audit-20261202-51a3831e\focused.log`.

An initial attempt used the same `--basetemp` before creating its parent directory. Thirty tests passed and three `tmp_path` fixtures errored with `FileNotFoundError`. After creating the new run directory on F:, the focused test command passed. No repository test or runtime code was changed to accommodate the environment.

## Static-only findings

- Static scan: `rg -n "OrganizationQualificationAuthority|qualification_at|organization_domain|organization.*auth|auth.*organization|world_admin" backend/app --glob '*.py'` and a scoped scan of `main.py`, the Organization qualification runtime, Organization government runtimes, services, and `test_organization_qualification_runtime.py`.
- Raw scoped scan: `F:\paralls-verification\thread-a\organization-qualification-issuer-audit-20261202-51a3831e\qualification-callers-rg.txt`.
- `OrganizationQualificationAuthority.record` and `qualification_at` are defined in `backend/app/gameplay/organization_qualification_runtime.py`. Current direct calls are in `backend/tests/test_organization_qualification_runtime.py`; no application-layer assembly caller was found.
- `backend/app/main.py` configures and uses `WorldAdminCredentialVerifier` for world-admin routes. The scan found no Organization-authority credential verifier or authenticated Organization issuer context. World Admin authentication does not establish Organization authority.
- `backend/app/gameplay/organization_government_runtime.py` and other Organization files are not A-exclusive in `docs/v2-coordination/BOUNDARIES.md`. `main.py` is a shared-boundary file. No production route or authentication context was added.

## Decision and remaining input

- The project owner has decided qualification may only be explicitly issued by Organization authority. The existing writer fixes the persisted principal to `actor_gameplay.organization_domain` and does not accept a caller-supplied principal.
- A production command entry still needs an authenticated Organization-authority identity source and an agreed owning file/route for the application assembly. No approved credential, session binding, or Organization authorization record currently supplies that identity. Do not derive it from role assignment, role-term scheduling, membership delegation, garrison roster, or World Admin authentication.
- This is a concrete integration dependency, not a missing qualification event or historical query contract. The existing explicit qualification event, durable receipt validation, `qualification_at(as_of_tick, authoritative_tick)`, and checkpoint + tail tests remain available for B.
- B still owns positive Morale/Presence `GameplayReadAs`, selector/session/clock integration, and reader-side historical, expiry/revocation/unknown, durable reopen, and checkpoint + tail validation. M2-2/U7 remains incomplete.

## Not verified

Production issuer routing, authenticated Organization authority, B's positive readers, M2-2/U7 completion, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege were not verified by this run.
