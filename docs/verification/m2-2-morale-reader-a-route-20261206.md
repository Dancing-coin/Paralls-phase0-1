# M2-2 Morale reader plus bound route on A source

## Baseline and environment

- A code/documentation HEAD before this evidence update: `948c3aa194c53963807d31cb64f0d1c6256b25f0`.
- Python: `3.12.2` from `F:/codex-temp/thread-a-python312/Scripts/python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`.
- `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Raw output: `F:/paralls-verification/thread-a/morale-b-reader-a-route-20261206-03/`.

## Verified

- B's Morale reader test was copied to an F-drive temporary test directory. Its fixture was adjusted only to use A's registered `county_siege_facility` `1.0.1` parent, matching A's `M6_5_PACK` contract. No source file in either checkout was changed.
- The copied reader tests plus A's bound WebSocket route tests returned `21 passed, 6 warnings`, exit `0`.
- The run covered positive and absent qualification, role/faction isolation, authoritative tick rejection, historical expiry/revocation, event-time filtering, durable reopen and checkpoint-tail reader reconstruction, plus A's actor/session-bound `morale_read` route.
- Environment and import checks are in `environment.log`. Pytest output is in `pytest.log`.

## Boundary and interpretation

- The first unmodified copy of B's test failed at fixture setup with `pack_parent_unknown` because B's test pins facility `1.0.0` while A's current M6-5 pack pins facility `1.0.1`. That output is retained under `F:/paralls-verification/thread-a/morale-b-reader-isolated-20261206-01/` and is a fixture-version mismatch, not a reader behavior failure.
- This run demonstrates that B's reader vectors can execute against A's current source after the already-versioned parent-pack reference is aligned. It does not prove that B's commit `5d5f25660303ea785dae9bed4e3d20786180b07e` is present in A's Git history. B must publish the exact shared-baseline reader SHA or the merge executor must create that checkout.
- The test exercises generic checkpoint-tail reader reconstruction. Checkpoint-backed Pool projection consumption remains unverified.

## B handoff

B should provide the exact reader source SHA used for the shared baseline and state whether checkpoint-backed Pool projection is a required contract. The shared baseline should rerun the same vectors with the production transport, session/actor binding, selector, cross-role/faction isolation, historical granted/revoked/expired/unknown states, durable reopen, and checkpoint-tail reconstruction.

## Uncovered

- `integration` application, U9, full backend, Harness `all`, deployment, live Unreal transport, complete siege, and Presence source completion remain unverified.
- This evidence does not close M2-2/U7 or Architecture v2. No `integration` or `main` ref was modified.

## Conclusion level

- **已验证**: A-source Morale reader vectors and A bound route together, with the stated fixture adaptation.
- **仅静态**: exact B commit presence and shared Git baseline composition.
- **未核实**: checkpoint-backed Pool projection and the broader gates listed above.
