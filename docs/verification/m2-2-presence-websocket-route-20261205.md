# M2-2 Presence WebSocket session route

## Scope and baseline

- Unit: expose the existing historical Presence `GameplayReadAs` reader through a session-bound `presence_read` WebSocket message.
- Code base: A branch at `186082cfa1cafdd4d6674d596b4a0325042d8f50` plus the uncommitted route and test changes recorded in this evidence.
- Runtime: Python `3.12.2` (`D:\python\python.exe`), SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw outputs are under `F:\paralls-verification\thread-a\presence-route-regression-20261205-01\`, `presence-route-selections-20261205-01\`, `presence-route-full-20261205-01\`, and `presence-route-failure-triage-20261205-01\`.

## Implementation and verified behavior

`backend/app/main.py` handles `presence_read` using the active WebSocket session binding, its backend-issued allowed actor set, and the authoritative session world clock. It accepts the exact request fields `actor_ref`, `organization_ref`, `place_ref`, and `as_of_tick`. Invalid input returns `presence_read_input_invalid`. Missing, expired, stale, unauthorized, future-tick, or unavailable projections fail closed with a session or unavailable error. Successful requests delegate to the already-registered `fact:place:gate-03:passability` reader with organization/place scope and return its scoped facts.

`backend/tests/test_websocket_connection_context.py::test_presence_read_uses_bound_actor_scope_and_authoritative_world_clock` verifies the successful response, bound actor enforcement, future-tick rejection, exact payload validation, read arguments, and unchanged event-store snapshot.

## Verification

| Check | Result | Raw evidence |
|---|---|---|
| Focused regression: Presence historical reader, Morale qualification, siege runtime, Information replay, WebSocket connection context | `146 passed, 5 warnings`, exit 0 | `presence-route-regression-20261205-01/pytest.log` |
| Frozen ownership / modifier / equipment / inventory / shared-replay selections | `24 / 12 / 87 / 56 / 990` selected, each `problems=0 improvements=0` | `presence-route-selections-20261205-01/{ownership,modifier,equipment,inventory,shared-replay}.log` |
| Presence route selection | `selected=1 problems=0 improvements=0` | `presence-route-selections-20261205-01/route-final-selection.log` |
| Registered selections | 132 manifests executed. One existing divergence: `test_run_exact_retry_survives_durable_reopen[start]`; see full log and isolated rerun | `presence-route-selections-20261205-01/registered/`, `summary.log` |
| Full backend | **Failed**, exit 1: `11163 passed, 6 failed, 2 skipped, 2 xfailed, 238 warnings` in `1310.13s` | `presence-route-full-20261205-01/pytest.log`, `junit.xml` |
| Isolated rerun of all six full-backend failures | All six reproduced, exit 1 | `presence-route-failure-triage-20261205-01/triage.log` |
| Detached commit verification for `cfa4911fba6b79f6e54df675e34dee0f41fe28ff` | Presence route plus historical Presence runtime: `25 passed, 5 warnings`, exit 0; detached `app.__file__` verified | `presence-route-detached-cfa4911f-20261205-01/pytest.log` |
| Whitespace check | `git diff --check` clean | command output in task session |

The six isolated failures were `test_all_22_repaired_budgets_equal_fixed_official_usage` (the installed Python environment lacks `tokenizers`), two Godot headless probes unable to resolve project script types, `test_run_exact_retry_survives_durable_reopen[start]` (persisted receipt mismatch), `test_cold_ready` (missing `resource_bounds` report key), and `test_recovery_owner_probe_measures_original_startup_before_full_oracle` (inherited malformed `GIT_CONFIG_VALUE_0`). These are current A-worktree full-suite failures. No detached-parent full-suite comparison was run in this unit.

## Static call-path review

- `backend/app/main.py::_handle_envelope` contains `morale_read` and `presence_read` message branches. The Presence branch calls `m6_5_siege_runtime.read_as.read_as` with the bound actor as principal, organization/place scope, requested historical tick, authoritative world tick, and the registered Presence FactType.
- `backend/app/gameplay/m6_5_siege_runtime.py` assembles the `GameplayReadAs` instance. Prior Presence reader evidence covers historical state reconstruction, qualification, and builder wiring.
- This unit adds no writer, EventSchema, Owner, FactType, or persistence path. It delegates historical evaluation to the existing reader and performs no writes.
- Checked with `rg` across `backend/app` and connection-context tests. No separate production caller of this new WebSocket message was found in this unit.

## Not covered and status

- Verified here: A-side WebSocket session route contract and focused route behavior, including zero-write behavior.
- Static only: reader assembly and registered FactType/source chain, based on prior A Presence reader evidence.
- Not verified: complete B selector/session acceptance, cross-role and cross-faction end-to-end matrix, deployment, live Unreal transport, complete siege, Harness `all`, or clean-environment full-backend pass.
- M2-2/U7 and Architecture v2 remain incomplete. No `integration` or `main` ref was changed.
