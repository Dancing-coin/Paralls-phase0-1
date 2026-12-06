# M2-2 Morale reader result reconciliation on A

## Scope

This record reconciles the result supplied from B's checkout with A's route evidence. It does not claim that B's commits are in A history or that a shared integration baseline exists.

## B result attribution

- Reader commit: `5d5f25660303ea785dae9bed4e3d20786180b07e`
- Input dependency: `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`
- Focused result: `176 passed, 6 warnings`
- Morale selection: `selected=9 problems=0 improvements=0`
- Frozen selections: `24/12/87/56/990`, all `problems=0 improvements=0`
- Covered by B's report: selector, cross-role/faction isolation, historical granted/revoked/expired behavior, SQLite reopen, and generic checkpoint + tail replay.
- B report leaves production WebSocket session/actor binding unverified.

## A-side composition

A HEAD `c94af88dff45042f5d7929a1335ec0bcfdecac78` ran the B reader vectors from an F-drive temporary copy together with A's Morale, Pool, Organization qualification, replay, Information, M6-5 and WebSocket tests. The only adaptation changed the temporary Facility parent identity from `county_siege_facility@1.0.0` to A's registered `@1.0.1`.

Command and raw output are recorded in `docs/verification/m2-2-morale-route-reader-compose-a-20261206.md` and `F:/paralls-verification/thread-a/m22-morale-route-reader-compose-a-20261206-02/`.

Result: `180 passed, 5 warnings`, exit `0`.

The unadapted fixture returned `8 failed, 172 passed` at setup with `pack_parent_identity_mismatch`. This is a fixture-version contract mismatch, not a reader behavior result.

## Current route evidence

`backend/app/main.py` contains the `morale_read` route. It rejects an unbound or expired session, an actor outside `allowed_actor_refs`, an `as_of_tick` beyond the session authoritative clock, and unavailable Morale projections. Existing A tests cover these checks.

## Status

- **已验证：** B's isolated reader behavior as reported by B, and A's temporary route-plus-reader compatibility composition.
- **仅静态：** exact committed shared route-plus-reader baseline and attribution of B code to A history.
- **未覆盖：** production message-to-reader matrix on one committed shared checkout, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and Presence source completion.

M2-2/U7 remains open until B or the merge executor records a committed shared checkout and reruns the production route matrix there.
