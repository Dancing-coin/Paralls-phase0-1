# M2-2 Organization qualification candidate follow-up (2026-11-30)

## Scope

This follow-up checks Organization's role-assignment and scheduled role-term event paths as possible historical selector sources for `GameplayReadAs`. It supplements the existing M2-2 contract and does not add an Owner, schema, reader, or qualification interpretation.

## Static source findings

| Candidate | Writer and persisted data | Historical qualification assessment |
|---|---|---|
| `gameplay.organization.role_assigned` | `RoleAssignment` contains `organization_ref`, `character_ref`, `role`, optional assignment references, `authorization_revision`, and `status`. `settle_role_assignment` writes the model to `gameplay:organization:{organization_ref}`. | It has no effective tick or time interval, does not express faction qualification, and has no `as_of_tick` reader. It cannot establish the Morale selector. |
| `gameplay.organization.role_term_recorded` | `record_schedule` writes a schedule batch containing membership, role term, shift, and work-order events. The payload has an ISO `effective_from` and optional `effective_to`. `schedule_view_for` filters it against caller-provided ISO `observed_at`. | It is a scheduled role term, not faction qualification. No authoritative mapping from `as_of_tick` to `observed_at` is defined, and the record does not prove faction membership. It cannot establish the Morale selector. |
| `gameplay.organization.membership_delegation_recorded@1` | Existing Organization membership/delegation stream, read by the roster-at-global-sequence helper. | It has no effective world tick and does not declare faction qualification. It remains unsuitable for historical selector qualification. |

The exact `rg` output and AST scan are retained at `F:/paralls-verification/thread-a/m2-2-read-as-source-followup-20261130-01/rg-qualification-candidates.log` and `.../ast-scan.log`. The scan confirms that `RoleAssignment` has no temporal fields and that `schedule_view_for` has no `as_of_tick` parameter. The event names were also searched in `event_schema_registry.py`; neither role event is registered there as a versioned EventSchema.

These findings do not establish that no other Organization contract exists outside the scanned A worktree. They establish that the inspected production paths do not supply the missing qualification source. The Organization Owner must identify and register an authoritative faction/role qualification stream before a positive Morale selector reader can be specified.

## Current A-tip verification

- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD before and after verification: `6f11333edddf04e8ecfcb186ef8133be8a0bb6ed`
- Python: `3.12.2`; SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `PYTHONPATH`: current A worktree `backend`; `TEMP` and `TMP`: the F-drive output directory.
- Information selection: `selected=7 problems=0 improvements=0`.
- Morale/Presence unavailable-boundary selection: `selected=5 problems=0 improvements=0`.
- Unique focused pytest nodes across both selections: `10 passed, 6 warnings, exit 0`.
- Raw commands and outputs: `F:/paralls-verification/thread-a/m2-2-read-as-source-followup-20261130-01/`.

## Status

- **Verified:** Existing Information recipient-private read contract and Morale/Presence unavailable boundaries at the A tip.
- **Static only:** Organization role event producer and consumer field/behavior assessment, schema registration search, and candidate exclusion.
- **Still blocked:** Positive Morale reader pending an Organization-owned temporal qualification contract; Presence reader pending historical source-time and subject qualification contracts. Frozen five selections, full backend, Harness all, production Gate values, deployment, Unreal transport, and end-to-end siege were not run.

M2-2/U7 remains blocked. This audit does not claim Architecture v2 completion or readiness to merge.
