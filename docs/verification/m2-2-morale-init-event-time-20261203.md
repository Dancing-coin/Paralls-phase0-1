# Morale initialization event time propagation

## Scope

Code commit `7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31` adds the optional `event_time` input to `MoraleRefoldAuthority.initialize` and forwards the committed casualty event time when the first casualty refold initializes the Pool. The optional value reaches `PoolAuthorityService.initialize`, whose persistence and idempotency behavior is covered by commit `d2db862ff11fe26b3cada65048e2e96d7dfc30d6`. Calls without a time retain the previous event shape.

## Verification

- RED before the code change reproduced the missing timestamp. `test_first_valid_casualty_initializes_and_refolds_morale_from_the_configured_baseline` observed `[None, 42]` for the Pool initialization and adjustment events. Raw output is `F:/paralls-verification/thread-a/m2-2-morale-init-event-time-red-20261203-02/focused.log`.
- Exact-commit focused tests on detached worktree `F:/codex-temp/a-morale-init-time-verify-7a191ebd` returned `28 passed, 2 warnings`. The regression confirms a casualty at tick 42 persists tick 42 on both generated Pool events. Raw output is `F:/paralls-verification/thread-a/m2-2-morale-init-event-time-exact-7a191ebd-20261203-01/focused.log`.
- The exact-commit `m2-2-morale-event-time` selection returned `selected=2 problems=0 improvements=0`, and `m1-3-pool` returned `selected=50 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990`, all with zero problems and improvements.
- The environment used Python `3.12.2`, SQLite `3.43.1`, and imported `app` from the detached A worktree. Python temporary files, pytest temporary files, and raw output were directed to F:.

## Remaining coverage

The full backend, Harness all, production Morale command assembly, subject-facing positive `GameplayReadAs`, session/authoritative-clock binding, and end-to-end reader replay were not run. This closes the Morale initialization timestamp propagation slice only. M2-2/U7 remains incomplete pending the normal integration of its dependency commits and B's reader verification.

The slice can be reverted independently with `git revert 7a191ebdb2b1c1baa69f0751b5d880c6c5f7bd31`, provided its Pool dependency is also reverted or otherwise remains available.
