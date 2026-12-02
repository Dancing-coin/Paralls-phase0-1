# M2-2 Organization qualification contract status

Date: 2026-12-02

A branch: `thread-a/ownership-bond-followup-20261121`

A HEAD reviewed: `e6706ad57bd350d6feeb6c0ca8b50e816cce954e`

## Contract available to B

The M2-2 read-as contract dated 2026-11-30 described Organization's historical qualification stream as a missing Owner input. That statement was accurate for its code baseline and is superseded for the current A branch by the qualification contract delivered in `organization_qualification_runtime.py`.

The registered event is `gameplay.organization.membership_qualification_recorded@1`, owned by the Organization principal. `OrganizationQualificationAuthority.record` persists explicit `granted`, `revoked`, or `unknown` qualification records to a stream keyed by organization, subject, and selector. Records include half-open effective tick bounds, recorded tick, source stream and revision, predecessor event, CAS revision, and durable transaction receipt. `qualification_at` validates the complete stream and receipts, rejects reads beyond the supplied authoritative tick as `unknown`, and resolves historical qualification at `as_of_tick`. Expired or revoked qualification is `denied`; malformed or incomplete history is `unknown`.

This stream is distinct from `gameplay.organization.membership_delegation_recorded@1`, which supports Morale's garrison roster at a `global_sequence`. Delegation and roster facts do not imply faction or role qualification.

## Issuer decision and production input boundary

The project owner confirmed on 2026-12-02 that qualification commands may be issued only through explicit Organization authority. The qualification command does not accept a caller-supplied principal. `OrganizationQualificationAuthority.record` writes with the fixed `actor_gameplay.organization_domain` principal. An explicit grant, revoke, or unknown command is required. Ordinary role assignment, role-term scheduling, membership delegation, and garrison roster events do not implicitly issue qualification.

Current static scans find the qualification writer and reader call sites in tests, with no application-level production command assembly invoking `record` or `qualification_at`. The issuer rule is decided, while production command assembly and its trust-boundary enforcement remain unimplemented. This is an assembly/invocation gap, not a missing event contract or missing history API.

The existing `gameplay.organization.role_assigned` source has no effective world tick or revoke lifecycle. The `gameplay.organization.role_term_recorded` source uses ISO schedule timestamps and denotes a work schedule. Neither is sufficient to auto-create historical `role:` or `faction:` qualifications. No conversion from those sources is authorized by the current contract. A caller that needs qualification facts must submit explicit Organization qualification commands with authoritative effective ticks. B's reader may use `qualification_at` directly and must preserve `unknown` when qualification history is absent or invalid.

## Evidence

- Verified runtime evidence: at A HEAD `21c7d74ca83ce21e4ad6d95bb6c8340f3ec7f105`, the six focused Organization qualification, siege, Presence, and Place test files returned `123 passed, 6 warnings`. Python was `3.12.2`, SQLite was `3.43.1`, and `app.__file__` resolved inside the A worktree. Raw output is `F:/paralls-verification/thread-a/m2-2-organization-reconcile-20261202-21c7d74c/`. A current diff check confirms no `backend/` changes between that tested commit and `893dbcf0`.
- Current static evidence: `F:/paralls-verification/thread-a/organization-qualification-authority-current-e6706ad5-20261202/call-sites.txt` lists the writer, reader, event declaration, and test call sites. `role-source-scan.log` under `F:/paralls-verification/thread-a/org-qualification-contract-20261202-893dbcf0/` lists the role assignment and schedule sources. These scans confirm no application caller and do not prove runtime integration.
- Verified runtime evidence at `e6706ad57bd350d6feeb6c0ca8b50e816cce954e`: `backend/tests/test_organization_qualification_runtime.py` returned `33 passed, 2 warnings` under Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` in this A worktree. Raw output is `F:/paralls-verification/thread-a/organization-qualification-authority-current-e6706ad5-20261202/focused.log`; environment and import evidence is in `environment.log`.

## B handoff and remaining scope

B can implement the positive Morale/Presence reader against this contract. B still owns selector mapping, `GameplayReadAs` wiring, session binding, authoritative-clock binding, cross-role/cross-faction behavior, durable reopen, and checkpoint plus tail replay reader validation. Positive production use requires an explicit qualification command issued from the Organization authority execution path. Tests may create explicit records through the Organization authority API. Missing or invalid qualification remains `unknown` at the input API and maps to B's agreed fail-closed reader result.

Presence also depends on the separately delivered Facility/Production breach and passability source contract. Production Gate values, end-to-end production command assembly, complete U7, and full siege remain unverified. M2-2/U7 is incomplete.
