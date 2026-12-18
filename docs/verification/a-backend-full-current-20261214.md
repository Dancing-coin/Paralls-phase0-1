# A current full-backend verification — 2026-12-14

## Scope

Fresh root-level `python -m pytest -v` run against A worktree HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` and its existing mixed working tree. The inherited `GIT_CONFIG_VALUE_0` / `GIT_CONFIG_COUNT` variables were removed from this verification process so child Git commands receive a valid environment. No environment values were changed outside the test command.

## Result

The suite completed in 2070.15 seconds with exit code 1:

- 12,122 passed
- 6 failed
- 2 skipped
- 2 xfailed
- 244 warnings

The six failures are all in Godot or asset-verification tests:

- `test_root_motion_probe_reports_imported_measurements_for_primary_packages`
- `test_probe_proves_shared_library_and_motor_ownership`
- `test_actor_demo_switches_real_character_actor_player_shells`
- `test_three_user_models_bind_real_skeleton_and_animations`
- `test_player_and_agent_combat_cross_live_websocket`
- `test_archive_door_role_scene_uses_the_current_active_skin_contract`

Five failures involve Godot probes or scenes with missing `.godot/imported` resources, or resources that therefore did not load. The archive-door source assertion expects `resolve_motion_realization(...)` on `KnightRoleSkin.gd`, while the current script extends `CharacterPackagePresentationAdapter.gd` and does not declare that exact method. These failures remain open for their Godot/asset owners. The run does not provide a passing full-backend gate.

Raw output is preserved outside the repository at `F:/paralls-verification/thread-a/full-backend-current-a-20261214-02.log`.

## Recovered test failures from the prior focused audit

The five previously failing backend nodes were corrected or isolated by their current contracts:

- Legacy snapshots omit unknown `event_time` when serialized. `GameplayEvent` now applies that rule at its serializer boundary. Snapshot and persistence tests returned `29 passed`.
- Population recovery measurement now passes with the inherited Git config variables removed from the test environment: `2 passed`.
- Population cold-ready report test passes against the current report schema: `5 passed`.

These focused passes do not waive the six full-run Godot/asset failures.

## Documentation and workspace checks

Harness `docs` passed all six checks and cleanup, exit code 0, run ID `985a46703685463389a28d1ce583b17f`. Exported evidence is under `F:/paralls-verification/thread-a/h1197-docs-20261214-01/`. `git diff --check` passed with existing CRLF conversion notices. `.harness` has no run artifacts.

After recording the result in the A board and daily log, Harness `docs` passed all six checks and cleanup again, exit code 0, run ID `2bf98aa0089c4a6696c1570f9decfcc5`. Exported evidence is under `F:/paralls-verification/thread-a/h1197-post-ledger-docs-20261214-01/`.

Harness `all`, shared append-boundary enforcement and Architecture v2 acceptance remain open. No commit, push or merge was made.
