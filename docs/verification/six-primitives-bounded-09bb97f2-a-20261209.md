# Six primitives bounded regression — exact A commit

## Commit and environment

- A code commit: `09bb97f2cbcce943aa70ff2aa1f89c4e24940047`
- Parent: `693e5466c9686abd6d9d839f5191ff388134180e`
- Checkout: clean detached worktree at `F:\codex-temp\six-primitives-09bb97f2-verify`.
- Python: `3.12.2`, executable `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\six-primitives-09bb97f2-verify\backend\app\__init__.py`.
- `PYTHONPATH` pointed to that checkout's `backend`. `TMP`, `TEMP`, `TMPDIR` and pytest basetemp were under the F-drive run directory.

## Focused command and result

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\six-primitives-bounded-09bb97f2-20261209-01\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_pool_checkpoint.py backend/tests/test_holdings_runtime.py backend/tests/test_holdings_fact_type_registry.py backend/tests/test_process_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_life_state_case_death_caller.py backend/tests/test_life_state_replay_participant.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_ownership_checkpoint.py
```

Result: **259 passed, 6 warnings**, exit 0, in 13.48 seconds. `test_process_runtime.py` covers the temporal selector's catch-up budget without merging ticks and suppresses interrupted/terminal process work. The combined set also covers Pool checkpoint replay, Holdings runtime/registry, Place passability, LifeState/Gate domain behavior, and Bond lifecycle/checkpoint.

Raw environment and pytest output are in `F:/paralls-verification/thread-a/six-primitives-bounded-09bb97f2-20261209-01/pytest-temp/`. The detached worktree status was clean before removal.

## Evidence scope

| Primitive | Evidence in this run | Still outside this run |
|---|---|---|
| Machine | LifeState and Facility/Gate domain tests | Generic Machine evaluation, tri-state conditions, pending/locked writes, revision-triggered evaluation and durable generic replay |
| Pool | Explicit integration API, revision pins, checkpoint/rebuild and bounded operations | Production rate-bearing caller, rate units/model, authoritative tick and pause/handoff/version settlement contracts |
| Holdings | Quantity/reservation lifecycle, registry and replay tests | Inventory production write-path integration through shared `inventory_runtime.py`; domain item/container and quality-source mapping |
| Process | Lifecycle projection, tick identity/selection, catch-up budget, interruption/resume and checkpoint/tail tests in the Process module | Production scheduler/dispatch, authoritative tick owner, catch-up policy beyond the bounded selector, durable temporal scheduling composition, versioned exit-condition inputs and Pool settlement receipt contract |
| Place | Gate passability and evidence-backed unknown behavior | Generic actor occupancy/movement event writer, path/occupancy revision history, generic schema ownership and durable movement replay |
| Bond | Lifecycle, transfer/revoke/expiry projection and checkpoint behavior | Formal transfer-summary conflict resolution and full M1-1 gates |

- **Branch verified**: yes, for the exact commit and listed tests.
- **Entered integration and reverified**: no.
- **Accepted by another thread on this baseline**: not verified.
- Full backend, Harness all, U9, integration composition, deployment, live Unreal, complete siege, and overall six-primitive acceptance were not run.
