# M3-3 Place source receipt validation

Date: 2026-11-29

## Defect and change

`PlacePassabilityAuthority` previously accepted breach and evidence events when `transaction_owns_event` returned true. That verifies the event's transaction owner but not the complete durable idempotency event vector. A truncated two-event Facility breach receipt could therefore still cause a Place passability write. The same gap applied to other trusted evidence source events.

Both source paths now call `replay_duplicate` using the event transaction's idempotency identity, then require the referenced event to occur in the validated committed-event vector. Existing event type, visibility, stream, and payload checks remain. Event schemas, payloads, and storage-core code were not changed.

## Verification

- Code/test commit: `3a7b98e1094879a1a4c70a238ca5ac09cd074f49`.
- TDD RED: the incomplete two-event Facility breach receipt was accepted and Place committed. Raw output: `F:\paralls-verification\thread-a\m3-3-place-source-red-20261129-01\red.log`.
- Focused Place tests returned `8 passed, 2 warnings` after the fix. The broader Facility/Presence, physical-input, M6-5, and Place command returned `85 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-place-source-focused-20261129-01\focused.log`.
- Registered selections: M1-3 Pool `36/0/0`; M3-3 Facility/Presence `7/0/0`; M3-3 physical-input `3/0/0`; M6-5 Facility integrity `5/0/0`; M6-5 layered impact gate `26/0/0`; M6-5 Presence passability `8/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990` selected nodes, each with `problems=0 improvements=0`.
- Selection and environment output: `F:\paralls-verification\thread-a\m3-3-place-source-final-20261129-01\`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified there.
- P-1 scanned 171 added code, test, and staged documentation/selection lines across five credential-pattern families: `credential_pattern_hits=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-place-source-final-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained at `810a46c1` during verification.

## Status

This closes incomplete-receipt acceptance for Place breach and evidence source validation only. M3-3 remains in progress; broader repository replay coverage and full backend regression are not claimed.
