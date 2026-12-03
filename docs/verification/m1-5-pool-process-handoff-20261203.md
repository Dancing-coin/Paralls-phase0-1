# M1-5 Pool-to-Process settlement handoff contract

## Scope

This slice adds a durable integration contract test for the existing Pool authority and Process projector. It changes no production runtime, EventSchema, event payload, Owner registration, or domain writer. The test models the initiating Owner committing Process progress only after Pool returns its committed receipt.

Code/test commit: `e304803f44a8dbda5e5b47b2e4457776814c30a8`.

## Verified

Environment: Python `3.12.2`, SQLite `3.43.1`. `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `PYTHONPATH` pointed to that worktree's `backend` directory. Raw outputs are under `F:/paralls-verification/thread-a/m1-5-pool-process-handoff-20261203-01/`.

- `python -m pytest backend/tests/test_process_runtime.py backend/tests/test_pool_runtime.py -q` returned `63 passed, 2 warnings`.
- The registered temporal Process selection returned `selected=6 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990` nodes, all with zero problems and improvements, totaling 1,169 nodes.
- All 99 registered unit selections returned zero problems and improvements across 748 selected node occurrences.
- `git diff --check` passed for the test and manifest changes.

The new contract test demonstrates that a stale Pool revision raises `revision_conflict` while Process remains at step zero and the Pool value stays unchanged. A valid tick settles once using `process-tick:<process_id>:<world_tick>` for the idempotency key and window reference. After closing and reopening the durable store, retry returns the original `duplicate_replayed` Pool receipt with the same transaction and resulting Pool revision. Only then does the initiating Owner append its Process step with the Pool transaction/event references and read revision. Checkpoint plus tail reconstruction matches full replay.

The first focused invocation could not create pytest's nested temporary directory because the unique F-drive run root had not yet been created. The run root was created, and the focused command then passed. Successful command output and environment are preserved in `process-pool-focused.log` and `environment.log`.

## U1–U11 for this slice

| Unit | Status |
|---|---|
| U1 Owner authorization and revision authority | Existing Pool and synthetic initiating Owner APIs only; no production caller added |
| U2 Durable next tick and lifecycle projection | Not implemented by this slice |
| U3 Process EventSchema registration | No event type or schema changed |
| U4 Deterministic tick selection | Previously verified in the temporal selector slice; unchanged here |
| U5 Pool settlement and receipt-driven step advance | Handoff contract verified through existing Pool receipt and initiating Owner append; no production adapter added |
| U6 Caller integration | Not implemented |
| U7 Visibility and subject reads | Not changed or verified |
| U8 Versioned tick/exit policy resolution | Not implemented |
| U9 Regression | Focused, temporal, frozen-five, and all registered selections passed; full backend not run for this test-only increment |
| U10 Evidence | Recorded here and in A daily/handoff |
| U11 Temporal selection | Six-node selection pinned to code/test commit `e304803f` |

## Remaining work

This test proves existing Pool idempotency and receipt recovery can support a two-Owner handoff. It does not implement the authorized domain consumer or production Process event writer. Durable `next_tick` derivation, versioned tick and exit policy resolution, clock authorization binding, production Pool-to-Process integration, Status domain adoption, and additional Process families remain open. The full backend was not run for this test-only change. Harness all, deployment, production Gate values, live Unreal transport, complete siege, and replay scaling remain unverified.
