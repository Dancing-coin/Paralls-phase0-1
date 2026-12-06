# B Morale `GameplayReadAs` acceptance slice

- B branch: `thread-b/morale-read-as-20261203`
- A compatibility input: `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, parent `8e83b7c63a135cf274e00d0220a9f05a802b39ed`
- B-applied dependency commit: `89e9e5f7`
- B reader implementation commit: `5d5f25660303ea785dae9bed4e3d20786180b07e`
- Verification checkout: `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127`
- Scan/test date: 2026-12-06, Asia/Shanghai
- Conclusion level: focused behavior tested; transport and full M2-2/U7 acceptance remain incomplete

## Changes and verified behavior

- A's compatibility commit adds optional Pool initialization `event_time` to the digest and committed event, accepts hierarchical Organization references such as `organization:garrison:east@1`, and retains malformed-reference rejection. The cherry-pick conflicted in already-present Organization qualification files and the EventSchema registry import. The result retains B's registry declaration and applies the validated A regex and Pool/tests changes. No other A commits were incorporated.
- B's `MoraleRefoldAuthority.initialize` now forwards optional `event_time`. `build_m6_5_siege_runtime` composes Morale and Information FactType registries and gives its `GameplayReadAs` the Morale authority. Before these changes, the forwarding test failed with `unexpected keyword argument 'event_time'`, and the assembled reader test failed with `read_as_fact_type_unknown`.
- A valid faction qualification returned Morale `100` at tick 10 and `75` after the committed tick-11 Pool adjustment. Assertions check the Owner, event time, and source revision. Reads left the EventStore snapshot unchanged.
- A wrong role and a different-faction-only qualification returned no fact. A grant starting at tick 5 was visible at tick 29 and hidden at its tick-30 expiry. A subsequent revocation preserved the tick-39 read and hid tick 40.
- Durable reopen preserved the Pool initialization timestamp and qualification stream. After a grant checkpoint, a Morale Pool adjustment and qualification revocation formed the tail. On reopen, generic checkpoint-plus-tail replay matched continuous full replay for state, source revision vector, and applied event IDs. `GameplayReadAs` then returned historical Morale at tick 19 and no fact after revocation at tick 20 without writing.
- The Pool projector has no checkpoint input API. The read itself reconstructs from complete EventStore streams, so this evidence covers persisted checkpoint/tail equivalence alongside post-reopen Morale reads. It does not claim checkpoint-backed Pool projection.

## Verification

- Environment command used `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`, `PYTHONPATH=<this worktree>\backend`, `import sys, sqlite3, app; print(sys.version); print(sqlite3.sqlite_version); print(app.__file__)`.
- Environment output: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/backend/app/__init__.py`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/environment-final.log`.
- Focused command ran nine files: `test_morale_read_as.py`, `test_morale_refold_runtime.py`, `test_pool_runtime.py`, `test_organization_qualification_runtime.py`, `test_gameplay_event_store_persistence.py`, `test_siege_information_runtime.py`, `test_information_replay_checkpoint.py`, `test_m6_5_siege_runtime.py`, and `test_websocket_connection_context.py`.
- Focused result: `176 passed, 6 warnings in 7.35s`, exit `0`. Raw log: `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/focused-final.log`.
- Registered reader selection `docs/verification/selection/m2-2-b-morale-read-as-first-slice.json`: `selected=9 problems=0 improvements=0`, exit `0`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/selection-morale-reader.log`.
- Frozen selections Ownership, Modifier, Equipment, Inventory and Shared Replay returned respectively `24/12/87/56/990`, all `problems=0 improvements=0`, exit `0`. Raw logs are `selection-ownership.log`, `selection-modifier.log`, `selection-equipment.log`, `selection-inventory.log`, and `selection-shared-replay.log` in the same raw directory.
- P-1 scanned the six staged documentation, daily, and selection files relative to `5d5f25660303ea785dae9bed4e3d20786180b07e` across five credential-pattern families. Result: `patterns_scanned=5 credential_pattern_hits=0`; no match required SHA-256 or public-status classification. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/p1-staged-docs.log`.
- `git diff --cached --check` returned exit code `0`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/diff-check-final.log`.
- Not run: all registered unit selections, full backend, Harness all, U9 probe, production Morale transport, deployment, live Unreal transport, and complete siege.

## U1-U10 status

| Item | Status | Evidence or remaining work |
|---|---|---|
| U1 contract | Done as input | A contract `docs/verification/m2-2-read-as-next-batch-contract-20261129.md` |
| U2 Owner/FactType semantics | Tested at reader boundary | M6-5 Morale declaration is present in the composed runtime registry and accepted by the reader |
| U3 authoritative facts | Partial | Morale initialization and adjustment events are timestamped and receipt-checked; production casualty-to-refold initialization is not exercised by this slice |
| U4 event schema and P-3 | Existing mapping tested | Pool events use existing schema; no event types were added |
| U5 rules package | Tested | M6-5 runtime constructs the reader from the loaded Morale and Information registries |
| U6 read paths | Partial | M6-5 runtime reader is assembled; `main.py` has no Morale WebSocket read message or session/actor binding test |
| U7 `read_as` | Partial | Positive values, role/faction isolation, history, expiry and revocation verified; transport-level session binding remains unverified |
| U8 replay | Partial | Durable reopen and generic checkpoint-plus-tail/full-replay equality tested; Pool projection remains checkpoint-free and reads full streams |
| U9 probe | Not run | Requires authenticated production Morale read transport |
| U10 evidence | Done for this slice | This file, selection manifest and F-drive logs |

## Remaining boundaries

- R-B-002 Pool timestamp input and R-B-003 hierarchical Organization reference no longer block this Morale reader slice.
- `main.py` currently handles `information_report_read` and `information_knowledge_read`; no Morale route binds the caller to a session actor and server clock. This remains outside the verified runtime reader behavior.
- The checkpoint is the generic `GameplayProjectionReplay` checkpoint for committed events. Morale's `projection_at` rebuilds its Pool stream from full EventStore history and does not consume the checkpoint.
- The Organization qualification writer in this test is invoked directly. Production authenticated Organization-authority command assembly remains separate and unverified.
- Presence has a separate source/time contract gap. M2-2/U7, U9, full backend, Harness all, production Gate activation, deployment, live Unreal transport and complete siege are not complete or verified here.
