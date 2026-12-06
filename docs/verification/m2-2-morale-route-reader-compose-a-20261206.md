# M2-2 Morale route + reader composition on A source

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested A HEAD: `c94af88dff45042f5d7929a1335ec0bcfdecac78`
- B reader source reviewed: `5d5f25660303ea785dae9bed4e3d20786180b07e`
- B dependency source reviewed: `89e9e5f7`
- Python: `3.12.2`, interpreter `D:\python\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`

## Verification

The B reader test was copied to an F-drive run directory and adapted only in that temporary copy to use A's registered Facility parent identity `county_siege_facility@1.0.1`. A's `M6_5_PACK` pins that parent identity, while the unmodified B fixture requests `1.0.0`, which the A validator correctly rejects as `pack_parent_identity_mismatch`.

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
D:\python\python.exe -m pytest -q <F-drive adapted B test> \
  backend/tests/test_morale_refold_runtime.py \
  backend/tests/test_pool_runtime.py \
  backend/tests/test_organization_qualification_runtime.py \
  backend/tests/test_gameplay_event_store_persistence.py \
  backend/tests/test_siege_information_runtime.py \
  backend/tests/test_information_replay_checkpoint.py \
  backend/tests/test_m6_5_siege_runtime.py \
  backend/tests/test_websocket_connection_context.py \
  --basetemp F:\paralls-verification\thread-a\m22-morale-route-reader-compose-a-20261206-02\pytest-temp
```

Result: `180 passed, 5 warnings in 8.71s`, exit `0`.

- Environment log: `F:\paralls-verification\thread-a\m22-morale-route-reader-compose-a-20261206-02\environment.log`
- Raw pytest log: `F:\paralls-verification\thread-a\m22-morale-route-reader-compose-a-20261206-02\focused.log`
- Exit record: `F:\paralls-verification\thread-a\m22-morale-route-reader-compose-a-20261206-02\exit-code.txt`

## Interpretation

- **已验证：** A's current source supports the B Morale reader vectors after the fixture's parent identity is aligned. This includes positive reads, role/faction isolation, historical qualification, expiry and revocation, durable reopen, generic checkpoint-plus-tail replay, Pool event-time behavior, and A's bound WebSocket `morale_read` route tests.
- **仅静态：** The adapted test is not a committed shared A+B baseline. B reader commit `5d5f2566` is not in A history. The temporary fixture adaptation does not establish a merge SHA.
- **仍需 B：** B must publish an exact committed composite base and reader SHA containing A's bound route and B's reader assembly, then run the production message-to-reader route matrix on that checkout with session/actor and authoritative-clock binding. B should report selector, cross-role/faction, granted/revoked/expired/unknown, durable reopen, and checkpoint-plus-tail outcomes against that exact composition.
- Checkpoint-backed Pool projection remains outside the currently established contract. The tested replay path reconstructs Pool state from the complete EventStore stream and compares generic checkpoint-plus-tail recovery.
- **未覆盖：** U9, full backend, Harness `all`, deployment activation, live Unreal transport, complete siege initialization-to-reader, Presence source completion, and M2-2/U7 closure.

The first unadapted run is retained as a diagnostic only. It returned `8 failed, 172 passed, 5 warnings` at fixture setup with `pack_parent_identity_mismatch`. No source file was changed by that run or its adaptation.
