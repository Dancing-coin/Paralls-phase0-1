# M2-2 Morale reader acceptance reconciliation

## A-side current-tree verification

- A branch: `thread-a/ownership-bond-followup-20261121`
- A HEAD: `61fb15e502ea433db3cdee803474168bbde72eec`
- Python: `3.12.2`; SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Focused Morale, Pool, Organization qualification, replay, M6-5, Information, and WebSocket tests: `177 passed, 6 warnings in 9.08s`, exit `0`.
- Current A `m2-2-read-as-next-batch.json`: `selected=14 problems=0 improvements=0`, exit `0`.
- Raw logs: `F:/paralls-verification/thread-a/morale-b-slice-current-a-tip-61fb15e5-20261206-01/` and `F:/paralls-verification/thread-a/morale-read-as-selection-a-tip-61fb15e5-20261206-01/`.

The current A tree contains the `morale_read` WebSocket route and bound actor/authoritative-clock handling. The route originated in A commit `74ffd8eae35eea22ba1f8e8385143cfc1b29aa4c`. The current A focused run includes `test_morale_read_uses_bound_actor_scope_and_authoritative_world_clock`.

## B reader report and baseline difference

- B reader implementation commit: `5d5f25660303ea785dae9bed4e3d20786180b07e`, parent `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f`.
- B report: `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/docs/verification/m2-2-b-morale-read-as-20261206.md`.
- B-reported focused suite: `176 passed, 6 warnings`; reader selection `9/0/0`; frozen selections Ownership/Modifier/Equipment/Inventory/Shared Replay `24/12/87/56/990`, all zero differences.
- B report says `main.py` has no Morale WebSocket route. This is accurate for B reader commit `5d5f256`, but stale when describing current A: the A route exists at the A commit above. A and B reports describe different code baselines and their results must remain separate.

B's report verifies Morale reads after valid faction qualification, wrong-role and wrong-faction denial, historical expiry and revocation, durable reopen, generic checkpoint-plus-tail/full replay equivalence, and zero-write reads. It explicitly states that `PoolAuthorityService` has no checkpoint input API and Morale reads reconstruct from complete EventStore streams. The report does not establish a checkpoint-backed Pool projection.

## Required B follow-up

1. Reconcile the reader with a shared test baseline containing the A `morale_read` route and B's Morale reader assembly. The A route already has a focused actor/session/clock test; B need not independently recreate that route. The combined path still needs a test proving the assembled Morale authority is reached through the bound production message path.
2. In the reconciled report, give the exact baseline SHA and reader SHA, and explicitly list the selector/session, cross-role/faction, grant/revoke/expiry/unknown, durable reopen, and checkpoint-plus-tail reader assertions that ran. Mark any unrun vector as unverified.
3. Keep checkpoint-backed Pool projection out of the acceptance claim unless the migration contract explicitly requires it. Existing B evidence covers generic checkpoint-plus-tail replay and full-stream Morale reconstruction.
4. Keep U9, deployment, live Unreal transport, complete siege, full backend, and Harness `all` as separately reported gates. Do not claim complete M2-2/U7 or Architecture v2 from the current focused slice.

## Status

- Verified on A current tree: focused composition and the 14-node registered read-as selection.
- Reported by B on its own baseline: focused reader, reader selection, frozen selections, durable reopen, generic checkpoint-plus-tail replay.
- Static baseline comparison: B reader commit `5d5f256` lacks the A `morale_read` route; A current tree contains it.
- Not verified: the combined A route + B Morale reader over a reconciled shared baseline, U9, full backend, Harness `all`, deployment, live Unreal, and complete siege.
- No B-owned files, `integration`, `main`, or external documentation repository were modified.
