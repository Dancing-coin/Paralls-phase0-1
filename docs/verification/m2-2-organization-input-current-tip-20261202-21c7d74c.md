# M2-2 Organization qualification input at current A tip

Date: 2026-12-02
A branch: `thread-a/ownership-bond-followup-20261121`
A HEAD: `21c7d74ca83ce21e4ad6d95bb6c8340f3ec7f105`
B reader branch: `origin/thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`

## Finding

B's report that Organization qualification input is missing is stale against the fetched A branch. A already has a separate tick-indexed Organization qualification event contract and history reader. It must not be confused with the Organization membership-delegation stream used by the Morale garrison roster at a death `global_sequence`.

The qualification producer API is `OrganizationQualificationAuthority.record`, its history reader is `qualification_at`, and its event is `gameplay.organization.membership_qualification_recorded@1`. The event uses the existing Organization principal `actor_gameplay.organization_domain`, project visibility, a per-organization/subject/selector stream, half-open effective tick intervals, source stream/revision, and a predecessor link. `qualification_at` checks the authoritative tick bound, complete stream history, transaction and idempotency receipt, then returns `allowed`, `denied`, or `unknown` with the source revision. Grant, revoke, expiry, cross-selector isolation, malformed history, durable reopen, and exact retry are covered by the existing contract tests.

The distinct `gameplay.organization.membership_delegation_recorded@1` stream remains the Morale roster source. Its `organization_garrison_roster_at` reader reconstructs membership at a `global_sequence` and fixes roster and LifeState revisions into the Morale refold pins. It does not define general historical `role:` or `faction:` qualification.

## Verified at this tip

Environment and raw output are recorded at `F:/paralls-verification/thread-a/m2-2-organization-reconcile-20261202-21c7d74c/`.

- Python: `3.12.2`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- `PYTHONPATH` pointed to this A worktree's `backend`.
- `TEMP` and `TMP` pointed to the unique F-drive verification directory.
- Command: `python -m pytest -q backend/tests/test_organization_qualification_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_siege_information_runtime.py backend/tests/test_population_presence_replay_participant.py backend/tests/test_presence_owner_admission.py backend/tests/test_place_passability_runtime.py`.
- Result: `123 passed, 6 warnings in 4.37s`, exit code `0`.

The exact environment and pytest output are in `environment.log` and `focused.log`. A fresh fetch confirmed the B branch SHA above. Its current tip includes coordination/evidence updates and a Morale/Presence boundary test that asserts `read_as_fact_type_reader_unavailable`; it does not include a positive Morale/Presence reader or qualification-stream wiring. The A-side static scan found no application call sites for `OrganizationQualificationAuthority.record` or `qualification_at` outside their tests. That call-site inventory is static evidence and leaves production composition unverified.

## B handoff

B can use the existing `qualification_at` contract as the historical subject-qualification source while wiring `GameplayReadAs`, session binding, and the authoritative clock. B still needs positive Morale/Presence reads, selector/session composition, cross-role/cross-faction isolation, historical reads, expiry/revocation/unknown behavior through the subject-facing result, durable reopen, and checkpoint + tail replay.

The input API and event contract are implemented and their focused behavior is verified. Application-level production invocation of the qualification writer and subject-facing `GameplayReadAs` integration remain static-only. Production Gate values, full backend, complete U7, and end-to-end siege were not verified here. No new Owner, runtime code, shared-boundary file, `integration`, or `main` change was made.
