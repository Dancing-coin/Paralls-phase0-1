# B Morale `GameplayReadAs` first slice

- Initial base: `90db1e915b38ef1ff88f4ab6f30a8dd824c6f4c0`; rebased onto A tip `8658c0aca0c22f71da7c9feee6043a40188890ef`
- B code SHA: `e2e79a3241a233e3cf7f9e9b92255c71e62f6316`
- Branch: `thread-b/morale-read-as-20261203`
- Scan/test command: `rg -n "GameplayReadAs|qualification_at|projection_at|POOL_EVENT_TYPES" backend/app/gameplay/read_as.py backend/app/gameplay/morale_refold_runtime.py backend/tests/test_morale_read_as.py`
- Verification command: Python `3.12.2`, `PYTHONPATH=<this worktree>\backend`, `python -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-b\m2-2-morale-read-as-20261203-01\pytest-temp-final` followed by seven named test files listed below
- Scan time: 2026-12-03, Asia/Shanghai
- Conclusion level: tested first slice; positive production read and integration remain unverified

## Implemented in B-owned files

- `GameplayReadAs` accepts an optional Morale authority and server-provided authoritative tick. It validates the registered Morale Owner, pool primitive, `gameplay.pool@1` mapping, faction visibility selector, exact organization/role scope, and Organization historical qualification before returning a fact.
- `MoraleRefoldAuthority.projection_at` rebuilds the Pool stream at `as_of_tick`, verifies committed transaction receipts and source revision pins, and fails closed when the stream has missing/non-monotonic event times, an incomplete receipt, an unsupported transaction or a malformed Pool history.
- Information reads remain on the existing path. Morale qualification absence and a future `as_of_tick` return no fact or reject without writing.
- A reader projection test uses a committed EventStore fixture with a timestamped Pool initialization because the current `PoolAuthorityService.initialize` API cannot write `event_time`. This validates projection behavior only and does not validate a production Morale initialization path.

## Verification

- Environment command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -c "import sys, app; print(sys.version); print(app.__file__)"`
- Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/environment-final.log`
- Result: Python `3.12.2`; `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-b-information-replay-20261127/backend/app/__init__.py`.
- Focused pytest covered `test_morale_read_as.py`, `test_morale_refold_runtime.py`, `test_organization_qualification_runtime.py`, `test_siege_information_runtime.py`, `test_information_replay_checkpoint.py`, `test_m6_5_siege_runtime.py`, and `test_websocket_connection_context.py`.
- Result: `118 passed, 6 warnings in 5.92s`, exit code `0`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/focused-final.log`.
- First-slice selection `docs/verification/selection/m2-2-b-morale-read-as-first-slice.json` returned `selected=4 problems=0 improvements=0`, exit code `0`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/selection.log`; per-run output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-selection-20261203-01/`.
- `git diff --check` returned exit code `0`. Raw output: `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/diff-check.log`.
- Full backend, frozen five selections, all registered selections, and Harness all were not run.

## A qualification dependency recheck

- A reported commits `5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee`, `86255953277080142e7404a10d1548db1f305987`, and `239d3a96e80201eee0796ec0a5bd39a394601dfb` as a complete dependency set. A reports `62 passed` and qualification selection `selected=33 problems=0 improvements=0`; these results were not independently rerun here. The commits remain on `origin/thread-a/organization-qualification-delivery-20261203`, outside current `origin/integration`.
- The current B tree already has the same `GameplayEvent.event_time` field and byte-identical `organization_qualification_runtime.py` as the reported commits. The Morale read path already calls `qualification_at` with the request's `as_of_tick` and server-supplied `authoritative_tick`.
- A fresh RED probe confirmed R-B-002 remains open: `PoolAuthorityService.initialize` has no `event_time` parameter, preventing the B-owned Morale wrapper from persisting initialization time through its normal writer. The probe was removed without retaining a failing test or production change. Pool implementation ownership is shared/A-side, so the existing request remains the handoff path.
- R-B-003 remains open because `QualificationKey.organization_ref` rejects the registered Morale ID `organization:garrison:east@1`. The reader therefore has no positive end-to-end qualification result for the registered garrison. Raw command outputs are in `F:/paralls-verification/thread-b/m2-2-morale-event-time-20261203-01/`.
- After the probe was removed, a fresh rerun returned `118 passed, 6 warnings` for the seven focused files and `selected=4 problems=0 improvements=0` for the registered first-slice selection. Python `3.12.2`, F-worktree `app.__file__`, and `git diff --check` were verified. Latest fetched `origin/integration` is `cd79102589670d64ac8d8b342dd91673c4d710e3`; the A delivery remains on its separate branch.

## U1-U10 status

| Item | Status | Evidence or remaining work |
|---|---|---|
| U1 contract | Done as input | A contract `docs/verification/m2-2-read-as-next-batch-contract-20261129.md` |
| U2 Owner/FactType semantics | Static | Morale declaration is read from the M6-5 pack in the focused tests |
| U3 authoritative facts | Partial | Existing Morale refold writes timestamped adjustments; Pool initialization has no time input |
| U4 event schema and P-3 | Static/current test | Existing Pool schema mapping is checked by `GameplayReadAs`; no schema was added |
| U5 rules package | Static/current test | Existing Morale package is loaded by the new reader tests |
| U6 read paths | Partial | Reader API added; runtime assembly and authenticated application route are not wired |
| U7 `read_as` | Partial | Qualification denial, future clock and missing-time cases fail closed; positive scoped read is blocked |
| U8 replay | Partial | Full-stream historical projection fixture is tested; Morale checkpoint + tail and durable reopen are not tested |
| U9 probe | Not run | Requires a positive authenticated production read path |
| U10 evidence | Done for this slice | This file and the F-drive raw outputs above |

## Blocking inputs registered for A

- `R-B-002` requests timestamped Pool initialization and agreement on Morale/runtime and application-route assembly ownership.
- `R-B-003` records that Organization qualification validation rejects the already-registered Morale reference `organization:garrison:east@1` because its current regex disallows the additional colon. The constructor failure was observed in `F:/paralls-verification/thread-b/m2-2-morale-read-as-20261203-01/red2.log`.
- Presence remains unavailable because its authoritative breach/impact source and time contract are not supplied.

No Morale/Presence migration completion, U7 completion, selection pass, or Architecture v2 acceptance is claimed.
